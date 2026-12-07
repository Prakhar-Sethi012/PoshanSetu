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
from app.ml_ranker.protocol_actions import ProtocolActionItem, map_shap_drivers_to_actions
from app.ml_ranker.trainer import MODEL_VERSION, load_or_train_tier2_bundle
from app.shared.clinical_dto import EvaluatedMeasurementDTO


class MlRankResult(BaseModel):
    pseudonym_id: str
    priority_rank_score: float | None = None
    referral_dropout_prob: float | None = None
    shap_reasons: list[str] = Field(default_factory=list)
    recommended_protocol_actions: list[ProtocolActionItem] = Field(default_factory=list)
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


def _extract_positive_shap_matrix(model: Any, explainer: Any | None, X: np.ndarray) -> np.ndarray:
    if explainer is not None:
        vals = explainer.shap_values(X)
        if isinstance(vals, list):
            return np.asarray(vals[-1], dtype=np.float64)
        arr = np.asarray(vals, dtype=np.float64)
        if arr.ndim == 3:
            return arr[:, :, -1]
        return arr
    # Exact native LightGBM C++ TreeSHAP (last column is bias)
    contrib = np.asarray(model.predict(X, pred_contrib=True), dtype=np.float64)
    return contrib[:, :-1]


def _extract_positive_shap_vector(model: Any, explainer: Any | None, X: np.ndarray) -> np.ndarray:
    return _extract_positive_shap_matrix(model, explainer, X)[0]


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
        return "High-risk maternal history (Anaemia)"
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


def _predict_probs_and_shap(model: Any, X: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Compute calibrated probabilities and TreeSHAP attributions in a single pred_contrib=True pass."""
    booster = getattr(model, "booster_", None)
    if booster is not None:
        contrib = np.asarray(booster.predict(X, pred_contrib=True), dtype=np.float64)
    else:
        contrib = np.asarray(model.predict(X, pred_contrib=True), dtype=np.float64)
    logits = np.clip(np.sum(contrib, axis=1), -40.0, 40.0)
    probs = 1.0 / (1.0 + np.exp(-logits))
    return probs, contrib[:, :-1]


def _build_ranked_results(features_list: list[ChildMlFeatures]) -> list[MlRankResult]:
    """Score a batch of feature vectors using one vectorized model + TreeSHAP pass."""
    if not features_list:
        return []
    mode = get_tier2_mode()
    if mode == "off":
        return [
            MlRankResult(
                pseudonym_id=item.pseudonym_id,
                priority_rank_score=None,
                referral_dropout_prob=None,
                shap_reasons=[],
                recommended_protocol_actions=[],
                model_version=MODEL_VERSION,
                mode="off",
            )
            for item in features_list
        ]

    bundle = load_or_train_tier2_bundle()
    det_model = bundle["deterioration_model"]
    drop_model = bundle["dropout_model"]
    model_version = bundle.get("model_version", MODEL_VERSION)

    X = np.asarray([item.to_feature_vector() for item in features_list], dtype=np.float64)
    det_probs, det_shaps = _predict_probs_and_shap(det_model, X)
    drop_probs, drop_shaps = _predict_probs_and_shap(drop_model, X)
    combined_shaps = 0.65 * det_shaps + 0.35 * drop_shaps

    results: list[MlRankResult] = []
    n_features = len(FEATURE_NAMES)
    for row_idx, features in enumerate(features_list):
        det_prob = float(det_probs[row_idx])
        drop_prob = float(drop_probs[row_idx])
        priority_rank_score = round(
            min(100.0, max(0.0, (0.65 * det_prob + 0.35 * drop_prob) * 100.0)), 1
        )
        dropout_prob_rounded = round(min(1.0, max(0.0, drop_prob)), 4)

        row_shap = combined_shaps[row_idx]
        positive_pairs = [
            (float(row_shap[i]), FEATURE_NAMES[i])
            for i in range(n_features)
            if row_shap[i] > 0.0
        ]
        if not positive_pairs:
            positive_pairs = [
                (abs(float(row_shap[i])), FEATURE_NAMES[i]) for i in range(n_features)
            ]
        positive_pairs.sort(key=lambda pair: pair[0], reverse=True)
        top_feature_keys = [name for _, name in positive_pairs[:3]]
        top_reasons = [_format_shap_reason(name, features) for name in top_feature_keys]
        recommended_actions = map_shap_drivers_to_actions(top_feature_keys)

        results.append(
            MlRankResult(
                pseudonym_id=features.pseudonym_id,
                priority_rank_score=priority_rank_score,
                referral_dropout_prob=dropout_prob_rounded,
                shap_reasons=top_reasons,
                recommended_protocol_actions=recommended_actions,
                model_version=model_version,
                mode=mode,
            )
        )
    return results


def score_child_ml(features: ChildMlFeatures) -> MlRankResult:
    """Run read-only Tier 2 LightGBM + SHAP inference governed by TIER2_MODEL_ENABLED."""
    return _build_ranked_results([features])[0]


def score_batch_ml(features_list: list[ChildMlFeatures]) -> list[MlRankResult]:
    """Score and sort a batch of child feature vectors with deterministic SHAP-to-MoHFW mapping."""
    return sorted(
        _build_ranked_results(features_list),
        key=lambda r: r.priority_rank_score if r.priority_rank_score is not None else -1.0,
        reverse=True,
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
