from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.identity.schemas import (
    BeneficiaryDetailNamedResponse,
    BeneficiaryDetailPseudonymisedResponse,
    BeneficiaryPhcConsentedResponse,
)
from app.identity.service import IdentityService
from app.shared.auth_stub import Principal, require_role
from app.shared.db import get_db
from app.shared.enums import Role
from app.shared.identity_stub import BeneficiaryMintDTO, MintedBeneficiaryResult

router = APIRouter(tags=["identity"])
splink_router = APIRouter(tags=["splink"])

_identity_service = IdentityService()


@router.get("/status")
async def identity_status() -> dict[str, str]:
    return {"module": "identity", "status": "ready"}


@router.post("/mint", response_model=MintedBeneficiaryResult)
async def mint_beneficiary(
    dto: BeneficiaryMintDTO,
    principal: Principal = Depends(
        require_role(Role.AWW, Role.ASHA, Role.SUPERVISOR, Role.CDPO)
    ),
    db: AsyncSession = Depends(get_db),
) -> MintedBeneficiaryResult:
    result = await _identity_service.mint_beneficiary(
        db, dto, actor_id=principal.user_id, actor_principal=principal
    )
    await db.commit()
    return result


@router.get(
    "/beneficiaries/{pseudonym_id}",
    response_model=(
        BeneficiaryDetailNamedResponse
        | BeneficiaryDetailPseudonymisedResponse
        | BeneficiaryPhcConsentedResponse
    ),
)
async def get_beneficiary_detail(
    pseudonym_id: str,
    principal: Principal = Depends(
        require_role(
            Role.AWW,
            Role.ASHA,
            Role.SUPERVISOR,
            Role.CDPO,
            Role.PHC_MO,
        )
    ),
    db: AsyncSession = Depends(get_db),
):
    return await _identity_service.get_beneficiary_detail(db, principal, pseudonym_id)


@splink_router.get("/status")
async def splink_status() -> dict[str, str]:
    return {"module": "splink", "status": "stub"}
