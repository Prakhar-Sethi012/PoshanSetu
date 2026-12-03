from datetime import date
import json
from pathlib import Path
import time

import pytest

from app.main import app
from app.ml_ranker.features import ChildMlFeatures, FEATURE_NAMES
from app.ml_ranker.protocol_actions import (
    FEATURE_TO_MOHFW_ACTION,
    ProtocolActionItem,
    map_shap_drivers_to_actions,
)
from app.ml_ranker.router import batch_score_beneficiaries, model_info, score_beneficiary
from app.ml_ranker.scorer import (
    MlRankResult,
    enrich_evaluated_dto_with_ml,
    score_batch_ml,
    score_child_ml,
)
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
    route_paths = set(app.openapi()["paths"].keys())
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
    for fname in ("features.py", "protocol_actions.py", "trainer.py", "scorer.py", "router.py"):
        src_lower = (ml_dir / fname).read_text(encoding="utf-8").lower()
        assert "sqlalchemy" not in src_lower
        assert "pii_vault" not in src_lower


def test_shap_protocol_100pct_feature_coverage() -> None:
    assert set(FEATURE_NAMES) <= set(FEATURE_TO_MOHFW_ACTION.keys())
    for feat_key in FEATURE_NAMES:
        item = FEATURE_TO_MOHFW_ACTION[feat_key]
        assert item.feature_key == feat_key
        assert item.risk_driver.strip()
        assert feat_key not in item.risk_driver
        assert item.action_code.strip()
        assert item.protocol_action.strip()
        assert item.responsible_role.strip()
        assert item.sla_window.strip()
        assert item.protocol_reference.strip()
        assert item.advisory_only is True


def test_shap_protocol_core_mappings_and_deduplication() -> None:
    expected_core = {
        "prior_missed_followups": (
            "ASHA_AWW_HOME_VISIT_48H",
            "Schedule structured ASHA/AWW home-visit follow-up and growth plotting via MCP card",
            "ASHA / AWW",
            "Within 48h",
        ),
        "maternal_anaemia_flag": (
            "ANM_ASHA_IFA_VHSND_AUDIT",
            "Audit maternal IFA supplementation, diet counselling, and PHC/ANC Hb re-check",
            "ANM / ASHA",
            "Next VHSND",
        ),
        "whz_velocity_30d": (
            "AWW_BIWEEKLY_TRACKING_THR",
            "Initiate bi-weekly weight/length tracking, feeding counselling, and THR compliance verification",
            "AWW",
            "Bi-weekly",
        ),
        "consecutive_faltering_months": (
            "AWW_BIWEEKLY_TRACKING_THR",
            "Initiate bi-weekly weight/length tracking, feeding counselling, and THR compliance verification",
            "AWW",
            "Bi-weekly",
        ),
        "prior_nrc_discharge_flag": (
            "POST_NRC_HBYC_RELAPSE_WATCH",
            "Enforce post-NRC quarterly/HBYC home-visit schedule and monitor for relapse signs",
            "ASHA / AWW",
            "Day 15/30",
        ),
        "is_migrant_flag": (
            "OFFLINE_QR_PASSPORT_ESCORT",
            "Issue offline QR continuity passport and arrange ASHA facility escort if danger signs appear",
            "ASHA / Supervisor",
            "Priority / 48h",
        ),
        "distance_to_phc_km": (
            "OFFLINE_QR_PASSPORT_ESCORT",
            "Issue offline QR continuity passport and arrange ASHA facility escort if danger signs appear",
            "ASHA / Supervisor",
            "Priority / 48h",
        ),
    }
    for key, (code, action_txt, role, sla) in expected_core.items():
        mapped = map_shap_drivers_to_actions([key])
        assert len(mapped) == 1
        assert (mapped[0].action_code, mapped[0].protocol_action, mapped[0].responsible_role, mapped[0].sla_window) == (
            code,
            action_txt,
            role,
            sla,
        )
        assert mapped[0].advisory_only is True

    # Deduplication preserves TreeSHAP rank order without duplicate action cards
    dedup_vel = map_shap_drivers_to_actions(
        ["whz_velocity_30d", "consecutive_faltering_months", "prior_missed_followups"]
    )
    assert [a.action_code for a in dedup_vel] == [
        "AWW_BIWEEKLY_TRACKING_THR",
        "ASHA_AWW_HOME_VISIT_48H",
    ]
    dedup_mig = map_shap_drivers_to_actions(
        ["is_migrant_flag", "distance_to_phc_km", "prior_nrc_discharge_flag"]
    )
    assert [a.action_code for a in dedup_mig] == [
        "OFFLINE_QR_PASSPORT_ESCORT",
        "POST_NRC_HBYC_RELAPSE_WATCH",
    ]


def test_shap_protocol_non_suppression_and_zero_causal_fabrication(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    forbidden_fields = {
        "clinical_flag",
        "tier1_flags",
        "case_status",
        "severity",
        "projected_risk_drop",
        "simulated_score",
    }
    assert forbidden_fields.isdisjoint(set(MlRankResult.model_fields.keys()))
    assert forbidden_fields.isdisjoint(set(ProtocolActionItem.model_fields.keys()))

    monkeypatch.setenv("TIER2_MODEL_ENABLED", "active")
    res = score_child_ml(_high_risk_child())
    assert 1 <= len(res.recommended_protocol_actions) <= 3
    action_codes = [a.action_code for a in res.recommended_protocol_actions]
    assert len(action_codes) == len(set(action_codes))
    assert all(a.advisory_only is True for a in res.recommended_protocol_actions)

    serialized = json.dumps(res.model_dump())
    for forbidden_str in ("projected_risk_drop", "simulated_score", "82% -> 28%"):
        assert forbidden_str not in serialized

    monkeypatch.setenv("TIER2_MODEL_ENABLED", "off")
    off_res = score_child_ml(_high_risk_child())
    assert off_res.recommended_protocol_actions == []


def test_shap_protocol_50_child_cpu_latency(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("TIER2_MODEL_ENABLED", "shadow_only")
    batch50 = [
        ChildMlFeatures(
            pseudonym_id=f"PS-LAT-{i:02d}",
            whz=-2.9 + (i % 5) * 0.4,
            waz=-2.4,
            haz=-1.5,
            age_months=12.0 + (i % 36),
            sex_binary=i % 2,
            whz_velocity_30d=-0.35,
            weight_velocity_30d=-0.1,
            consecutive_faltering_months=i % 3,
            prior_missed_followups=i % 3,
            prior_nrc_discharge_flag=i % 2,
            birth_lbw_flag=i % 2,
            maternal_anaemia_flag=i % 2,
            is_migrant_flag=i % 2,
            awc_quality_score=78.0,
            distance_to_phc_km=6.0 + i * 0.3,
            monsoon_season_flag=i % 2,
        )
        for i in range(50)
    ]
    _ = score_child_ml(batch50[0])

    t0 = time.perf_counter()
    ranked = score_batch_ml(batch50)
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    assert len(ranked) == 50
    assert elapsed_ms < 250.0, f"50-child CPU scoring+mapping exceeded 250 ms: {elapsed_ms:.2f} ms"
    assert all(1 <= len(r.recommended_protocol_actions) <= 3 for r in ranked)
    print(f"BENCHMARK_50_CHILD_CPU_MS={elapsed_ms:.2f}")
