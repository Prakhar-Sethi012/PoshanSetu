from datetime import datetime, timedelta
import hashlib
import secrets
from typing import Any
from uuid import uuid4
from fastapi import HTTPException
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.otp_store import (
    consume_db_otp_challenge,
    is_staging_master_otp_match,
    load_db_otp_challenge,
    persist_db_otp_challenge,
    send_otp_sms,
)
from app.cdpo.models import AwcDirectory
from app.consent.otp_store import (
    MAX_OTP_ATTEMPTS,
    OTP_TTL_SECONDS,
    OtpStore,
    hash_consent_otp,
    verify_consent_otp_hash,
)
from app.consent.schemas import (
    ConsentGrantResponse,
    ConsentHistoryResponse,
    ConsentRevokeRequest,
    InitiateOtpRequest,
    InitiateOtpResponse,
    OfflineWitnessConsentRequest,
    VerifyOtpRequest,
)
from app.core.config import get_settings
from app.identity.crypto import decrypt_pii
from app.identity.models import Beneficiary, ConsentGrant, GuardianContact
from app.notifications.dispatcher import LiveNotificationDispatcher
from app.shared.audit_stub import log_audit_event
from app.beneficiary.models import HouseholdMember
from app.shared.auth_stub import Principal, apply_rls_context, set_system_rls_context
from app.shared.enums import Role
from app.shared.clock import get_now
from app.shared.enums import UrgencyTier
from app.shared.notification_dto import NotificationRequestDTO, SafeTemplateVars
from app.shared.notify_stub import NotificationDispatcherProtocol

_RETENTION_DAYS = 365 * 3


def active_consent_filters(now: datetime | None = None) -> tuple[Any, ...]:
    """SQLAlchemy filters enforcing active, non-revoked, non-erased, non-expired DPDP grants."""
    current = now or get_now()
    return (
        ConsentGrant.status == "ACTIVE",
        ConsentGrant.revoked_at.is_(None),
        ConsentGrant.dpdp_erased_at.is_(None),
        ConsentGrant.retention_expires_at > current,
    )


def _to_grant_response(grant: ConsentGrant, *, now: datetime | None = None) -> ConsentGrantResponse:
    current = now or get_now()
    effective_status = grant.status
    if (
        effective_status == "ACTIVE"
        and grant.dpdp_erased_at is None
        and grant.revoked_at is None
        and grant.retention_expires_at <= current
    ):
        effective_status = "EXPIRED"
    return ConsentGrantResponse(
        consent_id=grant.consent_id,
        pseudonym_id=grant.pseudonym_id,
        phc_referral_sharing=grant.phc_referral_sharing,
        abdm_record_sync=grant.abdm_record_sync,
        sms_notifications=grant.sms_notifications,
        channel=grant.channel,
        notice_version=grant.notice_version,
        locale=grant.locale,
        status=effective_status,
        granted_at=grant.granted_at,
        retention_expires_at=grant.retention_expires_at,
        revoked_at=grant.revoked_at,
        witness_name=grant.witness_name,
        aww_user_id=grant.aww_user_id,
    )


async def _assert_beneficiary_household_access(
    db: AsyncSession,
    principal: Principal,
    pseudonym_id: str,
) -> None:
    """For BENEFICIARY callers, verify household linkage and elevate RLS for verified member."""
    if principal.role != Role.BENEFICIARY:
        await apply_rls_context(db, principal)
        return
    await apply_rls_context(db, principal)
    link = await db.scalar(
        select(HouseholdMember).where(
            HouseholdMember.account_id == principal.user_id,
            HouseholdMember.pseudonym_id == pseudonym_id,
        )
    )
    if link is None:
        raise HTTPException(
            status_code=403,
            detail="Beneficiary is not linked to your household",
            headers={"X-Error-Code": "FORBIDDEN_HOUSEHOLD_MEMBER"},
        )
    await set_system_rls_context(db)


