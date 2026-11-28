from __future__ import annotations

import hashlib
import hmac
import json
import logging
import time
from typing import Any

from app.core.config import get_settings
from app.core.rate_limit import increment_counter, reset_counter
from app.shared.clock import get_redis_client

logger = logging.getLogger("poshan_setu.consent_otp")

OTP_TTL_SECONDS = 900
MAX_OTP_ATTEMPTS = 5
_CONSENT_OTP_RL_PREFIX = "rl:consent_otp:"

# Process-local fallback: pseudonym_id -> (expires_at_epoch, payload)
_LOCAL_OTP_FALLBACK: dict[str, tuple[float, dict[str, Any]]] = {}


def hash_consent_otp(pseudonym_id: str, otp: str) -> str:
    """Compute domain-separated keyed HMAC-SHA256 digest for a DPDP consent OTP."""
    secret = get_settings().otp_hmac_secret.encode("utf-8")
    msg = f"consent:{pseudonym_id}:{otp}".encode("utf-8")
    return hmac.new(secret, msg, hashlib.sha256).hexdigest()


def verify_consent_otp_hash(pseudonym_id: str, otp: str, expected_hash: str) -> bool:
    computed = hash_consent_otp(pseudonym_id, otp)
    return hmac.compare_digest(computed, str(expected_hash))


class OtpStore:
    def _key(self, pseudonym_id: str) -> str:
        return f"consent:otp:{pseudonym_id}"

    async def set_pending_otp(
        self, pseudonym_id: str, payload: dict[str, Any], ttl_seconds: int = OTP_TTL_SECONDS
    ) -> None:
        reset_counter(f"{_CONSENT_OTP_RL_PREFIX}{pseudonym_id}")
        serialized = json.dumps(payload)
        try:
            client = get_redis_client()
            client.setex(self._key(pseudonym_id), ttl_seconds, serialized)
        except Exception as exc:
            logger.warning(
                "Redis unavailable for consent OTP store (%s); using process-local fallback.",
                exc,
            )
            _LOCAL_OTP_FALLBACK[pseudonym_id] = (time.time() + ttl_seconds, payload)

    async def get_pending_otp(self, pseudonym_id: str) -> dict[str, Any] | None:
        try:
            client = get_redis_client()
            raw = client.get(self._key(pseudonym_id))
            if raw is not None:
                return json.loads(raw.decode("utf-8") if isinstance(raw, bytes) else raw)
        except Exception as exc:
            logger.warning(
                "Redis lookup failed for consent OTP (%s); checking process-local fallback.",
                exc,
            )
        local = _LOCAL_OTP_FALLBACK.get(pseudonym_id)
        if local is None:
            return None
        expires_at, payload = local
        if time.time() > expires_at:
            _LOCAL_OTP_FALLBACK.pop(pseudonym_id, None)
            return None
        return payload

    async def record_failed_attempt(self, pseudonym_id: str) -> int:
        count, _ = increment_counter(f"{_CONSENT_OTP_RL_PREFIX}{pseudonym_id}", OTP_TTL_SECONDS)
        if count >= MAX_OTP_ATTEMPTS:
            await self.delete_pending_otp(pseudonym_id)
        return count

    async def delete_pending_otp(self, pseudonym_id: str) -> None:
        _LOCAL_OTP_FALLBACK.pop(pseudonym_id, None)
        reset_counter(f"{_CONSENT_OTP_RL_PREFIX}{pseudonym_id}")
        try:
            get_redis_client().delete(self._key(pseudonym_id))
        except Exception:
            pass
