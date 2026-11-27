from datetime import date
from pathlib import Path

import pytest

from app.main import app
from app.ml_ranker.features import ChildMlFeatures
from app.ml_ranker.router import batch_score_beneficiaries, model_info, score_beneficiary
from app.ml_ranker.scorer import enrich_evaluated_dto_with_ml, score_child_ml
from app.shared.clock import get_now
from app.shared.clinical_dto import EvaluatedMeasurementDTO
from app.shared.enums import CareLevel, ClinicalFlag, QualityStatus


def _run_sync_no_await(coro):
    try:
        coro.send(None)
    except StopIteration as exc:
        return exc.value
    raise AssertionError("Expected coroutine to complete without awaiting I/O")


def _high_risk_child() -> ChildMlFeatures:
    return ChildMlFeatures(
        pseudonym_id="PS-GDC-HIGH01",
        whz=-2.8,
        waz=-3.1,
        haz=-2.4,
        age_months=11.0,
        sex_binary=0,
        whz_velocity_30d=-0.75,
        weight_velocity_30d=-0.3,
        consecutive_faltering_months=2,
        prior_missed_followups=2,
        prior_nrc_discharge_flag=1,
        birth_lbw_flag=1,
        maternal_anaemia_flag=1,
        is_migrant_flag=1,
        awc_quality_score=58.0,
        distance_to_phc_km=22.4,
        monsoon_season_flag=1,
    )


def _healthy_child() -> ChildMlFeatures:
    return ChildMlFeatures(
        pseudonym_id="PS-GDC-LOW01",
        whz=0.2,
        waz=0.1,
        haz=0.0,
        age_months=36.0,
        sex_binary=1,
        whz_velocity_30d=0.1,
        weight_velocity_30d=0.25,
        consecutive_faltering_months=0,
        prior_missed_followups=0,
        prior_nrc_discharge_flag=0,
        birth_lbw_flag=0,
        maternal_anaemia_flag=0,
        is_migrant_flag=0,
        awc_quality_score=96.0,
        distance_to_phc_km=2.5,
        monsoon_season_flag=0,
    )


def test_ml_ranker_determinism_and_monotonicity(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("TIER2_MODEL_ENABLED", "active")
    high = _high_risk_child()
    low = _healthy_child()

    r1 = score_child_ml(high)
    r2 = score_child_ml(high)
    assert r1 == r2

    r_low = score_child_ml(low)
    assert r1.priority_rank_score is not None and r1.priority_rank_score > 65.0
    assert r_low.priority_rank_score is not None and r_low.priority_rank_score < 25.0
    assert 1 <= len(r1.shap_reasons) <= 3
    assert all(isinstance(reason, str) and len(reason) > 5 for reason in r1.shap_reasons)


def test_tier1_immutability_in_enrich_evaluated_dto(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("TIER2_MODEL_ENABLED", "shadow_only")
    original = EvaluatedMeasurementDTO(
        pseudonym_id="PS-GDC-HIGH01",
        awc_id="AWC-GDC-010",
        village_lgd_code="538410",
        measurement_id="MEAS-ML-01",
        measurement_date=date(2026, 11, 27),
        ingested_at=get_now(),
        quality_status=QualityStatus.VALID,
        whz=-2.8,
        waz=-3.1,
        haz=-2.4,
        tier1_flags=[ClinicalFlag.MAM, ClinicalFlag.SUW, ClinicalFlag.STUNTED],
        care_level=CareLevel.MAM_SUW_MONITORING,
        requires_express_lane=False,
    )

    enriched = enrich_evaluated_dto_with_ml(original, _high_risk_child())
    assert enriched.tier1_flags == original.tier1_flags
    assert enriched.care_level == original.care_level
    assert enriched.requires_express_lane == original.requires_express_lane
    assert enriched.ml_priority_score is not None and enriched.ml_priority_score > 65.0
    assert enriched.referral_dropout_prob is not None
    assert len(enriched.shap_reasons) > 0


def test_tier2_feature_flag_modes(monkeypatch: pytest.MonkeyPatch) -> None:
    high = _high_risk_child()

    monkeypatch.setenv("TIER2_MODEL_ENABLED", "off")
    off_res = score_child_ml(high)
    assert off_res.mode == "off"
    assert off_res.priority_rank_score is None
    assert off_res.referral_dropout_prob is None
    assert off_res.shap_reasons == []

    monkeypatch.setenv("TIER2_MODEL_ENABLED", "shadow_only")
    shadow_res = score_child_ml(high)
    assert shadow_res.mode == "shadow_only"
    assert shadow_res.priority_rank_score is not None

    monkeypatch.setenv("TIER2_MODEL_ENABLED", "active")
    active_res = score_child_ml(high)
    assert active_res.mode == "active"
    assert active_res.priority_rank_score == shadow_res.priority_rank_score


def test_ml_ranker_router_endpoints_and_zero_sql(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("TIER2_MODEL_ENABLED", "active")
    route_paths = {getattr(r, "path", None) for r in app.routes}
    assert "/api/v1/ml/score" in route_paths
    assert "/api/v1/ml/batch-score" in route_paths
    assert "/api/v1/ml/model-info" in route_paths

    high = _high_risk_child()
    low = _healthy_child()

    single = _run_sync_no_await(score_beneficiary(high))
    assert single.priority_rank_score is not None and single.priority_rank_score > 65.0

    ranked = _run_sync_no_await(batch_score_beneficiaries([low, high]))
    assert [r.pseudonym_id for r in ranked] == [high.pseudonym_id, low.pseudonym_id]

    info = _run_sync_no_await(model_info())
    assert info["model_version"] == "lgbm-gadchiroli-v1"
    assert info["mode"] == "active"
    assert info["artifact_exists"] is True
    assert len(info["feature_names"]) == 16

    ml_dir = Path(__file__).resolve().parents[2] / "app" / "ml_ranker"
    for fname in ("features.py", "trainer.py", "scorer.py", "router.py"):
        assert "sqlalchemy" not in (ml_dir / fname).read_text(encoding="utf-8").lower()
