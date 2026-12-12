from datetime import timedelta
import hashlib
import hmac
import re
import secrets
from typing import Any
from uuid import uuid4

from fastapi import HTTPException
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.models import OtpChallenge, User
from app.auth.otp_store import (
    AuthOtpStore,
    hash_auth_otp,
    hash_phone_identifier,
    is_staging_master_otp_match,
    send_otp_sms,
    verify_auth_otp_hash,
)
from app.auth.security import create_access_token, hash_mpin, verify_mpin
from app.aww.models import AdolescentAssessment, AwcDailyTrack
from app.beneficiary.linking import (
    build_member_qr_payload_map,
    collect_household_links,
)
from app.beneficiary.models import (
    AuthorizedNominee,
    BeneficiaryAuthAccount,
    BeneficiaryKycFrs,
    FamilyRegistrationRequest,
    GrievanceTicket,
    HouseholdMember,
)
from app.beneficiary.schemas import (
    ActiveOtpItem,
    BeneficiaryAuthResponse,
    BeneficiaryDashboardResponse,
    BeneficiaryDpdpEraseRequest,
    BeneficiaryForgotMpinInitiateRequest,
    BeneficiaryLoginRequest,
    BeneficiaryProfileResponse,
    BeneficiaryProfileUpdateRequest,
    BeneficiaryRegisterAccountRequest,
    BeneficiaryResetMpinRequest,
    FamilyRegistrationCreateRequest,
    FamilyRegistrationResponse,
    FrsEnrollRequest,
    GrievanceCreateRequest,
    GrievanceTicketResponse,
    HouseholdMemberSummary,
    KycInitiateOtpRequest,
    KycStatusResponse,
    KycVerifyOtpRequest,
    MemberDashboardCard,
    MobileChangeVerifyRequest,
    NomineeCreateRequest,
    NomineeResponse,
    OtpChallengeResponse,
)
from app.cases.models import CaseRecord, MeasurementReadOnly, PostDischargeTask
from app.cdpo.models import AwcDirectory
from app.clinical.models import MaternalAncVisit, MaternalProfile
from app.core.config import get_settings
from app.handovers.models import HandoverEvent
from app.identity.crypto import (
    decrypt_pii,
    encrypt_pii,
    hmac_aadhaar,
    hmac_abha,
)
from app.identity.models import (
    Beneficiary,
    BeneficiaryPii,
    BirthRecord,
    GuardianContact,
)
from app.identity.schemas import DpdpErasureRequestPayload, DpdpErasureResponse
from app.identity.service import IdentityService
from app.media.models import MediaObject
from app.shared.audit_stub import log_audit_event
from app.shared.auth_stub import Principal, apply_rls_context, set_system_rls_context
from app.shared.clock import get_now
from app.shared.enums import Role

_MAX_HOUSEHOLD_MEMBERS = 5


def _normalize_phone(raw: str) -> str:
    digits = re.sub(r"\D", "", raw)
    if len(digits) > 10 and digits.startswith("91"):
        digits = digits[-10:]
    if len(digits) != 10:
        raise HTTPException(status_code=422, detail="Phone number must be 10 digits")
    return digits


def _hmac_phone(phone10: str) -> str:
    secret = get_settings().pseudonym_hmac_secret.encode("utf-8")
    return hmac.new(secret, f"phone:{phone10}".encode("utf-8"), hashlib.sha256).hexdigest()


def _safe_decrypt_phone(enc: bytes | str | None, last4: str) -> str | None:
    if not enc:
        return None
    try:
        raw = decrypt_pii(enc)
        digits = re.sub(r"\D", "", raw)
        return digits[-10:] if len(digits) >= 10 else raw
    except Exception:
        return f"XXXXXX{last4}" if last4 else None


def _should_show_debug_otp() -> bool:
    s = get_settings()
    return s.env in {"development", "demo", "test"} or s.auth_stub_mode


def _to_ticket_response(row: GrievanceTicket) -> GrievanceTicketResponse:
    return GrievanceTicketResponse(
        ticket_id=row.ticket_id,
        account_id=row.account_id,
        pseudonym_id=row.pseudonym_id,
        awc_id=row.awc_id,
        sector_id=row.sector_id,
        category=row.category,
        description=row.description,
        photo_media_id=row.photo_media_id,
        sms_updates=row.sms_updates,
        status=row.status,
        assigned_to_user_id=row.assigned_to_user_id,
        resolution_notes=row.resolution_notes,
        timeline_json=list(row.timeline_json or []),
        created_at=row.created_at,
        resolved_at=row.resolved_at,
    )


def _to_reg_response(row: FamilyRegistrationRequest) -> FamilyRegistrationResponse:
    return FamilyRegistrationResponse(
        request_id=row.request_id,
        account_id=row.account_id,
        awc_id=row.awc_id,
        category=row.category,
        phone_last4=row.phone_last4,
        status=row.status,
        review_notes=row.review_notes,
        created_pseudonym_id=row.created_pseudonym_id,
        created_at=row.created_at,
        reviewed_at=row.reviewed_at,
    )


def _to_nominee_response(row: AuthorizedNominee) -> NomineeResponse:
    return NomineeResponse(
        nominee_id=row.nominee_id,
        account_id=row.account_id,
        pseudonym_id=row.pseudonym_id,
        nominee_name=decrypt_pii(row.nominee_name_enc),
        nominee_phone_last4=row.nominee_phone_last4,
        relation=row.relation,
        verified_at=row.verified_at,
        is_active=row.is_active,
        created_at=row.created_at,
    )


