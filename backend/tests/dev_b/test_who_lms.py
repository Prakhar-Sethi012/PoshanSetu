import csv
from datetime import date, timedelta
import json
from pathlib import Path
import sys

import pytest

from app.main import app
from app.quality.router import quality_status, who_lms_bundle
from app.quality.who_lms import (
    REFERENCE_DIR,
    adjust_height_for_posture,
    calculate_who_zscores,
    compute_lms_zscore,
    get_compressed_lms_bundle,
)

GOLDEN_PATH = REFERENCE_DIR / "who_anthro_golden_20.json"


def _load_golden_cases() -> list[dict]:
    with GOLDEN_PATH.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def _reference_bfa_zscore(sex: str, age_days: int, weight_kg: float, adj_cm: float) -> float:
    table_file = "bfa_boys.csv" if sex == "M" else "bfa_girls.csv"
    with (REFERENCE_DIR / table_file).open("r", encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            if int(row["age_days"]) == age_days:
                bmi = weight_kg / ((adj_cm / 100.0) ** 2)
                return compute_lms_zscore(bmi, float(row["L"]), float(row["M"]), float(row["S"]))
    raise AssertionError(f"age_days={age_days} not found in {table_file}")


@pytest.mark.parametrize("case", _load_golden_cases(), ids=lambda c: c["case_id"])
def test_who_anthro_golden_20(case: dict) -> None:
    dob = date(2023, 1, 1)
    measurement_date = dob + timedelta(days=case["age_days"])

    res = calculate_who_zscores(
        sex=case["sex"],
        weight_kg=case["weight_kg"],
        height_cm=case["height_cm"],
        posture=case["posture"],
        dob=dob,
        measurement_date=measurement_date,
    )

    assert res.age_days == case["age_days"]
    assert res.adjusted_lenhei_cm == pytest.approx(case["adjusted_lenhei_cm"], abs=1e-4)
    assert res.out_of_bounds == []

    assert res.whz is not None
    assert res.waz is not None
    assert res.haz is not None
    assert res.baz is not None

    assert abs(res.whz - case["expected_whz"]) <= 0.01, (
        f"{case['case_id']} WHZ delta={abs(res.whz - case['expected_whz']):.4f} "
        f"(got {res.whz}, expected {case['expected_whz']})"
    )
    assert abs(res.waz - case["expected_waz"]) <= 0.01, (
        f"{case['case_id']} WAZ delta={abs(res.waz - case['expected_waz']):.4f} "
        f"(got {res.waz}, expected {case['expected_waz']})"
    )
    assert abs(res.haz - case["expected_haz"]) <= 0.01, (
        f"{case['case_id']} HAZ delta={abs(res.haz - case['expected_haz']):.4f} "
        f"(got {res.haz}, expected {case['expected_haz']})"
    )

    expected_baz = _reference_bfa_zscore(
        case["sex"], case["age_days"], case["weight_kg"], case["adjusted_lenhei_cm"]
    )
    assert abs(res.baz - expected_baz) <= 0.01, (
        f"{case['case_id']} BAZ delta={abs(res.baz - expected_baz):.4f} "
        f"(got {res.baz}, expected {expected_baz})"
    )


def test_posture_adjustments_under_and_over_24m() -> None:
    # < 731 days + STANDING -> +0.7 cm
    adj_under, changed_under = adjust_height_for_posture(75.0, age_days=730, posture="STANDING")
    assert adj_under == pytest.approx(75.7)
    assert changed_under is True

    # < 731 days + RECUMBENT -> no adjustment
    adj_under_ok, changed_under_ok = adjust_height_for_posture(75.0, age_days=730, posture="RECUMBENT")
    assert adj_under_ok == pytest.approx(75.0)
    assert changed_under_ok is False

    # >= 731 days (exact boundary 731) + RECUMBENT -> -0.7 cm
    adj_over, changed_over = adjust_height_for_posture(88.5, age_days=731, posture="RECUMBENT")
    assert adj_over == pytest.approx(87.8)
    assert changed_over is True

    # >= 731 days + STANDING -> no adjustment
    adj_over_ok, changed_over_ok = adjust_height_for_posture(88.5, age_days=731, posture="STANDING")
    assert adj_over_ok == pytest.approx(88.5)
    assert changed_over_ok is False


def test_sub_millimeter_linear_interpolation_and_upper_tail_restriction() -> None:
    # Sub-0.1 cm height (75.75 cm) lies strictly between 75.7 and 75.8 lookup steps
    res_low = calculate_who_zscores(sex="M", age_days=365, weight_kg=9.6, height_cm=75.7, posture="RECUMBENT")
    res_mid = calculate_who_zscores(sex="M", age_days=365, weight_kg=9.6, height_cm=75.75, posture="RECUMBENT")
    res_high = calculate_who_zscores(sex="M", age_days=365, weight_kg=9.6, height_cm=75.8, posture="RECUMBENT")
    assert res_low.whz is not None and res_mid.whz is not None and res_high.whz is not None
    assert res_high.whz <= res_mid.whz <= res_low.whz

    # Extreme upper tail (Z > +3 SD) uses SD23 linear extrapolation instead of Box-Cox
    l_val, m_val, s_val = -0.3521, 9.5789, 0.08193
    raw_unrestricted = (((18.0 / m_val) ** l_val) - 1.0) / (s_val * l_val)
    sd2pos = m_val * ((1.0 + 2.0 * l_val * s_val) ** (1.0 / l_val))
    sd3pos = m_val * ((1.0 + 3.0 * l_val * s_val) ** (1.0 / l_val))
    expected_restricted = round(3.0 + (18.0 - sd3pos) / (sd3pos - sd2pos), 2)
    restricted = compute_lms_zscore(18.0, l_val, m_val, s_val)
    assert restricted > 3.0
    assert restricted == expected_restricted
    assert restricted != round(raw_unrestricted, 2)


def test_out_of_bounds_length_height_handling() -> None:
    # Under 24 months: valid WFL bounds are 45.0 - 110.0 cm
    too_short_u24 = calculate_who_zscores(
        sex="F", age_days=180, weight_kg=3.0, height_cm=44.5, posture="RECUMBENT"
    )
    assert too_short_u24.whz is None
    assert too_short_u24.waz is not None
    assert too_short_u24.haz is not None
    assert "HEIGHT_OUT_OF_WHZ_BOUNDS" in too_short_u24.out_of_bounds

    too_tall_u24 = calculate_who_zscores(
        sex="M", age_days=700, weight_kg=18.0, height_cm=110.2, posture="RECUMBENT"
    )
    assert too_tall_u24.whz is None
    assert "HEIGHT_OUT_OF_WHZ_BOUNDS" in too_tall_u24.out_of_bounds

    # >= 24 months: valid WFH bounds are 65.0 - 120.0 cm (including after -0.7 cm posture adjustment)
    pushed_below_wfh = calculate_who_zscores(
        sex="F", age_days=750, weight_kg=7.2, height_cm=65.3, posture="RECUMBENT"
    )
    assert pushed_below_wfh.adjusted_lenhei_cm == pytest.approx(64.6)
    assert pushed_below_wfh.posture_adjusted is True
    assert pushed_below_wfh.whz is None
    assert "HEIGHT_OUT_OF_WHZ_BOUNDS" in pushed_below_wfh.out_of_bounds

    too_tall_o24 = calculate_who_zscores(
        sex="M", age_days=1800, weight_kg=24.0, height_cm=120.5, posture="STANDING"
    )
    assert too_tall_o24.whz is None
    assert "HEIGHT_OUT_OF_WHZ_BOUNDS" in too_tall_o24.out_of_bounds


def test_who_lms_has_zero_sqlalchemy_imports() -> None:
    who_lms_source = (Path(__file__).resolve().parents[2] / "app" / "quality" / "who_lms.py").read_text(
        encoding="utf-8"
    )
    assert "sqlalchemy" not in who_lms_source.lower()
    assert "asyncsession" not in who_lms_source.lower()
    assert "app.quality.who_lms" in sys.modules


def _run_sync_no_await(coro):
    try:
        coro.send(None)
    except StopIteration as exc:
        return exc.value
    raise AssertionError("Expected coroutine to complete without awaiting I/O")


def test_quality_router_who_lms_bundle_endpoint() -> None:
    bundle = get_compressed_lms_bundle()
    assert len(bundle["tables"]) == 10

    route_paths = {getattr(r, "path", None) for r in app.routes}
    assert "/api/v1/quality/status" in route_paths
    assert "/api/v1/quality/who-lms-bundle" in route_paths

    status_payload = _run_sync_no_await(quality_status())
    assert status_payload == {"module": "quality", "status": "ok"}

    payload = _run_sync_no_await(who_lms_bundle())
    assert payload["standard"] == "WHO_2006_CHILD_GROWTH"
    assert set(payload["tables"].keys()) == {
        "wfa_boys",
        "wfa_girls",
        "lhfa_boys",
        "lhfa_girls",
        "wfl_boys",
        "wfl_girls",
        "wfh_boys",
        "wfh_girls",
        "bfa_boys",
        "bfa_girls",
    }
    assert len(payload["tables"]["wfa_boys"]["rows"]) == 1827
    assert len(payload["tables"]["wfl_boys"]["rows"]) == 651
    assert len(payload["tables"]["wfh_boys"]["rows"]) == 551
