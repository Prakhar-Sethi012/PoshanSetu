from __future__ import annotations

import hashlib
import hmac
import json
import logging
import time
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.otp_store import (
    consume_db_otp_challenge,
    load_db_otp_challenge,
    persist_db_otp_challenge,
    record_db_otp_failed_attempt,
)
from app.core.config import get_settings
from app.core.rate_limit import increment_counter, reset_counter
from app.core.redis_client import get_async_redis_client

logger = logging.getLogger("poshan_setu.consent_otp")

OTP_TTL_SECONDS = 900
MAX_OTP_ATTEMPTS = 5
_CONSENT_OTP_RL_PREFIX = "rl:consent_otp:"
_DB_PURPOSE = "DPDP_CONSENT"

# Process-local fallback (non-production only): pseudonym_id -> (expires_at_epoch, payload)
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
        self,
        pseudonym_id: str,
        payload: dict[str, Any],
        ttl_seconds: int = OTP_TTL_SECONDS,
        *,
        db: AsyncSession | None = None,
        beneficiary_id: str | None = None,
        target_phone: str | None = None,
        code: str | None = None,
        requested_by_awc: str | None = None,
    ) -> None:
        await reset_counter(f"{_CONSENT_OTP_RL_PREFIX}{pseudonym_id}")
        await persist_db_otp_challenge(
            purpose=_DB_PURPOSE,
            ref_id=pseudonym_id,
            otp_hash=str(payload.get("otp_hash") or ""),
            ttl_seconds=ttl_seconds,
            payload=payload,
            beneficiary_id=beneficiary_id or pseudonym_id,
            target_phone=target_phone,
            code=code,
            requested_by_awc=requested_by_awc,
            db=db,
        )
        serialized = json.dumps(payload)
        try:
            await get_async_redis_client().setex(self._key(pseudonym_id), ttl_seconds, serialized)
        except Exception:
            _LOCAL_OTP_FALLBACK[pseudonym_id] = (time.time() + ttl_seconds, payload)

    async def get_pending_otp(
        self,
        pseudonym_id: str,
        *,
        db: AsyncSession | None = None,
    ) -> dict[str, Any] | None:
        db_row = await load_db_otp_challenge(purpose=_DB_PURPOSE, ref_id=pseudonym_id, db=db)
        if db_row is not None:
            return db_row
        try:
            raw = await get_async_redis_client().get(self._key(pseudonym_id))
            if raw is not None:
                return json.loads(raw.decode("utf-8") if isinstance(raw, bytes) else raw)
        except Exception:
            pass
        local = _LOCAL_OTP_FALLBACK.get(pseudonym_id)
        if local is None:
            return None
        expires_at, payload = local
        if time.time() > expires_at:
            _LOCAL_OTP_FALLBACK.pop(pseudonym_id, None)
            return None
        return payload

    async def record_failed_attempt(
        self,
        pseudonym_id: str,
        *,
        db: AsyncSession | None = None,
    ) -> int:
        count, _ = await increment_counter(f"{_CONSENT_OTP_RL_PREFIX}{pseudonym_id}", OTP_TTL_SECONDS)
        db_count = await record_db_otp_failed_attempt(
            purpose=_DB_PURPOSE,
            ref_id=pseudonym_id,
            max_attempts=MAX_OTP_ATTEMPTS,
            db=db,
        )
        eff = max(count, db_count)
        if eff >= MAX_OTP_ATTEMPTS:
            await self.delete_pending_otp(pseudonym_id)
        return eff

    async def delete_pending_otp(
        self,
        pseudonym_id: str,
        *,
        db: AsyncSession | None = None,
    ) -> None:
        await consume_db_otp_challenge(purpose=_DB_PURPOSE, ref_id=pseudonym_id, db=db)
        _LOCAL_OTP_FALLBACK.pop(pseudonym_id, None)
        await reset_counter(f"{_CONSENT_OTP_RL_PREFIX}{pseudonym_id}")
        try:
            await get_async_redis_client().delete(self._key(pseudonym_id))
        except Exception:
            pass
