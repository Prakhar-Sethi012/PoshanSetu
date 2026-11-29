from datetime import date, timedelta
from pathlib import Path

from fastapi.exceptions import RequestValidationError
from fastapi.routing import APIRoute
import pytest

from app.main import app
from app.quality.centre_analytics import compute_awc_quality_scores
from app.quality.evaluator import evaluate_measurement_quality
from app.quality.longitudinal import PriorMeasurement
from app.quality.router import (
    evaluate_quality,
    get_awc_scores,
    get_scale_drift_alerts,
    router as quality_router,
)
from app.quality.validators import MeasurementInput, QualityEvaluateApiRequest
from app.shared.auth_stub import Principal
from app.shared.enums import BivRootCause, QualityStatus, Role
from scripts.seed_gadchiroli import generate_gadchiroli_dataset

REF_TODAY = date(2026, 11, 27)


def _run_sync_no_await(coro):
    try:
        coro.send(None)
    except StopIteration as exc:
        return exc.value
    raise AssertionError("Expected coroutine to complete without awaiting I/O")


def test_unit_trap_grams_and_swapped_hw_never_auto_correct() -> None:
    grams_input = MeasurementInput(
        sex="F",
        dob=REF_TODAY - timedelta(days=365),
        measurement_date=REF_TODAY,
        weight_kg=7800.0,
        height_cm=74.0,
        posture="RECUMBENT",
    )
    grams_res = evaluate_measurement_quality(grams_input, reference_today=REF_TODAY)
    assert grams_res.quality_status == QualityStatus.FLAGGED_STRUCTURAL
    assert "ERR_UNIT_GRAMS" in grams_res.validation_error_codes
    assert grams_input.weight_kg == 7800.0  # Never silently auto-corrected

    swapped_input = MeasurementInput(
        sex="M",
        dob=REF_TODAY - timedelta(days=365),
        measurement_date=REF_TODAY,
        weight_kg=68.0,
        height_cm=7.8,
        posture="RECUMBENT",
    )
    swapped_res = evaluate_measurement_quality(swapped_input, reference_today=REF_TODAY)
    assert swapped_res.quality_status == QualityStatus.FLAGGED_STRUCTURAL
    assert "ERR_SWAPPED_HW" in swapped_res.validation_error_codes
    assert swapped_input.weight_kg == 68.0 and swapped_input.height_cm == 7.8


def test_infant_under_6m_muac_rejected_with_http_422_and_structural_flag() -> None:
    # 4-month-old infant with non-null MUAC fails pure structural validator
    infant_payload = MeasurementInput(
        sex="F",
        dob=REF_TODAY - timedelta(days=120),
        measurement_date=REF_TODAY,
        weight_kg=6.2,
        height_cm=62.0,
        posture="RECUMBENT",
        muac_cm=11.0,
        feeding_difficulty_flag=False,
        oedema_grade="NONE",
    )
    struct_res = evaluate_measurement_quality(infant_payload, reference_today=REF_TODAY)
    assert struct_res.quality_status == QualityStatus.FLAGGED_STRUCTURAL
    assert "ERR_MUAC_UNDER_6M" in struct_res.validation_error_codes

    # API request schema enforces HTTP 422 Pydantic validation error for < 6m with non-null MUAC
    assert "/api/v1/quality/evaluate" in app.openapi()["paths"]
    evaluate_route = next(
        r
        for r in quality_router.routes
        if isinstance(r, APIRoute) and r.path == "/evaluate"
    )
    assert evaluate_route.endpoint is evaluate_quality
    with pytest.raises(Exception) as exc_info:
        QualityEvaluateApiRequest(
            sex="F",
            dob=REF_TODAY - timedelta(days=120),
            measurement_date=REF_TODAY,
            weight_kg=6.2,
            height_cm=62.0,
            posture="RECUMBENT",
            muac_cm=11.0,
        )
    assert "ERR_MUAC_UNDER_6M" in str(exc_info.value)

    # Without MUAC, 4-month-old infant passes cleanly via the endpoint
    valid_req = QualityEvaluateApiRequest(
        sex="F",
        dob=REF_TODAY - timedelta(days=120),
        measurement_date=REF_TODAY,
        weight_kg=6.2,
        height_cm=62.0,
        posture="RECUMBENT",
        muac_cm=None,
        feeding_difficulty_flag=False,
        oedema_grade="NONE",
    )
    ok_res = _run_sync_no_await(evaluate_quality(valid_req))
    assert ok_res.quality_status == QualityStatus.VALID


