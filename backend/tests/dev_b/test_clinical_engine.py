from datetime import date, timedelta
from pathlib import Path

from app.clinical.engine import ClinicalMeasurementRequest, evaluate_clinical_measurement
from app.clinical.longitudinal_trends import PostDischargeContext, PriorClinicalVisit
from app.clinical.maternal_newborn import (
    MaternalAncInput,
    NewbornBirthInput,
    build_hbnc_schedule,
    evaluate_maternal_anc,
    evaluate_newborn_birth,
)
from app.clinical.router import (
    AppetiteTestRequest,
    check_appetite_test,
    clinical_status,
    evaluate_birth,
    evaluate_maternal,
    evaluate_measurement,
)
from app.main import app
from app.shared.clinical_dto import EvaluatedMeasurementDTO
from app.shared.enums import CareLevel, ClinicalFlag, EvaluationSourceType, HBNC_VISIT_DAYS, QualityStatus
from scripts.seed_gadchiroli import (
    HOOK_EW1_REF,
    HOOK_LBW_REF,
    HOOK_NRC_DISCHARGE_REF,
    HOOK_PW_ANAEMIA_REF,
    generate_gadchiroli_dataset,
)

REF_TODAY = date(2026, 11, 27)


def _run_sync_no_await(coro):
    try:
        coro.send(None)
    except StopIteration as exc:
        return exc.value
    raise AssertionError("Expected coroutine to complete without awaiting I/O")


def test_dirty_measurement_produces_zero_clinical_flags() -> None:
    req = ClinicalMeasurementRequest(
        pseudonym_id="PS-GDC-TEST01",
        awc_id="AWC-GDC-001",
        village_lgd_code="538401",
        measurement_id="MEAS-DIRTY-01",
        sex="F",
        dob=REF_TODAY - timedelta(days=365),
        measurement_date=REF_TODAY,
        weight_kg=7800.0,
        height_cm=74.0,
        posture="RECUMBENT",
    )
    dto = evaluate_clinical_measurement(req, reference_today=REF_TODAY)
    assert isinstance(dto, EvaluatedMeasurementDTO)
    assert dto.quality_status == QualityStatus.FLAGGED_STRUCTURAL
    assert "ERR_UNIT_GRAMS" in dto.validation_error_codes
    assert dto.tier1_flags == []
    assert dto.care_level == CareLevel.ROUTINE_AWC
    assert dto.requires_express_lane is False


def test_sam_appetite_test_pass_vs_fail_routing() -> None:
    # 12m boy (365d), 74.0 cm, 6.2 kg -> WHZ ~ -3.8 (VALID + SAM)
    base_kwargs = dict(
        pseudonym_id="PS-GDC-SAM01",
        awc_id="AWC-GDC-010",
        village_lgd_code="538410",
        sex="M",
        dob=REF_TODAY - timedelta(days=365),
        measurement_date=REF_TODAY,
        weight_kg=6.2,
        height_cm=74.0,
        posture="RECUMBENT",
    )

    # Passed appetite test (30g >= 25g min for 4.0-6.9 kg) -> SAM_UNCOMPLICATED
    pass_dto = evaluate_clinical_measurement(
        ClinicalMeasurementRequest(measurement_id="MEAS-SAM-PASS", appetite_consumed_g=30.0, **base_kwargs),
        reference_today=REF_TODAY,
    )
    assert pass_dto.quality_status == QualityStatus.VALID
    assert pass_dto.whz is not None and pass_dto.whz < -3.0
    assert ClinicalFlag.SAM_UNCOMPLICATED in pass_dto.tier1_flags
    assert pass_dto.care_level == CareLevel.SAM_UNCOMPLICATED_AWC_PHC
    assert pass_dto.appetite_test_passed is True
    assert pass_dto.requires_express_lane is False

    # Failed appetite test (10g < 25g min for 4.0-6.9 kg) -> SAM_COMPLICATED + Express Lane
    fail_dto = evaluate_clinical_measurement(
        ClinicalMeasurementRequest(measurement_id="MEAS-SAM-FAIL", appetite_consumed_g=10.0, **base_kwargs),
        reference_today=REF_TODAY,
    )
    assert ClinicalFlag.SAM_COMPLICATED in fail_dto.tier1_flags
    assert fail_dto.care_level == CareLevel.EXPRESS_LANE_NRC
    assert fail_dto.appetite_test_passed is False
    assert fail_dto.requires_express_lane is True


