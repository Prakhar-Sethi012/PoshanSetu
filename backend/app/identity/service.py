from datetime import date
import hashlib
import hmac
import re
from typing import Literal
from uuid import uuid4
from fastapi import HTTPException
from sqlalchemy import delete, exists, func, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.cases.models import CaseRecord

from app.consent.service import active_consent_filters, get_active_phc_consent_map
from app.core.config import get_settings
from app.identity.crypto import (
    compute_phonetic_surname,
    decrypt_pii,
    encrypt_pii,
    hmac_aadhaar,
    hmac_abha,
    mask_aadhaar_last4,
    mask_abha_display,
)
from app.identity.lgd_registry import validate_mint_lgd_hierarchy_db
from app.identity.models import (
    AbhaToken,
    Beneficiary,
    BeneficiaryPii,
    ConsentGrant,
    DpdpErasureRequest,
    GuardianContact,
)
from app.identity.schemas import (
    BeneficiaryDetailNamedResponse,
    BeneficiaryDetailProjection,
    BeneficiaryDetailPseudonymisedResponse,
    BeneficiaryIdsBindRequest,
    BeneficiaryIdsBindResponse,
    BeneficiaryListResponse,
    BeneficiaryPhcConsentedResponse,
    BeneficiaryUpdateRequest,
    DpdpErasureRequestPayload,
    DpdpErasureResponse,
)
from app.shared.audit_stub import log_audit_event
from app.shared.auth_stub import Principal, apply_rls_context, set_system_rls_context
from app.shared.clock import get_now
from app.shared.enums import Role
from app.shared.identity_stub import (
    BeneficiaryMintDTO,
    MintedBeneficiaryResult,
    ResolvedContactDTO,
)


def mint_keyed_pseudonym(block_id: str, awc_id: str, source_child_ref: str) -> str:
    """Derive a 12-hex-char keyed HMAC-SHA256 pseudonym under configurable PSEUDONYM_PREFIX."""
    settings = get_settings()
    msg = f"{block_id}:{awc_id}:{source_child_ref}".encode("utf-8")
    digest = hmac.new(
        settings.pseudonym_hmac_secret.encode("utf-8"),
        msg,
        hashlib.sha256,
    ).hexdigest()[:12].upper()
    return f"{settings.pseudonym_prefix}{digest}"


def project_beneficiary_detail(
    principal: Principal,
    beneficiary: Beneficiary,
    *,
    pii_row: BeneficiaryPii | None = None,
    contact: GuardianContact | None = None,
    consent_active: bool = False,
) -> BeneficiaryDetailProjection:
    """Project beneficiary detail according to the caller's RBAC role and PHC consent."""
    if principal.role == Role.CDPO:
        return BeneficiaryDetailPseudonymisedResponse(
            view="pseudonymised",
            pseudonym_id=beneficiary.pseudonym_id,
            awc_id=beneficiary.awc_id,
            village_lgd_code=beneficiary.village_lgd_code,
            sector_id=beneficiary.sector_id,
            block_id=beneficiary.block_id,
            district_id=beneficiary.district_id,
            sex=beneficiary.sex,
            dob_year=beneficiary.dob.year,
            migration_status=beneficiary.migration_status,
            school_going_flag=beneficiary.school_going_flag,
        )
    if principal.role == Role.PHC_MO:
        if not consent_active or pii_row is None:
            return BeneficiaryPhcConsentedResponse(
                view="phc_consented",
                pseudonym_id=beneficiary.pseudonym_id,
                awc_id=beneficiary.awc_id,
                village_lgd_code=beneficiary.village_lgd_code,
                sector_id=beneficiary.sector_id,
                block_id=beneficiary.block_id,
                sex=beneficiary.sex,
                consent_active=False,
                child_name=None,
                mother_name=None,
                guardian_phone=None,
                dob=None,
                clinical_summary="REDACTED",
            )
        return BeneficiaryPhcConsentedResponse(
            view="phc_consented",
            pseudonym_id=beneficiary.pseudonym_id,
            awc_id=beneficiary.awc_id,
            village_lgd_code=beneficiary.village_lgd_code,
            sector_id=beneficiary.sector_id,
            block_id=beneficiary.block_id,
            sex=beneficiary.sex,
            consent_active=True,
            child_name=decrypt_pii(pii_row.child_name_enc),
            mother_name=decrypt_pii(pii_row.mother_name_enc),
            guardian_phone=decrypt_pii(contact.phone_enc) if contact else None,
            dob=date.fromisoformat(decrypt_pii(pii_row.dob_enc)),
            clinical_summary=f"Consented referral record ({beneficiary.migration_status})",
        )
    if pii_row is None:
        raise HTTPException(status_code=404, detail="Beneficiary PII not found")
    return BeneficiaryDetailNamedResponse(
        view="named",
        pseudonym_id=beneficiary.pseudonym_id,
        source_child_ref=beneficiary.source_child_ref,
        awc_id=beneficiary.awc_id,
        village_lgd_code=beneficiary.village_lgd_code,
        sector_id=beneficiary.sector_id,
        block_id=beneficiary.block_id,
        district_id=beneficiary.district_id,
        sex=beneficiary.sex,
        dob=date.fromisoformat(decrypt_pii(pii_row.dob_enc)),
        migration_status=beneficiary.migration_status,
        school_going_flag=beneficiary.school_going_flag,
        child_name=decrypt_pii(pii_row.child_name_enc),
        mother_name=decrypt_pii(pii_row.mother_name_enc),
        guardian_phone=decrypt_pii(contact.phone_enc) if contact else None,
    )


