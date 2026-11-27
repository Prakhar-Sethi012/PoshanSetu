import json
import logging
import time
from typing import Any
from app.shared.clock import get_redis_client

logger = logging.getLogger("poshan_setu.consent_otp")

OTP_TTL_SECONDS = 900
_LOCAL_OTP_FALLBACK: dict[str, tuple[float, str]] = {}


def _otp_key(pseudonym_id: str) -> str:
    return f"consent:otp:{pseudonym_id}"


class OtpStore:
    """Stores hashed consent OTPs in Redis (15-min TTL) with process-local fallback if Redis is down."""

    async def set_pending_otp(
        self, pseudonym_id: str, payload: dict[str, Any], ttl_seconds: int = OTP_TTL_SECONDS
    ) -> None:
        key = _otp_key(pseudonym_id)
        serialized = json.dumps(payload)
        try:
            client = get_redis_client()
            client.setex(key, ttl_seconds, serialized)
            return
        except Exception as exc:
            logger.warning(
                "Redis unavailable for consent OTP storage (%s); using process-local TTL fallback.",
                exc,
            )
            _LOCAL_OTP_FALLBACK[key] = (time.monotonic() + ttl_seconds, serialized)

    async def get_pending_otp(self, pseudonym_id: str) -> dict[str, Any] | None:
        key = _otp_key(pseudonym_id)
        try:
            client = get_redis_client()
            raw = client.get(key)
            if raw is None:
                return None
            return json.loads(raw.decode("utf-8") if isinstance(raw, bytes) else raw)
        except Exception as exc:
            logger.warning(
                "Redis unavailable for consent OTP read (%s); reading process-local TTL fallback.",
                exc,
            )
            entry = _LOCAL_OTP_FALLBACK.get(key)
            if entry is None:
                return None
            expires_at, serialized = entry
            if time.monotonic() > expires_at:
                _LOCAL_OTP_FALLBACK.pop(key, None)
                return None
            return json.loads(serialized)

    async def delete_pending_otp(self, pseudonym_id: str) -> None:
        key = _otp_key(pseudonym_id)
        _LOCAL_OTP_FALLBACK.pop(key, None)
        try:
            client = get_redis_client()
            client.delete(key)
        except Exception as exc:
            logger.warning(
                "Redis unavailable for consent OTP deletion (%s); cleared local fallback.",
                exc,
            )