def test_infant_under_6m_sam_always_complicated_express_lane() -> None:
    # 3m girl (91d), 60.0 cm, 4.0 kg -> WLZ < -3.0 -> SAM_COMPLICATED (never uncomplicated RUTF)
    dto = evaluate_clinical_measurement(
        ClinicalMeasurementRequest(
            pseudonym_id="PS-GDC-INF01",
            awc_id="AWC-GDC-010",
            village_lgd_code="538410",
            measurement_id="MEAS-INF-SAM",
            sex="F",
            dob=REF_TODAY - timedelta(days=91),
            measurement_date=REF_TODAY,
            weight_kg=4.0,
            height_cm=60.0,
            posture="RECUMBENT",
            muac_cm=None,
        ),
        reference_today=REF_TODAY,
    )
    assert dto.quality_status == QualityStatus.VALID
    assert dto.whz is not None and dto.whz < -3.0
    assert ClinicalFlag.SAM_COMPLICATED in dto.tier1_flags
    assert dto.care_level == CareLevel.EXPRESS_LANE_NRC
    assert dto.requires_express_lane is True


def test_early_warning_trends_and_post_discharge_relapse() -> None:
    dob_12m = REF_TODAY - timedelta(days=365)

    # EW-1: 7.6 -> 7.5 -> 7.5 kg triggers FALTERING_WEIGHT_2M
    ew1_dto = evaluate_clinical_measurement(
        ClinicalMeasurementRequest(
            pseudonym_id="PS-GDC-EW1",
            awc_id="AWC-GDC-008",
            village_lgd_code="538408",
            measurement_id="MEAS-EW1",
            sex="F",
            dob=dob_12m,
            measurement_date=REF_TODAY,
            weight_kg=7.5,
            height_cm=75.3,
            posture="RECUMBENT",
            prior_visits=[
                PriorClinicalVisit(measurement_date=REF_TODAY - timedelta(days=60), weight_kg=7.6, height_cm=74.1, whz=-1.6),
                PriorClinicalVisit(measurement_date=REF_TODAY - timedelta(days=30), weight_kg=7.5, height_cm=74.7, whz=-1.8),
            ],
        ),
        reference_today=REF_TODAY,
    )
    assert ClinicalFlag.FALTERING_WEIGHT_2M in ew1_dto.tier1_flags

    # EW-2: -0.7 SD drop within 30 days (-0.8 -> -1.5 SD) triggers ACUTE_WHZ_DROP even if WHZ >= -2.0
    ew2_dto = evaluate_clinical_measurement(
        ClinicalMeasurementRequest(
            pseudonym_id="PS-GDC-EW2",
            awc_id="AWC-GDC-008",
            village_lgd_code="538408",
            measurement_id="MEAS-EW2",
            sex="M",
            dob=REF_TODAY - timedelta(days=548),
            measurement_date=REF_TODAY,
            weight_kg=9.4,
            height_cm=81.0,
            posture="RECUMBENT",
            prior_visits=[
                PriorClinicalVisit(measurement_date=REF_TODAY - timedelta(days=30), weight_kg=10.0, height_cm=80.5, whz=-0.8),
            ],
        ),
        reference_today=REF_TODAY,
    )
    assert ew2_dto.whz is not None and ew2_dto.whz >= -2.0
    assert ClinicalFlag.ACUTE_WHZ_DROP in ew2_dto.tier1_flags
    assert ew2_dto.care_level == CareLevel.AT_RISK_EARLY_WARNING

    # EW-3: 3 consecutive MAM visits trigger STAGNANT_MAM
    ew3_dto = evaluate_clinical_measurement(
        ClinicalMeasurementRequest(
            pseudonym_id="PS-GDC-EW3",
            awc_id="AWC-GDC-008",
            village_lgd_code="538408",
            measurement_id="MEAS-EW3",
            sex="M",
            dob=REF_TODAY - timedelta(days=426),
            measurement_date=REF_TODAY,
            weight_kg=8.0,
            height_cm=76.0,
            posture="RECUMBENT",
            prior_visits=[
                PriorClinicalVisit(measurement_date=REF_TODAY - timedelta(days=60), weight_kg=7.8, height_cm=75.0, whz=-2.3),
                PriorClinicalVisit(measurement_date=REF_TODAY - timedelta(days=30), weight_kg=7.9, height_cm=75.5, whz=-2.35),
            ],
        ),
        reference_today=REF_TODAY,
    )
    assert ClinicalFlag.MAM in ew3_dto.tier1_flags
    assert ClinicalFlag.STAGNANT_MAM in ew3_dto.tier1_flags

    # Post-discharge relapse within 60-day window -> POST_DISCHARGE_RELAPSE + Express Lane
    relapse_dto = evaluate_clinical_measurement(
        ClinicalMeasurementRequest(
            pseudonym_id="PS-GDC-RELAPSE",
            awc_id="AWC-GDC-011",
            village_lgd_code="538411",
            measurement_id="MEAS-RELAPSE",
            sex="M",
            dob=REF_TODAY - timedelta(days=540),
            measurement_date=REF_TODAY,
            weight_kg=6.7,
            height_cm=76.5,
            posture="RECUMBENT",
            post_discharge=PostDischargeContext(
                discharge_date=REF_TODAY - timedelta(days=15),
                discharge_weight_kg=7.1,
                target_weight_kg=7.4,
            ),
        ),
        reference_today=REF_TODAY,
    )
    assert ClinicalFlag.POST_DISCHARGE_RELAPSE in relapse_dto.tier1_flags
    assert relapse_dto.care_level == CareLevel.EXPRESS_LANE_NRC
    assert relapse_dto.requires_express_lane is True


