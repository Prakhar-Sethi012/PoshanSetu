from __future__ import annotations

from collections import defaultdict
from datetime import date
from functools import lru_cache
import hashlib
import hmac
from pathlib import Path
import random
import time
from typing import Any

import joblib
import lightgbm as lgb
import numpy as np
from sklearn.metrics import average_precision_score, f1_score, precision_score, recall_score

from app.ml_ranker.features import FEATURE_NAMES, extract_features_from_history
from app.quality.centre_analytics import compute_awc_quality_scores
from app.shared.clock import get_now
from app.shared.enums import QualityStatus
from scripts.seed_gadchiroli import generate_gadchiroli_dataset

MODEL_VERSION = "lgbm-gadchiroli-v1"
MODEL_ARTIFACT_PATH = Path(__file__).resolve().parents[2] / "data" / "models" / "tier2_lgbm_v1.joblib"


def _sigmoid(x: np.ndarray) -> np.ndarray:
    return 1.0 / (1.0 + np.exp(-np.clip(x, -20.0, 20.0)))


def _sha256_sidecar_path(artifact_path: Path) -> Path:
    return artifact_path.with_name(f"{artifact_path.name}.sha256")


def _compute_file_sha256(file_path: Path) -> str:
    h = hashlib.sha256()
    with file_path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def train_and_save_tier2_models(
    artifact_path: Path = MODEL_ARTIFACT_PATH,
    seed: int = 42,
) -> dict[str, Any]:
    """Train deterministic CPU-only LightGBM deterioration + referral dropout models."""
    t0 = time.perf_counter()
    random.seed(seed)
    np.random.seed(seed)

    ref_date = date(2026, 11, 27)
    ds = generate_gadchiroli_dataset(reference_date=ref_date, seed=seed)

    awc_sector_map = {a.awc_id: a.sector_id for a in ds.awcs}
    awc_scores = {
        s.awc_id: s.quality_score
        for s in compute_awc_quality_scores(ds.measurements, awc_sector_map, ref_date)
    }
    birth_by_child = {b.child_pseudonym_id: b.birth_weight_kg for b in ds.birth_records}
    mother_hb_by_child: dict[str, float] = {}
    maternal_hb_by_mother = {p.mother_pseudonym_id: p.hb_g_dl for p in ds.maternal_profiles}
    for link in ds.mother_child_links:
        if link.mother_pseudonym_id in maternal_hb_by_mother:
            mother_hb_by_child[link.child_pseudonym_id] = maternal_hb_by_mother[link.mother_pseudonym_id]
    nrc_pids = {h.pseudonym_id for h in ds.nrc_discharge_hooks}

    meas_by_child: dict[str, list[Any]] = defaultdict(list)
    for m in ds.measurements:
        if m.quality_status == QualityStatus.VALID.value:
            meas_by_child[m.pseudonym_id].append(m)

    feature_rows: list[list[float]] = []
    for child in ds.children:
        visits = sorted(meas_by_child.get(child.pseudonym_id, []), key=lambda m: m.measurement_date)
        if not visits:
            continue
        latest = visits[-1]
        priors = [(v.measurement_date, v.weight_kg, v.whz) for v in visits[:-1]]
        age_months = max(0.0, (latest.measurement_date - child.dob).days / 30.4375)

        feat = extract_features_from_history(
            pseudonym_id=child.pseudonym_id,
            sex=child.sex,
            age_months=age_months,
            measurement_date=latest.measurement_date,
            whz=latest.whz,
            waz=latest.waz,
            haz=latest.haz,
            current_weight_kg=latest.weight_kg,
            prior_weights_and_whz=priors,
            prior_missed_followups=(
                1 if (int(hashlib.sha256(child.pseudonym_id.encode("utf-8")).hexdigest()[:8], 16) % 5 == 0) else 0
            ),
            prior_nrc_discharge_flag=1 if child.pseudonym_id in nrc_pids else 0,
            birth_weight_kg=birth_by_child.get(child.pseudonym_id),
            maternal_hb_g_dl=mother_hb_by_child.get(child.pseudonym_id),
            migration_status=child.migration_status,
            awc_quality_score=awc_scores.get(child.awc_id, 85.0),
            village_lgd_code=child.village_lgd_code,
        )
        feature_rows.append(feat.to_feature_vector())

    X = np.asarray(feature_rows, dtype=np.float64)
    idx = {name: i for i, name in enumerate(FEATURE_NAMES)}

    # Synthetic longitudinal risk labels with calibrated domain signal + deterministic noise
    det_logit = (
        -1.3
        - 1.1 * X[:, idx["whz"]]
        - 1.6 * np.minimum(0.0, X[:, idx["whz_velocity_30d"]])
        - 1.2 * np.minimum(0.0, X[:, idx["weight_velocity_30d"]])
        + 0.75 * X[:, idx["consecutive_faltering_months"]]
        + 1.3 * X[:, idx["prior_nrc_discharge_flag"]]
        + 0.8 * X[:, idx["birth_lbw_flag"]]
        + 0.6 * X[:, idx["maternal_anaemia_flag"]]
        + 0.02 * (24.0 - np.minimum(24.0, X[:, idx["age_months"]]))
        + np.random.normal(0.0, 0.35, size=len(X))
    )
    y_det = (_sigmoid(det_logit) >= 0.55).astype(np.int32)

    drop_logit = (
        -2.0
        + 2.1 * X[:, idx["is_migrant_flag"]]
        + 0.11 * X[:, idx["distance_to_phc_km"]]
        + 1.1 * X[:, idx["monsoon_season_flag"]]
        + 0.9 * X[:, idx["prior_missed_followups"]]
        + 0.9 * X[:, idx["prior_nrc_discharge_flag"]]
        + 0.03 * (85.0 - np.minimum(85.0, X[:, idx["awc_quality_score"]]))
        + np.random.normal(0.0, 0.35, size=len(X))
    )
    y_drop = (_sigmoid(drop_logit) >= 0.55).astype(np.int32)

    lgb_params = dict(
        n_estimators=60,
        max_depth=4,
        learning_rate=0.08,
        random_state=seed,
        n_jobs=1,
        verbose=-1,
    )

    # Deterministic 75/25 holdout split for honest evaluation_metrics vs Tier-1 WHZ baseline
    perm = np.random.default_rng(seed).permutation(len(X))
    split_idx = max(1, int(len(X) * 0.75))
    tr_idx, te_idx = perm[:split_idx], perm[split_idx:]
    eval_det = lgb.LGBMClassifier(**lgb_params)
    eval_det.fit(X[tr_idx], y_det[tr_idx])
    eval_drop = lgb.LGBMClassifier(**lgb_params)
    eval_drop.fit(X[tr_idx], y_drop[tr_idx])

    det_probs = eval_det.predict_proba(X[te_idx])[:, 1]
    det_preds = (det_probs >= 0.5).astype(np.int32)
    drop_probs = eval_drop.predict_proba(X[te_idx])[:, 1]
    drop_preds = (drop_probs >= 0.5).astype(np.int32)
    tier1_preds = (X[te_idx, idx["whz"]] < -2.0).astype(np.int32)

    evaluation_metrics = {
        "holdout_rows": int(len(te_idx)),
        "deterioration_precision": round(float(precision_score(y_det[te_idx], det_preds, zero_division=0)), 4),
        "deterioration_recall": round(float(recall_score(y_det[te_idx], det_preds, zero_division=0)), 4),
        "deterioration_f1": round(float(f1_score(y_det[te_idx], det_preds, zero_division=0)), 4),
        "deterioration_pr_auc": round(float(average_precision_score(y_det[te_idx], det_probs)), 4),
        "dropout_precision": round(float(precision_score(y_drop[te_idx], drop_preds, zero_division=0)), 4),
        "dropout_recall": round(float(recall_score(y_drop[te_idx], drop_preds, zero_division=0)), 4),
        "dropout_f1": round(float(f1_score(y_drop[te_idx], drop_preds, zero_division=0)), 4),
        "dropout_pr_auc": round(float(average_precision_score(y_drop[te_idx], drop_probs)), 4),
        "tier1_baseline_precision": round(float(precision_score(y_det[te_idx], tier1_preds, zero_division=0)), 4),
        "tier1_baseline_recall": round(float(recall_score(y_det[te_idx], tier1_preds, zero_division=0)), 4),
        "tier1_baseline_f1": round(float(f1_score(y_det[te_idx], tier1_preds, zero_division=0)), 4),
    }

    det_model = lgb.LGBMClassifier(**lgb_params)
    det_model.fit(X, y_det)

    drop_model = lgb.LGBMClassifier(**lgb_params)
    drop_model.fit(X, y_drop)

    elapsed = round(time.perf_counter() - t0, 3)
    bundle = {
        "model_version": MODEL_VERSION,
        "feature_names": list(FEATURE_NAMES),
        "deterioration_model": det_model,
        "dropout_model": drop_model,
        "evaluation_metrics": evaluation_metrics,
        "trained_at": get_now().isoformat(),
        "training_rows": int(len(X)),
        "training_seconds": elapsed,
    }
    artifact_path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(bundle, artifact_path)
    _sha256_sidecar_path(artifact_path).write_text(
        f"{_compute_file_sha256(artifact_path)}  {artifact_path.name}\n",
        encoding="utf-8",
    )
    return bundle


@lru_cache(maxsize=1)
def load_or_train_tier2_bundle(artifact_path: Path = MODEL_ARTIFACT_PATH) -> dict[str, Any]:
    """Load cached LightGBM bundle after SHA-256 verification, or train deterministically."""
    sha_path = _sha256_sidecar_path(artifact_path)
    if artifact_path.exists() and sha_path.exists():
        expected = sha_path.read_text(encoding="utf-8").strip().split()[0].lower()
        actual = _compute_file_sha256(artifact_path).lower()
        if not hmac.compare_digest(actual, expected):
            raise RuntimeError(
                f"Security check failed: SHA-256 mismatch for ML artifact {artifact_path.name}"
            )
        return joblib.load(artifact_path)
    return train_and_save_tier2_models(artifact_path=artifact_path, seed=42)
