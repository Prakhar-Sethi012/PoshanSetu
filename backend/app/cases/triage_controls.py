from datetime import datetime, timedelta
import logging
from uuid import uuid4
from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.cases.fsm import TERMINAL_STATUSES
from app.cases.models import BlockTriageState, CaseRecord, ShadowAlertLog
from app.core.config import get_settings
from app.core.redis_client import get_async_redis_client
from app.notifications.dispatcher import LiveNotificationDispatcher
from app.shared.audit_stub import log_audit_event
from app.shared.enums import CaseStatus, Role, UrgencyTier
from app.shared.notification_dto import NotificationRequestDTO, SafeTemplateVars
from app.shared.notify_stub import NotificationDispatcherProtocol

logger = logging.getLogger("poshan_setu.triage_controls")

# Process-local fallback (non-production only) for mo_urgent_cap:{mo_id}:{YYYY-MM-DD}
_LOCAL_MO_CAPS: dict[str, int] = {}


def reset_local_mo_caps(mo_id: str | None = None, day_str: str | None = None) -> None:
    """Synchronous test/reset helper to clear in-process MO cap fallback counters."""
    if mo_id and day_str:
        _LOCAL_MO_CAPS.pop(f"mo_urgent_cap:{mo_id}:{day_str}", None)
        return
    _LOCAL_MO_CAPS.clear()


async def reset_mo_caps_async(mo_id: str | None = None, day_str: str | None = None) -> None:
    """Async reset helper clearing both local fallback and Redis MO cap counters."""
    reset_local_mo_caps(mo_id, day_str)
    try:
        client = get_async_redis_client()
        if mo_id and day_str:
            await client.delete(f"mo_urgent_cap:{mo_id}:{day_str}")
        else:
            keys = [k async for k in client.scan_iter("mo_urgent_cap:*")]
            if keys:
                await client.delete(*keys)
    except Exception:
        pass


def get_mo_daily_cap_limit() -> int:
    return int(get_settings().mo_daily_urgent_cap)


def _cap_key(mo_id: str, now: datetime) -> str:
    return f"mo_urgent_cap:{mo_id}:{now.strftime('%Y-%m-%d')}"


async def increment_mo_urgent_cap(mo_id: str, now: datetime) -> tuple[int, int]:
    """Atomically increment mo_urgent_cap:{mo_id}:{YYYY-MM-DD} with 24h TTL via async Redis."""
    cap = get_mo_daily_cap_limit()
    key = _cap_key(mo_id, now)
    try:
        client = get_async_redis_client()
        count = int(await client.incr(key))
        if count == 1:
            await client.expire(key, 86400)
        return count, cap
    except Exception as exc:
        if get_settings().env == "production":
            logger.error("Redis unavailable incrementing MO daily cap in production: %s", exc)
            raise HTTPException(status_code=503, detail="Triage cap service unavailable") from exc
        logger.warning(
            "Redis unavailable for MO daily cap (%s); using process-local counter fallback.",
            exc,
        )
        _LOCAL_MO_CAPS[key] = _LOCAL_MO_CAPS.get(key, 0) + 1
        return _LOCAL_MO_CAPS[key], cap


async def get_mo_urgent_cap_count(mo_id: str, now: datetime) -> int:
    key = _cap_key(mo_id, now)
    try:
        raw = await get_async_redis_client().get(key)
        return int(raw) if raw is not None else 0
    except Exception as exc:
        if get_settings().env == "production":
            logger.error("Redis unavailable reading MO daily cap in production: %s", exc)
            raise HTTPException(status_code=503, detail="Triage cap service unavailable") from exc
        return _LOCAL_MO_CAPS.get(key, 0)


async def is_shadow_mode_active(
    db: AsyncSession, block_id: str, now: datetime
) -> bool:
    if get_settings().shadow_mode:
        return True
    state = await db.scalar(
        select(BlockTriageState).where(BlockTriageState.block_id == block_id)
    )
    return bool(
        state is not None
        and state.shadow_mode_until is not None
        and state.shadow_mode_until > now
    )


