from __future__ import annotations

import re
import secrets
from typing import Any
from uuid import uuid4
from fastapi import HTTPException
from pydantic import ValidationError
from sqlalchemy import func, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.models import AuthSession, SyncProcessedEvent, User
from app.auth.otp_store import (
    AUTH_OTP_COOLDOWN_SECONDS,
    AUTH_OTP_TTL_SECONDS,
    MAX_AUTH_OTP_ATTEMPTS,
    AuthOtpStore,
    hash_auth_otp,
    is_staging_master_otp_match,
    send_otp_sms,
    verify_auth_otp_hash,
)
from app.auth.schemas import (
    ForgotMpinInitiateRequest,
    ForgotMpinInitiateResponse,
    MobileUpdateInitiateRequest,
    MobileUpdateInitiateResponse,
    MobileUpdateVerifyRequest,
    MeasurementRemeasurePayload,
    OfflineVerifierPayload,
    OutboxBatchResponse,
    OutboxEventItem,
    OutboxEventResult,
    PrincipalWithPrefs,
    ProfileUpdateRequest,
    ResendOtpRequest,
    ResendOtpResponse,
    ResetMpinRequest,
    ResetMpinResponse,
    TokenResponse,
)
from app.auth.security import (
    OFFLINE_VERIFIER_ITERATIONS,
    create_access_token,
    derive_offline_verifier,
    generate_refresh_token,
    hash_mpin,
    hash_refresh_token,
    refresh_expiry_from_now,
    verify_mpin,
)
from app.core.config import get_settings
from app.core.rate_limit import (
    assert_not_locked_out,
    increment_counter,
    reset_counter,
)
from app.identity.crypto import (
    decrypt_pii,
    encrypt_pii,
    hmac_abha,
    mask_abha_display,
)
from app.notifications.dispatcher import LiveNotificationDispatcher
from app.shared.audit_stub import log_audit_event
from app.shared.auth_stub import (
    Principal,
    apply_rls_context,
    set_system_rls_context,
)
from app.shared.clock import get_now
from app.shared.enums import HandoverStatus, Role, UrgencyTier
from app.shared.notification_dto import NotificationRequestDTO, SafeTemplateVars

REFRESH_COOKIE_NAME = "poshan_refresh_token"
_LOGIN_WINDOW_SECONDS = 15 * 60
_LOGIN_MAX_FAILURES = 5
_DUMMY_MPIN_SALT = "00112233445566778899aabbccddeeff"
_DUMMY_MPIN_HASH = "0" * 64


def _safe_decrypt(value: str | bytes | None) -> str | None:
    if not value:
        return None
    try:
        return decrypt_pii(value)
    except Exception:
        return None


def _user_to_principal_prefs(user: User) -> PrincipalWithPrefs:
    return PrincipalWithPrefs(
        user_id=user.user_id,
        role=Role(user.role),
        awc_id=user.awc_id,
        village_lgd_code=user.village_lgd_code,
        sector_id=user.sector_id,
        block_id=user.block_id,
        phc_id=user.phc_id,
        district_id=user.district_id,
        preferred_locale=user.preferred_locale,
        full_name=user.full_name,
        mobile_phone=user.mobile_phone,
        photo_object_id=user.photo_object_id,
        abha_masked=_safe_decrypt(user.abha_display_enc),
        address=_safe_decrypt(user.address_enc),
        pin_code=user.pin_code,
        designation_status=user.designation_status,
        relief_for_user_id=user.relief_for_user_id,
        pin_reset_required=user.pin_reset_required,
    )


async def _find_user_by_identifier(db: AsyncSession, identifier: str) -> User | None:
    ident = identifier.strip()
    compact = re.sub(r"[\s-]", "", ident)
    phone10: str | None = None
    if re.fullmatch(r"(?:\+?91)?[6-9]\d{9}", compact):
        phone10 = compact[-10:]

    clauses = [
        User.phone_or_login == ident,
        func.lower(User.phone_or_login) == ident.lower(),
        User.user_id == ident,
        User.mobile_phone == ident,
    ]
    if phone10 is not None:
        clauses.extend(
            [
                User.mobile_phone == phone10,
                User.mobile_phone == f"+91{phone10}",
                User.phone_or_login == phone10,
            ]
        )
    user = await db.scalar(select(User).where(or_(*clauses)))
    if user is None and ident == "demo-mo-01":
        user = await db.scalar(select(User).where(User.user_id == "demo-phc-01"))
    return user


