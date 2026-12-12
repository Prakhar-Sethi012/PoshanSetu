from __future__ import annotations

from collections import OrderedDict
import logging
from uuid import uuid4

from pydantic import BaseModel, Field
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.notifications.dispatcher import record_demo_outbox_preview
from app.notifications.firewall import sanitize_notification_text
from app.shared.audit_stub import log_audit_event
from app.shared.auth_stub import set_system_rls_context
from app.shared.clock import get_now
from app.shared.enums import ClinicalFlag

logger = logging.getLogger("poshan_setu.notifications.digest")

_LIFE_THREATENING_CLINICAL_FLAGS: frozenset[str] = frozenset(
    {
        ClinicalFlag.PW_SEVERE_ANAEMIA.value,
        ClinicalFlag.PW_SEVERE_HYPERTENSION.value,
        ClinicalFlag.DAY1_VLBW_URGENT.value,
        ClinicalFlag.POST_DISCHARGE_RELAPSE.value,
    }
)

_LIFE_THREATENING_DANGER_SIGNS: frozenset[str] = frozenset(
    {
        "CONVULSIONS",
        "LETHARGY",
        "LETHARGIC",
        "UNCONSCIOUS",
        "FAST_BREATHING",
        "HYPOTHERMIA",
        "PERSISTENT_VOMITING",
        "SEVERE_DEHYDRATION",
        "SHOCK",
        "NOT_ABLE_TO_DRINK",
        "UNABLE_TO_DRINK",
        "BILATERAL_OEDEMA_SEVERE",
    }
)

_DIGEST_INBOX_LINK = "https://poshansetu.local/inbox"


class DigestGroupSummary(BaseModel):
    recipient_user_id: str | None = None
    recipient_role: str | None = None
    channel: str
    locale: str
    overflow_count: int
    routine_count: int
    bundled_count: int
    pseudonym_ids: list[str] = Field(default_factory=list)
    summary_notif_id: str | None = None
    delivery_status: str
    rendered_summary: str


class DigestFlushResponse(BaseModel):
    flushed_groups: int
    bundled_notifications_count: int
    summary_messages_sent: int
    dry_run: bool
    summaries: list[DigestGroupSummary] = Field(default_factory=list)


def is_life_threatening_emergency(
    *,
    clinical_flag: str | None = None,
    danger_signs: list[str] | None = None,
    oedema_grade: str | None = None,
    appetite_test_passed: bool | None = None,
) -> bool:
    """Return True if emergency signs mandate bypassing the MO daily urgent alert cap."""
    if clinical_flag and clinical_flag.strip().upper() in _LIFE_THREATENING_CLINICAL_FLAGS:
        return True
    if appetite_test_passed is False:
        return True

    oedema_norm = (oedema_grade or "").strip().upper()
    signs_norm = {s.strip().upper() for s in (danger_signs or []) if s and s.strip()}

    if oedema_norm in {"++", "+++"}:
        return True
    if oedema_norm == "+" and bool(signs_norm):
        return True
    if signs_norm.intersection(_LIFE_THREATENING_DANGER_SIGNS):
        return True
    return False


def _format_id_list(pseudonym_ids: list[str]) -> str:
    if not pseudonym_ids:
        return "None"
    shown = ", ".join(pseudonym_ids[:5])
    extra = len(pseudonym_ids) - 5
    return f"{shown} +{extra} more" if extra > 0 else shown


