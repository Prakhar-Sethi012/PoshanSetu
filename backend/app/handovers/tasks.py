import asyncio
from collections import defaultdict
from datetime import datetime, timedelta
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.models import User
from app.core.celery_app import celery_app
from app.handovers.models import HandoverAnticollusionAlert, HandoverEvent
from app.notifications.dispatcher import LiveNotificationDispatcher
from app.shared import clock
from app.shared.audit_stub import log_audit_event
from app.shared.auth_stub import set_system_rls_context
from app.shared.db import AsyncSessionLocal, engine
from app.shared.enums import HandoverStatus, Role, UrgencyTier
from app.shared.notification_dto import NotificationRequestDTO, SafeTemplateVars
from app.shared.notify_stub import NotificationDispatcherProtocol


def _has_rapid_offline_burst(timestamps: list[datetime], *, min_events: int = 3, max_gap_seconds: float = 5.0) -> bool:
    if len(timestamps) < min_events:
        return False
    ordered = sorted(timestamps)
    streak = 1
    for idx in range(1, len(ordered)):
        gap = (ordered[idx] - ordered[idx - 1]).total_seconds()
        if gap < max_gap_seconds:
            streak += 1
            if streak >= min_events:
                return True
        else:
            streak = 1
    return False


async def _resolve_supervisor_for_aww(db: AsyncSession, aww_user_id: str) -> str:
    aww = await db.scalar(select(User).where(User.user_id == aww_user_id))
    if aww is not None and aww.sector_id:
        sup = await db.scalar(
            select(User)
            .where(
                User.role == Role.SUPERVISOR.value,
                User.sector_id == aww.sector_id,
                User.is_active.is_(True),
            )
            .limit(1)
        )
        if sup is not None:
            return sup.user_id
    fallback_sup = await db.scalar(
        select(User)
        .where(User.role == Role.SUPERVISOR.value, User.is_active.is_(True))
        .limit(1)
    )
    return fallback_sup.user_id if fallback_sup is not None else "stub-supervisor-01"