def test_newborn_lbw_cutoffs_and_maternal_anc_protocol() -> None:
    # 2.1 kg -> DAY1_LBW_WATCHLIST + HBNC_LBW_WATCHLIST (express=False)
    lbw_dto = evaluate_newborn_birth(
        NewbornBirthInput(
            pseudonym_id="PS-GDC-LBW21",
            source_record_id="BIRTH-21",
            awc_id="AWC-GDC-009",
            village_lgd_code="538409",
            delivery_date=REF_TODAY - timedelta(days=1),
            birth_weight_kg=2.1,
            gestational_age_weeks=37,
        )
    )
    assert lbw_dto.source_type == EvaluationSourceType.BIRTH
    assert lbw_dto.measurement_id is None
    assert lbw_dto.tier1_flags == [ClinicalFlag.DAY1_LBW_WATCHLIST]
    assert lbw_dto.care_level == CareLevel.HBNC_LBW_WATCHLIST
    assert lbw_dto.requires_express_lane is False
    assert [d for d, _ in build_hbnc_schedule(REF_TODAY)] == list(HBNC_VISIT_DAYS)

    # 1.7 kg -> DAY1_FACILITY_CARE_LBW + SNCU_FACILITY_REFERRAL (express=True)
    fac_dto = evaluate_newborn_birth(
        NewbornBirthInput(
            pseudonym_id="PS-GDC-LBW17",
            source_record_id="BIRTH-17",
            awc_id="AWC-GDC-009",
            village_lgd_code="538409",
            delivery_date=REF_TODAY - timedelta(days=1),
            birth_weight_kg=1.7,
            gestational_age_weeks=36,
        )
    )
    assert ClinicalFlag.DAY1_FACILITY_CARE_LBW in fac_dto.tier1_flags
    assert ClinicalFlag.DAY1_PRETERM in fac_dto.tier1_flags
    assert fac_dto.care_level == CareLevel.SNCU_FACILITY_REFERRAL
    assert fac_dto.requires_express_lane is True

    # 1.4 kg -> DAY1_VLBW_URGENT + SNCU_FACILITY_REFERRAL (express=True)
    vlbw_dto = evaluate_newborn_birth(
        NewbornBirthInput(
            pseudonym_id="PS-GDC-VLBW14",
            source_record_id="BIRTH-14",
            awc_id="AWC-GDC-009",
            village_lgd_code="538409",
            delivery_date=REF_TODAY - timedelta(days=1),
            birth_weight_kg=1.4,
            gestational_age_weeks=33,
        )
    )
    assert ClinicalFlag.DAY1_VLBW_URGENT in vlbw_dto.tier1_flags
    assert vlbw_dto.care_level == CareLevel.SNCU_FACILITY_REFERRAL
    assert vlbw_dto.requires_express_lane is True

    # Maternal Hb 6.8 -> PW_SEVERE_ANAEMIA + PW_EXPRESS_PHC + express=True
    pw_severe = evaluate_maternal_anc(
        MaternalAncInput(
            mother_pseudonym_id="PS-GDC-PW68",
            source_record_id="MAT-68",
            awc_id="AWC-GDC-010",
            village_lgd_code="538410",
            visit_date=REF_TODAY,
            gestational_week=28,
            hb_g_dl=6.8,
            anc_weight_kg=44.5,
            prior_anc_weight_kg=43.8,
        )
    )
    assert pw_severe.source_type == EvaluationSourceType.MATERNAL
    assert ClinicalFlag.PW_SEVERE_ANAEMIA in pw_severe.tier1_flags
    assert ClinicalFlag.PW_POOR_GWG in pw_severe.tier1_flags
    assert pw_severe.care_level == CareLevel.PW_EXPRESS_PHC
    assert pw_severe.requires_express_lane is True

    # Maternal Hb 9.5 -> PW_ANAEMIA + PW_ROUTINE_JOINT (express=False)
    pw_mod = evaluate_maternal_anc(
        MaternalAncInput(
            mother_pseudonym_id="PS-GDC-PW95",
            source_record_id="MAT-95",
            awc_id="AWC-GDC-010",
            village_lgd_code="538410",
            visit_date=REF_TODAY,
            gestational_week=24,
            hb_g_dl=9.5,
            anc_weight_kg=48.0,
            prior_anc_weight_kg=46.5,
        )
    )
    assert pw_mod.tier1_flags == [ClinicalFlag.PW_ANAEMIA]
    assert pw_mod.care_level == CareLevel.PW_ROUTINE_JOINT
    assert pw_mod.requires_express_lane is False