def render_digest_summary(
    *,
    locale: str,
    overflow_count: int,
    routine_count: int,
    pseudonym_ids: list[str],
) -> str:
    """Build localized zero-PII consolidated digest text validated by the PII firewall."""
    id_text = _format_id_list(pseudonym_ids)
    lang = (locale or "en").lower()
    if lang == "mr":
        raw = (
            f"PoshanSetu संकलन: {overflow_count} प्राधान्य ओव्हरफ्लो प्रकरणे व "
            f"{routine_count} नियमित सूचना प्रलंबित (IDs: {id_text}). "
            f"तपासणीसाठी: {_DIGEST_INBOX_LINK}"
        )
    elif lang == "hi":
        raw = (
            f"PoshanSetu सारांश: {overflow_count} प्राथमिकता ओवरफ्लो मामले और "
            f"{routine_count} नियमित सूचनाएं समीक्षा हेतु लंबित (IDs: {id_text})। "
            f"इनबॉक्स: {_DIGEST_INBOX_LINK}"
        )
    elif lang == "gon":
        raw = (
            f"PoshanSetu संदेश: {overflow_count} ओव्हरफ्लो प्रकरणे अन "
            f"{routine_count} नियमित सूचना प्रलंबित (IDs: {id_text}). "
            f"{_DIGEST_INBOX_LINK}"
        )
    else:
        raw = (
            f"PoshanSetu Digest: {overflow_count} priority overflow cases and "
            f"{routine_count} routine alerts awaiting review (IDs: {id_text}). "
            f"Review queue: {_DIGEST_INBOX_LINK}"
        )
    return sanitize_notification_text(raw, field_name="digest_summary")


