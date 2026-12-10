from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.clinical.engine import effective_local_today
from app.quality.centre_analytics import AwcQualityScoreResult
from app.quality.evaluator import QualityEvaluationResult, evaluate_measurement_quality
from app.quality.live_queries import query_live_awc_quality_scores
from app.quality.validators import QualityEvaluateApiRequest
from app.quality.who_lms import get_compressed_lms_bundle
from app.shared.auth_stub import (
    DistrictQualityAlertsPrincipal,
    QualityDashboardPrincipal,
    RequireAllDomainRoles,
    RequireAnyAuthenticated,
    RequireClinicalCare,
)
from app.shared.clock import get_now
from app.shared.db import get_db

router = APIRouter(tags=["quality"])


@router.get("/status", dependencies=[RequireAnyAuthenticated])
async def quality_status() -> dict[str, str]:
    return {"status": "ok", "module": "quality"}


@router.get(
    "/who-lms-bundle",
    dependencies=[RequireAllDomainRoles],
)
async def who_lms_bundle() -> dict[str, Any]:
    return get_compressed_lms_bundle()


@router.post(
    "/evaluate",
    response_model=QualityEvaluationResult,
    dependencies=[RequireClinicalCare],
)
async def evaluate_quality(payload: QualityEvaluateApiRequest) -> QualityEvaluationResult:
    return evaluate_measurement_quality(
        payload=payload,
        prior_valid_measurements=payload.prior_valid_measurements,
        reference_today=effective_local_today(),
    )


@router.get("/awc-scores", response_model=list[AwcQualityScoreResult])
async def get_awc_scores(
    principal: QualityDashboardPrincipal,
    db: AsyncSession = Depends(get_db),
) -> list[AwcQualityScoreResult]:
    return await query_live_awc_quality_scores(db, principal, get_now().date())


@router.get("/scale-drift-alerts", response_model=list[AwcQualityScoreResult])
async def get_scale_drift_alerts(
    principal: DistrictQualityAlertsPrincipal,
    db: AsyncSession = Depends(get_db),
) -> list[AwcQualityScoreResult]:
    scores = await query_live_awc_quality_scores(db, principal, get_now().date())
    return [s for s in scores if s.scale_drift_alert]
