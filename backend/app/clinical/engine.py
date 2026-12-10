from __future__ import annotations

from datetime import date, datetime, timedelta
from typing import Literal
from pydantic import BaseModel, Field, field_validator, model_validator

from app.clinical.longitudinal_trends import (
    PostDischargeContext,
    PriorClinicalVisit,
    evaluate_longitudinal_trends,
)
from app.clinical.protocol_2023 import evaluate_child_protocol_2023, normalize_oedema_grade
from app.quality.evaluator import evaluate_measurement_quality
from app.quality.longitudinal import PriorMeasurement
from app.quality.validators import MeasurementInput, compute_age_months
from app.shared.clinical_dto import EvaluatedMeasurementDTO
from app.shared.clock import get_now
from app.shared.enums import CareLevel, ClinicalFlag, EvaluationSourceType, QualityStatus

_IST_OFFSET = timedelta(hours=5, minutes=30)


def effective_local_today(now_utc: datetime | None = None) -> date:
    """Return today's date allowing IST (+05:30) client dates during UTC evening overlap."""
    ref = now_utc or get_now()
    return max(ref.date(), (ref + _IST_OFFSET).date())

_ID_PATTERN = r"^[A-Za-z0-9_.:-]+$"


class ClinicalMeasurementRequest(MeasurementInput):
    pseudonym_id: str
    awc_id: str
    village_lgd_code: str
    measurement_id: str
    danger_signs: list[str] = Field(default_factory=list)
    temperature_c: float | None = None
    appetite_consumed_g: float | None = None
    appetite_test_passed: bool | None = None
    prior_visits: list[PriorClinicalVisit] = Field(default_factory=list)
    post_discharge: PostDischargeContext | None = None


class ClinicalEvaluateApiRequest(ClinicalMeasurementRequest):
    """HTTP API schema for POST /api/v1/clinical/evaluate with strict domain bounds."""

    pseudonym_id: str = Field(min_length=3, max_length=64, pattern=_ID_PATTERN)
    awc_id: str = Field(min_length=3, max_length=64, pattern=_ID_PATTERN)
    village_lgd_code: str = Field(min_length=3, max_length=32, pattern=_ID_PATTERN)
    measurement_id: str = Field(min_length=2, max_length=64, pattern=_ID_PATTERN)
    sex: Literal["M", "F"]
    weight_kg: float = Field(ge=0.3, le=60.0)
    height_cm: float | None = Field(default=None, ge=30.0, le=150.0)
    muac_cm: float | None = Field(default=None, ge=5.0, le=30.0)
    temperature_c: float | None = Field(default=None, ge=30.0, le=45.0)
    appetite_consumed_g: float | None = Field(default=None, ge=0.0, le=500.0)
    oedema_grade: str = "NONE"

    @field_validator("oedema_grade", mode="before")
    @classmethod
    def _normalize_oedema_grade(cls, value: str | None) -> str:
        return normalize_oedema_grade(value)

    @model_validator(mode="after")
    def _validate_clinical_dates_and_age(self) -> "ClinicalEvaluateApiRequest":
        today = effective_local_today()
        if self.measurement_date > today:
            raise ValueError("measurement_date cannot be in the future")
        if self.dob > self.measurement_date:
            raise ValueError("dob cannot be after measurement_date")
        _, age_months = compute_age_months(self.dob, self.measurement_date)
        if age_months < 0.0 or age_months > 72.0:
            raise ValueError("age_months must be between 0 and 72 months")
        return self