def test_seeded_gadchiroli_continuity_hooks_and_router() -> None:
    ds = generate_gadchiroli_dataset(reference_date=REF_TODAY, seed=42)
    hooks = ds.metadata["hook_pseudonym_ids"]
    child_by_pid = {c.pseudonym_id: c for c in ds.children}
    awc_by_id = {a.awc_id: a for a in ds.awcs}

    # 1. HOOK-EW1-001
    ew1_pid = hooks[HOOK_EW1_REF]
    ew1_child = child_by_pid[ew1_pid]
    ew1_meas = [m for m in ds.measurements if m.pseudonym_id == ew1_pid]
    ew1_dto = evaluate_clinical_measurement(
        ClinicalMeasurementRequest(
            pseudonym_id=ew1_pid,
            awc_id=ew1_child.awc_id,
            village_lgd_code=ew1_child.village_lgd_code,
            measurement_id=ew1_meas[-1].measurement_id,
            sex=ew1_child.sex,
            dob=ew1_child.dob,
            measurement_date=ew1_meas[-1].measurement_date,
            weight_kg=ew1_meas[-1].weight_kg,
            height_cm=ew1_meas[-1].height_cm,
            posture=ew1_meas[-1].posture,
            prior_visits=[
                PriorClinicalVisit(
                    measurement_date=m.measurement_date,
                    weight_kg=m.weight_kg,
                    height_cm=m.height_cm,
                    whz=m.whz,
                )
                for m in ew1_meas[:-1]
            ],
        ),
        reference_today=REF_TODAY,
    )
    assert ClinicalFlag.FALTERING_WEIGHT_2M in ew1_dto.tier1_flags

    # 2a. HOOK-LBW-001
    lbw_pid = hooks[HOOK_LBW_REF]
    lbw_birth = next(b for b in ds.birth_records if b.child_pseudonym_id == lbw_pid)
    lbw_dto = evaluate_newborn_birth(
        NewbornBirthInput(
            pseudonym_id=lbw_pid,
            source_record_id=lbw_birth.birth_id,
            awc_id=lbw_birth.awc_id,
            village_lgd_code=awc_by_id[lbw_birth.awc_id].village_lgd_code,
            delivery_date=lbw_birth.delivery_date,
            birth_weight_kg=lbw_birth.birth_weight_kg,
            gestational_age_weeks=lbw_birth.gestational_age_weeks,
        )
    )
    assert ClinicalFlag.DAY1_LBW_WATCHLIST in lbw_dto.tier1_flags
    assert lbw_dto.care_level == CareLevel.HBNC_LBW_WATCHLIST

    # 2b. HOOK-PW-ANAEMIA-001
    pw_pid = hooks[HOOK_PW_ANAEMIA_REF]
    pw_prof = next(p for p in ds.maternal_profiles if p.mother_pseudonym_id == pw_pid)
    pw_dto = evaluate_maternal_anc(
        MaternalAncInput(
            mother_pseudonym_id=pw_pid,
            source_record_id=pw_prof.rch_ref_id,
            awc_id=pw_prof.awc_id,
            village_lgd_code=pw_prof.village_lgd_code,
            visit_date=REF_TODAY,
            gestational_week=pw_prof.gestational_week,
            hb_g_dl=pw_prof.hb_g_dl,
            anc_weight_kg=pw_prof.anc_weight_kg,
            prior_anc_weight_kg=pw_prof.prior_anc_weight_kg,
        )
    )
    assert ClinicalFlag.PW_SEVERE_ANAEMIA in pw_dto.tier1_flags
    assert pw_dto.care_level == CareLevel.PW_EXPRESS_PHC
    assert pw_dto.requires_express_lane is True

    # 3. HOOK-NRC-DISCHARGE-001
    nrc_hook = ds.nrc_discharge_hooks[0]
    assert nrc_hook.source_child_ref == HOOK_NRC_DISCHARGE_REF
    assert nrc_hook.pseudonym_id == hooks[HOOK_NRC_DISCHARGE_REF]

    # Router wiring checks
    route_paths = set(app.openapi()["paths"].keys())
    assert "/api/v1/clinical/evaluate" in route_paths
    assert "/api/v1/clinical/evaluate-maternal" in route_paths
    assert "/api/v1/clinical/evaluate-birth" in route_paths
    assert "/api/v1/clinical/appetite-test" in route_paths
    assert _run_sync_no_await(clinical_status()) == {"module": "clinical", "status": "ok"}
    app_resp = _run_sync_no_await(check_appetite_test(AppetiteTestRequest(weight_kg=6.2, age_months=18.0, consumed_g=30.0)))
    assert app_resp.required_min_dose_g == 22.5 and app_resp.passed is True


