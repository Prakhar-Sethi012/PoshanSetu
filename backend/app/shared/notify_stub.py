import json
import logging
import os
from typing import Protocol
from uuid import uuid4
from sqlalchemy.ext.asyncio import AsyncSession
from app.shared.clock import get_now, get_redis_client
from app.shared.notification_dto import NotificationRequestDTO, mask_otp_in_body

logger = logging.getLogger("poshan_setu.notify_stub")

_MOCK_SMS_OUTBOX_KEY = "demo:mock_sms_outbox"
_MOCK_SMS_TTL_SECONDS = 300


class NotificationDispatcherProtocol(Protocol):
    async def dispatch(self, db: AsyncSession | None, dto: NotificationRequestDTO) -> str: ...


class StubNotificationDispatcher:
    """Unblocks Dev A consent OTP, handover OTP, and Express Lane alerts until Dev B wires notifications/."""

    async def dispatch(self, db: AsyncSession | None, dto: NotificationRequestDTO) -> str:
        notif_id = f"stub-notif-{uuid4().hex[:8]}"
        otp_code = dto.template_vars.otp_code
        vars_dict = dto.template_vars.model_dump(exclude_none=True)
        raw_body = (
            f"[{dto.template_key}] "
            + " ".join(f"{k}={v}" for k, v in vars_dict.items())
        ).strip()
        masked_body = mask_otp_in_body(raw_body, otp_code)

        logger.info("NOTIFY_STUB %s %s", notif_id, masked_body)

        if (
            os.getenv("ENV", "demo").lower() == "demo"
            and os.getenv("MOCK_SMS", "true").lower() == "true"
        ):
            preview_payload = json.dumps(
                {
                    "notif_id": notif_id,
                    "recipient_user_id": dto.recipient_user_id,
                    "beneficiary_pseudonym_id": dto.beneficiary_pseudonym_id,
                    "channel": dto.channel_preference,
                    "template_key": dto.template_key,
                    "locale": dto.locale,
                    "urgency": dto.urgency.value,
                    "rendered_body": raw_body,
                    "otp_code": otp_code,
                    "created_at": get_now().isoformat(),
                }
            )
            try:
                client = get_redis_client()
                client.lpush(_MOCK_SMS_OUTBOX_KEY, preview_payload)
                client.expire(_MOCK_SMS_OUTBOX_KEY, _MOCK_SMS_TTL_SECONDS)
            except Exception as exc:
                logger.warning(
                    "Demo SMS outbox Redis push skipped (%s).",
                    exc,
                )

        return notif_id