def _validate_mint_scope(principal: Principal, dto: BeneficiaryMintDTO) -> None:
    if principal.role == Role.AWW and principal.awc_id != dto.awc_id:
        raise HTTPException(status_code=403, detail="AWW cannot mint outside assigned AWC")
    if principal.role == Role.ASHA and principal.village_lgd_code != dto.village_lgd_code:
        raise HTTPException(status_code=403, detail="ASHA cannot mint outside assigned village")
    if principal.role == Role.SUPERVISOR and principal.sector_id != dto.sector_id:
        raise HTTPException(status_code=403, detail="Supervisor cannot mint outside assigned sector")
    if principal.role == Role.CDPO and principal.block_id != dto.block_id:
        raise HTTPException(status_code=403, detail="CDPO cannot mint outside assigned block")


class IdentityService:
    """Real Identity Vault Minter implementing IdentityMintProtocol."""

    async def _generate_unique_pseudonym_id(
        self, db: AsyncSession, dto: BeneficiaryMintDTO
    ) -> str:
        prefix = get_settings().pseudonym_prefix
        candidate = mint_keyed_pseudonym(dto.block_id, dto.awc_id, dto.source_child_ref)
        existing = await db.scalar(
            select(Beneficiary.pseudonym_id).where(Beneficiary.pseudonym_id == candidate)
        )
        while existing is not None:
            candidate = f"{prefix}{uuid4().hex[:12].upper()}"
            existing = await db.scalar(
                select(Beneficiary.pseudonym_id).where(Beneficiary.pseudonym_id == candidate)
            )
        return candidate

    async def mint_beneficiary(
        self,
        db: AsyncSession | None,
        dto: BeneficiaryMintDTO,
        actor_id: str = "system",
        actor_principal: Principal | None = None,
    ) -> MintedBeneficiaryResult:
        if db is None:
            return MintedBeneficiaryResult(
                pseudonym_id=mint_keyed_pseudonym(dto.block_id, dto.awc_id, dto.source_child_ref),
                created_new=True,
            )

        await set_system_rls_context(db)
        try:
            await validate_mint_lgd_hierarchy_db(db, dto)
            if actor_principal is not None:
                _validate_mint_scope(actor_principal, dto)
            if dto.abha_raw:
                abha_hmac = hmac_abha(dto.abha_raw)
                existing_abha = await db.scalar(
                    select(AbhaToken).where(AbhaToken.abha_hmac_token == abha_hmac)
                )
                if existing_abha is not None:
                    await log_audit_event(
                        db,
                        actor_id=actor_id,
                        action="IDENTITY_MINT",
                        target_id=existing_abha.pseudonym_id,
                        payload={"awc_id": dto.awc_id, "created_new": False, "dedup": "abha_hmac"},
                    )
                    return MintedBeneficiaryResult(
                        pseudonym_id=existing_abha.pseudonym_id,
                        created_new=False,
                    )

            existing_ref = await db.scalar(
                select(Beneficiary).where(
                    Beneficiary.source_child_ref == dto.source_child_ref,
                    Beneficiary.awc_id == dto.awc_id,
                )
            )
            if existing_ref is not None:
                await log_audit_event(
                    db,
                    actor_id=actor_id,
                    action="IDENTITY_MINT",
                    target_id=existing_ref.pseudonym_id,
                    payload={"awc_id": dto.awc_id, "created_new": False, "dedup": "source_child_ref"},
                )
                return MintedBeneficiaryResult(
                    pseudonym_id=existing_ref.pseudonym_id,
                    created_new=False,
                )

            pseudonym_id = await self._generate_unique_pseudonym_id(db, dto)
            beneficiary = Beneficiary(
                pseudonym_id=pseudonym_id,
                source_child_ref=dto.source_child_ref,
                awc_id=dto.awc_id,
                village_lgd_code=dto.village_lgd_code,
                sector_id=dto.sector_id,
                block_id=dto.block_id,
                district_id=dto.district_id,
                sex=dto.sex,
                dob=dto.dob,
                migration_status=dto.migration_status,
                school_going_flag=dto.school_going_flag,
            )
            db.add(beneficiary)
            await db.flush()

            phonetic_name = compute_phonetic_surname(dto.mother_name or dto.child_name)
            pii_row = BeneficiaryPii(
                pseudonym_id=pseudonym_id,
                child_name_enc=encrypt_pii(dto.child_name).encode("utf-8"),
                mother_name_enc=encrypt_pii(dto.mother_name).encode("utf-8"),
                dob_enc=encrypt_pii(dto.dob.isoformat()).encode("utf-8"),
                village_lgd_code=dto.village_lgd_code,
                phonetic_surname=phonetic_name,
                dob_year=dto.dob.year,
            )
            db.add(pii_row)
            await db.flush()

            if dto.guardian_phone:
                from app.beneficiary.linking import ensure_household_account_link

                digits = re.sub(r"\D", "", dto.guardian_phone)
                last4 = digits[-4:] if len(digits) >= 4 else digits
                db.add(
                    GuardianContact(
                        contact_id=f"cnt-{uuid4().hex}",
                        pseudonym_id=pseudonym_id,
                        phone_enc=encrypt_pii(dto.guardian_phone).encode("utf-8"),
                        phone_last4=last4 or None,
                        preferred_locale="mr",
                    )
                )
                await ensure_household_account_link(
                    db,
                    pseudonym_id=pseudonym_id,
                    category=beneficiary.beneficiary_type,
                    guardian_phone=dto.guardian_phone,
                    relation="FAMILY",
                    preferred_locale="mr",
                )

            if dto.abha_raw:
                db.add(
                    AbhaToken(
                        token_id=f"abh-{uuid4().hex}",
                        pseudonym_id=pseudonym_id,
                        abha_hmac_token=hmac_abha(dto.abha_raw),
                        abha_display_enc=encrypt_pii(mask_abha_display(dto.abha_raw)).encode("utf-8"),
                    )
                )

            await log_audit_event(
                db,
                actor_id=actor_id,
                action="IDENTITY_MINT",
                target_id=pseudonym_id,
                payload={"awc_id": dto.awc_id, "created_new": True},
            )
            return MintedBeneficiaryResult(pseudonym_id=pseudonym_id, created_new=True)
        finally:
            if actor_principal is not None:
                await apply_rls_context(db, actor_principal)

    async def resolve_contact(
        self, db: AsyncSession | None, pseudonym_id: str
    ) -> ResolvedContactDTO:
        """Resolve guardian contact ephemerally at send time; Dev B's notifier must never persist phone outside pii_vault."""
        if db is None:
            return ResolvedContactDTO(
                pseudonym_id=pseudonym_id,
                phone="+919800000001",
                preferred_locale="mr",
            )
        await set_system_rls_context(db)
        contact = await db.scalar(
            select(GuardianContact).where(GuardianContact.pseudonym_id == pseudonym_id)
        )
        if contact is None:
            return ResolvedContactDTO(
                pseudonym_id=pseudonym_id,
                phone=None,
                preferred_locale="mr",
            )
        locale_val: Literal["en", "mr", "hi"] = (
            contact.preferred_locale if contact.preferred_locale in ("en", "mr", "hi") else "mr"  # type: ignore[assignment]
        )
        return ResolvedContactDTO(
            pseudonym_id=pseudonym_id,
            phone=decrypt_pii(contact.phone_enc),
            preferred_locale=locale_val,
        )

    async def get_beneficiary_detail(
        self,
        db: AsyncSession,
        principal: Principal,
        pseudonym_id: str,
    ) -> BeneficiaryDetailProjection:
        await apply_rls_context(db, principal)
        beneficiary = await db.scalar(
            select(Beneficiary).where(
                Beneficiary.pseudonym_id == pseudonym_id,
                Beneficiary.deleted_at.is_(None),
            )
        )
        if beneficiary is None:
            raise HTTPException(status_code=404, detail="Beneficiary not found")

        if principal.role == Role.CDPO:
            await log_audit_event(
                db,
                actor_id=principal.user_id,
                action="BENEFICIARY_PSEUDONYMISED_READ",
                target_id=pseudonym_id,
                payload={"role": principal.role.value},
            )
            await db.commit()
            return project_beneficiary_detail(principal, beneficiary)

        if principal.role == Role.PHC_MO:
            consented_row = (
                await db.execute(
                    select(BeneficiaryPii, ConsentGrant)
                    .join(
                        ConsentGrant,
                        ConsentGrant.pseudonym_id == BeneficiaryPii.pseudonym_id,
                    )
                    .where(
                        BeneficiaryPii.pseudonym_id == pseudonym_id,
                        ConsentGrant.phc_referral_sharing.is_(True),
                        *active_consent_filters(get_now()),
                    )
                    .order_by(ConsentGrant.granted_at.desc())
                    .limit(1)
                )
            ).first()

            if consented_row is None:
                await log_audit_event(
                    db,
                    actor_id=principal.user_id,
                    action="PII_READ_REDACTED_NO_CONSENT",
                    target_id=pseudonym_id,
                    payload={"role": principal.role.value, "consent_active": False},
                )
                await db.commit()
                return project_beneficiary_detail(
                    principal, beneficiary, consent_active=False
                )

            pii_row, _grant = consented_row
            contact = await db.scalar(
                select(GuardianContact).where(GuardianContact.pseudonym_id == pseudonym_id)
            )
            await log_audit_event(
                db,
                actor_id=principal.user_id,
                action="PII_READ_PHC_CONSENTED",
                target_id=pseudonym_id,
                payload={"role": principal.role.value, "consent_active": True},
            )
            await db.commit()
            return project_beneficiary_detail(
                principal,
                beneficiary,
                pii_row=pii_row,
                contact=contact,
                consent_active=True,
            )

        pii_row = await db.scalar(
            select(BeneficiaryPii).where(BeneficiaryPii.pseudonym_id == pseudonym_id)
        )
        if pii_row is None:
            raise HTTPException(status_code=404, detail="Beneficiary PII not found")
        contact = await db.scalar(
            select(GuardianContact).where(GuardianContact.pseudonym_id == pseudonym_id)
        )
        await log_audit_event(
            db,
            actor_id=principal.user_id,
            action="PII_READ",
            target_id=pseudonym_id,
            payload={"role": principal.role.value},
        )
        await db.commit()
        return project_beneficiary_detail(
            principal, beneficiary, pii_row=pii_row, contact=contact
        )

    async def list_beneficiaries(
        self,
        db: AsyncSession,
        principal: Principal,
        *,
        awc_id: str | None = None,
        beneficiary_type: str | None = None,
        status: str | None = None,
        include_deleted: bool = False,
        limit: int = 50,
        offset: int = 0,
    ) -> BeneficiaryListResponse:
        await apply_rls_context(db, principal)
        filters = [Beneficiary.merged_into_pseudonym_id.is_(None)]
        if principal.role == Role.AWW:
            filters.append(Beneficiary.awc_id == (principal.awc_id or ""))
        elif principal.role == Role.ASHA:
            if principal.village_lgd_code:
                filters.append(Beneficiary.village_lgd_code == principal.village_lgd_code)
            else:
                filters.append(Beneficiary.awc_id == (principal.awc_id or ""))
        elif principal.role == Role.SUPERVISOR:
            filters.append(Beneficiary.sector_id == (principal.sector_id or ""))
        elif principal.role == Role.CDPO:
            filters.append(Beneficiary.block_id == (principal.block_id or ""))
        elif principal.role == Role.PHC_MO:
            filters.append(
                exists(
                    select(CaseRecord.case_id).where(
                        CaseRecord.pseudonym_id == Beneficiary.pseudonym_id,
                        CaseRecord.phc_id == (principal.phc_id or ""),
                    )
                )
            )
        elif principal.role == Role.DPO and principal.district_id:
            filters.append(Beneficiary.district_id == principal.district_id)
        if not include_deleted:
            filters.append(Beneficiary.deleted_at.is_(None))
        if awc_id:
            filters.append(Beneficiary.awc_id == awc_id.strip())
        if beneficiary_type:
            filters.append(Beneficiary.beneficiary_type == beneficiary_type.strip())
        if status:
            filters.append(Beneficiary.status == status.strip())

        total = int(
            (
                await db.scalar(
                    select(func.count(Beneficiary.pseudonym_id)).where(*filters)
                )
            )
            or 0
        )
        rows = (
            await db.scalars(
                select(Beneficiary)
                .where(*filters)
                .order_by(Beneficiary.created_at.desc(), Beneficiary.pseudonym_id.asc())
                .limit(limit)
                .offset(offset)
            )
        ).all()

        if principal.role == Role.CDPO or not rows:
            return BeneficiaryListResponse(
                items=[project_beneficiary_detail(principal, b) for b in rows],
                total=total,
                limit=limit,
                offset=offset,
            )

        pids = [b.pseudonym_id for b in rows]
        pii_map: dict[str, BeneficiaryPii] = {
            p.pseudonym_id: p
            for p in (
                await db.scalars(
                    select(BeneficiaryPii).where(BeneficiaryPii.pseudonym_id.in_(pids))
                )
            ).all()
        }
        contact_map: dict[str, GuardianContact] = {
            c.pseudonym_id: c
            for c in (
                await db.scalars(
                    select(GuardianContact).where(GuardianContact.pseudonym_id.in_(pids))
                )
            ).all()
        }
        active_phc_pids: set[str] = set()
        if principal.role == Role.PHC_MO:
            active_phc_pids = await get_active_phc_consent_map(db, pids)

        items: list[BeneficiaryDetailProjection] = []
        for ben in rows:
            pii = pii_map.get(ben.pseudonym_id)
            contact = contact_map.get(ben.pseudonym_id)
            if principal.role == Role.PHC_MO:
                consented = ben.pseudonym_id in active_phc_pids and pii is not None and ben.deleted_at is None
                items.append(
                    project_beneficiary_detail(
                        principal,
                        ben,
                        pii_row=pii if consented else None,
                        contact=contact if consented else None,
                        consent_active=consented,
                    )
                )
            elif pii is not None and ben.deleted_at is None:
                items.append(
                    project_beneficiary_detail(
                        principal, ben, pii_row=pii, contact=contact
                    )
                )
            else:
                # Erased/deleted rows retain pseudonymised metadata only when include_deleted=True
                items.append(
                    BeneficiaryDetailPseudonymisedResponse(
                        view="pseudonymised",
                        pseudonym_id=ben.pseudonym_id,
                        awc_id=ben.awc_id,
                        village_lgd_code=ben.village_lgd_code,
                        sector_id=ben.sector_id,
                        block_id=ben.block_id,
                        district_id=ben.district_id,
                        sex=ben.sex,
                        dob_year=ben.dob.year,
                        migration_status=ben.migration_status,
                        school_going_flag=ben.school_going_flag,
                    )
                )
        return BeneficiaryListResponse(
            items=items,
            total=total,
            limit=limit,
            offset=offset,
        )

    async def update_beneficiary(
        self,
        db: AsyncSession,
        principal: Principal,
        pseudonym_id: str,
        req: BeneficiaryUpdateRequest,
    ) -> BeneficiaryDetailProjection:
        await apply_rls_context(db, principal)
        ben = await db.scalar(
            select(Beneficiary).where(
                Beneficiary.pseudonym_id == pseudonym_id,
                Beneficiary.deleted_at.is_(None),
            )
        )
        if ben is None:
            raise HTTPException(status_code=404, detail="Beneficiary not found")

        now = get_now()
        updated_fields: list[str] = []
        next_awc = req.awc_id or ben.awc_id
        next_village = req.village_lgd_code or ben.village_lgd_code
        next_sector = req.sector_id or ben.sector_id
        next_block = req.block_id or ben.block_id
        next_district = req.district_id or ben.district_id
        if any(
            v is not None
            for v in (
                req.awc_id,
                req.village_lgd_code,
                req.sector_id,
                req.block_id,
                req.district_id,
            )
        ):
            if principal.role == Role.AWW and principal.awc_id and next_awc != principal.awc_id:
                raise HTTPException(
                    status_code=403, detail="AWW cannot reassign beneficiary outside own AWC"
                )
            await validate_mint_lgd_hierarchy_db(
                db,
                BeneficiaryMintDTO(
                    source_child_ref=ben.source_child_ref,
                    awc_id=next_awc,
                    village_lgd_code=next_village,
                    sector_id=next_sector,
                    block_id=next_block,
                    district_id=next_district,
                    sex=ben.sex,
                    dob=ben.dob,
                    child_name="validation-placeholder",
                    mother_name="validation-placeholder",
                )
            )
            ben.awc_id = next_awc
            ben.village_lgd_code = next_village
            ben.sector_id = next_sector
            ben.block_id = next_block
            ben.district_id = next_district
            updated_fields.append("lgd_scope")

        if req.migration_status is not None:
            ben.migration_status = req.migration_status
            updated_fields.append("migration_status")
        if req.school_going_flag is not None:
            ben.school_going_flag = req.school_going_flag
            updated_fields.append("school_going_flag")
        if req.beneficiary_type is not None:
            ben.beneficiary_type = req.beneficiary_type
            updated_fields.append("beneficiary_type")
        if req.status is not None:
            ben.status = req.status
            if req.status == "AGED_OUT" and ben.aged_out_at is None:
                ben.aged_out_at = now
            updated_fields.append("status")
        if req.lactating_since is not None:
            ben.lactating_since = req.lactating_since
            updated_fields.append("lactating_since")
        if req.baby_pseudonym_id is not None:
            ben.baby_pseudonym_id = req.baby_pseudonym_id
            updated_fields.append("baby_pseudonym_id")
        ben.updated_at = now

        if principal.role != Role.CDPO and any(
            v is not None for v in (req.child_name, req.mother_name, req.guardian_phone)
        ):
            pii_row = await db.scalar(
                select(BeneficiaryPii).where(BeneficiaryPii.pseudonym_id == pseudonym_id)
            )
            if pii_row is not None:
                if req.child_name is not None:
                    pii_row.child_name_enc = encrypt_pii(req.child_name.strip()).encode("utf-8")
                    updated_fields.append("child_name")
                if req.mother_name is not None:
                    pii_row.mother_name_enc = encrypt_pii(req.mother_name.strip()).encode("utf-8")
                    pii_row.phonetic_surname = compute_phonetic_surname(req.mother_name)
                    updated_fields.append("mother_name")
                pii_row.village_lgd_code = ben.village_lgd_code
                pii_row.updated_at = now
            if req.guardian_phone is not None:
                contact = await db.scalar(
                    select(GuardianContact).where(GuardianContact.pseudonym_id == pseudonym_id)
                )
                clean_phone = req.guardian_phone.strip()
                last4 = clean_phone[-4:] if len(clean_phone) >= 4 else clean_phone
                if contact is None:
                    db.add(
                        GuardianContact(
                            contact_id=f"con-{uuid4().hex}",
                            pseudonym_id=pseudonym_id,
                            phone_enc=encrypt_pii(clean_phone).encode("utf-8"),
                            phone_last4=last4,
                            preferred_locale="mr",
                        )
                    )
                else:
                    contact.phone_enc = encrypt_pii(clean_phone).encode("utf-8")
                    contact.phone_last4 = last4
                updated_fields.append("guardian_phone")

        await log_audit_event(
            db,
            actor_id=principal.user_id,
            action="BENEFICIARY_UPDATED",
            target_id=pseudonym_id,
            payload={"role": principal.role.value, "updated_fields": updated_fields},
        )
        await db.commit()
        return await self.get_beneficiary_detail(db, principal, pseudonym_id)

    async def soft_delete_beneficiary(
        self,
        db: AsyncSession,
        principal: Principal,
        pseudonym_id: str,
    ) -> dict[str, str]:
        await apply_rls_context(db, principal)
        ben = await db.scalar(
            select(Beneficiary).where(
                Beneficiary.pseudonym_id == pseudonym_id,
                Beneficiary.deleted_at.is_(None),
            )
        )
        if ben is None:
            raise HTTPException(status_code=404, detail="Beneficiary not found")
        now = get_now()
        ben.deleted_at = now
        ben.status = "ARCHIVED"
        ben.updated_at = now
        await log_audit_event(
            db,
            actor_id=principal.user_id,
            action="BENEFICIARY_SOFT_DELETED",
            target_id=pseudonym_id,
            payload={"role": principal.role.value, "deleted_at": now.isoformat()},
        )
        await db.commit()
        return {
            "pseudonym_id": pseudonym_id,
            "status": "ARCHIVED",
            "deleted_at": now.isoformat(),
        }

    async def bind_beneficiary_ids(
        self,
        db: AsyncSession,
        principal: Principal,
        pseudonym_id: str,
        req: BeneficiaryIdsBindRequest,
    ) -> BeneficiaryIdsBindResponse:
        await apply_rls_context(db, principal)
        ben = await db.scalar(
            select(Beneficiary).where(
                Beneficiary.pseudonym_id == pseudonym_id,
                Beneficiary.deleted_at.is_(None),
            )
        )
        if ben is None:
            raise HTTPException(status_code=404, detail="Beneficiary not found")
        if principal.role == Role.CDPO:
            raise HTTPException(
                status_code=403,
                detail="CDPO cannot bind PII identifiers in pii_vault",
            )

        now = get_now()
        pii_row = await db.scalar(
            select(BeneficiaryPii).where(BeneficiaryPii.pseudonym_id == pseudonym_id)
        )
        if pii_row is None:
            raise HTTPException(status_code=404, detail="Beneficiary PII record not found")

        abha_masked: str | None = None
        if req.abha_id:
            ahmac = hmac_abha(req.abha_id)
            conflict = await db.scalar(
                select(AbhaToken).where(
                    AbhaToken.abha_hmac_token == ahmac,
                    AbhaToken.pseudonym_id != pseudonym_id,
                )
            )
            if conflict is not None:
                raise HTTPException(
                    status_code=409,
                    detail="ABHA identifier is already bound to another beneficiary",
                )
            abha_masked = mask_abha_display(req.abha_id)
            existing_abha = await db.scalar(
                select(AbhaToken).where(AbhaToken.pseudonym_id == pseudonym_id)
            )
            if existing_abha is None:
                db.add(
                    AbhaToken(
                        token_id=f"abh-{uuid4().hex}",
                        pseudonym_id=pseudonym_id,
                        abha_hmac_token=ahmac,
                        abha_display_enc=encrypt_pii(abha_masked).encode("utf-8"),
                    )
                )
            else:
                existing_abha.abha_hmac_token = ahmac
                existing_abha.abha_display_enc = encrypt_pii(abha_masked).encode("utf-8")

        if req.aadhaar_number:
            pii_row.aadhaar_hmac_token = hmac_aadhaar(req.aadhaar_number)
            pii_row.aadhaar_last4 = mask_aadhaar_last4(req.aadhaar_number)
            pii_row.ekyc_verified_at = now
        pii_row.updated_at = now

        await log_audit_event(
            db,
            actor_id=principal.user_id,
            action="BENEFICIARY_IDS_BOUND",
            target_id=pseudonym_id,
            payload={
                "abha_bound": bool(req.abha_id),
                "aadhaar_bound": bool(req.aadhaar_number),
                "aadhaar_last4": pii_row.aadhaar_last4,
            },
        )
        await db.commit()
        return BeneficiaryIdsBindResponse(
            pseudonym_id=pseudonym_id,
            abha_masked=abha_masked,
            aadhaar_last4=pii_row.aadhaar_last4,
            ekyc_verified_at=pii_row.ekyc_verified_at,
        )

    async def erase_beneficiary_dpdp(
        self,
        db: AsyncSession,
        principal: Principal,
        pseudonym_id: str,
        req: DpdpErasureRequestPayload,
    ) -> DpdpErasureResponse:
        await apply_rls_context(db, principal)
        ben = await db.scalar(
            select(Beneficiary).where(Beneficiary.pseudonym_id == pseudonym_id)
        )
        if ben is None:
            raise HTTPException(status_code=404, detail="Beneficiary not found")

        now = get_now()
        erasure_id = f"DPDP-{uuid4().hex[:10].upper()}"
        erasure_req = DpdpErasureRequest(
            erasure_id=erasure_id,
            pseudonym_id=pseudonym_id,
            requested_by=principal.user_id,
            requested_role=principal.role.value,
            reason=req.reason.strip(),
            status="COMPLETED",
            requested_at=now,
            executed_at=now,
        )
        db.add(erasure_req)

        # Crypto-shred pii_vault under system context after caller RLS ownership verified
        await set_system_rls_context(db)
        scrubbed_count = 0
        pii_row = await db.scalar(
            select(BeneficiaryPii).where(BeneficiaryPii.pseudonym_id == pseudonym_id)
        )
        if pii_row is not None:
            pii_row.child_name_enc = encrypt_pii("[DPDP-ERASED]").encode("utf-8")
            pii_row.mother_name_enc = encrypt_pii("[DPDP-ERASED]").encode("utf-8")
            pii_row.father_name_enc = None
            pii_row.address_enc = None
            pii_row.phonetic_surname = None
            pii_row.aadhaar_hmac_token = None
            pii_row.aadhaar_last4 = None
            pii_row.frs_embedding_hash = None
            pii_row.updated_at = now
            scrubbed_count += 1

        del_contacts = await db.execute(
            delete(GuardianContact).where(GuardianContact.pseudonym_id == pseudonym_id)
        )
        del_abha = await db.execute(
            delete(AbhaToken).where(AbhaToken.pseudonym_id == pseudonym_id)
        )
        scrubbed_count += int(del_contacts.rowcount or 0) + int(del_abha.rowcount or 0)

        grants = (
            await db.scalars(
                select(ConsentGrant).where(ConsentGrant.pseudonym_id == pseudonym_id)
            )
        ).all()
        for grant in grants:
            grant.status = "ERASED"
            grant.phc_referral_sharing = False
            grant.abdm_record_sync = False
            grant.sms_notifications = False
            if grant.dpdp_erasure_requested_at is None:
                grant.dpdp_erasure_requested_at = now
            grant.dpdp_erased_at = now
            if grant.revoked_at is None:
                grant.revoked_at = now
            scrubbed_count += 1

        ben.deleted_at = now
        ben.status = "ERASED"
        ben.updated_at = now

        await log_audit_event(
            db,
            actor_id=principal.user_id,
            action="DPDP_ERASURE_COMPLETED",
            target_id=pseudonym_id,
            payload={
                "erasure_id": erasure_id,
                "reason": req.reason.strip(),
                "anonymized_vault_rows": scrubbed_count,
            },
        )
        await db.commit()
        return DpdpErasureResponse(
            erasure_id=erasure_id,
            pseudonym_id=pseudonym_id,
            status="COMPLETED",
            requested_at=now,
            executed_at=now,
            anonymized_vault_rows=scrubbed_count,
        )

    async def clear_vault_for_reseed(self, db: AsyncSession) -> None:
        """Clear pii_vault tables before a full deterministic synthetic cohort re-seed."""
        await set_system_rls_context(db)
        await db.execute(delete(AbhaToken))
        await db.execute(delete(ConsentGrant))
        await db.execute(delete(GuardianContact))
        await db.execute(delete(BeneficiaryPii))

    async def mint_beneficiaries_bulk(
        self,
        db: AsyncSession,
        items: list[tuple[str, BeneficiaryMintDTO, str | None]],
        *,
        actor_id: str = "seed_gadchiroli",
        chunk_size: int = 2000,
    ) -> int:
        """Fast batch insert into clinical_core.beneficiaries + encrypted pii_vault tables."""
        await set_system_rls_context(db)
        ben_rows: list[dict] = []
        pii_rows: list[dict] = []
        contact_rows: list[dict] = []
        abha_rows: list[dict] = []
        seen_abha: set[str] = set()

        for pid, dto, created_at in items:
            ben_rows.append(
                {
                    "pseudonym_id": pid,
                    "source_child_ref": dto.source_child_ref,
                    "awc_id": dto.awc_id,
                    "village_lgd_code": dto.village_lgd_code,
                    "sector_id": dto.sector_id,
                    "block_id": dto.block_id,
                    "district_id": dto.district_id,
                    "sex": dto.sex,
                    "dob": dto.dob,
                    "migration_status": dto.migration_status,
                    "school_going_flag": dto.school_going_flag,
                    "created_at": created_at,
                }
            )
            pii_rows.append(
                {
                    "pseudonym_id": pid,
                    "child_name_enc": encrypt_pii(dto.child_name).encode("utf-8"),
                    "mother_name_enc": encrypt_pii(dto.mother_name).encode("utf-8"),
                    "dob_enc": encrypt_pii(dto.dob.isoformat()).encode("utf-8"),
                    "village_lgd_code": dto.village_lgd_code,
                    "phonetic_surname": compute_phonetic_surname(dto.mother_name or dto.child_name),
                    "dob_year": dto.dob.year,
                    "created_at": created_at,
                }
            )
            if dto.guardian_phone:
                digits = re.sub(r"\D", "", dto.guardian_phone)
                last4 = digits[-4:] if len(digits) >= 4 else digits
                contact_rows.append(
                    {
                        "contact_id": f"cnt-{uuid4().hex}",
                        "pseudonym_id": pid,
                        "phone_enc": encrypt_pii(dto.guardian_phone).encode("utf-8"),
                        "phone_last4": last4 or None,
                        "preferred_locale": "mr",
                    }
                )
            if dto.abha_raw:
                ahmac = hmac_abha(dto.abha_raw)
                if ahmac not in seen_abha:
                    seen_abha.add(ahmac)
                    abha_rows.append(
                        {
                            "token_id": f"abh-{uuid4().hex}",
                            "pseudonym_id": pid,
                            "abha_hmac_token": ahmac,
                            "abha_display_enc": encrypt_pii(
                                mask_abha_display(dto.abha_raw)
                            ).encode("utf-8"),
                            "created_at": created_at,
                        }
                    )

        for start in range(0, len(ben_rows), chunk_size):
            await db.execute(
                text(
                    """
                    INSERT INTO clinical_core.beneficiaries (
                        pseudonym_id, source_child_ref, awc_id, village_lgd_code,
                        sector_id, block_id, district_id, sex, dob,
                        migration_status, school_going_flag, created_at
                    ) VALUES (
                        :pseudonym_id, :source_child_ref, :awc_id, :village_lgd_code,
                        :sector_id, :block_id, :district_id, :sex, :dob,
                        :migration_status, :school_going_flag, :created_at
                    )
                    """
                ),
                ben_rows[start : start + chunk_size],
            )
            await db.execute(
                text(
                    """
                    INSERT INTO pii_vault.beneficiary_pii (
                        pseudonym_id, child_name_enc, mother_name_enc, dob_enc,
                        village_lgd_code, phonetic_surname, dob_year, created_at
                    ) VALUES (
                        :pseudonym_id, :child_name_enc, :mother_name_enc, :dob_enc,
                        :village_lgd_code, :phonetic_surname, :dob_year, :created_at
                    )
                    """
                ),
                pii_rows[start : start + chunk_size],
            )

        for start in range(0, len(contact_rows), chunk_size):
            await db.execute(
                text(
                    """
                    INSERT INTO pii_vault.guardian_contacts (
                        contact_id, pseudonym_id, phone_enc, phone_last4, preferred_locale
                    ) VALUES (
                        :contact_id, :pseudonym_id, :phone_enc, :phone_last4, :preferred_locale
                    )
                    """
                ),
                contact_rows[start : start + chunk_size],
            )

        for start in range(0, len(abha_rows), chunk_size):
            await db.execute(
                text(
                    """
                    INSERT INTO pii_vault.abha_tokens (
                        token_id, pseudonym_id, abha_hmac_token, abha_display_enc, created_at
                    ) VALUES (
                        :token_id, :pseudonym_id, :abha_hmac_token, :abha_display_enc, :created_at
                    )
                    """
                ),
                abha_rows[start : start + chunk_size],
            )

        await log_audit_event(
            db,
            actor_id=actor_id,
            action="IDENTITY_BULK_SEED",
            target_id="gadchiroli-cohort",
            payload={"count": len(ben_rows)},
        )
        return len(ben_rows)