async def flush_queued_digests(
    db: AsyncSession,
    *,
    recipient_user_id: str | None = None,
    dry_run: bool = False,
    actor_user_id: str = "system-digest",
    auto_commit: bool = True,
) -> DigestFlushResponse:
    """Bundle all DIGEST_QUEUED rows per (recipient, role, channel) into consolidated zero-PII summaries."""
    await set_system_rls_context(db)

    where_recipient = ""
    params: dict[str, object] = {}
    if recipient_user_id is not None:
        where_recipient = "AND nl.recipient_user_id = :recipient_user_id"
        params["recipient_user_id"] = recipient_user_id

    rows = (
        await db.execute(
            text(
                f"""
                SELECT nl.notif_id,
                       nl.recipient_user_id,
                       COALESCE(u.role, 'UNKNOWN') AS recipient_role,
                       nl.beneficiary_pseudonym_id,
                       nl.channel,
                       nl.locale,
                       nl.urgency,
                       nl.created_at
                FROM clinical_core.notification_logs nl
                LEFT JOIN clinical_core.users u ON u.user_id = nl.recipient_user_id
                WHERE nl.delivery_status = 'DIGEST_QUEUED'
                  {where_recipient}
                ORDER BY nl.created_at ASC, nl.notif_id ASC
                """
            ),
            params,
        )
    ).mappings().all()

    if not rows:
        return DigestFlushResponse(
            flushed_groups=0,
            bundled_notifications_count=0,
            summary_messages_sent=0,
            dry_run=dry_run,
            summaries=[],
        )

    grouped: OrderedDict[tuple[str | None, str | None, str], list[dict[str, object]]] = OrderedDict()
    for row in rows:
        key = (
            str(row["recipient_user_id"]) if row["recipient_user_id"] is not None else None,
            str(row["recipient_role"]) if row["recipient_role"] is not None else None,
            str(row["channel"]),
        )
        grouped.setdefault(key, []).append(dict(row))

    settings = get_settings()
    demo_mode = settings.env == "demo"
    mock_sms = settings.mock_sms
    now_utc = get_now()

    summaries: list[DigestGroupSummary] = []
    total_bundled = 0
    sent_count = 0

    for (grp_recipient, grp_role, grp_channel), items in grouped.items():
        grp_locale = str(items[0].get("locale") or "en")
        overflow_cnt = sum(1 for r in items if str(r.get("urgency")) == "OVERFLOW_DIGEST")
        routine_cnt = len(items) - overflow_cnt
        unique_pids: list[str] = []
        seen_pids: set[str] = set()
        notif_ids: list[str] = []
        for r in items:
            notif_ids.append(str(r["notif_id"]))
            pid = r.get("beneficiary_pseudonym_id")
            if pid and str(pid) not in seen_pids:
                seen_pids.add(str(pid))
                unique_pids.append(str(pid))

        rendered_summary = render_digest_summary(
            locale=grp_locale,
            overflow_count=overflow_cnt,
            routine_count=routine_cnt,
            pseudonym_ids=unique_pids,
        )

        total_bundled += len(items)
        summary_notif_id: str | None = None
        if dry_run:
            group_status = "DRY_RUN_PREVIEW"
        else:
            summary_notif_id = f"digest-{uuid4().hex[:12]}"
            group_status = "MOCK_SENT" if (demo_mode and mock_sms) else "DISPATCHED"
            single_pid = unique_pids[0] if len(unique_pids) == 1 else None

            await db.execute(
                text(
                    """
                    INSERT INTO clinical_core.notification_logs (
                        notif_id, recipient_user_id, beneficiary_pseudonym_id,
                        channel, template_key, locale, urgency,
                        rendered_body, delivery_status, created_at, sent_at
                    ) VALUES (
                        :notif_id, :recipient_user_id, :beneficiary_pseudonym_id,
                        :channel, :template_key, :locale, :urgency,
                        :rendered_body, :delivery_status, :created_at, :sent_at
                    )
                    """
                ),
                {
                    "notif_id": summary_notif_id,
                    "recipient_user_id": grp_recipient,
                    "beneficiary_pseudonym_id": single_pid,
                    "channel": grp_channel,
                    "template_key": "DIGEST_SUMMARY_BUNDLE",
                    "locale": grp_locale,
                    "urgency": "DIGEST_SUMMARY",
                    "rendered_body": rendered_summary,
                    "delivery_status": group_status,
                    "created_at": now_utc,
                    "sent_at": now_utc,
                },
            )

            await db.execute(
                text(
                    """
                    UPDATE clinical_core.notification_logs
                    SET delivery_status = 'DIGEST_SENT',
                        sent_at = :sent_at
                    WHERE notif_id = ANY(:notif_ids)
                    """
                ),
                {"sent_at": now_utc, "notif_ids": notif_ids},
            )

            if demo_mode and mock_sms:
                await record_demo_outbox_preview(
                    {
                        "notif_id": summary_notif_id,
                        "recipient_user_id": grp_recipient,
                        "beneficiary_pseudonym_id": single_pid,
                        "channel": grp_channel,
                        "template_key": "DIGEST_SUMMARY_BUNDLE",
                        "locale": grp_locale,
                        "urgency": "DIGEST_SUMMARY",
                        "rendered_body": rendered_summary,
                        "masked_body": rendered_summary,
                        "otp_code": None,
                        "delivery_status": group_status,
                        "created_at": now_utc.isoformat(),
                    }
                )

            await log_audit_event(
                db,
                actor_id=actor_user_id,
                action="NOTIFICATION_DIGEST_FLUSHED",
                target_id=summary_notif_id,
                payload={
                    "recipient_user_id": grp_recipient,
                    "recipient_role": grp_role,
                    "channel": grp_channel,
                    "bundled_count": len(items),
                    "overflow_count": overflow_cnt,
                    "routine_count": routine_cnt,
                },
            )
            sent_count += 1

        summaries.append(
            DigestGroupSummary(
                recipient_user_id=grp_recipient,
                recipient_role=grp_role,
                channel=grp_channel,
                locale=grp_locale,
                overflow_count=overflow_cnt,
                routine_count=routine_cnt,
                bundled_count=len(items),
                pseudonym_ids=unique_pids,
                summary_notif_id=summary_notif_id,
                delivery_status=group_status,
                rendered_summary=rendered_summary,
            )
        )

    if not dry_run and auto_commit:
        await db.commit()

    return DigestFlushResponse(
        flushed_groups=len(summaries),
        bundled_notifications_count=total_bundled,
        summary_messages_sent=sent_count,
        dry_run=dry_run,
        summaries=summaries,
    )