def test_biv_who_flags_4_5_6_root_cause_mapping() -> None:
    # Flag 4 (SUSPECT_HEIGHT): 24m boy (731d), normal weight ~12.2 kg, implausibly short height 65.0 cm
    flag4_res = evaluate_measurement_quality(
        MeasurementInput(
            sex="M",
            dob=REF_TODAY - timedelta(days=731),
            measurement_date=REF_TODAY,
            weight_kg=12.2,
            height_cm=65.0,
            posture="STANDING",
        ),
        reference_today=REF_TODAY,
    )
    assert flag4_res.quality_status == QualityStatus.FLAGGED_BIV
    assert flag4_res.biv_root_cause == BivRootCause.SUSPECT_HEIGHT
    assert "ERR_BIV_HAZ" in flag4_res.validation_error_codes

    # Flag 5 (SUSPECT_WEIGHT): 24m boy (731d), normal height 87.0 cm, implausibly high weight 25.0 kg
    flag5_res = evaluate_measurement_quality(
        MeasurementInput(
            sex="M",
            dob=REF_TODAY - timedelta(days=731),
            measurement_date=REF_TODAY,
            weight_kg=25.0,
            height_cm=87.0,
            posture="STANDING",
        ),
        reference_today=REF_TODAY,
    )
    assert flag5_res.quality_status == QualityStatus.FLAGGED_BIV
    assert flag5_res.biv_root_cause == BivRootCause.SUSPECT_WEIGHT
    assert "ERR_BIV_WAZ" in flag5_res.validation_error_codes
    assert "ERR_BIV_WHZ" in flag5_res.validation_error_codes

    # Flag 6 (SUSPECT_DOB_AGE): 59m recorded DOB (1800d), physically ~5m size (65.5 cm, 6.8 kg -> WHZ normal)
    flag6_res = evaluate_measurement_quality(
        MeasurementInput(
            sex="M",
            dob=REF_TODAY - timedelta(days=1800),
            measurement_date=REF_TODAY,
            weight_kg=6.8,
            height_cm=65.5,
            posture="STANDING",
        ),
        reference_today=REF_TODAY,
    )
    assert flag6_res.quality_status == QualityStatus.FLAGGED_BIV
    assert flag6_res.biv_root_cause == BivRootCause.SUSPECT_DOB_AGE
    assert "ERR_BIV_HAZ" in flag6_res.validation_error_codes
    assert "ERR_BIV_WAZ" in flag6_res.validation_error_codes


def test_longitudinal_height_shrinkage_and_copy_paste_streak() -> None:
    dob = REF_TODAY - timedelta(days=540)
    # Height shrinkage: 80.0 cm -> 78.8 cm (> 0.5 cm drop)
    shrink_res = evaluate_measurement_quality(
        MeasurementInput(
            sex="F",
            dob=dob,
            measurement_date=REF_TODAY,
            weight_kg=9.8,
            height_cm=78.8,
            posture="RECUMBENT",
        ),
        prior_valid_measurements=[
            PriorMeasurement(measurement_date=REF_TODAY - timedelta(days=30), weight_kg=9.6, height_cm=80.0)
        ],
        reference_today=REF_TODAY,
    )
    assert shrink_res.quality_status == QualityStatus.FLAGGED_LONGITUDINAL
    assert "ERR_HEIGHT_SHRINKAGE" in shrink_res.validation_error_codes

    # 3 identical 7.4 kg / 68.0 cm monthly rows trigger WARN_COPY_PASTE_STREAK
    cp_res = evaluate_measurement_quality(
        MeasurementInput(
            sex="F",
            dob=REF_TODAY - timedelta(days=300),
            measurement_date=REF_TODAY,
            weight_kg=7.4,
            height_cm=68.0,
            posture="RECUMBENT",
        ),
        prior_valid_measurements=[
            PriorMeasurement(measurement_date=REF_TODAY - timedelta(days=60), weight_kg=7.4, height_cm=68.0),
            PriorMeasurement(measurement_date=REF_TODAY - timedelta(days=30), weight_kg=7.4, height_cm=68.0),
        ],
        reference_today=REF_TODAY,
    )
    assert cp_res.quality_status == QualityStatus.VALID
    assert "WARN_COPY_PASTE_STREAK" in cp_res.longitudinal_flags


def test_centre_analytics_detects_all_5_heaping_and_2_drift_awcs_zero_false_alarms(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    ds = generate_gadchiroli_dataset(reference_date=REF_TODAY, seed=42)
    awc_sector_map = {a.awc_id: a.sector_id for a in ds.awcs}

    scores = compute_awc_quality_scores(
        measurements=ds.measurements,
        awc_sector_map=awc_sector_map,
        reference_date=REF_TODAY,
    )
    assert len(scores) == 150

    heaping_alerts = {s.awc_id for s in scores if s.digit_heaping_alert}
    drift_alerts = {s.awc_id for s in scores if s.scale_drift_alert}

    assert heaping_alerts == set(ds.metadata["digit_heaping_awc_ids"])
    assert drift_alerts == set(ds.metadata["scale_drift_awc_ids"])
    assert len(heaping_alerts) == 5
    assert len(drift_alerts) == 2

    # Zero false alarms on the remaining 143 clean centres
    clean_awcs = [s for s in scores if s.awc_id not in heaping_alerts and s.awc_id not in drift_alerts]
    assert len(clean_awcs) == 143
    assert all(not s.digit_heaping_alert and not s.scale_drift_alert for s in clean_awcs)

    async def _fake_live_scores(_db, _principal, _today):
        return scores

    monkeypatch.setattr("app.quality.router.query_live_awc_quality_scores", _fake_live_scores)
    cdpo = Principal(user_id="test-cdpo", role=Role.CDPO, block_id="GDC-BLK-01")
    router_scores = _run_sync_no_await(get_awc_scores(principal=cdpo, db=object()))  # type: ignore[arg-type]
    router_drifts = _run_sync_no_await(get_scale_drift_alerts(principal=cdpo, db=object()))  # type: ignore[arg-type]
    assert len(router_scores) == 150
    assert {s.awc_id for s in router_drifts} == {"AWC-GDC-006", "AWC-GDC-007"}


def test_quality_guardian_modules_have_zero_sqlalchemy_imports() -> None:
    quality_dir = Path(__file__).resolve().parents[2] / "app" / "quality"
    for filename in ("validators.py", "biv.py", "longitudinal.py", "evaluator.py", "centre_analytics.py"):
        src = (quality_dir / filename).read_text(encoding="utf-8").lower()
        assert "sqlalchemy" not in src, f"Unexpected SQLAlchemy import in {filename}"
