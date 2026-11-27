from __future__ import annotations

from collections.abc import Sequence
from datetime import date
from pydantic import BaseModel, Field

from app.quality.validators import MeasurementInput


class PriorMeasurement(BaseModel):
    measurement_date: date
    weight_kg: float
    height_cm: float | None = None


class LongitudinalAssessment(BaseModel):
    hard_failed: bool = False
    error_codes: list[str] = Field(default_factory=list)
    longitudinal_flags: list[str] = Field(default_factory=list)


def check_longitudinal(
    current: MeasurementInput,
    prior_valid: Sequence[PriorMeasurement],
) -> LongitudinalAssessment:
    """Detect height shrinkage (>0.5cm), extreme monthly weight delta (>15%), and copy-paste streaks."""
    eligible = [p for p in prior_valid if p.measurement_date < current.measurement_date]
    if not eligible:
        return LongitudinalAssessment()

    ordered = sorted(eligible, key=lambda p: p.measurement_date)[-3:]
    prev = ordered[-1]

    error_codes: list[str] = []
    longitudinal_flags: list[str] = []
    hard_failed = False

    if (
        current.height_cm is not None
        and prev.height_cm is not None
        and (prev.height_cm - current.height_cm) > 0.5
    ):
        error_codes.append("ERR_HEIGHT_SHRINKAGE")
        longitudinal_flags.append("ERR_HEIGHT_SHRINKAGE")
        hard_failed = True

    delta_days = (current.measurement_date - prev.measurement_date).days
    if 15 <= delta_days <= 45 and prev.weight_kg > 0:
        pct_change = abs(current.weight_kg - prev.weight_kg) / prev.weight_kg
        if pct_change > 0.15:
            error_codes.append("ERR_EXTREME_WEIGHT_DELTA")
            longitudinal_flags.append("ERR_EXTREME_WEIGHT_DELTA")
            hard_failed = True

    # Zero-variance copy-paste streak: identical weight_kg AND height_cm across >= 2 consecutive weighings
    if (
        current.height_cm is not None
        and prev.height_cm is not None
        and abs(current.weight_kg - prev.weight_kg) < 1e-6
        and abs(current.height_cm - prev.height_cm) < 1e-6
        and delta_days >= 15
    ):
        longitudinal_flags.append("WARN_COPY_PASTE_STREAK")

    return LongitudinalAssessment(
        hard_failed=hard_failed,
        error_codes=error_codes,
        longitudinal_flags=longitudinal_flags,
    )