async def check_or_trigger_batch_triage(
    db: AsyncSession,
    block_id: str,
    now: datetime,
    *,
    exclude_case_id: str | None = None,
    actor_id: str = "system-triage",
    surge_min_alerts_24h: int = 6,
    surge_multiplier: float = 3.0,
    allow_auto_trigger: bool = True,
) -> bool:
    state = await db.scalar(
        select(BlockTriageState).where(BlockTriageState.block_id == block_id)
    )
    if state is not None and state.batch_triage_active:
        if state.batch_triage_expires_at is None or state.batch_triage_expires_at > now:
            return True
        state.batch_triage_active = False
        state.updated_at = now

    if not allow_auto_trigger:
        return False

    window_24h = now - timedelta(hours=24)
    window_7d = now - timedelta(days=7)

    non_acute_statuses = tuple(
        s.value for s in (*TERMINAL_STATUSES, CaseStatus.POST_DISCHARGE_FOLLOWUP)
    )
    stmt_24h = select(func.count(CaseRecord.case_id)).where(
        CaseRecord.block_id == block_id,
        CaseRecord.is_express_lane.is_(True),
        CaseRecord.status.notin_(non_acute_statuses),
        CaseRecord.created_at >= window_24h,
        CaseRecord.created_at <= now,
    )
    if exclude_case_id:
        stmt_24h = stmt_24h.where(CaseRecord.case_id != exclude_case_id)
    alerts_24h = int(await db.scalar(stmt_24h) or 0)
    alerts_7d = int(
        await db.scalar(
            select(func.count(CaseRecord.case_id)).where(
                CaseRecord.block_id == block_id,
                CaseRecord.is_express_lane.is_(True),
                CaseRecord.created_at >= window_7d,
                CaseRecord.created_at < window_24h,
            )
        )
        or 0
    )
    avg_7d = alerts_7d / 6.0 if alerts_7d > 0 else 0.0
    if alerts_24h >= surge_min_alerts_24h and alerts_24h > surge_multiplier * max(avg_7d, 1.0):
        expires_at = now + timedelta(hours=24)
        if state is None:
            state = BlockTriageState(
                block_id=block_id,
                batch_triage_active=True,
                batch_triage_expires_at=expires_at,
                toggled_by=actor_id,
                updated_at=now,
            )
            db.add(state)
        else:
            state.batch_triage_active = True
            state.batch_triage_expires_at = expires_at
            state.toggled_by = actor_id
            state.updated_at = now
        await log_audit_event(
            db,
            actor_id=actor_id,
            action="BATCH_TRIAGE_AUTO_TRIGGERED",
            target_id=block_id,
            payload={
                "alerts_24h": alerts_24h,
                "avg_7d": round(avg_7d, 2),
                "expires_at": expires_at.isoformat(),
            },
        )
        return True

    return False


