from datetime import date
import hashlib
from typing import Literal, Protocol
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession


class BeneficiaryMintDTO(BaseModel):
    source_child_ref: str
    awc_id: str
    village_lgd_code: str
    sector_id: str
    block_id: str
    district_id: str
    sex: str
    dob: date
    child_name: str
    mother_name: str
    guardian_phone: str | None = None
    abha_raw: str | None = None
    migration_status: str = "RESIDENT"
    school_going_flag: bool = False


class MintedBeneficiaryResult(BaseModel):
    pseudonym_id: str
    created_new: bool


class ResolvedContactDTO(BaseModel):
    pseudonym_id: str
    phone: str | None = None
    preferred_locale: Literal["en", "mr", "hi"] = "mr"


class IdentityMintProtocol(Protocol):
    async def mint_beneficiary(
        self, db: AsyncSession | None, dto: BeneficiaryMintDTO
    ) -> MintedBeneficiaryResult: ...

    async def resolve_contact(
        self, db: AsyncSession | None, pseudonym_id: str
    ) -> ResolvedContactDTO:
        """Resolve guardian contact ephemerally at send time; Dev B's notifier must never persist phone outside pii_vault."""
        ...


class StubIdentityMinter:
    """Dev B calls this in seed_gadchiroli.py and ingestion so Dev B never touches pii_vault directly."""

    async def mint_beneficiary(
        self, db: AsyncSession | None, dto: BeneficiaryMintDTO
    ) -> MintedBeneficiaryResult:
        raw = f"{dto.block_id}:{dto.source_child_ref}".encode("utf-8")
        digest = hashlib.sha256(raw).hexdigest()[:6].upper()
        return MintedBeneficiaryResult(
            pseudonym_id=f"PS-GDC-{digest}",
            created_new=True,
        )

    async def resolve_contact(
        self, db: AsyncSession | None, pseudonym_id: str
    ) -> ResolvedContactDTO:
        """Resolve a deterministic mock contact for stub mode; Dev B's notifier calls this at send time and must never persist the returned phone outside pii_vault."""
        return ResolvedContactDTO(
            pseudonym_id=pseudonym_id,
            phone="+919800000001",
            preferred_locale="mr",
        )
