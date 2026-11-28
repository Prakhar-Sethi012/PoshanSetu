from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.consent.schemas import (
    ConsentGrantResponse,
    ConsentHistoryResponse,
    InitiateOtpRequest,
    InitiateOtpResponse,
    OfflineWitnessConsentRequest,
    VerifyOtpRequest,
)
from app.consent.service import ConsentService
from app.shared.auth_stub import Principal, require_role
from app.shared.db import get_db
from app.shared.enums import Role

router = APIRouter(tags=["consent"])
_consent_service = ConsentService()


@router.get("/status", dependencies=[Depends(require_role())])
async def consent_status() -> dict[str, str]:
    return {"module": "consent", "status": "ready"}


@router.post("/initiate-otp", response_model=InitiateOtpResponse)
async def initiate_otp(
    payload: InitiateOtpRequest,
    principal: Principal = Depends(
        require_role(Role.AWW, Role.ASHA, Role.SUPERVISOR, Role.CDPO, Role.PHC_MO)
    ),
    db: AsyncSession = Depends(get_db),
) -> InitiateOtpResponse:
    return await _consent_service.initiate_otp(db, principal, payload)


@router.post("/verify", response_model=ConsentGrantResponse)
async def verify_otp(
    payload: VerifyOtpRequest,
    principal: Principal = Depends(
        require_role(Role.AWW, Role.ASHA, Role.SUPERVISOR, Role.CDPO, Role.PHC_MO)
    ),
    db: AsyncSession = Depends(get_db),
) -> ConsentGrantResponse:
    return await _consent_service.verify_otp(db, principal, payload)


@router.post("/offline-witness", response_model=ConsentGrantResponse)
async def offline_witness(
    payload: OfflineWitnessConsentRequest,
    principal: Principal = Depends(
        require_role(Role.AWW, Role.ASHA, Role.SUPERVISOR, Role.CDPO)
    ),
    db: AsyncSession = Depends(get_db),
) -> ConsentGrantResponse:
    return await _consent_service.record_offline_witness(db, principal, payload)


@router.post("/{consent_id}/revoke", response_model=ConsentGrantResponse)
async def revoke_consent(
    consent_id: str,
    principal: Principal = Depends(
        require_role(Role.AWW, Role.ASHA, Role.SUPERVISOR, Role.CDPO, Role.PHC_MO)
    ),
    db: AsyncSession = Depends(get_db),
) -> ConsentGrantResponse:
    return await _consent_service.revoke_consent(db, principal, consent_id)


@router.get("/{pseudonym_id}", response_model=ConsentHistoryResponse)
async def get_consent_history(
    pseudonym_id: str,
    principal: Principal = Depends(
        require_role(Role.AWW, Role.ASHA, Role.SUPERVISOR, Role.CDPO, Role.PHC_MO)
    ),
    db: AsyncSession = Depends(get_db),
) -> ConsentHistoryResponse:
    return await _consent_service.get_consent_history(db, principal, pseudonym_id)
