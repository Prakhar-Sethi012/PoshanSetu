import hashlib
import hmac
import json
import logging
import os
import time
from typing import Any
import redis
from app.shared import clock

logger = logging.getLogger("poshan_setu.handover_otp")

HANDOVER_OTP_TTL_SECONDS = 900
_LOCAL_HANDOVER_OTP: dict[str, tuple[float, str]] = {}

_REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
_OTP_REDIS_POOL = redis.ConnectionPool.from_url(
    _REDIS_URL,
    max_connections=10,
    socket_connect_timeout=0.15,
    socket_timeout=0.15,
)
_OTP_REDIS_CLIENT = redis.Redis(connection_pool=_OTP_REDIS_POOL)


def _otp_key(handover_id: str) -> str:
    return f"handover:otp:{handover_id}"


def hash_handover_otp(handover_id: str, otp_code: str) -> str:
    secret = os.getenv("JWT_SECRET", "dev-change-in-prod-jwt-secret").encode("utf-8")
    msg = f"{handover_id}:{otp_code.strip()}".encode("utf-8")
    return hmac.new(secret, msg, hashlib.sha256).hexdigest()


def verify_handover_otp_hash(handover_id: str, otp_code: str, expected_hash: str) -> bool:
    candidate = hash_handover_otp(handover_id, otp_code)
    return hmac.compare_digest(candidate, expected_hash)


class HandoverOtpStore:
    """Stores hashed 4-digit handover OTPs in Redis (15-min TTL) with process-local fallback."""

    async def set_otp(
        self,
        handover_id: str,
        otp_hash: str,
        *,
        ttl_seconds: int = HANDOVER_OTP_TTL_SECONDS,
    ) -> None:
        key = _otp_key(handover_id)
        now_ts = clock.get_now().timestamp()
        serialized = json.dumps(
            {
                "otp_hash": otp_hash,
                "expires_at_epoch": now_ts + ttl_seconds,
            }
        )
        try:
            _OTP_REDIS_CLIENT.setex(key, ttl_seconds, serialized)
            return
        except Exception as exc:
            logger.warning(
                "Redis unavailable for handover OTP storage (%s); using process-local TTL fallback.",
                exc,
            )
            _LOCAL_HANDOVER_OTP[key] = (time.monotonic() + ttl_seconds, serialized)

    async def get_otp(self, handover_id: str) -> dict[str, Any] | None:
        key = _otp_key(handover_id)
        payload: dict[str, Any] | None = None
        try:
            raw = _OTP_REDIS_CLIENT.get(key)
            if raw is not None:
                payload = json.loads(raw.decode("utf-8") if isinstance(raw, bytes) else raw)
        except Exception as exc:
            logger.warning(
                "Redis unavailable for handover OTP read (%s); reading process-local TTL fallback.",
                exc,
            )
            entry = _LOCAL_HANDOVER_OTP.get(key)
            if entry is not None:
                expires_mono, serialized = entry
                if time.monotonic() > expires_mono:
                    _LOCAL_HANDOVER_OTP.pop(key, None)
                    return None
                payload = json.loads(serialized)

        if payload is None:
            return None

        exp_epoch = float(payload.get("expires_at_epoch", 0))
        if exp_epoch and clock.get_now().timestamp() > exp_epoch:
            await self.delete_otp(handover_id)
            return None
        return payload

    async def delete_otp(self, handover_id: str) -> None:
        key = _otp_key(handover_id)
        _LOCAL_HANDOVER_OTP.pop(key, None)
        try:
            _OTP_REDIS_CLIENT.delete(key)
        except Exception as exc:
            logger.warning(
                "Redis unavailable for handover OTP deletion (%s); cleared local fallback.",
                exc,
            )
