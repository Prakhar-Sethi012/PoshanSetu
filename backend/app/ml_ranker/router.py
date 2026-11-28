from __future__ import annotations

from typing import Any
from fastapi import APIRouter, Depends

from app.ml_ranker.features import ChildMlFeatures, FEATURE_NAMES
from app.ml_ranker.scorer import MlRankResult, get_tier2_mode, score_child_ml
from app.ml_ranker.trainer import MODEL_ARTIFACT_PATH, MODEL_VERSION, load_or_train_tier2_bundle
from app.shared.auth_stub import require_role
from app.shared.enums import Role

router = APIRouter(tags=["ml"])


@router.get("/status", dependencies=[Depends(require_role())])
async def ml_status() -> dict[str, str]:
    return {"module": "ml_ranker", "status": "ok", "mode": get_tier2_mode()}


@router.post(
    "/score",
    response_model=MlRankResult,
    dependencies=[Depends(require_role(Role.AWW, Role.SUPERVISOR, Role.PHC_MO, Role.CDPO))],
)
async def score_beneficiary(payload: ChildMlFeatures) -> MlRankResult:
    return score_child_ml(payload)


@router.post(
    "/batch-score",
    response_model=list[MlRankResult],
    dependencies=[Depends(require_role(Role.AWW, Role.SUPERVISOR, Role.PHC_MO, Role.CDPO))],
)
async def batch_score_beneficiaries(payload: list[ChildMlFeatures]) -> list[MlRankResult]:
    results = [score_child_ml(item) for item in payload]
    return sorted(
        results,
        key=lambda r: r.priority_rank_score if r.priority_rank_score is not None else -1.0,
        reverse=True,
    )


@router.get(
    "/model-info",
    dependencies=[Depends(require_role(Role.SUPERVISOR, Role.PHC_MO, Role.CDPO, Role.DPO))],
)
async def model_info() -> dict[str, Any]:
    bundle = load_or_train_tier2_bundle()
    return {
        "model_version": bundle.get("model_version", MODEL_VERSION),
        "mode": get_tier2_mode(),
        "feature_names": list(FEATURE_NAMES),
        "artifact_exists": MODEL_ARTIFACT_PATH.exists(),
        "artifact_path": str(MODEL_ARTIFACT_PATH),
        "training_rows": bundle.get("training_rows"),
        "training_seconds": bundle.get("training_seconds"),
    }
