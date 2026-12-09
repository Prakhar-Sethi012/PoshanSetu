from __future__ import annotations

from datetime import timedelta
import hashlib
import hmac
import json
import logging
import re
from typing import Any
from uuid import uuid4

from fastapi import HTTPException
import httpx
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.models import OtpChallenge
from app.core.config import get_settings
from app.core.rate_limit import increment_counter, reset_counter
from app.core.redis_client import get_async_redis_client
from app.shared.clock import get_now
from app.shared.db import AsyncSessionLocal

logger = logging.getLogger(__name__)

AUTH_OTP_TTL_SECONDS = 900  # 15 minutes
AUTH_OTP_COOLDOWN_SECONDS = 30
MAX_AUTH_OTP_ATTEMPTS = 5
_AUTH_OTP_RL_PREFIX = "rl:auth:otp:"

# Process-local non-production fallbacks: key -> (expires_at_epoch, payload)
_LOCAL_AUTH_OTP: dict[str, tuple[float, dict[str, Any]]] = {}
_LOCAL_AUTH_COOLDOWN: dict[str, float] = {}


def hash_phone_identifier(raw_phone: str | None) -> str | None:
    """Return deterministic 256-bit HMAC matching BeneficiaryAuthAccount.phone_hmac without storing raw PII."""
    if not raw_phone:
        return None
    digits = re.sub(r"\D", "", raw_phone)
    if len(digits) < 10:
        return None
    phone10 = digits[-10:]
    secret = get_settings().pseudonym_hmac_secret.encode("utf-8")
    return hmac.new(secret, f"phone:{phone10}".encode("utf-8"), hashlib.sha256).hexdigest()


def is_staging_master_otp_match(otp: str | None) -> bool:
    """Return True only when STAGING_MASTER_OTP is explicitly configured in env and matches."""
    master = get_settings().staging_master_otp.strip()
    if not master or not otp:
        return False
    return hmac.compare_digest(otp.strip(), master)


async def send_otp_sms(phone: str | None, otp_code: str, purpose: str) -> None:
    """Optional SMS gateway dispatch via Twilio env vars with zero-PII logging fallback."""
    settings = get_settings()
    sid = settings.twilio_account_sid.strip()
    token = settings.twilio_auth_token.strip()
    sender = settings.twilio_from_number.strip()
    digits = re.sub(r"\D", "", phone or "")
    if sid and token and sender and len(digits) >= 10:
        to_e164 = (phone or "").strip() if (phone or "").strip().startswith("+") else f"+91{digits[-10:]}"
        body = f"PoshanSetu verification code for {purpose.replace('_', ' ').title()}: {otp_code}. Valid for 15 minutes."
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                resp = await client.post(
                    f"https://api.twilio.com/2010-04-01/Accounts/{sid}/Messages.json",
                    auth=(sid, token),
                    data={"From": sender, "To": to_e164, "Body": body},
                )
                if resp.status_code >= 400:
                    logger.warning("Twilio SMS gateway returned HTTP %s for purpose=%s", resp.status_code, purpose)
                return
        except Exception as exc:
            logger.warning("Twilio SMS gateway request failed (%s); falling back cleanly.", exc)
            return
    logger.info("OTP challenge queued purpose=%s delivery=in_app_or_log", purpose)


async def persist_db_otp_challenge(
    *,
    purpose: str,
    ref_id: str,
    otp_hash: str,
    ttl_seconds: int,
    payload: dict[str, Any] | None = None,
    beneficiary_id: str | None = None,
    target_phone: str | None = None,
    code: str | None = None,
    requested_by_awc: str | None = None,
    db: AsyncSession | None = None,
) -> None:
    now = get_now()
    expires_at = now + timedelta(seconds=ttl_seconds)
    phone_hmac = hash_phone_identifier(target_phone)

    async def _write(session: AsyncSession) -> None:
        await session.execute(
            update(OtpChallenge)
            .where(
                OtpChallenge.purpose == purpose,
                OtpChallenge.ref_id == ref_id,
                OtpChallenge.consumed_at.is_(None),
            )
            .values(consumed_at=now, code=None)
        )
        session.add(
            OtpChallenge(
                challenge_id=f"OTP-{uuid4().hex[:12].upper()}",
                purpose=purpose,
                ref_id=ref_id,
                beneficiary_id=beneficiary_id,
                target_phone=phone_hmac,
                code=code,
                otp_hash=otp_hash,
                payload_json=dict(payload or {"otp_hash": otp_hash}),
                requested_by_awc=requested_by_awc,
                attempts=0,
                created_at=now,
                expires_at=expires_at,
                consumed_at=None,
            )
        )

    if db is not None:
        await _write(db)
        await db.flush()
    else:
        async with AsyncSessionLocal() as session:
            await _write(session)
            await session.commit()