class ConsentService:
    def __init__(self, notifier: NotificationDispatcherProtocol | None = None) -> None:
        self._otp_store = OtpStore()
        self._notifier = notifier or LiveNotificationDispatcher()

    async def initiate_otp(
        self,
        db: AsyncSession,
        principal: Principal,
        req: InitiateOtpRequest,
    ) -> InitiateOtpResponse:
        await _assert_beneficiary_household_access(db, principal, req.pseudonym_id)
        beneficiary = await db.scalar(
            select(Beneficiary).where(Beneficiary.pseudonym_id == req.pseudonym_id)
        )
        if beneficiary is None:
            raise HTTPException(status_code=404, detail="Beneficiary not found")

        phone = req.guardian_phone
        if not phone:
            contact = await db.scalar(
                select(GuardianContact).where(
                    GuardianContact.pseudonym_id == req.pseudonym_id
                )
            )
            if contact is not None:
                phone = decrypt_pii(contact.phone_enc)

        phone_token = (
            hashlib.sha256(phone.strip().encode("utf-8")).hexdigest() if phone else None
        )
        otp = f"{secrets.randbelow(1_000_000):06d}"
        otp_hash = hash_consent_otp(req.pseudonym_id, otp)

        awc_row = await db.scalar(
            select(AwcDirectory).where(AwcDirectory.awc_id == beneficiary.awc_id)
        )
        requested_by_awc = (
            f"{awc_row.awc_name} ({beneficiary.awc_id})"
            if awc_row is not None and awc_row.awc_name
            else beneficiary.awc_id
        )
        await self._otp_store.set_pending_otp(
            req.pseudonym_id,
            {
                "otp_hash": otp_hash,
                "phc_referral_sharing": req.phc_referral_sharing,
                "abdm_record_sync": req.abdm_record_sync,
                "sms_notifications": req.sms_notifications,
                "locale": req.locale,
                "notice_version": req.notice_version,
                "verified_phone_token": phone_token,
            },
            ttl_seconds=OTP_TTL_SECONDS,
            db=db,
            beneficiary_id=req.pseudonym_id,
            target_phone=phone,
            code=otp,
            requested_by_awc=requested_by_awc,
        )
        await send_otp_sms(phone, otp, "DPDP_CONSENT")

        notif_id = await self._notifier.dispatch(
            db,
            NotificationRequestDTO(
                beneficiary_pseudonym_id=req.pseudonym_id,
                channel_preference="SMS",
                template_key="dpdp_consent_otp",
                locale=req.locale,
                urgency=UrgencyTier.OTP,
                template_vars=SafeTemplateVars(
                    pseudonym_id=req.pseudonym_id,
                    otp_code=otp,
                ),
            ),
        )
        await log_audit_event(
            db,
            actor_id=principal.user_id,
            action="CONSENT_OTP_INITIATED",
            target_id=req.pseudonym_id,
            payload={"notice_version": req.notice_version, "locale": req.locale},
        )
        await db.commit()

        settings = get_settings()
        show_debug = settings.env == "demo" and settings.mock_sms
        return InitiateOtpResponse(
            pseudonym_id=req.pseudonym_id,
            expires_in_seconds=OTP_TTL_SECONDS,
            notif_id=notif_id,
            debug_otp=otp if show_debug else None,
        )

    async def verify_otp(
        self,
        db: AsyncSession,
        principal: Principal,
        req: VerifyOtpRequest,
    ) -> ConsentGrantResponse:
        await _assert_beneficiary_household_access(db, principal, req.pseudonym_id)
        beneficiary = await db.scalar(
            select(Beneficiary).where(Beneficiary.pseudonym_id == req.pseudonym_id)
        )
        if beneficiary is None:
            raise HTTPException(status_code=404, detail="Beneficiary not found")

        pending = await self._otp_store.get_pending_otp(req.pseudonym_id, db=db)
        if pending is None:
            raise HTTPException(status_code=400, detail="OTP expired or not initiated")

        if not verify_consent_otp_hash(req.pseudonym_id, req.otp, str(pending["otp_hash"])):
            attempts = await self._otp_store.record_failed_attempt(req.pseudonym_id, db=db)
            if attempts >= MAX_OTP_ATTEMPTS:
                raise HTTPException(
                    status_code=429,
                    detail="Too many failed OTP attempts; OTP invalidated",
                    headers={"Retry-After": str(OTP_TTL_SECONDS)},
                )
            raise HTTPException(status_code=400, detail="Invalid OTP")

        await self._otp_store.delete_pending_otp(req.pseudonym_id, db=db)

        now = get_now()
        await db.execute(
            update(ConsentGrant)
            .where(
                ConsentGrant.pseudonym_id == req.pseudonym_id,
                ConsentGrant.status == "ACTIVE",
            )
            .values(status="EXPIRED")
        )

        grant = ConsentGrant(
            consent_id=f"cns-{uuid4().hex}",
            pseudonym_id=req.pseudonym_id,
            phc_referral_sharing=bool(pending["phc_referral_sharing"]),
            abdm_record_sync=bool(pending["abdm_record_sync"]),
            sms_notifications=bool(pending["sms_notifications"]),
            channel="MOTHER_OTP",
            otp_hash=None,
            verified_phone_token=pending.get("verified_phone_token"),
            notice_version=str(pending["notice_version"]),
            locale=str(pending["locale"]),
            status="ACTIVE",
            granted_at=now,
            retention_expires_at=now + timedelta(days=_RETENTION_DAYS),
        )
        db.add(grant)

        await log_audit_event(
            db,
            actor_id=principal.user_id,
            action="CONSENT_GRANTED",
            target_id=grant.consent_id,
            payload={
                "pseudonym_id": req.pseudonym_id,
                "channel": "MOTHER_OTP",
                "phc_referral_sharing": grant.phc_referral_sharing,
                "abdm_record_sync": grant.abdm_record_sync,
                "sms_notifications": grant.sms_notifications,
            },
        )
        await db.commit()
        return _to_grant_response(grant)

    async def record_offline_witness(
        self,
        db: AsyncSession,
        principal: Principal,
        req: OfflineWitnessConsentRequest,
        *,
        auto_commit: bool = True,
    ) -> ConsentGrantResponse:
        await apply_rls_context(db, principal)
        beneficiary = await db.scalar(
            select(Beneficiary).where(Beneficiary.pseudonym_id == req.pseudonym_id)
        )
        if beneficiary is None:
            raise HTTPException(status_code=404, detail="Beneficiary not found")

        if req.signature_payload_b64:
            sig_hash = hashlib.sha256(
                req.signature_payload_b64.encode("utf-8")
            ).hexdigest()
        else:
            raw_sig = req.signature_hash or ""
            sig_hash = (
                raw_sig
                if len(raw_sig) == 64
                else hashlib.sha256(raw_sig.encode("utf-8")).hexdigest()
            )

        now = get_now()
        await db.execute(
            update(ConsentGrant)
            .where(
                ConsentGrant.pseudonym_id == req.pseudonym_id,
                ConsentGrant.status == "ACTIVE",
            )
            .values(status="EXPIRED")
        )

        grant = ConsentGrant(
            consent_id=f"cns-{uuid4().hex}",
            pseudonym_id=req.pseudonym_id,
            phc_referral_sharing=req.phc_referral_sharing,
            abdm_record_sync=req.abdm_record_sync,
            sms_notifications=req.sms_notifications,
            channel="AWW_WITNESSED_OFFLINE",
            signature_hash=sig_hash,
            witness_name=req.witness_name,
            aww_user_id=principal.user_id,
            notice_version=req.notice_version,
            locale=req.locale,
            status="ACTIVE",
            granted_at=now,
            retention_expires_at=now + timedelta(days=_RETENTION_DAYS),
        )
        db.add(grant)

        await log_audit_event(
            db,
            actor_id=principal.user_id,
            action="CONSENT_GRANTED",
            target_id=grant.consent_id,
            payload={
                "pseudonym_id": req.pseudonym_id,
                "channel": "AWW_WITNESSED_OFFLINE",
                "phc_referral_sharing": grant.phc_referral_sharing,
                "abdm_record_sync": grant.abdm_record_sync,
                "sms_notifications": grant.sms_notifications,
            },
        )
        if auto_commit:
            await db.commit()
        else:
            await db.flush()
        return _to_grant_response(grant)

    async def initiate_revoke_otp(
        self,
        db: AsyncSession,
        principal: Principal,
        consent_id: str,
    ) -> InitiateOtpResponse:
        if principal.role == Role.BENEFICIARY:
            await set_system_rls_context(db)
        else:
            await apply_rls_context(db, principal)
        grant = await db.scalar(
            select(ConsentGrant).where(ConsentGrant.consent_id == consent_id)
        )
        if grant is None:
            raise HTTPException(status_code=404, detail="Consent grant not found")
        if principal.role == Role.BENEFICIARY:
            await _assert_beneficiary_household_access(db, principal, grant.pseudonym_id)

        await set_system_rls_context(db)
        beneficiary = await db.scalar(
            select(Beneficiary).where(Beneficiary.pseudonym_id == grant.pseudonym_id)
        )
        contact = await db.scalar(
            select(GuardianContact).where(GuardianContact.pseudonym_id == grant.pseudonym_id)
        )
        phone = decrypt_pii(contact.phone_enc) if contact is not None else None
        otp = f"{secrets.randbelow(900000) + 100000:06d}"
        otp_hash = hash_consent_otp(grant.pseudonym_id, otp)
        awc_id = beneficiary.awc_id if beneficiary else ""
        awc_row = (
            await db.scalar(select(AwcDirectory).where(AwcDirectory.awc_id == awc_id))
            if awc_id
            else None
        )
        requested_by_awc = (
            f"{awc_row.awc_name} ({awc_id})" if awc_row and awc_row.awc_name else (awc_id or "Anganwadi Centre")
        )
        await persist_db_otp_challenge(
            purpose="DPDP_REVOKE",
            ref_id=consent_id,
            otp_hash=otp_hash,
            ttl_seconds=OTP_TTL_SECONDS,
            payload={"otp_hash": otp_hash, "pseudonym_id": grant.pseudonym_id},
            beneficiary_id=grant.pseudonym_id,
            target_phone=phone,
            code=otp,
            requested_by_awc=requested_by_awc,
            db=db,
        )
        await send_otp_sms(phone, otp, "DPDP_REVOKE")
        await log_audit_event(
            db,
            actor_id=principal.user_id,
            action="CONSENT_REVOKE_OTP_SENT",
            target_id=consent_id,
            payload={"pseudonym_id": grant.pseudonym_id},
        )
        await db.commit()
        settings = get_settings()
        show_debug = settings.env in {"development", "demo", "test"} or settings.auth_stub_mode
        return InitiateOtpResponse(
            pseudonym_id=grant.pseudonym_id,
            expires_in_seconds=OTP_TTL_SECONDS,
            notif_id=f"REV-{consent_id}",
            debug_otp=otp if show_debug else None,
        )

    async def revoke_consent(
        self,
        db: AsyncSession,
        principal: Principal,
        consent_id: str,
        req: ConsentRevokeRequest | None = None,
    ) -> ConsentGrantResponse:
        if principal.role == Role.BENEFICIARY:
            await set_system_rls_context(db)
        else:
            await apply_rls_context(db, principal)
        grant = await db.scalar(
            select(ConsentGrant).where(ConsentGrant.consent_id == consent_id)
        )
        if grant is None:
            raise HTTPException(status_code=404, detail="Consent grant not found")
        if principal.role == Role.BENEFICIARY:
            await _assert_beneficiary_household_access(db, principal, grant.pseudonym_id)

        if req is not None:
            if principal.role != Role.BENEFICIARY and req.guardian_present is False:
                raise HTTPException(
                    status_code=422,
                    detail="Guardian must be physically present at centre or withdraw from Family portal",
                )
            if req.verification_mode == "OTP" or req.otp is not None:
                if not req.otp:
                    raise HTTPException(status_code=422, detail="Guardian OTP is required")
                master_ok = is_staging_master_otp_match(req.otp)
                pending = await load_db_otp_challenge(purpose="DPDP_REVOKE", ref_id=consent_id, db=db)
                if not master_ok and (
                    pending is None
                    or not verify_consent_otp_hash(
                        grant.pseudonym_id, req.otp, str(pending.get("otp_hash", ""))
                    )
                ):
                    raise HTTPException(status_code=400, detail="Invalid or expired consent withdrawal OTP")
                await consume_db_otp_challenge(purpose="DPDP_REVOKE", ref_id=consent_id, db=db)
            elif req.verification_mode == "OFFLINE_WITNESS":
                if req.guardian_present is not True:
                    raise HTTPException(
                        status_code=422,
                        detail="guardian_present=true is required for witnessed withdrawal",
                    )
                if not (req.signature_payload_b64 or req.signature_hash):
                    raise HTTPException(
                        status_code=422,
                        detail="Witness signature evidence is required for offline consent withdrawal",
                    )

        now = get_now()
        grant.status = "REVOKED"
        grant.revoked_at = now
        await log_audit_event(
            db,
            actor_id=principal.user_id,
            action="CONSENT_REVOKED",
            target_id=grant.consent_id,
            payload={
                "pseudonym_id": grant.pseudonym_id,
                "verification_mode": req.verification_mode if req else None,
                "guardian_present": req.guardian_present if req else None,
                "reason": req.reason if req else None,
            },
        )
        await db.commit()
        return _to_grant_response(grant)

    async def renew_consent(
        self,
        db: AsyncSession,
        principal: Principal,
        consent_id: str,
    ) -> ConsentGrantResponse:
        if principal.role == Role.BENEFICIARY:
            await set_system_rls_context(db)
        else:
            await apply_rls_context(db, principal)
        grant = await db.scalar(
            select(ConsentGrant).where(ConsentGrant.consent_id == consent_id)
        )
        if grant is None:
            raise HTTPException(status_code=404, detail="Consent grant not found")
        if principal.role == Role.BENEFICIARY:
            await _assert_beneficiary_household_access(db, principal, grant.pseudonym_id)
        if grant.dpdp_erased_at is not None or grant.status == "REVOKED" or grant.revoked_at is not None:
            raise HTTPException(
                status_code=409,
                detail="Cannot renew a revoked or DPDP-erased consent grant",
            )

        now = get_now()
        grant.status = "ACTIVE"
        grant.retention_expires_at = now + timedelta(days=_RETENTION_DAYS)
        await log_audit_event(
            db,
            actor_id=principal.user_id,
            action="CONSENT_RENEWED",
            target_id=grant.consent_id,
            payload={
                "pseudonym_id": grant.pseudonym_id,
                "retention_expires_at": grant.retention_expires_at.isoformat(),
            },
        )
        await db.commit()
        return _to_grant_response(grant, now=now)

    async def get_consent_history(
        self,
        db: AsyncSession,
        principal: Principal,
        pseudonym_id: str,
    ) -> ConsentHistoryResponse:
        await _assert_beneficiary_household_access(db, principal, pseudonym_id)
        beneficiary = await db.scalar(
            select(Beneficiary).where(Beneficiary.pseudonym_id == pseudonym_id)
        )
        if beneficiary is None:
            raise HTTPException(status_code=404, detail="Beneficiary not found")

        rows = (
            await db.scalars(
                select(ConsentGrant)
                .where(ConsentGrant.pseudonym_id == pseudonym_id)
                .order_by(ConsentGrant.granted_at.desc())
            )
        ).all()
        now = get_now()
        history = [_to_grant_response(row, now=now) for row in rows]
        active = next((g for g in history if g.status == "ACTIVE"), None)
        return ConsentHistoryResponse(
            pseudonym_id=pseudonym_id,
            active_consent=active,
            history=history,
        )


async def has_active_phc_consent(db: AsyncSession, pseudonym_id: str) -> bool:
    """Return True if beneficiary holds an ACTIVE, non-expired consent grant with phc_referral_sharing=True."""
    grant_id = await db.scalar(
        select(ConsentGrant.consent_id)
        .where(
            ConsentGrant.pseudonym_id == pseudonym_id,
            ConsentGrant.phc_referral_sharing.is_(True),
            *active_consent_filters(),
        )
        .limit(1)
    )
    return grant_id is not None


async def get_active_phc_consent_map(
    db: AsyncSession, pseudonym_ids: list[str]
) -> set[str]:
    """Return subset of pseudonym_ids with an ACTIVE, non-expired phc_referral_sharing consent grant."""
    if not pseudonym_ids:
        return set()
    rows = (
        await db.scalars(
            select(ConsentGrant.pseudonym_id)
            .where(
                ConsentGrant.pseudonym_id.in_(pseudonym_ids),
                ConsentGrant.phc_referral_sharing.is_(True),
                *active_consent_filters(),
            )
            .distinct()
        )
    ).all()
    return set(rows)
