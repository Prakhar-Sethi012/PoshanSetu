from __future__ import annotations

from typing import Any, Literal
from fastapi import APIRouter, Body, Depends
from pydantic import BaseModel, ConfigDict

from app.ml_ranker.features import ChildMlFeatures, FEATURE_NAMES
from app.ml_ranker.scorer import MlRankResult, get_tier2_mode, score_child_ml, set_tier2_mode
from app.ml_ranker.trainer import MODEL_ARTIFACT_PATH, MODEL_VERSION, load_or_train_tier2_bundle
from app.shared.audit_stub import log_audit_event
from app.shared.auth_stub import (
    DistrictExecutivePrincipal,
    DistrictQualityAlertsPrincipal,
    RequireAnyAuthenticated,
    RequireClinicalLeadership,
    RequireMlScoring,
)
from app.shared.clock import get_now
from app.shared.db import get_db

router = APIRouter(tags=["ml"])


class MlToggleModeRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    mode: Literal["off", "shadow_only", "active"]


@router.get("/status", dependencies=[RequireAnyAuthenticated])
async def ml_status() -> dict[str, str]:
    return {"status": "ok", "module": "ml_ranker"}


@router.post(
    "/score",
    response_model=MlRankResult,
    dependencies=[RequireMlScoring],
)
async def score_beneficiary(payload: ChildMlFeatures) -> MlRankResult:
    return score_child_ml(payload)


@router.post(
    "/batch-score",
    response_model=list[MlRankResult],
    dependencies=[RequireMlScoring],
)
async def batch_score_beneficiaries(
    payload: list[ChildMlFeatures] = Body(..., min_length=1, max_length=500),
) -> list[MlRankResult]:
    results = [score_child_ml(item) for item in payload]
    return sorted(
        results,
        key=lambda r: r.priority_rank_score if r.priority_rank_score is not None else -1.0,
        reverse=True,
    )


@router.get(
    "/model-info",
    dependencies=[RequireClinicalLeadership],
)
async def model_info() -> dict[str, Any]:
    bundle = load_or_train_tier2_bundle()
    return {
        "model_version": bundle.get("model_version", MODEL_VERSION),
        "mode": get_tier2_mode(),
        "feature_names": list(FEATURE_NAMES),
        "artifact_exists": MODEL_ARTIFACT_PATH.exists(),
        "training_rows": bundle.get("training_rows"),
        "training_seconds": bundle.get("training_seconds"),
    }


@router.get("/evaluation-metrics")
async def evaluation_metrics(
    principal: DistrictQualityAlertsPrincipal,
) -> dict[str, Any]:
    """Return Tier 2 LightGBM evaluation metrics vs Tier-1 baseline without exposing artifact paths."""
    del principal
    bundle = load_or_train_tier2_bundle()
    return {
        "model_version": bundle.get("model_version", MODEL_VERSION),
        "mode": get_tier2_mode(),
        "feature_count": len(FEATURE_NAMES),
        "training_rows": bundle.get("training_rows"),
        "training_seconds": bundle.get("training_seconds"),
        "trained_at": bundle.get("trained_at"),
        "metrics": bundle.get("evaluation_metrics") or {},
    }


@router.post("/toggle-mode")
async def toggle_ml_mode(
    payload: MlToggleModeRequest,
    principal: DistrictExecutivePrincipal,
    db: Any = Depends(get_db),
) -> dict[str, Any]:
    """Switch Tier 2 ML scoring mode (off / shadow_only / active) with audit logging."""
    previous_mode = get_tier2_mode()
    set_tier2_mode(payload.mode)
    await log_audit_event(
        db,
        actor_id=principal.user_id,
        action="ML_TOGGLE_MODE",
        target_id=str(MODEL_VERSION),
        payload={"previous_mode": previous_mode, "new_mode": payload.mode},
    )
    await db.commit()
    return {
        "model_version": MODEL_VERSION,
        "previous_mode": previous_mode,
        "mode": payload.mode,
        "updated_by": principal.user_id,
        "updated_at": get_now().isoformat(),
    }