async def run_handover_anticollusion_check(
    db: AsyncSession,
    notifier: NotificationDispatcherProtocol | None = None,
) -> dict:
    """Expire stale PENDING_BENEFICIARY_ACK handovers (>72h) and flag anomalous AWW patterns."""
    await set_system_rls_context(db)
    now = clock.get_now()
    dispatcher = notifier or LiveNotificationDispatcher()

    # 1. Auto-expire handovers older than 72h still in PENDING_BENEFICIARY_ACK
    expiry_cutoff = now - timedelta(hours=72)
    stale_rows = (
        await db.scalars(
            select(HandoverEvent).where(
                HandoverEvent.status == HandoverStatus.PENDING_BENEFICIARY_ACK.value,
                HandoverEvent.initiated_at < expiry_cutoff,
            )
        )
    ).all()

    expired_ids: list[str] = []
    for ev in stale_rows:
        ev.status = HandoverStatus.EXPIRED_UNCONFIRMED.value
        expired_ids.append(ev.handover_id)
        await log_audit_event(
            db,
            actor_id="system-handover-anticollusion",
            action="HANDOVER_EXPIRED_UNCONFIRMED",
            target_id=ev.handover_id,
            payload={
                "aww_user_id": ev.aww_user_id,
                "awc_id": ev.awc_id,
                "initiated_at": ev.initiated_at.isoformat(),
            },
        )
    await db.flush()

    # 2. Evaluate rolling 7-day window per AWW
    window_start = now - timedelta(days=7)
    recent_rows = (
        await db.scalars(
            select(HandoverEvent).where(HandoverEvent.initiated_at >= window_start)
        )
    ).all()

    by_aww: dict[str, list[HandoverEvent]] = defaultdict(list)
    for ev in recent_rows:
        by_aww[ev.aww_user_id].append(ev)

    flagged_awws: list[dict[str, object]] = []
    for aww_user_id, events in sorted(by_aww.items()):
        reasons: list[str] = []

        expired_count = sum(
            1 for ev in events if ev.status == HandoverStatus.EXPIRED_UNCONFIRMED.value
        )
        if expired_count >= 3:
            reasons.append(f"EXPIRED_UNCONFIRMED_GE_3:{expired_count}")

        offline_events = [
            ev for ev in events if ev.verification_path == "OFFLINE_CANVAS"
        ]
        sig_counts: dict[str, int] = defaultdict(int)
        for ev in offline_events:
            if ev.signature_hash:
                sig_counts[ev.signature_hash] += 1
        dup_sigs = {k: v for k, v in sig_counts.items() if v >= 2}
        if dup_sigs:
            reasons.append(f"DUPLICATE_SIGNATURE_HASH:{max(dup_sigs.values())}")

        if _has_rapid_offline_burst(
            [ev.captured_at_device_utc for ev in offline_events]
        ):
            reasons.append("RAPID_OFFLINE_CONFIRM_LT_5S")

        no_qr_count = sum(
            1
            for ev in events
            if (not ev.child_qr_present) or (ev.signature_hash or "").startswith("NO_QR:")
        )
        if len(events) >= 5 and ((no_qr_count / len(events)) * 100.0) > 20.0:
            reasons.append(f"HIGH_NO_QR_FALLBACK_RATE:{no_qr_count}/{len(events)}")

        if reasons:
            supervisor_id = await _resolve_supervisor_for_aww(db, aww_user_id)
            awc_id = events[0].awc_id if events else "UNKNOWN"
            for r in reasons:
                code = (
                    "QR_LESS_RATE_EXCEEDED"
                    if r.startswith("HIGH_NO_QR_FALLBACK_RATE:")
                    else "UNUSUAL_ASHA_COSIGN_PAIRING"
                    if r.startswith("UNUSUAL_ASHA")
                    else "SAME_DEVICE_FALLBACK_CONCENTRATION"
                    if r.startswith("DUPLICATE_SIGNATURE_HASH:")
                    else "REPEATED_CARD_LOST"
                )
                existing_alert = await db.scalar(
                    select(HandoverAnticollusionAlert).where(
                        HandoverAnticollusionAlert.aww_user_id == aww_user_id,
                        HandoverAnticollusionAlert.indicator_code == code,
                        HandoverAnticollusionAlert.status == "OPEN",
                        HandoverAnticollusionAlert.created_at >= window_start,
                    )
                )
                if existing_alert is None:
                    db.add(
                        HandoverAnticollusionAlert(
                            alert_id=f"HCA-{uuid4().hex[:10].upper()}",
                            handover_id=events[0].handover_id if events else None,
                            aww_user_id=aww_user_id,
                            pseudonym_id=None,
                            awc_id=awc_id,
                            indicator_code=code,
                            severity="HIGH",
                            details_json={
                                "action": "SUPERVISOR_ALERT",
                                "detail": r,
                                "expired_count_7d": expired_count,
                                "offline_count_7d": len(offline_events),
                            },
                            status="OPEN",
                            created_at=now,
                        )
                    )
            await log_audit_event(
                db,
                actor_id="system-handover-anticollusion",
                action="HANDOVER_ANTICOLLUSION_ALERT",
                target_id=aww_user_id,
                payload={
                    "reasons": reasons,
                    "expired_count_7d": expired_count,
                    "offline_count_7d": len(offline_events),
                    "supervisor_id": supervisor_id,
                },
            )
            await dispatcher.dispatch(
                db,
                NotificationRequestDTO(
                    recipient_user_id=supervisor_id,
                    channel_preference="PUSH",
                    template_key="SUPERVISOR_ANTICOLLUSION_ALERT",
                    locale="mr",
                    urgency=UrgencyTier.EXPRESS,
                    template_vars=SafeTemplateVars(
                        urgency_tier="EXPRESS",
                        deep_link=f"/handovers/anticollusion/{aww_user_id}",
                        item_count=len(reasons),
                    ),
                ),
            )
            flagged_awws.append({"aww_user_id": aww_user_id, "reasons": reasons})

    await db.commit()
    return {
        "checked_at_utc": now.isoformat(),
        "expired_count": len(expired_ids),
        "expired_handover_ids": expired_ids,
        "flagged_awws": flagged_awws,
    }


async def _run_with_db(coro_fn) -> dict:
    try:
        async with AsyncSessionLocal() as db:
            return await coro_fn(db)
    finally:
        await engine.dispose()


@celery_app.task(name="app.handovers.tasks.handover_anticollusion_check")
def handover_anticollusion_check() -> dict:
    return asyncio.run(_run_with_db(run_handover_anticollusion_check))
