from datetime import date
from typing import Protocol
from uuid import uuid4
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


class IdentityMintProtocol(Protocol):
    async def mint_beneficiary(
        self, db: AsyncSession | None, dto: BeneficiaryMintDTO
    ) -> MintedBeneficiaryResult: ...


class StubIdentityMinter:
    """Dev B calls this in seed_gadchiroli.py and ingestion so Dev B never touches pii_vault directly."""
    async def mint_beneficiary(
        self, db: AsyncSession | None, dto: BeneficiaryMintDTO
    ) -> MintedBeneficiaryResult:
        return MintedBeneficiaryResult(
            pseudonym_id=f"PS-GDC-{uuid4().hex[:6].upper()}",
            created_new=True,
        )