async def load_db_otp_challenge(
    *,
    purpose: str,
    ref_id: str,
    db: AsyncSession | None = None,
) -> dict[str, Any] | None:
    now = get_now()

    async def _read(session: AsyncSession) -> dict[str, Any] | None:
        row = await session.scalar(
            select(OtpChallenge)
            .where(
                OtpChallenge.purpose == purpose,
                OtpChallenge.ref_id == ref_id,
                OtpChallenge.consumed_at.is_(None),
                OtpChallenge.expires_at > now,
            )
            .order_by(OtpChallenge.created_at.desc())
            .limit(1)
        )
        if row is None:
            return None
        data = dict(row.payload_json or {})
        data.setdefault("otp_hash", row.otp_hash)
        return data

    if db is not None:
        return await _read(db)
    async with AsyncSessionLocal() as session:
        return await _read(session)


async def record_db_otp_failed_attempt(
    *,
    purpose: str,
    ref_id: str,
    max_attempts: int,
    db: AsyncSession | None = None,
) -> int:
    now = get_now()

    async def _bump(session: AsyncSession) -> int:
        row = await session.scalar(
            select(OtpChallenge)
            .where(
                OtpChallenge.purpose == purpose,
                OtpChallenge.ref_id == ref_id,
                OtpChallenge.consumed_at.is_(None),
                OtpChallenge.expires_at > now,
            )
            .order_by(OtpChallenge.created_at.desc())
            .limit(1)
        )
        if row is None:
            return 0
        row.attempts = int(row.attempts or 0) + 1
        if row.attempts >= max_attempts:
            row.consumed_at = now
            row.code = None
        await session.flush()
        return row.attempts

    async with AsyncSessionLocal() as session:
        cnt = await _bump(session)
        await session.commit()
        return cnt


async def consume_db_otp_challenge(
    *,
    purpose: str,
    ref_id: str,
    db: AsyncSession | None = None,
) -> None:
    now = get_now()

    async def _consume(session: AsyncSession) -> None:
        await session.execute(
            update(OtpChallenge)
            .where(
                OtpChallenge.purpose == purpose,
                OtpChallenge.ref_id == ref_id,
                OtpChallenge.consumed_at.is_(None),
            )
            .values(consumed_at=now, code=None)
        )

    if db is not None:
        await _consume(db)
        await db.flush()
    else:
        async with AsyncSessionLocal() as session:
            await _consume(session)
            await session.commit()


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
        except Exception:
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
        *,
        db: AsyncSession | None = None,
        beneficiary_id: str | None = None,
        target_phone: str | None = None,
        requested_by_awc: str | None = None,
    ) -> None:
        await reset_counter(f"{_AUTH_OTP_RL_PREFIX}{purpose}:{target_key}")
        await persist_db_otp_challenge(
            purpose=purpose,
            ref_id=target_key,
            otp_hash=str(payload.get("otp_hash") or ""),
            ttl_seconds=ttl_seconds,
            payload=payload,
            beneficiary_id=beneficiary_id,
            target_phone=target_phone,
            code=None,
            requested_by_awc=requested_by_awc,
            db=db,
        )
        serialized = json.dumps(payload)
        redis_key = self._otp_key(purpose, target_key)
        try:
            await get_async_redis_client().setex(redis_key, ttl_seconds, serialized)
        except Exception:
            _LOCAL_AUTH_OTP[redis_key] = (get_now().timestamp() + ttl_seconds, payload)

    async def get_pending_otp(
        self,
        purpose: str,
        target_key: str,
        *,
        db: AsyncSession | None = None,
    ) -> dict[str, Any] | None:
        db_row = await load_db_otp_challenge(purpose=purpose, ref_id=target_key, db=db)
        if db_row is not None:
            return db_row
        redis_key = self._otp_key(purpose, target_key)
        try:
            raw = await get_async_redis_client().get(redis_key)
            if raw is not None:
                return json.loads(raw.decode("utf-8") if isinstance(raw, bytes) else raw)
        except Exception:
            pass
        local = _LOCAL_AUTH_OTP.get(redis_key)
        if local is None:
            return None
        expires_at, payload = local
        if get_now().timestamp() > expires_at:
            _LOCAL_AUTH_OTP.pop(redis_key, None)
            return None
        return payload

    async def record_failed_attempt(
        self,
        purpose: str,
        target_key: str,
        *,
        db: AsyncSession | None = None,
    ) -> int:
        count, _ = await increment_counter(
            f"{_AUTH_OTP_RL_PREFIX}{purpose}:{target_key}",
            AUTH_OTP_TTL_SECONDS,
        )
        db_count = await record_db_otp_failed_attempt(
            purpose=purpose,
            ref_id=target_key,
            max_attempts=MAX_AUTH_OTP_ATTEMPTS,
            db=db,
        )
        eff = max(count, db_count)
        if eff >= MAX_AUTH_OTP_ATTEMPTS:
            await self.delete_pending_otp(purpose, target_key)
        return eff

    async def delete_pending_otp(
        self,
        purpose: str,
        target_key: str,
        *,
        db: AsyncSession | None = None,
    ) -> None:
        await consume_db_otp_challenge(purpose=purpose, ref_id=target_key, db=db)
        redis_key = self._otp_key(purpose, target_key)
        _LOCAL_AUTH_OTP.pop(redis_key, None)
        await reset_counter(f"{_AUTH_OTP_RL_PREFIX}{purpose}:{target_key}")
        try:
            await get_async_redis_client().delete(redis_key)
        except Exception:
            pass