def evaluate_clinical_measurement(
    request: ClinicalMeasurementRequest,
    reference_today: date | None = None,
    ingested_at: datetime | None = None,
) -> EvaluatedMeasurementDTO:
    """Run Quality Guardian first; execute Tier 1 Clinical Engine ONLY when QualityStatus.VALID."""
    now_utc = ingested_at or get_now()
    today = reference_today or now_utc.date()

    prior_quality = [
        PriorMeasurement(
            measurement_date=p.measurement_date,
            weight_kg=p.weight_kg,
            height_cm=p.height_cm,
        )
        for p in request.prior_visits
    ]
    q_res = evaluate_measurement_quality(
        payload=request,
        prior_valid_measurements=prior_quality,
        reference_today=today,
    )

    # Strict Quality Gate: non-VALID rows produce zero clinical flags and route to PENDING_REMEASURE
    if q_res.quality_status != QualityStatus.VALID:
        return EvaluatedMeasurementDTO(
            pseudonym_id=request.pseudonym_id,
            awc_id=request.awc_id,
            village_lgd_code=request.village_lgd_code,
            source_type=EvaluationSourceType.MEASUREMENT,
            source_record_id=request.measurement_id,
            measurement_id=request.measurement_id,
            measurement_date=request.measurement_date,
            ingested_at=now_utc,
            quality_status=q_res.quality_status,
            validation_error_codes=q_res.validation_error_codes,
            biv_root_cause=q_res.biv_root_cause,
            whz=q_res.zscores.whz if q_res.zscores else None,
            waz=q_res.zscores.waz if q_res.zscores else None,
            haz=q_res.zscores.haz if q_res.zscores else None,
            baz=q_res.zscores.baz if q_res.zscores else None,
            tier1_flags=[],
            care_level=CareLevel.ROUTINE_AWC,
            danger_signs=[],
            oedema_grade=request.oedema_grade,
            appetite_test_passed=None,
            requires_express_lane=False,
        )

    assert q_res.zscores is not None
    _, age_months = compute_age_months(request.dob, request.measurement_date)

    proto = evaluate_child_protocol_2023(
        age_months=age_months,
        weight_kg=request.weight_kg,
        whz=q_res.zscores.whz,
        waz=q_res.zscores.waz,
        haz=q_res.zscores.haz,
        muac_cm=request.muac_cm,
        oedema_grade=request.oedema_grade,
        feeding_difficulty_flag=request.feeding_difficulty_flag,
        danger_signs=request.danger_signs,
        temperature_c=request.temperature_c,
        appetite_consumed_g=request.appetite_consumed_g,
        appetite_test_passed=request.appetite_test_passed,
    )

    trends = evaluate_longitudinal_trends(
        current_date=request.measurement_date,
        current_weight_kg=request.weight_kg,
        current_whz=q_res.zscores.whz,
        current_muac_cm=request.muac_cm,
        age_months=age_months,
        oedema_grade=request.oedema_grade,
        prior_visits=request.prior_visits,
        post_discharge=request.post_discharge,
    )

    merged_flags = list(proto.tier1_flags)
    if trends.flags:
        if ClinicalFlag.NORMAL in merged_flags:
            merged_flags.remove(ClinicalFlag.NORMAL)
        for flag in trends.flags:
            if flag not in merged_flags:
                merged_flags.append(flag)

    care_level = proto.care_level
    requires_express = proto.requires_express_lane

    if trends.upgrade_to_express_lane:
        requires_express = True
        care_level = CareLevel.EXPRESS_LANE_NRC
    elif trends.recommended_care_level == CareLevel.AT_RISK_EARLY_WARNING and care_level == CareLevel.ROUTINE_AWC:
        care_level = CareLevel.AT_RISK_EARLY_WARNING

    return EvaluatedMeasurementDTO(
        pseudonym_id=request.pseudonym_id,
        awc_id=request.awc_id,
        village_lgd_code=request.village_lgd_code,
        source_type=EvaluationSourceType.MEASUREMENT,
        source_record_id=request.measurement_id,
        measurement_id=request.measurement_id,
        measurement_date=request.measurement_date,
        ingested_at=now_utc,
        quality_status=q_res.quality_status,
        validation_error_codes=q_res.validation_error_codes,
        biv_root_cause=q_res.biv_root_cause,
        whz=q_res.zscores.whz,
        waz=q_res.zscores.waz,
        haz=q_res.zscores.haz,
        baz=q_res.zscores.baz,
        tier1_flags=merged_flags,
        care_level=care_level,
        danger_signs=proto.danger_signs,
        oedema_grade=request.oedema_grade,
        appetite_test_passed=proto.appetite_test_passed,
        requires_express_lane=requires_express,
    )
