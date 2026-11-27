from __future__ import annotations

from datetime import date
from functools import lru_cache
from typing import Any

from fastapi import APIRouter

from app.quality.centre_analytics import AwcQualityScoreResult, compute_awc_quality_scores
from app.quality.evaluator import QualityEvaluationResult, evaluate_measurement_quality
from app.quality.longitudinal import PriorMeasurement
from app.quality.validators import QualityEvaluateApiRequest
from app.quality.who_lms import get_compressed_lms_bundle
from app.shared.clock import get_now

router = APIRouter(tags=["quality"])


@lru_cache(maxsize=2)
def _cached_gadchiroli_awc_scores(reference_date: date) -> list[AwcQualityScoreResult]:
    from scripts.seed_gadchiroli import generate_gadchiroli_dataset

    ds = generate_gadchiroli_dataset(reference_date=reference_date, seed=42)
    awc_sector_map = {a.awc_id: a.sector_id for a in ds.awcs}
    return compute_awc_quality_scores(
        measurements=ds.measurements,
        awc_sector_map=awc_sector_map,
        reference_date=reference_date,
    )


@router.get("/status")
async def quality_status() -> dict[str, str]:
    return {"module": "quality", "status": "ok"}


@router.get("/who-lms-bundle")
async def who_lms_bundle() -> dict[str, Any]:
    return get_compressed_lms_bundle()


@router.post("/evaluate", response_model=QualityEvaluationResult)
async def evaluate_quality(payload: QualityEvaluateApiRequest) -> QualityEvaluationResult:
    priors = [PriorMeasurement(**item) for item in payload.prior_valid_measurements]
    return evaluate_measurement_quality(
        payload=payload,
        prior_valid_measurements=priors,
        reference_today=get_now().date(),
    )


@router.get("/awc-scores", response_model=list[AwcQualityScoreResult])
async def get_awc_scores() -> list[AwcQualityScoreResult]:
    return _cached_gadchiroli_awc_scores(get_now().date())


@router.get("/scale-drift-alerts", response_model=list[AwcQualityScoreResult])
async def get_scale_drift_alerts() -> list[AwcQualityScoreResult]:
    scores = _cached_gadchiroli_awc_scores(get_now().date())
    return [s for s in scores if s.scale_drift_alert]
