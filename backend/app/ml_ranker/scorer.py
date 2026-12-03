from __future__ import annotations

from functools import lru_cache
from typing import Any, Literal

import numpy as np
from pydantic import BaseModel, Field

from app.core.config import get_settings

try:
    import shap  # type: ignore[import-untyped]
except ImportError:  # pragma: no cover
    shap = None

from app.ml_ranker.features import ChildMlFeatures, FEATURE_NAMES
from app.ml_ranker.trainer import MODEL_VERSION, load_or_train_tier2_bundle
from app.shared.clinical_dto import EvaluatedMeasurementDTO


class MlRankResult(BaseModel):
    pseudonym_id: str
    priority_rank_score: float | None = None
    referral_dropout_prob: float | None = None
    shap_reasons: list[str] = Field(default_factory=list)
    model_version: str = MODEL_VERSION
    mode: str = "shadow_only"


_RUNTIME_TIER2_MODE_OVERRIDE: Literal["off", "shadow_only", "active"] | None = None


def set_tier2_mode(mode: Literal["off", "shadow_only", "active"] | None) -> None:
    """Set or clear runtime Tier 2 mode override without mutating .env on disk."""
    global _RUNTIME_TIER2_MODE_OVERRIDE
    _RUNTIME_TIER2_MODE_OVERRIDE = mode


def get_tier2_mode() -> Literal["off", "shadow_only", "active"]:
    if _RUNTIME_TIER2_MODE_OVERRIDE is not None:
        return _RUNTIME_TIER2_MODE_OVERRIDE
    raw = get_settings().tier2_model_enabled.strip().lower()
    if raw in {"off", "false", "0", "disabled"}:
        return "off"
    if raw in {"active", "true", "1", "on"}:
        return "active"
    return "shadow_only"


@lru_cache(maxsize=1)
def _get_explainers() -> tuple[Any, Any] | None:
    if shap is None:
        return None
    bundle = load_or_train_tier2_bundle()
    return (
        shap.TreeExplainer(bundle["deterioration_model"]),
        shap.TreeExplainer(bundle["dropout_model"]),
    )


def _extract_positive_shap_vector(model: Any, explainer: Any | None, X: np.ndarray) -> np.ndarray:
    if explainer is not None:
        vals = explainer.shap_values(X)
        if isinstance(vals, list):
            arr = np.asarray(vals[-1], dtype=np.float64)
            return arr[0]
        arr = np.asarray(vals, dtype=np.float64)
        if arr.ndim == 3:
            return arr[0, :, -1]
        return arr[0]
    # Exact native LightGBM C++ TreeSHAP (last column is bias)
    contrib = np.asarray(model.predict(X, pred_contrib=True), dtype=np.float64)
    return contrib[0, :-1]


def _format_shap_reason(feature_name: str, features: ChildMlFeatures) -> str:
    if feature_name == "whz":
        return f"Low WHZ ({features.whz:+.2f} SD)"
    if feature_name == "waz":
        return f"Low WAZ ({features.waz:+.2f} SD)"
    if feature_name == "haz":
        return f"Stunted HAZ ({features.haz:+.2f} SD)"
    if feature_name == "age_months":
        return f"High-vulnerability age ({features.age_months:.0f} months)"
    if feature_name == "whz_velocity_30d":
        return f"WHZ dropped {features.whz_velocity_30d:+.2f} SD in 30d"
    if feature_name == "weight_velocity_30d":
        return f"Poor weight velocity ({features.weight_velocity_30d:+.2f} kg/mo)"
    if feature_name == "consecutive_faltering_months":
        return f"{features.consecutive_faltering_months} consecutive faltering months"
    if feature_name == "prior_missed_followups":
        return f"{features.prior_missed_followups} prior missed follow-ups"
    if feature_name == "prior_nrc_discharge_flag":
        return "Prior NRC discharge relapse window"
    if feature_name == "birth_lbw_flag":
        return "Low birth weight (<2.5 kg) history"
    if feature_name == "maternal_anaemia_flag":
        return "Maternal anaemia risk factor"
    if feature_name == "is_migrant_flag":
        return "Migrant household (high referral dropout risk)"
    if feature_name == "awc_quality_score":
        return f"Low AWC quality score ({features.awc_quality_score:.0f}/100)"
    if feature_name == "distance_to_phc_km":
        return f"Long distance to PHC ({features.distance_to_phc_km:.1f} km)"
    if feature_name == "sex_binary":
        return "Sex-stratified growth-risk profile"
    if feature_name == "monsoon_season_flag":
        return "Monsoon access barrier to PHC"
    return f"Elevated risk on {feature_name}"


def score_child_ml(features: ChildMlFeatures) -> MlRankResult:
    """Run read-only Tier 2 LightGBM + SHAP inference governed by TIER2_MODEL_ENABLED."""
    mode = get_tier2_mode()
    if mode == "off":
        return MlRankResult(
            pseudonym_id=features.pseudonym_id,
            priority_rank_score=None,
            referral_dropout_prob=None,
            shap_reasons=[],
            model_version=MODEL_VERSION,
            mode="off",
        )

    bundle = load_or_train_tier2_bundle()
    det_model = bundle["deterioration_model"]
    drop_model = bundle["dropout_model"]
    explainers = _get_explainers()
    det_exp, drop_exp = explainers if explainers is not None else (None, None)

    X = np.asarray([features.to_feature_vector()], dtype=np.float64)
    det_prob = float(det_model.predict_proba(X)[0, 1])
    drop_prob = float(drop_model.predict_proba(X)[0, 1])

    priority_rank_score = round(min(100.0, max(0.0, (0.65 * det_prob + 0.35 * drop_prob) * 100.0)), 1)
    dropout_prob_rounded = round(min(1.0, max(0.0, drop_prob)), 4)

    det_shap = _extract_positive_shap_vector(det_model, det_exp, X)
    drop_shap = _extract_positive_shap_vector(drop_model, drop_exp, X)
    combined_shap = 0.65 * det_shap + 0.35 * drop_shap

    positive_pairs = [
        (float(combined_shap[i]), FEATURE_NAMES[i])
        for i in range(len(FEATURE_NAMES))
        if combined_shap[i] > 0.0
    ]
    if not positive_pairs:
        positive_pairs = [
            (abs(float(combined_shap[i])), FEATURE_NAMES[i]) for i in range(len(FEATURE_NAMES))
        ]
    positive_pairs.sort(key=lambda pair: pair[0], reverse=True)
    top_reasons = [_format_shap_reason(name, features) for _, name in positive_pairs[:3]]

    return MlRankResult(
        pseudonym_id=features.pseudonym_id,
        priority_rank_score=priority_rank_score,
        referral_dropout_prob=dropout_prob_rounded,
        shap_reasons=top_reasons,
        model_version=bundle.get("model_version", MODEL_VERSION),
        mode=mode,
    )


def enrich_evaluated_dto_with_ml(
    dto: EvaluatedMeasurementDTO,
    features: ChildMlFeatures,
) -> EvaluatedMeasurementDTO:
    """Attach read-only Tier 2 ML metadata without ever mutating Tier 1 clinical fields."""
    ml_res = score_child_ml(features)
    return dto.model_copy(
        update={
            "ml_priority_score": ml_res.priority_rank_score,
            "referral_dropout_prob": ml_res.referral_dropout_prob,
            "shap_reasons": ml_res.shap_reasons,
        }
    )
