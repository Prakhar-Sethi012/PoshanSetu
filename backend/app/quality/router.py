from __future__ import annotations

from datetime import date
from functools import lru_cache
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.quality.centre_analytics import AwcQualityScoreResult, compute_awc_quality_scores
from app.quality.evaluator import QualityEvaluationResult, evaluate_measurement_quality
from app.quality.live_queries import query_live_awc_quality_scores
from app.quality.longitudinal import PriorMeasurement
from app.quality.validators import QualityEvaluateApiRequest
from app.quality.who_lms import get_compressed_lms_bundle
from app.shared.auth_stub import Principal, require_role
from app.shared.clock import get_now
from app.shared.db import get_db
from app.shared.enums import Role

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


@router.get("/status", dependencies=[Depends(require_role())])
async def quality_status() -> dict[str, str]:
    return {"module": "quality", "status": "ok"}


@router.get(
    "/who-lms-bundle",
    dependencies=[
        Depends(
            require_role(
                Role.AWW, Role.ASHA, Role.SUPERVISOR, Role.CDPO, Role.PHC_MO, Role.DPO
            )
        )
    ],
)
async def who_lms_bundle() -> dict[str, Any]:
    return get_compressed_lms_bundle()


@router.post(
    "/evaluate",
    response_model=QualityEvaluationResult,
    dependencies=[
        Depends(require_role(Role.AWW, Role.ASHA, Role.SUPERVISOR, Role.CDPO, Role.PHC_MO))
    ],
)
async def evaluate_quality(payload: QualityEvaluateApiRequest) -> QualityEvaluationResult:
    priors = [PriorMeasurement(**item) for item in payload.prior_valid_measurements]
    return evaluate_measurement_quality(
        payload=payload,
        prior_valid_measurements=priors,
        reference_today=get_now().date(),
    )


@router.get("/awc-scores", response_model=list[AwcQualityScoreResult])
async def get_awc_scores(
    principal: Principal = Depends(
        require_role(Role.AWW, Role.SUPERVISOR, Role.CDPO, Role.DPO)
    ),
    db: AsyncSession | None = Depends(get_db),
) -> list[AwcQualityScoreResult]:
    session = db if isinstance(db, AsyncSession) else None
    today = get_now().date()
    if session is not None:
        return await query_live_awc_quality_scores(session, principal, today)
    if get_settings().env != "demo":
        raise HTTPException(status_code=503, detail="Database session required")
    return _cached_gadchiroli_awc_scores(today)


@router.get("/scale-drift-alerts", response_model=list[AwcQualityScoreResult])
async def get_scale_drift_alerts(
    principal: Principal = Depends(
        require_role(Role.SUPERVISOR, Role.CDPO, Role.DPO)
    ),
    db: AsyncSession | None = Depends(get_db),
) -> list[AwcQualityScoreResult]:
    session = db if isinstance(db, AsyncSession) else None
    today = get_now().date()
    if session is not None:
        scores = await query_live_awc_quality_scores(session, principal, today)
        return [s for s in scores if s.scale_drift_alert]
    if get_settings().env != "demo":
        raise HTTPException(status_code=503, detail="Database session required")
    scores = _cached_gadchiroli_awc_scores(today)
    return [s for s in scores if s.scale_drift_alert]
