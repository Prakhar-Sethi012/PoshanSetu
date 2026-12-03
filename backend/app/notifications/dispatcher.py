from __future__ import annotations

from collections import defaultdict, deque
from datetime import datetime, time, timezone
import json
import logging
from typing import Any, Literal
from uuid import uuid4

from pydantic import BaseModel, ConfigDict
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.redis_client import get_async_redis_client
from app.notifications.firewall import (
    assert_no_pii_in_template_vars,
    assert_no_pii_in_text,
    sanitize_notification_text,
)
from app.notifications.templates import render_template
from app.shared.clock import get_now
from app.shared.enums import UrgencyTier
from app.shared.notification_dto import (
    NotificationRequestDTO,
    SafeTemplateVars,
    mask_otp_in_body,
)
from app.shared.notify_stub import NotificationDispatcherProtocol

logger = logging.getLogger("poshan_setu.notifications")

_DISPATCH_LOG: list[dict[str, Any]] = []
_DEMO_OUTBOX: deque[dict[str, Any]] = deque(maxlen=200)
_LOCAL_ROUTINE_DAILY_COUNTS: dict[str, int] = defaultdict(int)
_MOCK_SMS_OUTBOX_KEY = "demo:mock_sms_outbox"
_MOCK_SMS_TTL_SECONDS = 300


async def record_demo_outbox_preview(preview: dict[str, Any]) -> None:
    """Append a zero-PII notification preview to the in-memory & Redis demo outbox."""
    _DEMO_OUTBOX.appendleft(preview)
    try:
        client = get_async_redis_client()
        await client.lpush(_MOCK_SMS_OUTBOX_KEY, json.dumps(preview))
        await client.expire(_MOCK_SMS_OUTBOX_KEY, _MOCK_SMS_TTL_SECONDS)
    except Exception as exc:
        logger.warning("Demo SMS outbox Redis push skipped (%s).", exc)


class SafeNotificationPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    pseudonym_id: str
    template_code: str
    language: Literal["en", "hi", "mr", "gon"] = "mr"
    urgency: UrgencyTier = UrgencyTier.ROUTINE
    awc_name: str = ""
    village_name: str = ""
    visit_window: str = ""
    action_summary: str = ""
    deep_link: str | None = None
    sla_deadline: str | None = None
    recipient_user_id: str | None = None
    channel_preference: Literal["SMS", "WHATSAPP", "PUSH"] = "SMS"


def _render_dto_body(dto: NotificationRequestDTO) -> str:
    vars_dict = dto.template_vars.model_dump(exclude_none=True)
    if dto.template_key in {
        "EXPRESS_SAM_REFERRAL",
        "DAY1_LBW_HBNC",
        "PW_SEVERE_ANAEMIA",
        "POST_DISCHARGE_FOLLOWUP",
        "REMEASURE_QUALITY_ALERT",
    }:
        return render_template(
            dto.template_key,
            dto.locale,
            {
                "pseudonym_id": dto.template_vars.pseudonym_id or dto.beneficiary_pseudonym_id or "",
                "awc_name": "",
                "village_name": "",
                "visit_window": dto.template_vars.sla_deadline or dto.template_vars.urgency_tier or "",
                "action_summary": dto.template_vars.deep_link or "",
            },
        )
    return (
        f"[{dto.template_key}] "
        + " ".join(f"{k}={v}" for k, v in vars_dict.items())
    ).strip()


async def _check_and_record_routine_cap(
    db: AsyncSession | None,
    *,
    subject_key: str,
    now_utc: datetime,
    daily_cap: int,
) -> bool:
    """Return True if this ROUTINE notification exceeds today's fatigue cap."""
    day_str = now_utc.date().isoformat()
    redis_key = f"notify:routine_cap:{day_str}:{subject_key}"
    try:
        client = get_async_redis_client()
        new_count = int(await client.incr(redis_key))
        await client.expire(redis_key, 86400)
        return new_count > daily_cap
    except Exception:
        pass

    if db is not None:
        day_start = datetime.combine(now_utc.date(), time.min, tzinfo=timezone.utc)
        day_end = datetime.combine(now_utc.date(), time.max, tzinfo=timezone.utc)
        existing_sent = int(
            (
                await db.scalar(
                    text(
                        """
                        SELECT COUNT(*)
                        FROM clinical_core.notification_logs
                        WHERE created_at >= :day_start
                          AND created_at <= :day_end
                          AND urgency = 'ROUTINE'
                          AND delivery_status <> 'DIGEST_QUEUED'
                          AND COALESCE(recipient_user_id, beneficiary_pseudonym_id, 'default') = :subject_key
                        """
                    ),
                    {
                        "day_start": day_start,
                        "day_end": day_end,
                        "subject_key": subject_key,
                    },
                )
            )
            or 0
        )
        return (existing_sent + 1) > daily_cap

    _LOCAL_ROUTINE_DAILY_COUNTS[redis_key] += 1
    return _LOCAL_ROUTINE_DAILY_COUNTS[redis_key] > daily_cap