class AuthService:
    def __init__(self) -> None:
        self._otp_store = AuthOtpStore()
        self._notifier = LiveNotificationDispatcher()

    async def login(
        self,
        db: AsyncSession,
        phone_or_login: str,
        mpin: str,
        *,
        client_ip: str = "unknown",
    ) -> TokenResponse:
        normalized_login = phone_or_login.strip().lower()
        rl_key = f"rl:login:{normalized_login}:{client_ip}"
        await assert_not_locked_out(
            rl_key,
            max_failures=_LOGIN_MAX_FAILURES,
            detail="Too many failed login attempts; please retry after 15 minutes",
        )

        user = await _find_user_by_identifier(db, phone_or_login)
        # Constant-time mitigation: always perform full 100k PBKDF2-SHA256 verification.
        mpin_ok = verify_mpin(
            mpin,
            user.mpin_hash if user is not None else _DUMMY_MPIN_HASH,
            user.mpin_salt if user is not None else _DUMMY_MPIN_SALT,
        )
        if not user or not user.is_active or not mpin_ok:
            await increment_counter(rl_key, _LOGIN_WINDOW_SECONDS)
            raise HTTPException(status_code=401, detail="Invalid login or MPIN")

        await reset_counter(rl_key)

        role = Role(user.role)
        raw_refresh = generate_refresh_token()
        now = get_now()
        session = AuthSession(
            session_id=f"sess-{uuid4().hex}",
            user_id=user.user_id,
            refresh_token_hash=hash_refresh_token(raw_refresh),
            token_family_id=f"fam-{uuid4().hex}",
            revoked=False,
            expires_at=refresh_expiry_from_now(now),
        )
        db.add(session)

        access_token, expires_in = create_access_token(
            user_id=user.user_id,
            role=role,
            awc_id=user.awc_id,
            village_lgd_code=user.village_lgd_code,
            sector_id=user.sector_id,
            block_id=user.block_id,
            phc_id=user.phc_id,
            district_id=user.district_id,
        )
        verifier_hash = derive_offline_verifier(mpin, user.mpin_salt)

        await log_audit_event(
            db,
            actor_id=user.user_id,
            action="AUTH_LOGIN",
            target_id=user.user_id,
            payload={"role": role.value, "session_id": session.session_id},
        )
        await db.commit()

        return TokenResponse(
            access_token=access_token,
            expires_in=expires_in,
            refresh_token=raw_refresh,
            principal=_user_to_principal_prefs(user),
            offline_verifier=OfflineVerifierPayload(
                mpin_salt=user.mpin_salt,
                verifier_hash=verifier_hash,
                iterations=OFFLINE_VERIFIER_ITERATIONS,
            ),
        )

    async def refresh(self, db: AsyncSession, raw_refresh_token: str) -> TokenResponse:
        if not raw_refresh_token:
            raise HTTPException(status_code=401, detail="Missing refresh token")

        token_hash = hash_refresh_token(raw_refresh_token)
        session = await db.scalar(
            select(AuthSession).where(AuthSession.refresh_token_hash == token_hash)
        )
        if not session:
            raise HTTPException(status_code=401, detail="Invalid refresh token")

        if session.revoked:
            await db.execute(
                update(AuthSession)
                .where(AuthSession.token_family_id == session.token_family_id)
                .values(revoked=True)
            )
            await log_audit_event(
                db,
                actor_id=session.user_id,
                action="AUTH_REFRESH_REUSE_DETECTED",
                target_id=session.token_family_id,
                payload={"reused_session_id": session.session_id},
            )
            await db.commit()
            raise HTTPException(
                status_code=401,
                detail="Refresh token reuse detected; token family revoked",
            )

        now = get_now()
        if session.expires_at <= now:
            raise HTTPException(status_code=401, detail="Refresh token expired")

        user = await db.scalar(select(User).where(User.user_id == session.user_id))
        if not user or not user.is_active:
            raise HTTPException(status_code=401, detail="User inactive or missing")

        session.revoked = True
        new_raw_refresh = generate_refresh_token()
        new_session = AuthSession(
            session_id=f"sess-{uuid4().hex}",
            user_id=user.user_id,
            refresh_token_hash=hash_refresh_token(new_raw_refresh),
            token_family_id=session.token_family_id,
            revoked=False,
            expires_at=refresh_expiry_from_now(now),
        )
        db.add(new_session)

        role = Role(user.role)
        access_token, expires_in = create_access_token(
            user_id=user.user_id,
            role=role,
            awc_id=user.awc_id,
            village_lgd_code=user.village_lgd_code,
            sector_id=user.sector_id,
            block_id=user.block_id,
            phc_id=user.phc_id,
            district_id=user.district_id,
        )
        await log_audit_event(
            db,
            actor_id=user.user_id,
            action="AUTH_REFRESH",
            target_id=new_session.session_id,
            payload={"token_family_id": session.token_family_id},
        )
        await db.commit()

        return TokenResponse(
            access_token=access_token,
            expires_in=expires_in,
            refresh_token=new_raw_refresh,
            principal=_user_to_principal_prefs(user),
            offline_verifier=None,
        )

    async def logout(
        self, db: AsyncSession, raw_refresh_token: str | None, actor_id: str
    ) -> None:
        if not raw_refresh_token:
            return
        token_hash = hash_refresh_token(raw_refresh_token)
        session = await db.scalar(
            select(AuthSession).where(AuthSession.refresh_token_hash == token_hash)
        )
        if not session:
            return
        await db.execute(
            update(AuthSession)
            .where(AuthSession.token_family_id == session.token_family_id)
            .values(revoked=True)
        )
        await log_audit_event(
            db,
            actor_id=actor_id,
            action="AUTH_LOGOUT",
            target_id=session.token_family_id,
            payload={"session_id": session.session_id},
        )
        await db.commit()

    async def get_me(self, db: AsyncSession, principal: Principal) -> PrincipalWithPrefs:
        user = await db.scalar(select(User).where(User.user_id == principal.user_id))
        if user:
            return _user_to_principal_prefs(user)
        return PrincipalWithPrefs(
            user_id=principal.user_id,
            role=principal.role,
            awc_id=principal.awc_id,
            village_lgd_code=principal.village_lgd_code,
            sector_id=principal.sector_id,
            block_id=principal.block_id,
            phc_id=principal.phc_id,
            district_id=principal.district_id,
            preferred_locale="mr",
        )

    async def forgot_mpin_initiate(
        self,
        db: AsyncSession,
        req: ForgotMpinInitiateRequest,
        *,
        client_ip: str = "unknown",
    ) -> ForgotMpinInitiateResponse:
        await set_system_rls_context(db)
        user = await _find_user_by_identifier(db, req.phone_or_login)
        if user is None or not user.is_active:
            # Uniform response prevents user enumeration while respecting rate-limit pacing
            return ForgotMpinInitiateResponse(
                otp_sent=True,
                expires_in_seconds=AUTH_OTP_TTL_SECONDS,
                cooldown_seconds=AUTH_OTP_COOLDOWN_SECONDS,
                debug_otp=None,
            )

        await self._otp_store.assert_and_mark_cooldown("reset_mpin", user.user_id)
        otp = f"{secrets.randbelow(900000) + 100000:06d}"
        otp_hash = hash_auth_otp("reset_mpin", user.user_id, otp)
        await self._otp_store.set_pending_otp(
            "reset_mpin",
            user.user_id,
            {
                "otp_hash": otp_hash,
                "user_id": user.user_id,
                "locale": req.locale,
            },
            ttl_seconds=AUTH_OTP_TTL_SECONDS,
            db=db,
            target_phone=user.mobile_phone,
            requested_by_awc=user.awc_id,
        )
        await send_otp_sms(user.mobile_phone, otp, "PASSWORD_RESET")
        await self._notifier.dispatch(
            db,
            NotificationRequestDTO(
                recipient_user_id=user.user_id,
                beneficiary_pseudonym_id=None,
                channel_preference="SMS",
                template_key="auth_mpin_reset_otp",
                locale=req.locale,
                urgency=UrgencyTier.OTP,
                template_vars=SafeTemplateVars(otp_code=otp),
            ),
        )
        await log_audit_event(
            db,
            actor_id=user.user_id,
            action="MPIN_RESET_OTP_SENT",
            target_id=user.user_id,
            payload={"client_ip": client_ip},
        )
        await db.commit()
        return ForgotMpinInitiateResponse(
            otp_sent=True,
            expires_in_seconds=AUTH_OTP_TTL_SECONDS,
            cooldown_seconds=AUTH_OTP_COOLDOWN_SECONDS,
            debug_otp=otp if get_settings().env != "production" else None,
        )

    async def reset_mpin(
        self,
        db: AsyncSession,
        req: ResetMpinRequest,
        *,
        client_ip: str = "unknown",
    ) -> ResetMpinResponse:
        await set_system_rls_context(db)
        user = await _find_user_by_identifier(db, req.phone_or_login)
        if user is None or not user.is_active:
            raise HTTPException(status_code=400, detail="Invalid or expired MPIN reset OTP")

        master_ok = is_staging_master_otp_match(req.otp)
        pending = await self._otp_store.get_pending_otp("reset_mpin", user.user_id, db=db)
        if not master_ok and (
            not pending
            or not verify_auth_otp_hash(
                "reset_mpin", user.user_id, req.otp, str(pending.get("otp_hash", ""))
            )
        ):
            attempts = await self._otp_store.record_failed_attempt("reset_mpin", user.user_id, db=db)
            if attempts >= MAX_AUTH_OTP_ATTEMPTS:
                raise HTTPException(
                    status_code=429,
                    detail="Too many invalid MPIN reset OTP attempts; request a new OTP",
                )
            raise HTTPException(status_code=400, detail="Invalid or expired MPIN reset OTP")

        now = get_now()
        new_hash, new_salt = hash_mpin(req.new_mpin)
        user.mpin_hash = new_hash
        user.mpin_salt = new_salt
        user.pin_reset_required = False
        user.updated_at = now

        revoke_result = await db.execute(
            update(AuthSession)
            .where(AuthSession.user_id == user.user_id, AuthSession.revoked.is_(False))
            .values(revoked=True)
        )
        sessions_revoked = int(revoke_result.rowcount or 0)
        await self._otp_store.delete_pending_otp("reset_mpin", user.user_id, db=db)
        for cand in {req.phone_or_login, user.phone_or_login, user.mobile_phone, user.user_id}:
            if cand and cand.strip():
                await reset_counter(f"rl:login:{cand.strip().lower()}:{client_ip}")
        await log_audit_event(
            db,
            actor_id=user.user_id,
            action="MPIN_RESET",
            target_id=user.user_id,
            payload={"sessions_revoked": sessions_revoked, "client_ip": client_ip},
        )
        await db.commit()
        return ResetMpinResponse(user_id=user.user_id, sessions_revoked=sessions_revoked)

    async def resend_otp(
        self,
        db: AsyncSession,
        principal: Principal | None,
        req: ResendOtpRequest,
    ) -> ResendOtpResponse:
        settings = get_settings()
        is_non_prod = settings.env != "production"

        if req.purpose == "reset_mpin":
            if not req.phone_or_login:
                raise HTTPException(
                    status_code=400,
                    detail="phone_or_login is required when purpose=reset_mpin",
                )
            init_resp = await self.forgot_mpin_initiate(
                db,
                ForgotMpinInitiateRequest(
                    phone_or_login=req.phone_or_login,
                    locale=req.locale,
                ),
            )
            return ResendOtpResponse(
                purpose="reset_mpin",
                otp_sent=init_resp.otp_sent,
                expires_in_seconds=init_resp.expires_in_seconds,
                cooldown_seconds=init_resp.cooldown_seconds,
                debug_otp=init_resp.debug_otp,
            )

        if principal is None:
            raise HTTPException(status_code=401, detail="Bearer token required")

        if req.purpose == "mobile_update":
            await set_system_rls_context(db)
            pending = await self._otp_store.get_pending_otp("mobile_update", principal.user_id)
            target_mobile = req.new_mobile_phone or (
                str(pending["new_mobile_phone"]) if pending and pending.get("new_mobile_phone") else None
            )
            if not target_mobile:
                raise HTTPException(
                    status_code=400,
                    detail="No pending mobile update found; provide new_mobile_phone",
                )
            await self._otp_store.assert_and_mark_cooldown("mobile_update", principal.user_id)
            otp = f"{secrets.randbelow(900000) + 100000:06d}"
            await self._otp_store.set_pending_otp(
                "mobile_update",
                principal.user_id,
                {
                    "otp_hash": hash_auth_otp("mobile_update", principal.user_id, otp),
                    "new_mobile_phone": target_mobile,
                },
                ttl_seconds=AUTH_OTP_TTL_SECONDS,
            )
            await self._notifier.dispatch(
                db,
                NotificationRequestDTO(
                    recipient_user_id=principal.user_id,
                    beneficiary_pseudonym_id=None,
                    channel_preference="SMS",
                    template_key="auth_mobile_update_otp",
                    locale=req.locale,
                    urgency=UrgencyTier.OTP,
                    template_vars=SafeTemplateVars(otp_code=otp),
                ),
            )
            await log_audit_event(
                db,
                actor_id=principal.user_id,
                action="MOBILE_UPDATE_OTP_RESENT",
                target_id=principal.user_id,
                payload={"masked_mobile": f"XXXXXX{target_mobile[-4:]}"},
            )
            await db.commit()
            return ResendOtpResponse(
                purpose="mobile_update",
                otp_sent=True,
                expires_in_seconds=AUTH_OTP_TTL_SECONDS,
                cooldown_seconds=AUTH_OTP_COOLDOWN_SECONDS,
                debug_otp=otp if is_non_prod else None,
            )

        if req.purpose == "consent":
            if not req.pseudonym_id:
                raise HTTPException(
                    status_code=400,
                    detail="pseudonym_id is required when purpose=consent",
                )
            from app.consent.otp_store import OTP_TTL_SECONDS, OtpStore, hash_consent_otp
            from app.identity.models import Beneficiary

            await apply_rls_context(db, principal)
            ben = await db.scalar(
                select(Beneficiary).where(Beneficiary.pseudonym_id == req.pseudonym_id)
            )
            if ben is None:
                raise HTTPException(status_code=404, detail="Beneficiary not found in caller scope")
            await self._otp_store.assert_and_mark_cooldown("consent", req.pseudonym_id)
            consent_store = OtpStore()
            prev = await consent_store.get_pending_otp(req.pseudonym_id)
            otp = f"{secrets.randbelow(900000) + 100000:06d}"
            await consent_store.set_pending_otp(
                req.pseudonym_id,
                {
                    "otp_hash": hash_consent_otp(req.pseudonym_id, otp),
                    "phc_referral_sharing": bool(prev.get("phc_referral_sharing", True)) if prev else True,
                    "abdm_record_sync": bool(prev.get("abdm_record_sync", False)) if prev else False,
                    "sms_notifications": bool(prev.get("sms_notifications", True)) if prev else True,
                    "locale": req.locale,
                },
                ttl_seconds=OTP_TTL_SECONDS,
            )
            await self._notifier.dispatch(
                db,
                NotificationRequestDTO(
                    beneficiary_pseudonym_id=req.pseudonym_id,
                    channel_preference="SMS",
                    template_key="dpdp_consent_otp",
                    locale=req.locale,
                    urgency=UrgencyTier.OTP,
                    template_vars=SafeTemplateVars(pseudonym_id=req.pseudonym_id, otp_code=otp),
                ),
            )
            await log_audit_event(
                db,
                actor_id=principal.user_id,
                action="CONSENT_OTP_RESENT",
                target_id=req.pseudonym_id,
                payload={"locale": req.locale},
            )
            await db.commit()
            return ResendOtpResponse(
                purpose="consent",
                otp_sent=True,
                expires_in_seconds=OTP_TTL_SECONDS,
                cooldown_seconds=AUTH_OTP_COOLDOWN_SECONDS,
                debug_otp=otp if is_non_prod else None,
            )

        # purpose == "handover"
        if not req.handover_id:
            raise HTTPException(
                status_code=400,
                detail="handover_id is required when purpose=handover",
            )
        from app.handovers.models import HandoverEvent
        from app.handovers.otp_store import (
            HANDOVER_OTP_TTL_SECONDS,
            HandoverOtpStore,
            hash_handover_otp,
        )

        await apply_rls_context(db, principal)
        handover = await db.scalar(
            select(HandoverEvent).where(HandoverEvent.handover_id == req.handover_id)
        )
        if handover is None:
            raise HTTPException(status_code=404, detail="Handover not found in caller scope")
        if handover.status != HandoverStatus.PENDING_BENEFICIARY_ACK.value:
            raise HTTPException(
                status_code=409,
                detail=f"Cannot resend OTP for handover in status {handover.status}",
            )
        await self._otp_store.assert_and_mark_cooldown("handover", req.handover_id)
        otp = f"{secrets.randbelow(900000) + 100000:06d}"
        handover_store = HandoverOtpStore()
        await handover_store.set_otp(
            req.handover_id,
            hash_handover_otp(req.handover_id, otp),
            ttl_seconds=HANDOVER_OTP_TTL_SECONDS,
        )
        await self._notifier.dispatch(
            db,
            NotificationRequestDTO(
                beneficiary_pseudonym_id=handover.pseudonym_id,
                channel_preference="SMS",
                template_key="handover_mother_otp",
                locale=req.locale,
                urgency=UrgencyTier.OTP,
                template_vars=SafeTemplateVars(
                    pseudonym_id=handover.pseudonym_id,
                    otp_code=otp,
                    item_count=1,
                ),
            ),
        )
        await log_audit_event(
            db,
            actor_id=principal.user_id,
            action="HANDOVER_OTP_RESENT",
            target_id=req.handover_id,
            payload={"pseudonym_id": handover.pseudonym_id},
        )
        await db.commit()
        return ResendOtpResponse(
            purpose="handover",
            otp_sent=True,
            expires_in_seconds=HANDOVER_OTP_TTL_SECONDS,
            cooldown_seconds=AUTH_OTP_COOLDOWN_SECONDS,
            debug_otp=otp if is_non_prod else None,
        )

    async def update_profile(
        self,
        db: AsyncSession,
        principal: Principal,
        req: ProfileUpdateRequest,
    ) -> PrincipalWithPrefs:
        await set_system_rls_context(db)
        user = await db.scalar(select(User).where(User.user_id == principal.user_id))
        if user is None:
            raise HTTPException(status_code=404, detail="Authenticated user record not found")

        now = get_now()
        updated_fields: list[str] = []
        if req.full_name is not None:
            user.full_name = req.full_name.strip()
            updated_fields.append("full_name")
        locale_val = req.preferred_locale or req.preferred_language
        if locale_val is not None:
            user.preferred_locale = locale_val
            updated_fields.append("preferred_locale")
        if req.preferred_mode is not None:
            updated_fields.append("preferred_mode")
        if req.address is not None:
            user.address_enc = (
                encrypt_pii(req.address.strip()).encode("utf-8")
                if req.address.strip()
                else None
            )
            updated_fields.append("address")
        if req.pin_code is not None:
            user.pin_code = req.pin_code
            updated_fields.append("pin_code")
        if req.photo_object_id is not None:
            user.photo_object_id = req.photo_object_id.strip() or None
            updated_fields.append("photo_object_id")
        if req.abha_id is not None:
            masked = mask_abha_display(req.abha_id)
            user.abha_display_enc = encrypt_pii(masked).encode("utf-8")
            user.abha_hmac = hmac_abha(req.abha_id)
            updated_fields.append("abha_id")

        user.updated_at = now
        await log_audit_event(
            db,
            actor_id=principal.user_id,
            action="USER_PROFILE_UPDATED",
            target_id=principal.user_id,
            payload={"updated_fields": updated_fields},
        )
        await db.commit()
        return _user_to_principal_prefs(user)

    async def initiate_mobile_update(
        self,
        db: AsyncSession,
        principal: Principal,
        req: MobileUpdateInitiateRequest,
    ) -> MobileUpdateInitiateResponse:
        await set_system_rls_context(db)
        user = await db.scalar(select(User).where(User.user_id == principal.user_id))
        if user is None:
            raise HTTPException(status_code=404, detail="Authenticated user record not found")

        await self._otp_store.assert_and_mark_cooldown("mobile_update", principal.user_id)
        otp = f"{secrets.randbelow(900000) + 100000:06d}"
        await self._otp_store.set_pending_otp(
            "mobile_update",
            principal.user_id,
            {
                "otp_hash": hash_auth_otp("mobile_update", principal.user_id, otp),
                "new_mobile_phone": req.new_mobile_phone,
            },
            ttl_seconds=AUTH_OTP_TTL_SECONDS,
            db=db,
            target_phone=req.new_mobile_phone,
            requested_by_awc=user.awc_id,
        )
        await send_otp_sms(req.new_mobile_phone, otp, "MOBILE_UPDATE")
        await self._notifier.dispatch(
            db,
            NotificationRequestDTO(
                recipient_user_id=principal.user_id,
                beneficiary_pseudonym_id=None,
                channel_preference="SMS",
                template_key="auth_mobile_update_otp",
                locale=req.locale,
                urgency=UrgencyTier.OTP,
                template_vars=SafeTemplateVars(otp_code=otp),
            ),
        )
        masked = f"XXXXXX{req.new_mobile_phone[-4:]}"
        await log_audit_event(
            db,
            actor_id=principal.user_id,
            action="MOBILE_UPDATE_OTP_SENT",
            target_id=principal.user_id,
            payload={"masked_mobile": masked},
        )
        await db.commit()
        return MobileUpdateInitiateResponse(
            otp_sent=True,
            masked_mobile=masked,
            expires_in_seconds=AUTH_OTP_TTL_SECONDS,
            cooldown_seconds=AUTH_OTP_COOLDOWN_SECONDS,
            debug_otp=otp if get_settings().env != "production" else None,
        )

    async def verify_mobile_update(
        self,
        db: AsyncSession,
        principal: Principal,
        req: MobileUpdateVerifyRequest,
    ) -> PrincipalWithPrefs:
        await set_system_rls_context(db)
        user = await db.scalar(select(User).where(User.user_id == principal.user_id))
        if user is None:
            raise HTTPException(status_code=404, detail="Authenticated user record not found")

        pending = await self._otp_store.get_pending_otp("mobile_update", principal.user_id, db=db)
        if not pending or not verify_auth_otp_hash(
            "mobile_update", principal.user_id, req.otp, str(pending.get("otp_hash", ""))
        ):
            attempts = await self._otp_store.record_failed_attempt("mobile_update", principal.user_id, db=db)
            if attempts >= MAX_AUTH_OTP_ATTEMPTS:
                raise HTTPException(
                    status_code=429,
                    detail="Too many invalid mobile verification OTP attempts",
                )
            raise HTTPException(status_code=400, detail="Invalid or expired mobile verification OTP")

        target_mobile = str(pending.get("new_mobile_phone") or req.new_mobile_phone or "")
        if req.new_mobile_phone and req.new_mobile_phone != pending.get("new_mobile_phone"):
            raise HTTPException(status_code=400, detail="Mobile number does not match pending OTP")
        if not target_mobile:
            raise HTTPException(status_code=400, detail="Missing pending mobile number")

        user.mobile_phone = target_mobile
        user.updated_at = get_now()
        await self._otp_store.delete_pending_otp("mobile_update", principal.user_id, db=db)
        await log_audit_event(
            db,
            actor_id=principal.user_id,
            action="MOBILE_NUMBER_UPDATED",
            target_id=principal.user_id,
            payload={"masked_mobile": f"XXXXXX{target_mobile[-4:]}"},
        )
        await db.commit()
        return _user_to_principal_prefs(user)


