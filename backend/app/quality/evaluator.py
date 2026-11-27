from __future__ import annotations

from collections.abc import Sequence
from datetime import date
from pydantic import BaseModel, Field

from app.quality.biv import check_biv
from app.quality.longitudinal import PriorMeasurement, check_longitudinal
from app.quality.validators import MeasurementInput, validate_structural
from app.quality.who_lms import WhoZScoreResult, calculate_who_zscores
from app.shared.enums import BivRootCause, QualityStatus


class QualityEvaluationResult(BaseModel):
    quality_status: QualityStatus
    validation_error_codes: list[str] = Field(default_factory=list)
    biv_root_cause: BivRootCause | None = None
    biv_action_hint: str | None = None
    longitudinal_flags: list[str] = Field(default_factory=list)
    zscores: WhoZScoreResult | None = None


def evaluate_measurement_quality(
    payload: MeasurementInput,
    prior_valid_measurements: Sequence[PriorMeasurement] = (),
    reference_today: date | None = None,
) -> QualityEvaluationResult:
    """Unified Quality Guardian gatekeeper: Structural -> WHO LMS -> BIV -> Longitudinal."""
    struct = validate_structural(payload, reference_today=reference_today)
    if not struct.passed:
        return QualityEvaluationResult(
            quality_status=QualityStatus.FLAGGED_STRUCTURAL,
            validation_error_codes=struct.error_codes,
        )

    zscores = calculate_who_zscores(
        sex=payload.sex,
        weight_kg=payload.weight_kg,
        height_cm=payload.height_cm,
        posture=payload.posture,
        dob=payload.dob,
        measurement_date=payload.measurement_date,
    )

    biv = check_biv(zscores)
    if not biv.passed:
        return QualityEvaluationResult(
            quality_status=QualityStatus.FLAGGED_BIV,
            validation_error_codes=biv.error_codes,
            biv_root_cause=biv.biv_root_cause,
            biv_action_hint=biv.biv_action_hint,
            zscores=zscores,
        )

    long_res = check_longitudinal(payload, prior_valid_measurements)
    if long_res.hard_failed:
        return QualityEvaluationResult(
            quality_status=QualityStatus.FLAGGED_LONGITUDINAL,
            validation_error_codes=long_res.error_codes,
            longitudinal_flags=long_res.longitudinal_flags,
            zscores=zscores,
        )

    return QualityEvaluationResult(
        quality_status=QualityStatus.VALID,
        longitudinal_flags=long_res.longitudinal_flags,
        zscores=zscores,
    )
