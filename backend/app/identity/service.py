from datetime import date
import hashlib
import hmac
import re
from typing import Literal
from uuid import uuid4
from fastapi import HTTPException
from sqlalchemy import delete, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.identity.crypto import (
    compute_phonetic_surname,
    decrypt_pii,
    encrypt_pii,
    hmac_abha,
    mask_abha_display,
)
from app.identity.lgd_registry import validate_mint_lgd_hierarchy
from app.identity.models import (
    AbhaToken,
    Beneficiary,
    BeneficiaryPii,
    ConsentGrant,
    GuardianContact,
)
from app.identity.schemas import (
    BeneficiaryDetailNamedResponse,
    BeneficiaryDetailProjection,
    BeneficiaryDetailPseudonymisedResponse,
    BeneficiaryPhcConsentedResponse,
)
from app.shared.audit_stub import log_audit_event
from app.shared.auth_stub import Principal, apply_rls_context, set_system_rls_context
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

        validate_mint_lgd_hierarchy(dto)
        if actor_principal is not None:
            _validate_mint_scope(actor_principal, dto)

        await set_system_rls_context(db)
        try:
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
            select(Beneficiary).where(Beneficiary.pseudonym_id == pseudonym_id)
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
                        ConsentGrant.status == "ACTIVE",
                        ConsentGrant.phc_referral_sharing.is_(True),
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
