from fastapi import APIRouter, Body, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.consent.schemas import (
    ConsentGrantResponse,
    ConsentHistoryResponse,
    ConsentRevokeRequest,
    InitiateOtpRequest,
    InitiateOtpResponse,
    OfflineWitnessConsentRequest,
    VerifyOtpRequest,
)
from app.consent.service import ConsentService
from app.shared.auth_stub import (
    ConsentAccessPrincipal,
    FieldAndCdpoPrincipal,
    RequireAnyAuthenticated,
)
from app.shared.db import get_db

router = APIRouter(tags=["consent"])
_consent_service = ConsentService()


@router.get("/status", dependencies=[RequireAnyAuthenticated])
async def consent_status() -> dict[str, str]:
    return {"status": "ok", "module": "consent"}


@router.post("/initiate-otp", response_model=InitiateOtpResponse)
async def initiate_otp(
    payload: InitiateOtpRequest,
    principal: ConsentAccessPrincipal,
    db: AsyncSession = Depends(get_db),
) -> InitiateOtpResponse:
    return await _consent_service.initiate_otp(db, principal, payload)


@router.post("/verify", response_model=ConsentGrantResponse)
async def verify_otp(
    payload: VerifyOtpRequest,
    principal: ConsentAccessPrincipal,
    db: AsyncSession = Depends(get_db),
) -> ConsentGrantResponse:
    return await _consent_service.verify_otp(db, principal, payload)


@router.post("/offline-witness", response_model=ConsentGrantResponse)
async def offline_witness(
    payload: OfflineWitnessConsentRequest,
    principal: FieldAndCdpoPrincipal,
    db: AsyncSession = Depends(get_db),
) -> ConsentGrantResponse:
    return await _consent_service.record_offline_witness(db, principal, payload)


@router.post("/{consent_id}/revoke/initiate-otp", response_model=InitiateOtpResponse)
async def initiate_revoke_otp(
    consent_id: str,
    principal: ConsentAccessPrincipal,
    db: AsyncSession = Depends(get_db),
) -> InitiateOtpResponse:
    return await _consent_service.initiate_revoke_otp(db, principal, consent_id)


@router.post("/{consent_id}/revoke", response_model=ConsentGrantResponse)
async def revoke_consent(
    consent_id: str,
    principal: ConsentAccessPrincipal,
    payload: ConsentRevokeRequest | None = Body(default=None),
    db: AsyncSession = Depends(get_db),
) -> ConsentGrantResponse:
    return await _consent_service.revoke_consent(db, principal, consent_id, payload)


@router.post("/{consent_id}/renew", response_model=ConsentGrantResponse)
async def renew_consent(
    consent_id: str,
    principal: ConsentAccessPrincipal,
    db: AsyncSession = Depends(get_db),
) -> ConsentGrantResponse:
    return await _consent_service.renew_consent(db, principal, consent_id)


@router.get("/{pseudonym_id}", response_model=ConsentHistoryResponse)
async def get_consent_history(
    pseudonym_id: str,
    principal: ConsentAccessPrincipal,
    db: AsyncSession = Depends(get_db),
) -> ConsentHistoryResponse:
    return await _consent_service.get_consent_history(db, principal, pseudonym_id)