class LiveNotificationDispatcher:
    """Dev B live notification dispatcher implementing NotificationDispatcherProtocol."""

    def __init__(self) -> None:
        self.last_status_by_id: dict[str, str] = {}

    async def dispatch(self, db: AsyncSession | None, dto: NotificationRequestDTO) -> str:
        assert_no_pii_in_template_vars(dto.template_vars)

        notif_id = f"notif-{uuid4().hex[:12]}" if db is not None else f"stub-notif-{uuid4().hex[:8]}"
        otp_code = dto.template_vars.otp_code
        raw_body = _render_dto_body(dto)
        masked_body = sanitize_notification_text(
            mask_otp_in_body(raw_body, otp_code),
            field_name="rendered_body",
        )

        now_utc = get_now()
        settings = get_settings()
        demo_mode = settings.env == "demo"
        mock_sms = settings.mock_sms
        effective_urgency = dto.template_vars.urgency_tier or dto.urgency.value

        if effective_urgency == "OVERFLOW_DIGEST":
            digest_queued = True
        elif effective_urgency == UrgencyTier.ROUTINE.value or (
            dto.urgency == UrgencyTier.ROUTINE
            and effective_urgency not in {UrgencyTier.EXPRESS.value, UrgencyTier.OTP.value, "DIGEST_SUMMARY"}
        ):
            subject_key = dto.recipient_user_id or dto.beneficiary_pseudonym_id or "default"
            digest_queued = await _check_and_record_routine_cap(
                db,
                subject_key=subject_key,
                now_utc=now_utc,
                daily_cap=settings.routine_daily_cap,
            )
        else:
            digest_queued = False

        if digest_queued:
            delivery_status = "DIGEST_QUEUED"
            sent_at = None
        else:
            delivery_status = "MOCK_SENT" if (demo_mode and mock_sms) else "DISPATCHED"
            sent_at = now_utc

        self.last_status_by_id[notif_id] = delivery_status

        if db is not None:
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
                    "notif_id": notif_id,
                    "recipient_user_id": dto.recipient_user_id,
                    "beneficiary_pseudonym_id": dto.beneficiary_pseudonym_id,
                    "channel": dto.channel_preference,
                    "template_key": dto.template_key,
                    "locale": dto.locale,
                    "urgency": effective_urgency,
                    "rendered_body": masked_body,
                    "delivery_status": delivery_status,
                    "created_at": now_utc,
                    "sent_at": sent_at,
                },
            )

        if demo_mode and mock_sms and not digest_queued:
            preview = {
                "notif_id": notif_id,
                "recipient_user_id": dto.recipient_user_id,
                "beneficiary_pseudonym_id": dto.beneficiary_pseudonym_id,
                "channel": dto.channel_preference,
                "template_key": dto.template_key,
                "locale": dto.locale,
                "urgency": effective_urgency,
                "rendered_body": raw_body,
                "masked_body": masked_body,
                "otp_code": otp_code,
                "delivery_status": delivery_status,
                "created_at": now_utc.isoformat(),
            }
            await record_demo_outbox_preview(preview)

        logger.info("NOTIFY_LIVE %s %s %s", notif_id, dto.template_key, masked_body)
        return notif_id


def get_local_demo_outbox() -> list[dict[str, Any]]:
    return list(_DEMO_OUTBOX)


async def render_and_dispatch_notification(
    db: AsyncSession | None,
    payload: SafeNotificationPayload,
    dispatcher: NotificationDispatcherProtocol | None = None,
) -> dict[str, Any]:
    """Validate PII firewall, render localized template, and dispatch via NotificationDispatcherProtocol."""
    assert_no_pii_in_template_vars(payload)

    rendered_body = render_template(
        payload.template_code,
        payload.language,
        payload.model_dump(),
    )
    assert_no_pii_in_text(rendered_body, field_name="rendered_body")

    shared_vars = SafeTemplateVars(
        pseudonym_id=payload.pseudonym_id,
        urgency_tier=payload.urgency.value,
        sla_deadline=payload.sla_deadline,
        deep_link=payload.deep_link,
    )
    locale_for_dto: Literal["en", "mr", "hi"] = "mr" if payload.language == "gon" else payload.language

    req_dto = NotificationRequestDTO(
        recipient_user_id=payload.recipient_user_id,
        beneficiary_pseudonym_id=payload.pseudonym_id,
        channel_preference=payload.channel_preference,
        template_key=payload.template_code,
        locale=locale_for_dto,
        urgency=payload.urgency,
        template_vars=shared_vars,
    )

    active_dispatcher = dispatcher or LiveNotificationDispatcher()
    notif_id = await active_dispatcher.dispatch(db, req_dto)
    delivery_status = getattr(active_dispatcher, "last_status_by_id", {}).get(
        notif_id, "DISPATCHED"
    )

    record = {
        "notif_id": notif_id,
        "pseudonym_id": payload.pseudonym_id,
        "template_code": payload.template_code,
        "language": payload.language,
        "urgency": payload.urgency.value,
        "rendered_body": rendered_body,
        "delivery_status": delivery_status,
        "dispatched_at": get_now().isoformat(),
    }
    _DISPATCH_LOG.append(record)
    return record
