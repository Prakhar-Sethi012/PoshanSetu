from datetime import date, timedelta
from pathlib import Path
import time

from app.shared.enums import BivRootCause, QualityStatus
from scripts.seed_gadchiroli import (
    HOOK_EW1_REF,
    HOOK_LBW_REF,
    HOOK_NRC_DISCHARGE_REF,
    HOOK_PW_ANAEMIA_REF,
    generate_gadchiroli_dataset,
)


def test_seed_gadchiroli_determinism() -> None:
    ref_date = date(2026, 11, 27)
    ds1 = generate_gadchiroli_dataset(reference_date=ref_date, seed=42)
    ds2 = generate_gadchiroli_dataset(reference_date=ref_date, seed=42)

    assert [c.pseudonym_id for c in ds1.children] == [c.pseudonym_id for c in ds2.children]
    assert [m.pseudonym_id for m in ds1.mothers] == [m.pseudonym_id for m in ds2.mothers]
    assert [m.weight_kg for m in ds1.measurements[:200]] == [m.weight_kg for m in ds2.measurements[:200]]
    assert ds1.metadata == ds2.metadata


def test_seed_gadchiroli_exact_counts_and_dirty_data_injections() -> None:
    ref_date = date(2026, 11, 27)
    t0 = time.perf_counter()
    ds = generate_gadchiroli_dataset(reference_date=ref_date, seed=42)
    elapsed = time.perf_counter() - t0
    assert elapsed < 15.0

    # Baseline counts
    assert len(ds.awcs) == 150
    assert len(ds.children) == 6000
    assert len({c.pseudonym_id for c in ds.children}) == 6000
    assert len(ds.mothers) >= 3000
    assert 18000 <= len(ds.measurements) <= 36000

    # 5 digit-heaping AWCs (> 50% trailing 90-day weights ending in .0 or .5)
    heaping_awcs = ds.metadata["digit_heaping_awc_ids"]
    assert len(heaping_awcs) == 5
    cutoff_90d = ref_date - timedelta(days=90)
    for awc_id in heaping_awcs:
        trailing = [
            m for m in ds.measurements if m.awc_id == awc_id and m.measurement_date >= cutoff_90d
        ]
        assert trailing
        heaped = sum(1 for m in trailing if round((m.weight_kg * 10) % 5) == 0)
        assert heaped / len(trailing) > 0.50

    # 2 scale-drift AWCs (+0.4 kg and -0.4 kg starting 30 days ago)
    pos_awc = ds.metadata["scale_drift_positive_awc_id"]
    neg_awc = ds.metadata["scale_drift_negative_awc_id"]
    assert pos_awc != neg_awc
    assert pos_awc not in heaping_awcs and neg_awc not in heaping_awcs
    assert len(ds.metadata["scale_drift_awc_ids"]) == 2
    cutoff_30d = ref_date - timedelta(days=30)
    pos_recent = [m.whz for m in ds.measurements if m.awc_id == pos_awc and m.measurement_date >= cutoff_30d and m.whz is not None]
    neg_recent = [m.whz for m in ds.measurements if m.awc_id == neg_awc and m.measurement_date >= cutoff_30d and m.whz is not None]
    assert sum(pos_recent) / len(pos_recent) > sum(neg_recent) / len(neg_recent)

    # 30 migrant children with blank ABHA and paired cross-AWC records
    migrants = [c for c in ds.children if c.migration_status in {"MIGRANT_IN", "MIGRATED_OUT"}]
    assert len(migrants) == 30
    assert all(c.mint_dto.abha_raw is None for c in migrants)
    assert len(ds.metadata["splink_migrant_pairs"]) == 15

    # 15 locked-DOB Flag 6 / SUSPECT_DOB_AGE children
    locked_dob_children = [c for c in ds.children if c.is_locked_dob_biv]
    assert len(locked_dob_children) == 15
    locked_pids = {c.pseudonym_id for c in locked_dob_children}
    flagged_biv_pids = {
        m.pseudonym_id
        for m in ds.measurements
        if m.quality_status == QualityStatus.FLAGGED_BIV.value
        and m.biv_root_cause == BivRootCause.SUSPECT_DOB_AGE.value
    }
    assert locked_pids.issubset(flagged_biv_pids)

    # 8 oedema / medical danger-sign children
    oedema_danger_children = [c for c in ds.children if c.is_oedema_or_danger]
    assert len(oedema_danger_children) == 8
    od_pids = {c.pseudonym_id for c in oedema_danger_children}
    express_evals = [
        ev for ev in ds.clinical_evaluations if ev.pseudonym_id in od_pids and ev.requires_express_lane
    ]
    assert len(express_evals) == 8


def test_seed_gadchiroli_empirical_wasting_calibration() -> None:
    ds = generate_gadchiroli_dataset(reference_date=date(2026, 11, 27), seed=42)
    wasting_pct = ds.metadata["empirical_wasting_pct"]
    severe_wasting_pct = ds.metadata["empirical_severe_wasting_pct"]

    assert 17.0 <= wasting_pct <= 22.0, f"Wasting pct out of band: {wasting_pct}"
    assert 4.0 <= severe_wasting_pct <= 7.0, f"Severe wasting pct out of band: {severe_wasting_pct}"


def test_seed_gadchiroli_continuity_hooks() -> None:
    ds = generate_gadchiroli_dataset(reference_date=date(2026, 11, 27), seed=42)
    child_by_ref = {c.source_child_ref: c for c in ds.children}

    # 1. HOOK-EW1-001: consecutive flat/falling weight (7.6 -> 7.5 -> 7.5 kg)
    assert HOOK_EW1_REF in child_by_ref
    ew1_child = child_by_ref[HOOK_EW1_REF]
    ew1_meas = [m for m in ds.measurements if m.pseudonym_id == ew1_child.pseudonym_id]
    assert [m.weight_kg for m in ew1_meas[-3:]] == [7.6, 7.5, 7.5]

    # 2a. HOOK-LBW-001: newborn birth_weight_kg = 2.1
    assert HOOK_LBW_REF in child_by_ref
    lbw_child = child_by_ref[HOOK_LBW_REF]
    lbw_births = [b for b in ds.birth_records if b.child_pseudonym_id == lbw_child.pseudonym_id]
    assert len(lbw_births) == 1
    assert lbw_births[0].birth_weight_kg == 2.1

    # 2b. HOOK-PW-ANAEMIA-001: pregnant woman Hb = 6.8 g/dL
    pw_profiles = [p for p in ds.maternal_profiles if p.source_ref == HOOK_PW_ANAEMIA_REF]
    assert len(pw_profiles) == 1
    assert pw_profiles[0].hb_g_dl == 6.8

    # 3. HOOK-NRC-DISCHARGE-001: admission, discharge, and target weights seeded
    assert HOOK_NRC_DISCHARGE_REF in child_by_ref
    assert len(ds.nrc_discharge_hooks) == 1
    nrc = ds.nrc_discharge_hooks[0]
    assert nrc.source_child_ref == HOOK_NRC_DISCHARGE_REF
    assert nrc.admission_weight_kg < nrc.discharge_weight_kg < nrc.target_weight_kg


def test_seed_gadchiroli_enforces_zero_pii_vault_and_clock_usage() -> None:
    src = (Path(__file__).resolve().parents[2] / "scripts" / "seed_gadchiroli.py").read_text(
        encoding="utf-8"
    )
    assert "pii_vault" not in src
    assert "datetime.now(" not in src
    assert "get_now" in src
