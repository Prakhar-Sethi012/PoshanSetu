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

logger = logging.getLogger("poshan_setu.handover_otp")

HANDOVER_OTP_TTL_SECONDS = 900
MAX_HANDOVER_OTP_ATTEMPTS = 5
_HANDOVER_OTP_RL_PREFIX = "rl:handover_otp:"
_DB_PURPOSE = "HANDOVER_CONFIRM"

# Process-local fallback (non-production only): handover_id -> (expires_at_epoch, payload)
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
        *,
        db: AsyncSession | None = None,
        beneficiary_id: str | None = None,
        target_phone: str | None = None,
        code: str | None = None,
        requested_by_awc: str | None = None,
    ) -> None:
        await reset_counter(f"{_HANDOVER_OTP_RL_PREFIX}{handover_id}")
        payload = {"otp_hash": otp_hash}
        await persist_db_otp_challenge(
            purpose=_DB_PURPOSE,
            ref_id=handover_id,
            otp_hash=otp_hash,
            ttl_seconds=ttl_seconds,
            payload=payload,
            beneficiary_id=beneficiary_id,
            target_phone=target_phone,
            code=code,
            requested_by_awc=requested_by_awc,
            db=db,
        )
        try:
            await get_async_redis_client().setex(
                self._key(handover_id),
                ttl_seconds,
                json.dumps(payload),
            )
        except Exception:
            _LOCAL_HANDOVER_OTP[handover_id] = (time.time() + ttl_seconds, payload)

    async def get_otp(
        self,
        handover_id: str,
        *,
        db: AsyncSession | None = None,
    ) -> dict[str, Any] | None:
        db_row = await load_db_otp_challenge(purpose=_DB_PURPOSE, ref_id=handover_id, db=db)
        if db_row is not None:
            return db_row
        try:
            raw = await get_async_redis_client().get(self._key(handover_id))
            if raw is not None:
                return json.loads(raw.decode("utf-8") if isinstance(raw, bytes) else raw)
        except Exception:
            pass
        local = _LOCAL_HANDOVER_OTP.get(handover_id)
        if local is None:
            return None
        expires_at, payload = local
        if time.time() > expires_at:
            _LOCAL_HANDOVER_OTP.pop(handover_id, None)
            return None
        return payload

    async def record_failed_attempt(
        self,
        handover_id: str,
        *,
        db: AsyncSession | None = None,
    ) -> int:
        count, _ = await increment_counter(
            f"{_HANDOVER_OTP_RL_PREFIX}{handover_id}",
            HANDOVER_OTP_TTL_SECONDS,
        )
        db_count = await record_db_otp_failed_attempt(
            purpose=_DB_PURPOSE,
            ref_id=handover_id,
            max_attempts=MAX_HANDOVER_OTP_ATTEMPTS,
            db=db,
        )
        eff = max(count, db_count)
        if eff >= MAX_HANDOVER_OTP_ATTEMPTS:
            await self.delete_otp(handover_id)
        return eff

    async def delete_otp(
        self,
        handover_id: str,
        *,
        db: AsyncSession | None = None,
    ) -> None:
        await consume_db_otp_challenge(purpose=_DB_PURPOSE, ref_id=handover_id, db=db)
        _LOCAL_HANDOVER_OTP.pop(handover_id, None)
        await reset_counter(f"{_HANDOVER_OTP_RL_PREFIX}{handover_id}")
        try:
            await get_async_redis_client().delete(self._key(handover_id))
        except Exception:
            pass
