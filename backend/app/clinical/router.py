from __future__ import annotations

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from app.clinical.engine import ClinicalMeasurementRequest, evaluate_clinical_measurement
from app.clinical.maternal_newborn import (
    MaternalAncInput,
    NewbornBirthInput,
    evaluate_maternal_anc,
    evaluate_newborn_birth,
)
from app.clinical.protocol_2023 import evaluate_appetite_test
from app.shared.auth_stub import require_role
from app.shared.clinical_dto import EvaluatedMeasurementDTO
from app.shared.enums import Role

router = APIRouter(tags=["clinical"])

_CLINICAL_ROLES = (Role.AWW, Role.ASHA, Role.SUPERVISOR, Role.PHC_MO, Role.CDPO)


class AppetiteTestRequest(BaseModel):
    weight_kg: float
    age_months: float
    consumed_g: float


class AppetiteTestResponse(BaseModel):
    required_min_dose_g: float
    passed: bool


@router.get("/status", dependencies=[Depends(require_role())])
async def clinical_status() -> dict[str, str]:
    return {"module": "clinical", "status": "ok"}


@router.post(
    "/evaluate",
    response_model=EvaluatedMeasurementDTO,
    dependencies=[Depends(require_role(*_CLINICAL_ROLES))],
)
async def evaluate_measurement(payload: ClinicalMeasurementRequest) -> EvaluatedMeasurementDTO:
    return evaluate_clinical_measurement(payload)


@router.post(
    "/evaluate-maternal",
    response_model=EvaluatedMeasurementDTO,
    dependencies=[Depends(require_role(*_CLINICAL_ROLES))],
)
async def evaluate_maternal(payload: MaternalAncInput) -> EvaluatedMeasurementDTO:
    return evaluate_maternal_anc(payload)


@router.post(
    "/evaluate-birth",
    response_model=EvaluatedMeasurementDTO,
    dependencies=[Depends(require_role(*_CLINICAL_ROLES))],
)
async def evaluate_birth(payload: NewbornBirthInput) -> EvaluatedMeasurementDTO:
    return evaluate_newborn_birth(payload)


@router.post(
    "/appetite-test",
    response_model=AppetiteTestResponse,
    dependencies=[Depends(require_role(*_CLINICAL_ROLES))],
)
async def check_appetite_test(payload: AppetiteTestRequest) -> AppetiteTestResponse:
    min_dose, passed = evaluate_appetite_test(
        weight_kg=payload.weight_kg,
        age_months=payload.age_months,
        consumed_g=payload.consumed_g,
    )
    return AppetiteTestResponse(required_min_dose_g=min_dose, passed=passed)