class BeneficiaryService:
    def __init__(self) -> None:
        self._otp_store = AuthOtpStore()

    async def _resolve_awc_and_worker_meta(
        self, db: AsyncSession, awc_ids: set[str]
    ) -> tuple[dict[str, str], dict[str, tuple[str, str]]]:
        clean_ids = {aid for aid in awc_ids if aid}
        if not clean_ids:
            return {}, {}
        awc_rows = (
            await db.scalars(
                select(AwcDirectory).where(AwcDirectory.awc_id.in_(clean_ids))
            )
        ).all()
        awc_names = {r.awc_id: r.awc_name for r in awc_rows if r.awc_name}

        worker_rows = (
            await db.scalars(
                select(User).where(
                    User.awc_id.in_(clean_ids),
                    User.is_active.is_(True),
                    User.role.in_([Role.AWW.value, Role.ASHA.value]),
                )
            )
        ).all()
        workers: dict[str, tuple[str, str]] = {}
        # Prefer assigned AWW for the centre; fall back to ASHA when no AWW row exists
        for row in sorted(worker_rows, key=lambda u: (0 if u.role == Role.AWW.value else 1, u.user_id)):
            if row.awc_id and row.awc_id not in workers:
                workers[row.awc_id] = (row.full_name, row.role)
        return awc_names, workers

    async def _load_member_summaries(
        self,
        db: AsyncSession,
        account_id: str,
        *,
        account: BeneficiaryAuthAccount | None = None,
    ) -> list[HouseholdMemberSummary]:
        resolved_account = account
        if resolved_account is None:
            resolved_account = await db.scalar(
                select(BeneficiaryAuthAccount).where(
                    BeneficiaryAuthAccount.account_id == account_id
                )
            )
        if resolved_account is None:
            return []
        links, ben_map = await collect_household_links(db, resolved_account)
        if not links:
            return []
        pids = [lk.pseudonym_id for lk in links]
        piis = (
            await db.scalars(
                select(BeneficiaryPii).where(BeneficiaryPii.pseudonym_id.in_(pids))
            )
        ).all()
        pii_map = {p.pseudonym_id: p for p in piis}
        bens = list(ben_map.values())
        awc_names, workers = await self._resolve_awc_and_worker_meta(
            db, {b.awc_id for b in bens if b.awc_id}
        )
        qr_map = await build_member_qr_payload_map(db, ben_map)

        out: list[HouseholdMemberSummary] = []
        for lk in links:
            b = ben_map.get(lk.pseudonym_id)
            p = pii_map.get(lk.pseudonym_id)
            awc_id = b.awc_id if b else None
            worker = workers.get(awc_id) if awc_id else None
            out.append(
                HouseholdMemberSummary(
                    link_id=lk.link_id,
                    pseudonym_id=lk.pseudonym_id,
                    relation=lk.relation,
                    category=b.beneficiary_type if b else lk.category,
                    full_name=decrypt_pii(p.child_name_enc) if p else None,
                    awc_id=awc_id,
                    awc_name=awc_names.get(awc_id) if awc_id else None,
                    worker_name=worker[0] if worker else None,
                    worker_role=worker[1] if worker else None,
                    dob=b.dob if b else None,
                    sex=b.sex if b else None,
                    qr_payload=qr_map.get(lk.pseudonym_id),
                )
            )
        return out

    async def login(
        self, db: AsyncSession, req: BeneficiaryLoginRequest
    ) -> BeneficiaryAuthResponse:
        phone10 = _normalize_phone(req.phone)
        phone_hmac = _hmac_phone(phone10)
        await set_system_rls_context(db)
        account = await db.scalar(
            select(BeneficiaryAuthAccount).where(
                BeneficiaryAuthAccount.phone_hmac == phone_hmac,
                BeneficiaryAuthAccount.is_active.is_(True),
            )
        )
        if account is None or not verify_mpin(req.mpin, account.mpin_hash, account.mpin_salt):
            raise HTTPException(status_code=401, detail="Invalid phone or MPIN")

        token, expires_in = create_access_token(
            user_id=account.account_id,
            role=Role.BENEFICIARY,
        )
        members = await self._load_member_summaries(db, account.account_id)
        await log_audit_event(
            db,
            actor_id=account.account_id,
            action="BENEFICIARY_LOGIN",
            target_id=account.account_id,
            payload={"phone_last4": account.phone_last4},
        )
        await db.commit()
        return BeneficiaryAuthResponse(
            access_token=token,
            expires_in=expires_in,
            account_id=account.account_id,
            phone_last4=account.phone_last4,
            mobile_phone=_safe_decrypt_phone(account.phone_enc, account.phone_last4) or phone10,
            preferred_locale=account.preferred_locale,
            sms_prefs=dict(account.sms_prefs_json or {}),
            members=members,
        )

    async def initiate_forgot_mpin(
        self, db: AsyncSession, req: BeneficiaryForgotMpinInitiateRequest
    ) -> OtpChallengeResponse:
        phone10 = _normalize_phone(req.phone)
        phone_hmac = _hmac_phone(phone10)
        await set_system_rls_context(db)
        account = await db.scalar(
            select(BeneficiaryAuthAccount).where(
                BeneficiaryAuthAccount.phone_hmac == phone_hmac,
                BeneficiaryAuthAccount.is_active.is_(True),
            )
        )
        if account is None:
            return OtpChallengeResponse(otp_sent=True, debug_otp=None)

        await self._otp_store.assert_and_mark_cooldown("ben_reset_mpin", phone10)
        otp = f"{secrets.randbelow(900000) + 100000}"
        await self._otp_store.set_pending_otp(
            "ben_reset_mpin",
            phone10,
            {"otp_hash": hash_auth_otp("ben_reset_mpin", phone10, otp), "account_id": account.account_id},
            target_phone=phone10,
            db=db,
        )
        await send_otp_sms(phone10, otp, "PASSWORD_RESET")
        await log_audit_event(
            db,
            actor_id=account.account_id,
            action="BENEFICIARY_MPIN_RESET_OTP_SENT",
            target_id=account.account_id,
            payload={"phone_last4": account.phone_last4},
        )
        await db.commit()
        return OtpChallengeResponse(
            otp_sent=True,
            debug_otp=otp if _should_show_debug_otp() else None,
        )

    async def reset_mpin(
        self, db: AsyncSession, req: BeneficiaryResetMpinRequest
    ) -> dict[str, str]:
        phone10 = _normalize_phone(req.phone)
        phone_hmac = _hmac_phone(phone10)
        await set_system_rls_context(db)
        account = await db.scalar(
            select(BeneficiaryAuthAccount).where(
                BeneficiaryAuthAccount.phone_hmac == phone_hmac,
                BeneficiaryAuthAccount.is_active.is_(True),
            )
        )
        master_ok = is_staging_master_otp_match(req.otp)
        pending = await self._otp_store.get_pending_otp("ben_reset_mpin", phone10, db=db)
        if account is None or (
            not master_ok
            and (
                not pending
                or not verify_auth_otp_hash(
                    "ben_reset_mpin", phone10, req.otp, str(pending.get("otp_hash", ""))
                )
            )
        ):
            attempts = await self._otp_store.record_failed_attempt("ben_reset_mpin", phone10, db=db)
            if attempts >= 5:
                raise HTTPException(
                    status_code=429,
                    detail="Too many invalid MPIN reset OTP attempts; request a new OTP",
                )
            raise HTTPException(status_code=400, detail="Invalid or expired MPIN reset OTP")

        new_hash, new_salt = hash_mpin(req.new_mpin)
        account.mpin_hash = new_hash
        account.mpin_salt = new_salt
        account.updated_at = get_now()
        await self._otp_store.delete_pending_otp("ben_reset_mpin", phone10, db=db)
        await log_audit_event(
            db,
            actor_id=account.account_id,
            action="BENEFICIARY_MPIN_RESET",
            target_id=account.account_id,
            payload={"phone_last4": account.phone_last4},
        )
        await db.commit()
        return {"account_id": account.account_id, "status": "reset"}

    async def initiate_register_otp(self, phone: str) -> OtpChallengeResponse:
        phone10 = _normalize_phone(phone)
        await self._otp_store.assert_and_mark_cooldown("ben_reg", phone10)
        otp = f"{secrets.randbelow(900000) + 100000}"
        await self._otp_store.set_pending_otp(
            "ben_reg",
            phone10,
            {"otp_hash": hash_auth_otp("ben_reg", phone10, otp)},
            target_phone=phone10,
        )
        await send_otp_sms(phone10, otp, "BENEFICIARY_REGISTER")
        return OtpChallengeResponse(
            debug_otp=otp if _should_show_debug_otp() else None
        )

    async def register_account(
        self, db: AsyncSession, req: BeneficiaryRegisterAccountRequest
    ) -> BeneficiaryAuthResponse:
        phone10 = _normalize_phone(req.phone)
        master_ok = is_staging_master_otp_match(req.otp)
        pending = await self._otp_store.get_pending_otp("ben_reg", phone10, db=db)
        if not master_ok and (
            not pending
            or not verify_auth_otp_hash(
                "ben_reg", phone10, req.otp, str(pending.get("otp_hash", ""))
            )
        ):
            raise HTTPException(status_code=401, detail="Invalid or expired OTP")
        await self._otp_store.delete_pending_otp("ben_reg", phone10, db=db)

        phone_hmac = _hmac_phone(phone10)
        await set_system_rls_context(db)
        existing = await db.scalar(
            select(BeneficiaryAuthAccount).where(
                BeneficiaryAuthAccount.phone_hmac == phone_hmac
            )
        )
        if existing is not None:
            raise HTTPException(
                status_code=409, detail="Beneficiary account already exists for this phone"
            )

        mpin_hash, mpin_salt = hash_mpin(req.mpin)
        account = BeneficiaryAuthAccount(
            account_id=f"ACC-{uuid4().hex[:12].upper()}",
            phone_hmac=phone_hmac,
            phone_enc=encrypt_pii(phone10),
            phone_last4=phone10[-4:],
            mpin_hash=mpin_hash,
            mpin_salt=mpin_salt,
            preferred_locale=req.preferred_locale,
            sms_prefs_json={
                "complaint_updates": True,
                "ration_reminders": True,
                "vaccine_reminders": True,
                "checkup_reminders": True,
            },
        )
        db.add(account)
        await db.flush()

        # Auto-link all matching guardian_contacts beneficiaries for this household phone
        contacts = (
            await db.scalars(
                select(GuardianContact).where(GuardianContact.phone_last4 == phone10[-4:])
            )
        ).all()
        linked_pids: set[str] = set()
        for gc in contacts:
            try:
                decrypted = re.sub(r"\D", "", decrypt_pii(gc.phone_enc))
            except Exception:
                continue
            if decrypted.endswith(phone10) and gc.pseudonym_id not in linked_pids:
                ben = await db.scalar(
                    select(Beneficiary).where(
                        Beneficiary.pseudonym_id == gc.pseudonym_id,
                        Beneficiary.deleted_at.is_(None),
                    )
                )
                if ben is not None:
                    db.add(
                        HouseholdMember(
                            link_id=f"HM-{uuid4().hex[:12].upper()}",
                            account_id=account.account_id,
                            pseudonym_id=ben.pseudonym_id,
                            relation="FAMILY",
                            category=ben.beneficiary_type,
                        )
                    )
                    linked_pids.add(ben.pseudonym_id)

        await log_audit_event(
            db,
            actor_id=account.account_id,
            action="BENEFICIARY_ACCOUNT_REGISTERED",
            target_id=account.account_id,
            payload={"linked_members": len(linked_pids)},
        )
        await db.commit()
        token, expires_in = create_access_token(
            user_id=account.account_id, role=Role.BENEFICIARY
        )
        members = await self._load_member_summaries(db, account.account_id)
        return BeneficiaryAuthResponse(
            access_token=token,
            expires_in=expires_in,
            account_id=account.account_id,
            phone_last4=account.phone_last4,
            mobile_phone=phone10,
            preferred_locale=account.preferred_locale,
            sms_prefs=dict(account.sms_prefs_json or {}),
            members=members,
        )

    async def get_me(
        self, db: AsyncSession, principal: Principal
    ) -> BeneficiaryProfileResponse:
        await set_system_rls_context(db)
        account = await db.scalar(
            select(BeneficiaryAuthAccount).where(
                BeneficiaryAuthAccount.account_id == principal.user_id
            )
        )
        if account is None:
            raise HTTPException(status_code=404, detail="Account not found")
        members = await self._load_member_summaries(db, account.account_id)
        primary = members[0] if members else None
        return BeneficiaryProfileResponse(
            account_id=account.account_id,
            phone_last4=account.phone_last4,
            mobile_phone=_safe_decrypt_phone(account.phone_enc, account.phone_last4),
            preferred_locale=account.preferred_locale,
            sms_prefs=dict(account.sms_prefs_json or {}),
            members=members,
            member_count=len(members),
            primary_awc_id=primary.awc_id if primary else None,
            primary_awc_name=primary.awc_name if primary else None,
            primary_worker_name=primary.worker_name if primary else None,
        )

    async def update_me(
        self,
        db: AsyncSession,
        principal: Principal,
        req: BeneficiaryProfileUpdateRequest,
    ) -> BeneficiaryProfileResponse:
        await set_system_rls_context(db)
        account = await db.scalar(
            select(BeneficiaryAuthAccount).where(
                BeneficiaryAuthAccount.account_id == principal.user_id
            )
        )
        if account is None:
            raise HTTPException(status_code=404, detail="Account not found")
        if req.preferred_locale is not None:
            account.preferred_locale = req.preferred_locale
        if req.sms_prefs is not None:
            merged = dict(account.sms_prefs_json or {})
            merged.update(req.sms_prefs)
            account.sms_prefs_json = merged
        account.updated_at = get_now()
        await log_audit_event(
            db,
            actor_id=principal.user_id,
            action="BENEFICIARY_PROFILE_UPDATED",
            target_id=principal.user_id,
            payload={
                "preferred_locale": account.preferred_locale,
                "sms_prefs": account.sms_prefs_json,
            },
        )
        await db.commit()
        return await self.get_me(db, principal)

    async def initiate_mobile_change(
        self, principal: Principal, new_phone: str
    ) -> OtpChallengeResponse:
        phone10 = _normalize_phone(new_phone)
        key = f"{principal.user_id}:{phone10}"
        await self._otp_store.assert_and_mark_cooldown("ben_mob", key)
        otp = f"{secrets.randbelow(900000) + 100000}"
        await self._otp_store.set_pending_otp(
            "ben_mob",
            key,
            {"otp_hash": hash_auth_otp("ben_mob", key, otp)},
            target_phone=phone10,
        )
        await send_otp_sms(phone10, otp, "BENEFICIARY_MOBILE_CHANGE")
        return OtpChallengeResponse(
            debug_otp=otp if _should_show_debug_otp() else None
        )

    async def verify_mobile_change(
        self, db: AsyncSession, principal: Principal, req: MobileChangeVerifyRequest
    ) -> BeneficiaryProfileResponse:
        phone10 = _normalize_phone(req.new_phone)
        key = f"{principal.user_id}:{phone10}"
        master_ok = is_staging_master_otp_match(req.otp)
        pending = await self._otp_store.get_pending_otp("ben_mob", key, db=db)
        if not master_ok and (
            not pending
            or not verify_auth_otp_hash(
                "ben_mob", key, req.otp, str(pending.get("otp_hash", ""))
            )
        ):
            raise HTTPException(status_code=401, detail="Invalid or expired OTP")
        await self._otp_store.delete_pending_otp("ben_mob", key, db=db)

        await set_system_rls_context(db)
        account = await db.scalar(
            select(BeneficiaryAuthAccount).where(
                BeneficiaryAuthAccount.account_id == principal.user_id
            )
        )
        if account is None:
            raise HTTPException(status_code=404, detail="Account not found")
        account.phone_hmac = _hmac_phone(phone10)
        account.phone_enc = encrypt_pii(phone10)
        account.phone_last4 = phone10[-4:]
        account.updated_at = get_now()
        await log_audit_event(
            db,
            actor_id=principal.user_id,
            action="BENEFICIARY_MOBILE_UPDATED",
            target_id=principal.user_id,
            payload={"phone_last4": account.phone_last4},
        )
        await db.commit()
        return await self.get_me(db, principal)

    async def dpdp_erase_member(
        self,
        db: AsyncSession,
        principal: Principal,
        req: BeneficiaryDpdpEraseRequest,
    ) -> DpdpErasureResponse:
        await apply_rls_context(db, principal)
        link = await db.scalar(
            select(HouseholdMember).where(
                HouseholdMember.account_id == principal.user_id,
                HouseholdMember.pseudonym_id == req.pseudonym_id,
            )
        )
        if link is None:
            raise HTTPException(
                status_code=403,
                detail="Beneficiary is not linked to your household",
                headers={"X-Error-Code": "FORBIDDEN_HOUSEHOLD_MEMBER"},
            )
        await set_system_rls_context(db)
        ben = await db.scalar(
            select(Beneficiary).where(Beneficiary.pseudonym_id == req.pseudonym_id)
        )
        if ben is None:
            raise HTTPException(status_code=404, detail="Beneficiary not found")
        delegated_principal = Principal(
            user_id=principal.user_id, role=Role.AWW, awc_id=ben.awc_id
        )
        return await IdentityService().erase_beneficiary_dpdp(
            db,
            delegated_principal,
            req.pseudonym_id,
            DpdpErasureRequestPayload(reason=req.reason),
        )

    async def get_dashboard(
        self, db: AsyncSession, principal: Principal
    ) -> BeneficiaryDashboardResponse:
        await set_system_rls_context(db)
        account = await db.scalar(
            select(BeneficiaryAuthAccount).where(
                BeneficiaryAuthAccount.account_id == principal.user_id
            )
        )
        if account is None:
            return BeneficiaryDashboardResponse(
                account_id=principal.user_id, member_count=0, members=[]
            )
        links, ben_map = await collect_household_links(db, account)
        if not links:
            return BeneficiaryDashboardResponse(
                account_id=principal.user_id, member_count=0, members=[]
            )
        awc_names, workers = await self._resolve_awc_and_worker_meta(
            db, {b.awc_id for b in ben_map.values() if b.awc_id}
        )
        qr_map = await build_member_qr_payload_map(db, ben_map)

        now = get_now()
        month_start = now.date().replace(day=1)
        cards: list[MemberDashboardCard] = []

        for lk in links:
            pid = lk.pseudonym_id
            ben = ben_map.get(pid)
            if ben is None:
                continue
            pii = await db.scalar(
                select(BeneficiaryPii).where(BeneficiaryPii.pseudonym_id == pid)
            )
            full_name = decrypt_pii(pii.child_name_enc) if pii else pid

            meas_rows = (
                await db.scalars(
                    select(MeasurementReadOnly)
                    .where(
                        MeasurementReadOnly.pseudonym_id == pid,
                        MeasurementReadOnly.quality_status == "VALID",
                    )
                    .order_by(
                        MeasurementReadOnly.measurement_date.desc(),
                        MeasurementReadOnly.ingested_at.desc(),
                    )
                    .limit(5)
                )
            ).all()
            if not meas_rows:
                meas_rows = (
                    await db.scalars(
                        select(MeasurementReadOnly)
                        .where(MeasurementReadOnly.pseudonym_id == pid)
                        .order_by(
                            MeasurementReadOnly.measurement_date.desc(),
                            MeasurementReadOnly.ingested_at.desc(),
                        )
                        .limit(5)
                    )
                ).all()
            recent_meas_list = [
                {
                    "measurement_id": m.measurement_id,
                    "measurement_date": m.measurement_date.isoformat(),
                    "weight_kg": m.weight_kg,
                    "height_cm": m.height_cm,
                    "muac_cm": m.muac_cm,
                    "whz": m.whz,
                    "waz": m.waz,
                    "haz": m.haz,
                    "quality_status": m.quality_status,
                }
                for m in meas_rows
            ]
            latest_meas = recent_meas_list[0] if recent_meas_list else None
            worker_info = workers.get(ben.awc_id)

            cases = (
                await db.scalars(
                    select(CaseRecord)
                    .where(CaseRecord.pseudonym_id == pid)
                    .order_by(CaseRecord.created_at.desc())
                    .limit(5)
                )
            ).all()
            case_ids = [c.case_id for c in cases]
            tasks = (
                (
                    await db.scalars(
                        select(PostDischargeTask)
                        .where(PostDischargeTask.case_id.in_(case_ids))
                        .order_by(PostDischargeTask.due_at.asc())
                    )
                ).all()
                if case_ids
                else []
            )

            handovers = (
                await db.scalars(
                    select(HandoverEvent)
                    .where(HandoverEvent.pseudonym_id == pid)
                    .order_by(HandoverEvent.initiated_at.desc())
                    .limit(5)
                )
            ).all()

            mat_profile_dict: dict[str, Any] | None = None
            anc_visits_list: list[dict[str, Any]] = []
            birth_list: list[dict[str, Any]] = []
            if ben.beneficiary_type in {"PREGNANT", "LACTATING"}:
                mp = await db.scalar(
                    select(MaternalProfile).where(
                        MaternalProfile.mother_pseudonym_id == pid
                    )
                )
                if mp is not None:
                    mat_profile_dict = {
                        "status": mp.status,
                        "gestational_week": mp.gestational_week,
                        "hb_g_dl": mp.hb_g_dl,
                        "edd_date": mp.edd_date.isoformat() if mp.edd_date else None,
                        "delivery_date": mp.delivery_date.isoformat()
                        if mp.delivery_date
                        else None,
                    }
                ancs = (
                    await db.scalars(
                        select(MaternalAncVisit)
                        .where(MaternalAncVisit.mother_pseudonym_id == pid)
                        .order_by(MaternalAncVisit.visit_date.desc())
                        .limit(5)
                    )
                ).all()
                anc_visits_list = [
                    {
                        "anc_visit_id": a.anc_visit_id,
                        "visit_date": a.visit_date.isoformat(),
                        "gestational_week": a.gestational_week,
                        "hb_g_dl": a.hb_g_dl,
                        "bp_mmhg": a.bp_mmhg,
                    }
                    for a in ancs
                ]
                brs = (
                    await db.scalars(
                        select(BirthRecord).where(
                            BirthRecord.mother_pseudonym_id == pid
                        )
                    )
                ).all()
                birth_list = [
                    {
                        "birth_id": br.birth_id,
                        "delivery_date": br.delivery_date.isoformat(),
                        "birth_weight_kg": br.birth_weight_kg,
                        "child_pseudonym_id": br.child_pseudonym_id,
                    }
                    for br in brs
                ]

            daily_summary: dict[str, int] | None = None
            age_days = (now.date() - ben.dob).days
            if ben.beneficiary_type == "CHILD" and 1095 <= age_days <= 2192:
                tracks = (
                    await db.scalars(
                        select(AwcDailyTrack).where(
                            AwcDailyTrack.pseudonym_id == pid,
                            AwcDailyTrack.track_date >= month_start,
                        )
                    )
                ).all()
                daily_summary = {
                    "days_present": sum(1 for t in tracks if t.attendance),
                    "morning_snacks": sum(1 for t in tracks if t.morning_snack),
                    "hot_cooked_meals": sum(1 for t in tracks if t.hot_cooked_meal),
                }

            adol_dict: dict[str, Any] | None = None
            if ben.beneficiary_type == "ADOLESCENT":
                adol = await db.scalar(
                    select(AdolescentAssessment)
                    .where(AdolescentAssessment.pseudonym_id == pid)
                    .order_by(AdolescentAssessment.assessed_date.desc())
                    .limit(1)
                )
                if adol is not None:
                    adol_dict = {
                        "assessment_id": adol.assessment_id,
                        "assessed_date": adol.assessed_date.isoformat(),
                        "bmi": adol.bmi,
                        "hb_g_dl": adol.hb_g_dl,
                        "ifa_tablets_given": adol.ifa_tablets_given,
                    }

            cards.append(
                MemberDashboardCard(
                    pseudonym_id=pid,
                    full_name=full_name,
                    awc_id=ben.awc_id,
                    awc_name=awc_names.get(ben.awc_id),
                    worker_name=worker_info[0] if worker_info else None,
                    worker_role=worker_info[1] if worker_info else None,
                    category=ben.beneficiary_type,
                    relation=lk.relation,
                    dob=ben.dob,
                    sex=ben.sex,
                    qr_payload=qr_map.get(pid),
                    latest_measurement=latest_meas,
                    recent_measurements=recent_meas_list,
                    recent_cases=[
                        {
                            "case_id": c.case_id,
                            "status": c.status,
                            "tier1_primary_flag": c.tier1_primary_flag,
                            "care_level": c.care_level,
                            "is_express_lane": c.is_express_lane,
                            "created_at": c.created_at.isoformat(),
                        }
                        for c in cases
                    ],
                    post_discharge_tasks=[
                        {
                            "task_id": t.task_id,
                            "day_offset": t.day_offset,
                            "due_date": t.due_at.date().isoformat() if t.due_at else None,
                            "status": t.status,
                        }
                        for t in tasks
                    ],
                    recent_handovers=[
                        {
                            "handover_id": h.handover_id,
                            "item_type": h.item_type,
                            "status": h.status,
                            "initiated_at": h.initiated_at.isoformat(),
                        }
                        for h in handovers
                    ],
                    maternal_profile=mat_profile_dict,
                    recent_anc_visits=anc_visits_list,
                    birth_records=birth_list,
                    daily_track_summary=daily_summary,
                    latest_adolescent_assessment=adol_dict,
                )
            )

        return BeneficiaryDashboardResponse(
            account_id=principal.user_id,
            member_count=len(cards),
            members=cards,
        )

    async def initiate_family_reg_otp(self, phone: str) -> OtpChallengeResponse:
        phone10 = _normalize_phone(phone)
        await self._otp_store.assert_and_mark_cooldown("fam_reg", phone10)
        otp = f"{secrets.randbelow(900000) + 100000}"
        await self._otp_store.set_pending_otp(
            "fam_reg", phone10, {"otp_hash": hash_auth_otp("fam_reg", phone10, otp)}
        )
        return OtpChallengeResponse(
            debug_otp=otp if _should_show_debug_otp() else None
        )

    async def create_family_registration_request(
        self,
        db: AsyncSession,
        req: FamilyRegistrationCreateRequest,
        principal: Principal | None = None,
    ) -> FamilyRegistrationResponse:
        phone10 = _normalize_phone(req.phone)
        if principal is None:
            if not req.otp_code:
                raise HTTPException(
                    status_code=401,
                    detail="Either authentication or verified otp_code is required",
                )
            pending = await self._otp_store.get_pending_otp("fam_reg", phone10)
            if not pending or not verify_auth_otp_hash(
                "fam_reg", phone10, req.otp_code, str(pending.get("otp_hash", ""))
            ):
                raise HTTPException(status_code=401, detail="Invalid or expired OTP")
            await self._otp_store.delete_pending_otp("fam_reg", phone10)

        await set_system_rls_context(db)
        row = FamilyRegistrationRequest(
            request_id=f"FREQ-{uuid4().hex[:12].upper()}",
            account_id=principal.user_id if principal else None,
            awc_id=req.awc_id,
            category=req.category,
            beneficiary_name_enc=encrypt_pii(req.beneficiary_name),
            guardian_name_enc=encrypt_pii(req.guardian_name) if req.guardian_name else None,
            phone_last4=phone10[-4:],
            phone_enc=encrypt_pii(phone10),
            payload_json={
                "dob": req.dob.isoformat() if req.dob else None,
                "sex": req.sex,
                "gestational_week": req.gestational_week,
                "edd": req.edd.isoformat() if req.edd else None,
                "delivery_date": req.delivery_date.isoformat() if req.delivery_date else None,
                "baby_details": req.baby_details,
            },
            status="PENDING",
        )
        db.add(row)
        await log_audit_event(
            db,
            actor_id=principal.user_id if principal else f"ANON:{phone10[-4:]}",
            action="FAMILY_REGISTRATION_REQUESTED",
            target_id=row.request_id,
            payload={"awc_id": req.awc_id, "category": req.category},
        )
        await db.commit()
        await db.refresh(row)
        return _to_reg_response(row)

    async def list_family_registration_requests(
        self, db: AsyncSession, principal: Principal
    ) -> list[FamilyRegistrationResponse]:
        await apply_rls_context(db, principal)
        rows = (
            await db.scalars(
                select(FamilyRegistrationRequest)
                .where(FamilyRegistrationRequest.account_id == principal.user_id)
                .order_by(FamilyRegistrationRequest.created_at.desc())
            )
        ).all()
        return [_to_reg_response(r) for r in rows]

    async def get_kyc_status(
        self, db: AsyncSession, principal: Principal
    ) -> KycStatusResponse:
        await apply_rls_context(db, principal)
        kyc = await db.scalar(
            select(BeneficiaryKycFrs)
            .where(BeneficiaryKycFrs.account_id == principal.user_id)
            .order_by(BeneficiaryKycFrs.updated_at.desc())
            .limit(1)
        )
        nominees = (
            await db.scalars(
                select(AuthorizedNominee).where(
                    AuthorizedNominee.account_id == principal.user_id,
                    AuthorizedNominee.is_active.is_(True),
                )
            )
        ).all()
        return KycStatusResponse(
            account_id=principal.user_id,
            id_type=kyc.id_type if kyc else None,
            id_last4=kyc.id_last4 if kyc else None,
            ekyc_verified_at=kyc.ekyc_verified_at if kyc else None,
            frs_media_id=kyc.frs_media_id if kyc else None,
            frs_enrolled_at=kyc.frs_enrolled_at if kyc else None,
            biometric_consent_given=bool(kyc and kyc.biometric_consent_given),
            nominees=[_to_nominee_response(n) for n in nominees],
        )

    def _validate_id_format(self, id_type: str, id_number: str) -> str:
        digits = re.sub(r"\D", "", id_number)
        if id_type == "AADHAAR" and len(digits) != 12:
            raise HTTPException(status_code=422, detail="Aadhaar must be 12 digits")
        if id_type == "ABHA" and len(digits) != 14:
            raise HTTPException(status_code=422, detail="ABHA must be 14 digits")
        return digits

    async def initiate_kyc_otp(
        self, principal: Principal, req: KycInitiateOtpRequest
    ) -> OtpChallengeResponse:
        self._validate_id_format(req.id_type, req.id_number)
        key = f"{principal.user_id}:{req.id_type}"
        await self._otp_store.assert_and_mark_cooldown("ben_kyc", key)
        otp = f"{secrets.randbelow(900000) + 100000}"
        await self._otp_store.set_pending_otp(
            "ben_kyc", key, {"otp_hash": hash_auth_otp("ben_kyc", key, otp)}
        )
        return OtpChallengeResponse(
            debug_otp=otp if _should_show_debug_otp() else None
        )

    async def verify_kyc_otp(
        self, db: AsyncSession, principal: Principal, req: KycVerifyOtpRequest
    ) -> KycStatusResponse:
        digits = self._validate_id_format(req.id_type, req.id_number)
        key = f"{principal.user_id}:{req.id_type}"
        pending = await self._otp_store.get_pending_otp("ben_kyc", key)
        if not pending or not verify_auth_otp_hash(
            "ben_kyc", key, req.otp, str(pending.get("otp_hash", ""))
        ):
            raise HTTPException(status_code=401, detail="Invalid or expired OTP")
        await self._otp_store.delete_pending_otp("ben_kyc", key)

        id_token = hmac_aadhaar(digits) if req.id_type == "AADHAAR" else hmac_abha(digits)
        now = get_now()
        await apply_rls_context(db, principal)
        kyc = await db.scalar(
            select(BeneficiaryKycFrs).where(
                BeneficiaryKycFrs.account_id == principal.user_id,
                BeneficiaryKycFrs.pseudonym_id == req.pseudonym_id,
            )
        )
        if kyc is None:
            kyc = BeneficiaryKycFrs(
                kyc_id=f"KYC-{uuid4().hex[:12].upper()}",
                account_id=principal.user_id,
                pseudonym_id=req.pseudonym_id,
                id_type=req.id_type,
                id_hmac_token=id_token,
                id_last4=digits[-4:],
                ekyc_verified_at=now,
                updated_at=now,
            )
            db.add(kyc)
        else:
            kyc.id_type = req.id_type
            kyc.id_hmac_token = id_token
            kyc.id_last4 = digits[-4:]
            kyc.ekyc_verified_at = now
            kyc.updated_at = now

        await log_audit_event(
            db,
            actor_id=principal.user_id,
            action="BENEFICIARY_EKYC_VERIFIED",
            target_id=kyc.kyc_id,
            payload={"id_type": req.id_type, "id_last4": digits[-4:]},
        )
        await db.commit()
        return await self.get_kyc_status(db, principal)

    async def enroll_frs(
        self, db: AsyncSession, principal: Principal, req: FrsEnrollRequest
    ) -> KycStatusResponse:
        if not req.biometric_consent_given:
            raise HTTPException(
                status_code=400,
                detail="Biometric consent is required for FRS enrollment",
                headers={"X-Error-Code": "BIOMETRIC_CONSENT_REQUIRED"},
            )
        await set_system_rls_context(db)
        media = await db.scalar(
            select(MediaObject).where(MediaObject.media_id == req.frs_media_id)
        )
        if media is None:
            raise HTTPException(status_code=404, detail="FRS media object not found")

        await apply_rls_context(db, principal)
        now = get_now()
        kyc = await db.scalar(
            select(BeneficiaryKycFrs).where(
                BeneficiaryKycFrs.account_id == principal.user_id,
                BeneficiaryKycFrs.pseudonym_id == req.pseudonym_id,
            )
        )
        if kyc is None:
            kyc = BeneficiaryKycFrs(
                kyc_id=f"KYC-{uuid4().hex[:12].upper()}",
                account_id=principal.user_id,
                pseudonym_id=req.pseudonym_id,
                id_type="ABHA",
                id_hmac_token="",
                id_last4="0000",
                frs_media_id=req.frs_media_id,
                frs_enrolled_at=now,
                biometric_consent_given=True,
                updated_at=now,
            )
            db.add(kyc)
        else:
            kyc.frs_media_id = req.frs_media_id
            kyc.frs_enrolled_at = now
            kyc.biometric_consent_given = True
            kyc.updated_at = now

        await log_audit_event(
            db,
            actor_id=principal.user_id,
            action="BENEFICIARY_FRS_ENROLLED",
            target_id=kyc.kyc_id,
            payload={"frs_media_id": req.frs_media_id},
        )
        await db.commit()
        return await self.get_kyc_status(db, principal)

    async def list_nominees(
        self, db: AsyncSession, principal: Principal
    ) -> list[NomineeResponse]:
        await apply_rls_context(db, principal)
        rows = (
            await db.scalars(
                select(AuthorizedNominee)
                .where(
                    AuthorizedNominee.account_id == principal.user_id,
                    AuthorizedNominee.is_active.is_(True),
                )
                .order_by(AuthorizedNominee.created_at.desc())
            )
        ).all()
        return [_to_nominee_response(r) for r in rows]

    async def add_nominee(
        self, db: AsyncSession, principal: Principal, req: NomineeCreateRequest
    ) -> NomineeResponse:
        phone10 = _normalize_phone(req.nominee_phone)
        await apply_rls_context(db, principal)
        now = get_now()
        nom = AuthorizedNominee(
            nominee_id=f"NOM-{uuid4().hex[:12].upper()}",
            account_id=principal.user_id,
            pseudonym_id=req.pseudonym_id,
            nominee_name_enc=encrypt_pii(req.nominee_name),
            nominee_phone_enc=encrypt_pii(phone10),
            nominee_phone_last4=phone10[-4:],
            relation=req.relation,
            verified_at=now,
            is_active=True,
        )
        db.add(nom)
        await log_audit_event(
            db,
            actor_id=principal.user_id,
            action="BENEFICIARY_NOMINEE_ADDED",
            target_id=nom.nominee_id,
            payload={"relation": req.relation, "phone_last4": phone10[-4:]},
        )
        await db.commit()
        await db.refresh(nom)
        return _to_nominee_response(nom)

    async def delete_nominee(
        self, db: AsyncSession, principal: Principal, nominee_id: str
    ) -> dict[str, str]:
        await apply_rls_context(db, principal)
        nom = await db.scalar(
            select(AuthorizedNominee).where(
                AuthorizedNominee.nominee_id == nominee_id,
                AuthorizedNominee.account_id == principal.user_id,
            )
        )
        if nom is None:
            raise HTTPException(status_code=404, detail="Nominee not found")
        nom.is_active = False
        await log_audit_event(
            db,
            actor_id=principal.user_id,
            action="BENEFICIARY_NOMINEE_REMOVED",
            target_id=nominee_id,
            payload={},
        )
        await db.commit()
        return {"status": "deactivated", "nominee_id": nominee_id}

    async def list_grievances(
        self, db: AsyncSession, principal: Principal
    ) -> list[GrievanceTicketResponse]:
        await apply_rls_context(db, principal)
        rows = (
            await db.scalars(
                select(GrievanceTicket)
                .where(GrievanceTicket.account_id == principal.user_id)
                .order_by(GrievanceTicket.created_at.desc())
            )
        ).all()
        return [_to_ticket_response(r) for r in rows]

    async def create_grievance(
        self, db: AsyncSession, principal: Principal, req: GrievanceCreateRequest
    ) -> GrievanceTicketResponse:
        await set_system_rls_context(db)
        target_awc = req.awc_id or "AWC-GDC-001"
        sector_id: str | None = None
        if req.pseudonym_id:
            ben = await db.scalar(
                select(Beneficiary).where(Beneficiary.pseudonym_id == req.pseudonym_id)
            )
            if ben is not None:
                target_awc = req.awc_id or ben.awc_id
                sector_id = ben.sector_id
        else:
            first_link = await db.scalar(
                select(HouseholdMember).where(
                    HouseholdMember.account_id == principal.user_id
                )
            )
            if first_link is not None:
                ben = await db.scalar(
                    select(Beneficiary).where(
                        Beneficiary.pseudonym_id == first_link.pseudonym_id
                    )
                )
                if ben is not None:
                    target_awc = req.awc_id or ben.awc_id
                    sector_id = ben.sector_id

        now = get_now()
        ticket = GrievanceTicket(
            ticket_id=f"GRV-{uuid4().hex[:12].upper()}",
            account_id=principal.user_id,
            pseudonym_id=req.pseudonym_id,
            awc_id=target_awc,
            sector_id=sector_id,
            category=req.category,
            description=req.description.strip(),
            photo_media_id=req.photo_media_id,
            sms_updates=req.sms_updates,
            status="OPEN",
            timeline_json=[
                {"event": "SUBMITTED", "at": now.isoformat(), "by": principal.user_id}
            ],
        )
        db.add(ticket)
        await log_audit_event(
            db,
            actor_id=principal.user_id,
            action="BENEFICIARY_GRIEVANCE_SUBMITTED",
            target_id=ticket.ticket_id,
            payload={"category": req.category, "awc_id": target_awc},
        )
        await db.commit()
        await db.refresh(ticket)
        return _to_ticket_response(ticket)

    async def get_active_otps(
        self, db: AsyncSession, principal: Principal
    ) -> list[ActiveOtpItem]:
        await set_system_rls_context(db)
        account = await db.scalar(
            select(BeneficiaryAuthAccount).where(
                BeneficiaryAuthAccount.account_id == principal.user_id
            )
        )
        member_pids = list(
            (
                await db.scalars(
                    select(HouseholdMember.pseudonym_id).where(
                        HouseholdMember.account_id == principal.user_id
                    )
                )
            ).all()
        )
        phone_hmacs: set[str] = set()
        if account is not None:
            if account.phone_hmac:
                phone_hmacs.add(account.phone_hmac)
            decrypted_phone = _safe_decrypt_phone(account.phone_enc, "")
            normalized_hmac = hash_phone_identifier(decrypted_phone)
            if normalized_hmac:
                phone_hmacs.add(normalized_hmac)

        scope_clauses = []
        if member_pids:
            scope_clauses.append(OtpChallenge.beneficiary_id.in_(member_pids))
        if phone_hmacs:
            scope_clauses.append(OtpChallenge.target_phone.in_(tuple(phone_hmacs)))
        if not scope_clauses:
            return []

        now = get_now()
        rows = (
            await db.scalars(
                select(OtpChallenge)
                .where(
                    OtpChallenge.consumed_at.is_(None),
                    OtpChallenge.expires_at > now,
                    OtpChallenge.code.is_not(None),
                    OtpChallenge.purpose.in_(
                        ("DPDP_CONSENT", "DPDP_REVOKE", "HANDOVER_CONFIRM")
                    ),
                    or_(*scope_clauses),
                )
                .order_by(OtpChallenge.created_at.desc())
            )
        ).all()
        member_pid_set = set(member_pids)
        filtered = [
            row
            for row in rows
            if (row.beneficiary_id and row.beneficiary_id in member_pid_set)
            or (row.target_phone and row.target_phone in phone_hmacs)
        ]
        return [
            ActiveOtpItem(
                purpose=row.purpose,
                code=str(row.code),
                requested_by=row.requested_by_awc or "Anganwadi Centre",
                expires_at=row.expires_at,
            )
            for row in filtered
        ]