async def apply_express_lane_routing(
    db: AsyncSession,
    case: CaseRecord,
    *,
    trigger_reason: str,
    now: datetime,
    supervisor_id: str,
    mo_id: str,
    notifier: NotificationDispatcherProtocol | None = None,
    actor_id: str = "system-intake",
    surge_min_alerts_24h: int = 6,
    surge_multiplier: float = 3.0,
    life_threatening: bool = False,
) -> str:
    """Apply Pilot Shadow Mode, Surge/Batch-Triage Circuit Breaker, and Daily Per-MO Cap."""
    dispatcher = notifier or LiveNotificationDispatcher()

    if await is_shadow_mode_active(db, case.block_id, now):
        shadow = ShadowAlertLog(
            shadow_id=f"shd-{uuid4().hex[:12]}",
            case_id=case.case_id,
            block_id=case.block_id,
            target_mo_id=mo_id,
            trigger_reason=trigger_reason,
            would_have_sent_at=now,
        )
        db.add(shadow)
        case.is_express_lane = True
        case.is_overflow_queue = False
        case.owner_user_id = supervisor_id
        case.owner_role = Role.SUPERVISOR.value
        case.sla_due_at = now + timedelta(hours=2)
        await log_audit_event(
            db,
            actor_id=actor_id,
            action="EXPRESS_SHADOW_LOGGED",
            target_id=case.case_id,
            payload={
                "block_id": case.block_id,
                "target_mo_id": mo_id,
                "trigger_reason": trigger_reason,
            },
        )
        return "SHADOW_LOGGED"

    if await check_or_trigger_batch_triage(
        db,
        case.block_id,
        now,
        exclude_case_id=case.case_id,
        actor_id=actor_id,
        surge_min_alerts_24h=surge_min_alerts_24h,
        surge_multiplier=surge_multiplier,
        allow_auto_trigger=not life_threatening,
    ):
        case.is_express_lane = True
        case.is_overflow_queue = True
        case.owner_user_id = supervisor_id
        case.owner_role = Role.SUPERVISOR.value
        case.sla_due_at = now + timedelta(hours=4)
        await dispatcher.dispatch(
            db,
            NotificationRequestDTO(
                recipient_user_id=supervisor_id,
                beneficiary_pseudonym_id=case.pseudonym_id,
                channel_preference="PUSH",
                template_key="BATCH_TRIAGE_SUPERVISOR_QUEUE",
                locale="mr",
                urgency=UrgencyTier.ROUTINE,
                template_vars=SafeTemplateVars(
                    pseudonym_id=case.pseudonym_id,
                    urgency_tier="ROUTINE",
                    sla_deadline=case.sla_due_at.isoformat(),
                    deep_link=f"/cases/{case.case_id}",
                ),
            ),
        )
        await log_audit_event(
            db,
            actor_id=actor_id,
            action="EXPRESS_ROUTED_BATCH_TRIAGE",
            target_id=case.case_id,
            payload={"block_id": case.block_id, "supervisor_id": supervisor_id},
        )
        return "BATCH_TRIAGE"

    count, cap = await increment_mo_urgent_cap(mo_id, now)
    case.is_express_lane = True
    case.owner_user_id = mo_id
    case.owner_role = Role.PHC_MO.value

    if count <= cap or life_threatening:
        cap_bypassed = count > cap and life_threatening
        case.is_overflow_queue = False
        case.sla_due_at = now + timedelta(hours=2)
        safe_vars = SafeTemplateVars(
            pseudonym_id=case.pseudonym_id,
            urgency_tier="EXPRESS",
            sla_deadline=case.sla_due_at.isoformat(),
            deep_link=f"/cases/{case.case_id}",
            cap_bypassed=True if cap_bypassed else None,
        )
        for recipient in (supervisor_id, mo_id):
            await dispatcher.dispatch(
                db,
                NotificationRequestDTO(
                    recipient_user_id=recipient,
                    beneficiary_pseudonym_id=case.pseudonym_id,
                    channel_preference="SMS",
                    template_key="EXPRESS_LANE_REFERRAL",
                    locale="mr",
                    urgency=UrgencyTier.EXPRESS,
                    template_vars=safe_vars,
                ),
            )
        await log_audit_event(
            db,
            actor_id=actor_id,
            action="EXPRESS_LANE_CAP_BYPASSED" if cap_bypassed else "EXPRESS_LANE_DISPATCHED",
            target_id=case.case_id,
            payload={
                "mo_id": mo_id,
                "cap_count": count,
                "cap_limit": cap,
                "cap_bypassed": cap_bypassed,
                "trigger_reason": trigger_reason,
            },
        )
        return "EXPRESS_CAP_BYPASSED" if cap_bypassed else "EXPRESS_SENT"

    case.is_overflow_queue = True
    case.sla_due_at = now + timedelta(hours=4)
    await dispatcher.dispatch(
        db,
        NotificationRequestDTO(
            recipient_user_id=mo_id,
            beneficiary_pseudonym_id=case.pseudonym_id,
            channel_preference="PUSH",
            template_key="PHC_OVERFLOW_DIGEST",
            locale="mr",
            urgency=UrgencyTier.ROUTINE,
            template_vars=SafeTemplateVars(
                pseudonym_id=case.pseudonym_id,
                urgency_tier="OVERFLOW_DIGEST",
                sla_deadline=case.sla_due_at.isoformat(),
                deep_link=f"/phc/inbox",
                item_count=count,
            ),
        ),
    )
    await log_audit_event(
        db,
        actor_id=actor_id,
        action="EXPRESS_LANE_OVERFLOW_QUEUED",
        target_id=case.case_id,
        payload={
            "mo_id": mo_id,
            "cap_count": count,
            "cap_limit": cap,
            "urgency_tier": "OVERFLOW_DIGEST",
        },
    )
    return "OVERFLOW_DIGEST"
