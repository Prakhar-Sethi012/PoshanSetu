from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.identity.schemas import (
    BeneficiaryDetailProjection,
    BeneficiaryIdsBindRequest,
    BeneficiaryIdsBindResponse,
    BeneficiaryListResponse,
    BeneficiaryUpdateRequest,
    DpdpErasureRequestPayload,
    DpdpErasureResponse,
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
    "/beneficiaries",
    response_model=BeneficiaryListResponse,
)
async def list_beneficiaries(
    principal: ClinicalCarePrincipal,
    awc_id: str | None = Query(default=None),
    beneficiary_type: str | None = Query(default=None),
    status: str | None = Query(default=None),
    include_deleted: bool = Query(default=False),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: AsyncSession = Depends(get_db),
) -> BeneficiaryListResponse:
    return await _identity_service.list_beneficiaries(
        db,
        principal,
        awc_id=awc_id,
        beneficiary_type=beneficiary_type,
        status=status,
        include_deleted=include_deleted,
        limit=limit,
        offset=offset,
    )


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


@router.patch(
    "/beneficiaries/{pseudonym_id}",
    response_model=BeneficiaryDetailProjection,
)
async def update_beneficiary(
    pseudonym_id: str,
    payload: BeneficiaryUpdateRequest,
    principal: FieldAndCdpoPrincipal,
    db: AsyncSession = Depends(get_db),
) -> BeneficiaryDetailProjection:
    return await _identity_service.update_beneficiary(
        db, principal, pseudonym_id, payload
    )


@router.delete("/beneficiaries/{pseudonym_id}")
async def soft_delete_beneficiary(
    pseudonym_id: str,
    principal: FieldAndCdpoPrincipal,
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    return await _identity_service.soft_delete_beneficiary(
        db, principal, pseudonym_id
    )


@router.post(
    "/beneficiaries/{pseudonym_id}/ids",
    response_model=BeneficiaryIdsBindResponse,
)
async def bind_beneficiary_ids(
    pseudonym_id: str,
    payload: BeneficiaryIdsBindRequest,
    principal: FieldAndCdpoPrincipal,
    db: AsyncSession = Depends(get_db),
) -> BeneficiaryIdsBindResponse:
    return await _identity_service.bind_beneficiary_ids(
        db, principal, pseudonym_id, payload
    )


@router.post(
    "/beneficiaries/{pseudonym_id}/erase",
    response_model=DpdpErasureResponse,
)
async def erase_beneficiary_dpdp(
    pseudonym_id: str,
    payload: DpdpErasureRequestPayload,
    principal: FieldAndCdpoPrincipal,
    db: AsyncSession = Depends(get_db),
) -> DpdpErasureResponse:
    return await _identity_service.erase_beneficiary_dpdp(
        db, principal, pseudonym_id, payload
    )
