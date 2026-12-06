from __future__ import annotations

import hashlib
import hmac
import json
import logging
from typing import Any

from fastapi import HTTPException

from app.core.config import get_settings
from app.core.rate_limit import increment_counter, reset_counter
from app.core.redis_client import get_async_redis_client
from app.shared.clock import get_now

logger = logging.getLogger(__name__)

AUTH_OTP_TTL_SECONDS = 900  # 15 minutes
AUTH_OTP_COOLDOWN_SECONDS = 30
MAX_AUTH_OTP_ATTEMPTS = 5
_AUTH_OTP_RL_PREFIX = "rl:auth:otp:"

# Process-local non-production fallbacks: key -> (expires_at_epoch, payload)
_LOCAL_AUTH_OTP: dict[str, tuple[float, dict[str, Any]]] = {}
_LOCAL_AUTH_COOLDOWN: dict[str, float] = {}


def hash_auth_otp(purpose: str, target_key: str, otp: str) -> str:
    """Compute domain-separated keyed HMAC-SHA256 digest for an auth OTP."""
    secret = get_settings().otp_hmac_secret.encode("utf-8")
    msg = f"auth:{purpose}:{target_key}:{otp}".encode("utf-8")
    return hmac.new(secret, msg, hashlib.sha256).hexdigest()


def verify_auth_otp_hash(purpose: str, target_key: str, otp: str, expected_hash: str) -> bool:
    computed = hash_auth_otp(purpose, target_key, otp)
    return hmac.compare_digest(computed, str(expected_hash))


class AuthOtpStore:
    def _otp_key(self, purpose: str, target_key: str) -> str:
        return f"auth:otp:{purpose}:{target_key}"

    def _cooldown_key(self, purpose: str, target_key: str) -> str:
        return f"auth:otp:cooldown:{purpose}:{target_key}"

    async def assert_and_mark_cooldown(
        self,
        purpose: str,
        target_key: str,
        cooldown_seconds: int = AUTH_OTP_COOLDOWN_SECONDS,
    ) -> None:
        now_epoch = get_now().timestamp()
        cd_key = self._cooldown_key(purpose, target_key)
        try:
            client = get_async_redis_client()
            raw = await client.get(cd_key)
            if raw is not None:
                expires_at = float(raw.decode("utf-8") if isinstance(raw, bytes) else raw)
                remaining = int(max(1, round(expires_at - now_epoch)))
                if expires_at > now_epoch:
                    raise HTTPException(
                        status_code=429,
                        detail=f"OTP resend cooldown active; retry in {remaining}s",
                        headers={"Retry-After": str(remaining)},
                    )
            await client.setex(cd_key, cooldown_seconds, str(now_epoch + cooldown_seconds))
            return
        except HTTPException:
            raise
        except Exception as exc:
            if get_settings().env == "production":
                logger.error("Redis unavailable checking auth OTP cooldown in production: %s", exc)
                raise HTTPException(status_code=503, detail="OTP store unavailable") from exc
            local_until = _LOCAL_AUTH_COOLDOWN.get(cd_key)
            if local_until is not None and local_until > now_epoch:
                remaining = int(max(1, round(local_until - now_epoch)))
                raise HTTPException(
                    status_code=429,
                    detail=f"OTP resend cooldown active; retry in {remaining}s",
                    headers={"Retry-After": str(remaining)},
                )
            _LOCAL_AUTH_COOLDOWN[cd_key] = now_epoch + cooldown_seconds

    async def set_pending_otp(
        self,
        purpose: str,
        target_key: str,
        payload: dict[str, Any],
        ttl_seconds: int = AUTH_OTP_TTL_SECONDS,
    ) -> None:
        await reset_counter(f"{_AUTH_OTP_RL_PREFIX}{purpose}:{target_key}")
        serialized = json.dumps(payload)
        redis_key = self._otp_key(purpose, target_key)
        try:
            await get_async_redis_client().setex(redis_key, ttl_seconds, serialized)
        except Exception as exc:
            if get_settings().env == "production":
                logger.error("Redis unavailable storing auth OTP in production: %s", exc)
                raise HTTPException(status_code=503, detail="OTP store unavailable") from exc
            _LOCAL_AUTH_OTP[redis_key] = (get_now().timestamp() + ttl_seconds, payload)

    async def get_pending_otp(self, purpose: str, target_key: str) -> dict[str, Any] | None:
        redis_key = self._otp_key(purpose, target_key)
        try:
            raw = await get_async_redis_client().get(redis_key)
            if raw is not None:
                return json.loads(raw.decode("utf-8") if isinstance(raw, bytes) else raw)
            return None
        except Exception as exc:
            if get_settings().env == "production":
                logger.error("Redis unavailable retrieving auth OTP in production: %s", exc)
                raise HTTPException(status_code=503, detail="OTP store unavailable") from exc
        local = _LOCAL_AUTH_OTP.get(redis_key)
        if local is None:
            return None
        expires_at, payload = local
        if get_now().timestamp() > expires_at:
            _LOCAL_AUTH_OTP.pop(redis_key, None)
            return None
        return payload

    async def record_failed_attempt(self, purpose: str, target_key: str) -> int:
        count, _ = await increment_counter(
            f"{_AUTH_OTP_RL_PREFIX}{purpose}:{target_key}",
            AUTH_OTP_TTL_SECONDS,
        )
        if count >= MAX_AUTH_OTP_ATTEMPTS:
            await self.delete_pending_otp(purpose, target_key)
        return count

    async def delete_pending_otp(self, purpose: str, target_key: str) -> None:
        redis_key = self._otp_key(purpose, target_key)
        _LOCAL_AUTH_OTP.pop(redis_key, None)
        await reset_counter(f"{_AUTH_OTP_RL_PREFIX}{purpose}:{target_key}")
        try:
            await get_async_redis_client().delete(redis_key)
        except Exception:
            pass