class SyncOutboxService:
    async def _record_remeasure_measurement(
        self,
        db: AsyncSession,
        principal: Principal,
        req: "MeasurementRemeasurePayload",
        *,
        captured_at_utc: Any = None,
        client_event_id: Any = None,
    ) -> str:
        dto, _ = await self.record_remeasure_measurement_dto(
            db,
            principal,
            req,
            captured_at_utc=captured_at_utc,
            client_event_id=client_event_id,
        )
        return f"Measurement {dto.measurement_id} ({dto.quality_status.value}) recorded"

    async def record_remeasure_measurement_dto(
        self,
        db: AsyncSession,
        principal: Principal,
        req: "MeasurementRemeasurePayload",
        *,
        captured_at_utc: Any = None,
        client_event_id: Any = None,
    ) -> tuple[Any, str]:
        import json
        from sqlalchemy import text
        from app.cases.intake import CaseIntakeService
        from app.clinical.engine import (
            ClinicalMeasurementRequest,
            effective_local_today,
            evaluate_clinical_measurement,
        )
        from app.clinical.protocol_2023 import normalize_oedema_grade
        from app.identity.models import Beneficiary
        from app.ingestion.priors import (
            load_longitudinal_priors,
            sync_tier2_ml_mode_from_db,
        )
        from app.ml_ranker.features import extract_features_from_history
        from app.ml_ranker.scorer import enrich_evaluated_dto_with_ml, get_tier2_mode
        from app.quality.validators import compute_age_months
        from app.shared.enums import MeasurementSource, QualityStatus

        pid = req.pseudonym_id.strip()
        ben = await db.scalar(
            select(Beneficiary).where(
                Beneficiary.pseudonym_id == pid,
                Beneficiary.deleted_at.is_(None),
            )
        )
        if ben is None:
            raise ValueError(f"Beneficiary {pid} not found or outside RLS scope")

        now_utc = get_now()
        m_date = (
            req.measurement_date
            or (captured_at_utc.date() if captured_at_utc else effective_local_today(now_utc))
        )
        measurement_id = f"MEAS-SYNC-{uuid4().hex[:8].upper()}"
        oedema_norm = normalize_oedema_grade(req.oedema_grade)

        await sync_tier2_ml_mode_from_db(db)
        priors = await load_longitudinal_priors(
            db,
            pseudonym_id=ben.pseudonym_id,
            awc_id=ben.awc_id,
            before_date=m_date,
        )

        dto = evaluate_clinical_measurement(
            ClinicalMeasurementRequest(
                pseudonym_id=ben.pseudonym_id,
                awc_id=ben.awc_id,
                village_lgd_code=ben.village_lgd_code,
                measurement_id=measurement_id,
                sex=ben.sex,
                dob=ben.dob,
                measurement_date=m_date,
                weight_kg=float(req.weight_kg),
                height_cm=float(req.height_cm) if req.height_cm is not None else None,
                posture=req.posture or "RECUMBENT",
                muac_cm=float(req.muac_cm) if req.muac_cm is not None else None,
                oedema_grade=oedema_norm,
                feeding_difficulty_flag=bool(req.feeding_difficulty_flag),
                source=MeasurementSource.REMEASURE,
                danger_signs=list(req.danger_signs or []),
                appetite_test_passed=req.appetite_test_passed,
                temperature_c=float(req.temperature_c) if req.temperature_c is not None else None,
                prior_visits=priors.prior_visits,
                post_discharge=priors.post_discharge,
            ),
            reference_today=effective_local_today(now_utc),
            ingested_at=now_utc,
        )
        if dto.quality_status == QualityStatus.VALID:
            _, age_months = compute_age_months(ben.dob, m_date)
            features = extract_features_from_history(
                pseudonym_id=ben.pseudonym_id,
                sex=ben.sex,
                age_months=age_months,
                measurement_date=m_date,
                whz=dto.whz,
                waz=dto.waz,
                haz=dto.haz,
                current_weight_kg=float(req.weight_kg),
                prior_weights_and_whz=priors.prior_weights_and_whz,
                prior_missed_followups=priors.prior_missed_followups,
                prior_nrc_discharge_flag=priors.prior_nrc_discharge_flag,
                birth_weight_kg=priors.birth_weight_kg,
                maternal_hb_g_dl=priors.maternal_hb_g_dl,
                migration_status=ben.migration_status,
                awc_quality_score=priors.awc_quality_score,
                village_lgd_code=ben.village_lgd_code,
            )
            dto = enrich_evaluated_dto_with_ml(dto, features)

        await db.execute(
            text(
                """
                INSERT INTO clinical_core.measurements (
                    measurement_id, pseudonym_id, awc_id, measurement_date,
                    ingested_at, weight_kg, height_cm, posture, muac_cm,
                    oedema_grade, feeding_difficulty_flag, temperature_c,
                    recorded_by_user_id, recorded_by_role,
                    whz, waz, haz, baz, quality_status, source, client_event_id
                ) VALUES (
                    :measurement_id, :pseudonym_id, :awc_id, :measurement_date,
                    :ingested_at, :weight_kg, :height_cm, :posture, :muac_cm,
                    :oedema_grade, :feeding_difficulty_flag, :temperature_c,
                    :recorded_by_user_id, :recorded_by_role,
                    :whz, :waz, :haz, :baz, :quality_status, :source, :client_event_id
                )
                """
            ),
            {
                "measurement_id": measurement_id,
                "pseudonym_id": ben.pseudonym_id,
                "awc_id": ben.awc_id,
                "measurement_date": m_date,
                "ingested_at": now_utc,
                "weight_kg": float(req.weight_kg),
                "height_cm": float(req.height_cm) if req.height_cm is not None else None,
                "posture": req.posture or "RECUMBENT",
                "muac_cm": float(req.muac_cm) if req.muac_cm is not None else None,
                "oedema_grade": oedema_norm,
                "feeding_difficulty_flag": bool(req.feeding_difficulty_flag),
                "temperature_c": float(req.temperature_c) if req.temperature_c is not None else None,
                "recorded_by_user_id": principal.user_id,
                "recorded_by_role": principal.role.value,
                "whz": dto.whz,
                "waz": dto.waz,
                "haz": dto.haz,
                "baz": dto.baz,
                "quality_status": dto.quality_status.value,
                "source": MeasurementSource.REMEASURE.value,
                "client_event_id": client_event_id,
            },
        )
        if dto.quality_status != QualityStatus.VALID:
            await db.execute(
                text(
                    """
                    INSERT INTO clinical_core.quality_flags (
                        flag_id, measurement_id, validation_error_codes_json,
                        biv_root_cause, created_at
                    ) VALUES (
                        :flag_id, :measurement_id, CAST(:codes AS jsonb),
                        :biv_root_cause, :created_at
                    )
                    """
                ),
                {
                    "flag_id": f"QF-{measurement_id}",
                    "measurement_id": measurement_id,
                    "codes": json.dumps(dto.validation_error_codes),
                    "biv_root_cause": dto.biv_root_cause.value if dto.biv_root_cause else None,
                    "created_at": now_utc,
                },
            )
        else:
            await db.execute(
                text(
                    """
                    INSERT INTO clinical_core.clinical_evaluations (
                        eval_id, measurement_id, pseudonym_id, tier1_flags_json,
                        care_level, danger_signs_json, appetite_test_passed,
                        requires_express_lane, evaluated_at
                    ) VALUES (
                        :eval_id, :measurement_id, :pseudonym_id, CAST(:flags AS jsonb),
                        :care_level, CAST(:danger_signs AS jsonb), :appetite_test_passed,
                        :requires_express_lane, :evaluated_at
                    )
                    """
                ),
                {
                    "eval_id": f"EVAL-{measurement_id}",
                    "measurement_id": measurement_id,
                    "pseudonym_id": ben.pseudonym_id,
                    "flags": json.dumps([f.value for f in dto.tier1_flags]),
                    "care_level": dto.care_level.value,
                    "danger_signs": json.dumps(dto.danger_signs),
                    "appetite_test_passed": dto.appetite_test_passed,
                    "requires_express_lane": dto.requires_express_lane,
                    "evaluated_at": now_utc,
                },
            )
            if dto.ml_priority_score is not None:
                await db.execute(
                    text(
                        """
                        INSERT INTO clinical_core.ml_risk_scores (
                            score_id, pseudonym_id, priority_rank_score,
                            referral_dropout_prob, shap_reasons_json,
                            model_version, mode, scored_at
                        ) VALUES (
                            :score_id, :pseudonym_id, :priority_rank_score,
                            :referral_dropout_prob, CAST(:shap_reasons AS jsonb),
                            'lgbm-gadchiroli-v1', :ml_mode, :scored_at
                        )
                        """
                    ),
                    {
                        "score_id": f"ML-{measurement_id}",
                        "pseudonym_id": ben.pseudonym_id,
                        "priority_rank_score": dto.ml_priority_score,
                        "referral_dropout_prob": dto.referral_dropout_prob or 0.0,
                        "shap_reasons": json.dumps(dto.shap_reasons),
                        "ml_mode": get_tier2_mode(),
                        "scored_at": now_utc,
                    },
                )

        await CaseIntakeService().process_evaluation(db, dto, auto_commit=False)
        await log_audit_event(
            db,
            actor_id=principal.user_id,
            action="SYNC_MEASUREMENT_REMEASURE",
            target_id=pid,
            payload={
                "measurement_id": measurement_id,
                "quality_status": dto.quality_status.value,
            },
        )
        return dto, measurement_id

    async def _dispatch_event(
        self, db: AsyncSession, principal: Principal, item: OutboxEventItem
    ) -> str:
        if item.event_type == "CONSENT_OFFLINE_WITNESS":
            from app.consent.schemas import OfflineWitnessConsentRequest
            from app.consent.service import ConsentService

            payload = dict(item.payload)
            payload.setdefault("captured_at_device_utc", item.captured_at_device_utc)
            req = OfflineWitnessConsentRequest.model_validate(payload)
            grant = await ConsentService().record_offline_witness(
                db, principal, req, auto_commit=False
            )
            return f"Consent {grant.consent_id} recorded"

        if item.event_type == "HANDOVER_OFFLINE_CONFIRM":
            proof_keys = {
                "handover_id",
                "child_qr_present",
                "child_qr_payload",
                "signature_hash",
                "signature_payload_b64",
                "audio_played_flag",
            }
            if any(k in item.payload for k in proof_keys):
                from app.handovers.schemas import HandoverOfflineConfirmRequest
                from app.handovers.service import HandoverService

                payload = dict(item.payload)
                payload.setdefault("captured_at_device_utc", item.captured_at_device_utc)
                req = HandoverOfflineConfirmRequest.model_validate(payload)
                event = await HandoverService().record_offline_confirm(
                    db, principal, req, auto_commit=False
                )
                return f"Handover {event.handover_id} verified offline"

            if not item.payload.get("pseudonym_id") or not (
                item.payload.get("handover_id") or item.payload.get("batch_id")
            ):
                raise ValueError("HANDOVER_OFFLINE_CONFIRM requires pseudonym_id and batch_id/handover_id")
            await log_audit_event(
                db,
                actor_id=principal.user_id,
                action="SYNC_HANDOVER_OFFLINE_CONFIRM",
                target_id=str(item.payload.get("handover_id") or item.payload.get("batch_id")),
                payload=item.payload,
            )
            return "Handover confirmation staged"

        if item.event_type == "MEASUREMENT_REMEASURE":
            from app.auth.schemas import MeasurementRemeasurePayload

            pid = str(item.payload.get("pseudonym_id") or "").strip()
            if not pid or item.payload.get("weight_kg") is None:
                raise ValueError("MEASUREMENT_REMEASURE requires pseudonym_id and weight_kg")
            req_meas = MeasurementRemeasurePayload.model_validate(item.payload)
            return await self._record_remeasure_measurement(
                db,
                principal,
                req_meas,
                captured_at_utc=item.captured_at_device_utc,
                client_event_id=item.client_event_id,
            )

        if item.event_type == "CASE_CLOSURE_PROOF":
            from app.cases.schemas import CaseCloseRequest
            from app.cases.service import CaseService

            case_id = str(item.payload.get("case_id") or "")
            if not case_id:
                raise ValueError("CASE_CLOSURE_PROOF requires case_id")
            close_payload = dict(item.payload)
            close_payload.pop("case_id", None)
            close_payload.setdefault("transition_key", f"sync-{item.client_event_id}")
            req = CaseCloseRequest.model_validate(close_payload)
            await CaseService().close_case(
                db, principal, case_id, req, auto_commit=False
            )
            return f"Case {case_id} closed with proof"

        if item.event_type == "ASHA_VISIT":
            from uuid import uuid4 as _uuid4
            from app.asha.models import AshaVisit
            from app.asha.router import (
                AshaVisitCompleteRequest,
                _derive_visit_flags,
                _ensure_urgent_phc_case,
            )
            from app.identity.models import Beneficiary

            visit_id = item.payload.get("asha_visit_id")
            req = AshaVisitCompleteRequest(
                vitals=dict(item.payload.get("vitals") or {}),
                breastfeeding_ok=item.payload.get("breastfeeding_ok"),
                cord_care_ok=item.payload.get("cord_care_ok"),
                danger_signs=list(item.payload.get("danger_signs") or []),
                pnc_danger_signs=list(item.payload.get("pnc_danger_signs") or []),
                ifa_adherence=item.payload.get("ifa_adherence"),
                urgent_phc_referred=bool(item.payload.get("urgent_phc_referred", False)),
                notes=item.payload.get("notes"),
            )
            flags = _derive_visit_flags(req)
            now_utc = item.captured_at_device_utc
            visit = None
            if visit_id:
                visit = await db.scalar(
                    select(AshaVisit).where(AshaVisit.asha_visit_id == str(visit_id))
                )
            if visit is None:
                pid = item.payload.get("pseudonym_id")
                awc_id = str(item.payload.get("awc_id") or "AWC-GDC-001")
                village = str(item.payload.get("village_lgd_code") or principal.village_lgd_code or "538401")
                if pid:
                    ben = await db.scalar(
                        select(Beneficiary).where(Beneficiary.pseudonym_id == str(pid))
                    )
                    if ben is not None:
                        awc_id = ben.awc_id
                        village = ben.village_lgd_code
                visit = AshaVisit(
                    asha_visit_id=str(visit_id or f"ASHAV-{_uuid4().hex[:12].upper()}"),
                    pseudonym_id=str(pid) if pid else None,
                    case_id=item.payload.get("case_id"),
                    awc_id=awc_id,
                    village_lgd_code=village,
                    visit_type=str(item.payload.get("visit_type") or "HBNC"),
                    day_offset=item.payload.get("day_offset"),
                    due_date=now_utc.date(),
                    status="REFERRED_PHC" if req.urgent_phc_referred else "COMPLETED",
                    created_at=now_utc,
                )
                db.add(visit)
            visit.vitals_json = req.vitals
            visit.breastfeeding_ok = req.breastfeeding_ok
            visit.cord_care_ok = req.cord_care_ok
            visit.danger_signs_json = req.danger_signs
            visit.pnc_danger_signs_json = req.pnc_danger_signs
            visit.ifa_adherence = req.ifa_adherence
            visit.clinical_flags_json = flags
            visit.urgent_phc_referred = req.urgent_phc_referred
            visit.status = "REFERRED_PHC" if req.urgent_phc_referred else "COMPLETED"
            visit.asha_user_id = principal.user_id
            visit.completed_at = now_utc
            await db.flush()
            if req.urgent_phc_referred:
                await _ensure_urgent_phc_case(
                    db,
                    visit=visit,
                    actor_id=principal.user_id,
                    notes=req.notes,
                    now_utc=now_utc,
                )
            await log_audit_event(
                db,
                actor_id=principal.user_id,
                action="SYNC_ASHA_VISIT",
                target_id=visit.asha_visit_id,
                payload={"status": visit.status, "case_id": visit.case_id},
            )
            return f"ASHA visit {visit.asha_visit_id} synced"

        if item.event_type == "ASHA_COSIGN":
            from app.handovers.schemas import HandoverAshaCosignRequest
            from app.handovers.service import HandoverService

            hid = str(item.payload.get("handover_id") or "").strip()
            if not hid:
                raise ValueError("ASHA_COSIGN requires handover_id")
            dev_id = (
                item.payload.get("asha_device_id")
                or item.payload.get("device_id")
                or None
            )
            req = HandoverAshaCosignRequest(
                handover_id=hid,
                asha_device_id=dev_id,
                notes=item.payload.get("notes"),
            )
            event = await HandoverService().asha_cosign(
                db, principal, req, device_id=dev_id, auto_commit=False
            )
            return f"Handover {event.handover_id} co-signed offline"

        raise ValueError(f"Unsupported event_type {item.event_type}")

    async def process_batch(
        self, db: AsyncSession, principal: Principal, events: list[OutboxEventItem]
    ) -> OutboxBatchResponse:
        results: list[OutboxEventResult] = []
        for item in events:
            existing = await db.scalar(
                select(SyncProcessedEvent).where(
                    SyncProcessedEvent.client_event_id == item.client_event_id
                )
            )
            if existing is not None and not (
                existing.status == "CONFLICT" and existing.retryable
            ):
                results.append(
                    OutboxEventResult(
                        client_event_id=item.client_event_id,
                        status="DUPLICATE_SKIPPED",
                        detail=f"Previously processed with status {existing.status}",
                        retryable=False,
                        attempt_count=int(existing.attempt_count or 1),
                        error_code=existing.last_error_code,
                    )
                )
                continue

            next_attempt = int(existing.attempt_count or 1) + 1 if existing is not None else 1
            try:
                async with db.begin_nested():
                    await apply_rls_context(db, principal)
                    detail = await self._dispatch_event(db, principal, item)
                    if existing is None:
                        db.add(
                            SyncProcessedEvent(
                                client_event_id=item.client_event_id,
                                user_id=principal.user_id,
                                event_type=item.event_type,
                                captured_at_device_utc=item.captured_at_device_utc,
                                processed_at=get_now(),
                                status="APPLIED",
                                attempt_count=next_attempt,
                                last_error_code=None,
                                retryable=False,
                            )
                        )
                    else:
                        existing.processed_at = get_now()
                        existing.status = "APPLIED"
                        existing.attempt_count = next_attempt
                        existing.last_error_code = None
                        existing.retryable = False
                results.append(
                    OutboxEventResult(
                        client_event_id=item.client_event_id,
                        status="APPLIED",
                        detail=detail,
                        retryable=False,
                        attempt_count=next_attempt,
                        error_code=None,
                    )
                )
            except (ValidationError, HTTPException, ValueError) as exc:
                detail = exc.detail if isinstance(exc, HTTPException) else str(exc)
                error_code = (
                    (exc.headers or {}).get("X-Error-Code")
                    if isinstance(exc, HTTPException)
                    else None
                ) or (
                    f"HTTP_{exc.status_code}"
                    if isinstance(exc, HTTPException)
                    else "OUTBOX_CONFLICT"
                )
                is_retryable = next_attempt < 10
                async with db.begin_nested():
                    if existing is None:
                        db.add(
                            SyncProcessedEvent(
                                client_event_id=item.client_event_id,
                                user_id=principal.user_id,
                                event_type=item.event_type,
                                captured_at_device_utc=item.captured_at_device_utc,
                                processed_at=get_now(),
                                status="CONFLICT",
                                attempt_count=next_attempt,
                                last_error_code=error_code,
                                retryable=is_retryable,
                            )
                        )
                    else:
                        existing.processed_at = get_now()
                        existing.status = "CONFLICT"
                        existing.attempt_count = next_attempt
                        existing.last_error_code = error_code
                        existing.retryable = is_retryable
                results.append(
                    OutboxEventResult(
                        client_event_id=item.client_event_id,
                        status="CONFLICT",
                        detail=str(detail),
                        retryable=is_retryable,
                        attempt_count=next_attempt,
                        error_code=error_code,
                    )
                )

        await db.commit()
        return OutboxBatchResponse(results=results)
