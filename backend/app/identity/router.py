from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.identity.schemas import (
    BeneficiaryDetailProjection,
    IdentityMintRequest,
)
from app.identity.service import IdentityService
from app.identity.splink_router import splink_router
from app.shared.auth_stub import (
    ClinicalCarePrincipal,
    FieldAndCdpoPrincipal,
    RequireAnyAuthenticated,
)
from app.shared.db import get_db
from app.shared.identity_stub import MintedBeneficiaryResult

router = APIRouter(tags=["identity"])

_identity_service = IdentityService()


@router.get("/status", dependencies=[RequireAnyAuthenticated])
async def identity_status() -> dict[str, str]:
    return {"status": "ok", "module": "identity"}


@router.post("/mint", response_model=MintedBeneficiaryResult)
async def mint_beneficiary(
    dto: IdentityMintRequest,
    principal: FieldAndCdpoPrincipal,
    db: AsyncSession = Depends(get_db),
) -> MintedBeneficiaryResult:
    result = await _identity_service.mint_beneficiary(
        db, dto, actor_id=principal.user_id, actor_principal=principal
    )
    await db.commit()
    return result


@router.get(
    "/beneficiaries/{pseudonym_id}",
    response_model=BeneficiaryDetailProjection,
)
async def get_beneficiary_detail(
    pseudonym_id: str,
    principal: ClinicalCarePrincipal,
    db: AsyncSession = Depends(get_db),
) -> BeneficiaryDetailProjection:
    return await _identity_service.get_beneficiary_detail(db, principal, pseudonym_id)