def test_clinical_modules_have_zero_sqlalchemy_imports() -> None:
    clinical_dir = Path(__file__).resolve().parents[2] / "app" / "clinical"
    for filename in ("protocol_2023.py", "longitudinal_trends.py", "maternal_newborn.py", "engine.py"):
        src = (clinical_dir / filename).read_text(encoding="utf-8").lower()
        assert "sqlalchemy" not in src, f"Unexpected SQLAlchemy import in {filename}"


def test_maternal_anc_bp_thresholds() -> None:
    normal = evaluate_maternal_anc(
        MaternalAncInput(
            mother_pseudonym_id="PS-BP-NORM",
            source_record_id="MAT-BP-1",
            awc_id="AWC-GDC-010",
            village_lgd_code="538410",
            visit_date=REF_TODAY,
            gestational_week=24,
            hb_g_dl=11.8,
            bp_systolic=120,
            bp_diastolic=80,
        )
    )
    assert normal.tier1_flags == [ClinicalFlag.NORMAL]
    assert normal.care_level == CareLevel.ROUTINE_AWC
    assert normal.requires_express_lane is False

    gestational = evaluate_maternal_anc(
        MaternalAncInput(
            mother_pseudonym_id="PS-BP-GEST",
            source_record_id="MAT-BP-2",
            awc_id="AWC-GDC-010",
            village_lgd_code="538410",
            visit_date=REF_TODAY,
            gestational_week=26,
            hb_g_dl=11.4,
            bp_systolic=144,
            bp_diastolic=92,
        )
    )
    assert gestational.tier1_flags == [ClinicalFlag.PW_HYPERTENSION]
    assert gestational.care_level == CareLevel.PW_ROUTINE_JOINT
    assert gestational.requires_express_lane is False

    severe = evaluate_maternal_anc(
        MaternalAncInput(
            mother_pseudonym_id="PS-BP-SEV",
            source_record_id="MAT-BP-3",
            awc_id="AWC-GDC-010",
            village_lgd_code="538410",
            visit_date=REF_TODAY,
            gestational_week=32,
            hb_g_dl=11.2,
            bp_systolic=162,
            bp_diastolic=112,
        )
    )
    assert severe.tier1_flags == [ClinicalFlag.PW_SEVERE_HYPERTENSION]
    assert severe.care_level == CareLevel.PW_EXPRESS_PHC
    assert severe.requires_express_lane is True

    # Severe anaemia + gestational hypertension preserves urgent Express Lane priority
    combined = evaluate_maternal_anc(
        MaternalAncInput(
            mother_pseudonym_id="PS-BP-COMBO",
            source_record_id="MAT-BP-4",
            awc_id="AWC-GDC-010",
            village_lgd_code="538410",
            visit_date=REF_TODAY,
            gestational_week=28,
            hb_g_dl=6.5,
            bp_systolic=144,
            bp_diastolic=92,
        )
    )
    assert ClinicalFlag.PW_SEVERE_ANAEMIA in combined.tier1_flags
    assert ClinicalFlag.PW_HYPERTENSION in combined.tier1_flags
    assert combined.care_level == CareLevel.PW_EXPRESS_PHC
    assert combined.requires_express_lane is True
