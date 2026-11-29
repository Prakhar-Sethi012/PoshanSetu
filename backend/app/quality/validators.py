from __future__ import annotations

from datetime import date
import math
from pydantic import BaseModel, Field, model_validator

from app.shared.clock import get_now
from app.shared.enums import MeasurementSource

WHO_DAYS_PER_MONTH = 30.4375
MAX_AGE_DAYS = 1826


class MeasurementInput(BaseModel):
    """Pure input payload for Quality Guardian evaluation."""

    pseudonym_id: str | None = None
    awc_id: str | None = None
    sex: str
    dob: date
    measurement_date: date
    weight_kg: float
    height_cm: float | None = None
    posture: str | None = None
    muac_cm: float | None = None
    oedema_grade: str = "NONE"
    feeding_difficulty_flag: bool = False
    source: MeasurementSource = MeasurementSource.POSHAN_EXPORT


class PriorMeasurement(BaseModel):
    measurement_date: date
    weight_kg: float = Field(gt=0, le=60.0)
    height_cm: float | None = Field(default=None, ge=30.0, le=150.0)


class QualityEvaluateApiRequest(MeasurementInput):
    """API-facing request model enforcing age-gated MUAC (< 6m) and typed prior measurements."""

    prior_valid_measurements: list[PriorMeasurement] = Field(default_factory=list, max_length=120)

    @model_validator(mode="after")
    def _enforce_infant_muac_gate(self) -> "QualityEvaluateApiRequest":
        validate_infant_muac_gate(self)
        return self


class StructuralValidationResult(BaseModel):
    passed: bool
    error_codes: list[str] = Field(default_factory=list)
    age_days: int
    age_months: float


def compute_age_months(dob: date, measurement_date: date) -> tuple[int, float]:
    age_days = (measurement_date - dob).days
    return age_days, age_days / WHO_DAYS_PER_MONTH


def validate_infant_muac_gate(payload: MeasurementInput) -> None:
    """Pydantic helper: reject non-null MUAC for infants < 6 months with ValueError (HTTP 422 in FastAPI)."""
    age_days, age_months = compute_age_months(payload.dob, payload.measurement_date)
    if age_days >= 0 and age_months < 6.0 and payload.muac_cm is not None:
        raise ValueError(
            "ERR_MUAC_UNDER_6M: muac_cm must be null for infants < 6 months; "
            "use feeding_difficulty_flag, oedema_grade, WLZ, and weight velocity."
        )


def validate_structural(
    payload: MeasurementInput,
    reference_today: date | None = None,
) -> StructuralValidationResult:
    """Run structural, unit-trap, plausible-bound, and age-gated MUAC checks without mutating inputs."""
    today = reference_today or get_now().date()
    error_codes: list[str] = []

    age_days, age_months = compute_age_months(payload.dob, payload.measurement_date)

    if payload.measurement_date > today:
        error_codes.append("ERR_FUTURE_DATE")
    if payload.dob > payload.measurement_date:
        error_codes.append("ERR_DOB_AFTER_MEASUREMENT")
    elif age_days < 0 or age_days > MAX_AGE_DAYS or age_months >= 60.0:
        error_codes.append("ERR_AGE_OUT_OF_BOUNDS")

    if payload.sex.strip().upper() not in {"M", "F"}:
        error_codes.append("ERR_INVALID_SEX")

    w = payload.weight_kg
    h = payload.height_cm

    swapped_hw = (
        not math.isnan(w)
        and not math.isinf(w)
        and w > 45.0
        and h is not None
        and not math.isnan(h)
        and h < 25.0
    )
    unit_grams = (
        not swapped_hw
        and not math.isnan(w)
        and not math.isinf(w)
        and 40.0 < w < 30000.0
    )

    if swapped_hw:
        error_codes.append("ERR_SWAPPED_HW")
    elif unit_grams:
        error_codes.append("ERR_UNIT_GRAMS")
    elif math.isnan(w) or math.isinf(w) or w <= 0.5 or w > 40.0:
        error_codes.append("ERR_IMPLAUSIBLE_RANGE")

    if h is not None and not swapped_hw:
        if math.isnan(h) or math.isinf(h) or h < 35.0 or h > 130.0:
            if "ERR_IMPLAUSIBLE_RANGE" not in error_codes:
                error_codes.append("ERR_IMPLAUSIBLE_RANGE")

    if age_days >= 0 and age_months < 6.0 and payload.muac_cm is not None:
        error_codes.append("ERR_MUAC_UNDER_6M")

    return StructuralValidationResult(
        passed=len(error_codes) == 0,
        error_codes=error_codes,
        age_days=age_days,
        age_months=round(age_months, 2),
    )
