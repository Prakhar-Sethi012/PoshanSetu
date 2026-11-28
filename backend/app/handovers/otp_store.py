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

logger = logging.getLogger("poshan_setu.handover_otp")

HANDOVER_OTP_TTL_SECONDS = 900
MAX_HANDOVER_OTP_ATTEMPTS = 5
_HANDOVER_OTP_RL_PREFIX = "rl:handover_otp:"

# Process-local fallback: handover_id -> (expires_at_epoch, payload)
_LOCAL_HANDOVER_OTP: dict[str, tuple[float, dict[str, Any]]] = {}


def hash_handover_otp(handover_id: str, otp: str) -> str:
    """Compute domain-separated keyed HMAC-SHA256 digest for a THR handover OTP."""
    secret = get_settings().otp_hmac_secret.encode("utf-8")
    msg = f"handover:{handover_id}:{otp}".encode("utf-8")
    return hmac.new(secret, msg, hashlib.sha256).hexdigest()


def verify_handover_otp_hash(handover_id: str, otp: str, expected_hash: str) -> bool:
    computed = hash_handover_otp(handover_id, otp)
    return hmac.compare_digest(computed, expected_hash)


class HandoverOtpStore:
    def _key(self, handover_id: str) -> str:
        return f"handover:otp:{handover_id}"

    async def set_otp(
        self,
        handover_id: str,
        otp_hash: str,
        ttl_seconds: int = HANDOVER_OTP_TTL_SECONDS,
    ) -> None:
        reset_counter(f"{_HANDOVER_OTP_RL_PREFIX}{handover_id}")
        payload = {"otp_hash": otp_hash}
        try:
            client = get_redis_client()
            client.setex(self._key(handover_id), ttl_seconds, json.dumps(payload))
        except Exception as exc:
            logger.warning(
                "Redis unavailable for handover OTP store (%s); using process-local fallback.",
                exc,
            )
            _LOCAL_HANDOVER_OTP[handover_id] = (time.time() + ttl_seconds, payload)

    async def get_otp(self, handover_id: str) -> dict[str, Any] | None:
        try:
            client = get_redis_client()
            raw = client.get(self._key(handover_id))
            if raw is not None:
                return json.loads(raw.decode("utf-8") if isinstance(raw, bytes) else raw)
        except Exception as exc:
            logger.warning(
                "Redis unavailable for handover OTP lookup (%s); checking process-local fallback.",
                exc,
            )
        local = _LOCAL_HANDOVER_OTP.get(handover_id)
        if local is None:
            return None
        expires_at, payload = local
        if time.time() > expires_at:
            _LOCAL_HANDOVER_OTP.pop(handover_id, None)
            return None
        return payload

    async def record_failed_attempt(self, handover_id: str) -> int:
        count, _ = increment_counter(
            f"{_HANDOVER_OTP_RL_PREFIX}{handover_id}",
            HANDOVER_OTP_TTL_SECONDS,
        )
        if count >= MAX_HANDOVER_OTP_ATTEMPTS:
            await self.delete_otp(handover_id)
        return count

    async def delete_otp(self, handover_id: str) -> None:
        _LOCAL_HANDOVER_OTP.pop(handover_id, None)
        reset_counter(f"{_HANDOVER_OTP_RL_PREFIX}{handover_id}")
        try:
            get_redis_client().delete(self._key(handover_id))
        except Exception:
            pass
