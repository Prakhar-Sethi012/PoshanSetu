from typing import Any

from fastapi import APIRouter, Body, Depends, HTTPException
from pydantic import ValidationError
from sqlalchemy.ext.asyncio import AsyncSession

from app.fhir.parser import FhirRchParser
from app.fhir.service import FhirService
from app.shared.auth_stub import ClinicalCarePrincipal, RequireAnyAuthenticated
from app.shared.db import get_db
from app.shared.fhir_dto import MaternalBirthRecordDTO

router = APIRouter(tags=["fhir"])

_fhir_service = FhirService()
_rch_parser = FhirRchParser()


@router.get("/status", dependencies=[RequireAnyAuthenticated])
async def fhir_status() -> dict[str, str]:
    return {"status": "ok", "module": "fhir"}


@router.get("/cases/{case_id}/referral-bundle")
async def export_referral_bundle(
    case_id: str,
    principal: ClinicalCarePrincipal,
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    return await _fhir_service.get_referral_bundle(db, principal, case_id)


@router.get("/cases/{case_id}/discharge-bundle")
async def export_discharge_bundle(
    case_id: str,
    principal: ClinicalCarePrincipal,
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    return await _fhir_service.get_discharge_bundle(db, principal, case_id)


@router.post("/parse-rch-bundle", response_model=list[MaternalBirthRecordDTO])
async def parse_rch_bundle_endpoint(
    principal: ClinicalCarePrincipal,
    bundle_json: dict[str, Any] = Body(...),
) -> list[MaternalBirthRecordDTO]:
    try:
        return _rch_parser.parse_rch_bundle(bundle_json)
    except (ValueError, ValidationError, KeyError) as exc:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid RCH/U-WIN FHIR Bundle: {exc}",
        ) from exc
