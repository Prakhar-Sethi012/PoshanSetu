from __future__ import annotations

import argparse
import asyncio
import csv
from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta, timezone
import hashlib
import json
import math
from pathlib import Path
import random
import sys
from typing import Any
from uuid import uuid4

_BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(_BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(_BACKEND_ROOT))

import numpy as np
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.security import hash_mpin
from app.identity.service import IdentityService
from app.shared.enums import POST_DISCHARGE_VISIT_DAYS
from app.quality.who_lms import (
    AGE_CUTOFF_24M_DAYS,
    POSTURE_ADJUSTMENT_CM,
    WFH_MAX_CM,
    WFH_MIN_CM,
    WFL_MAX_CM,
    WFL_MIN_CM,
    _interpolate_lenhei_lms,
    _load_lms_tables,
    calculate_who_zscores,
)
from app.shared.auth_stub import set_system_rls_context
from app.shared.clock import get_now
from app.shared.db import AsyncSessionLocal
from app.shared.enums import (
    BivRootCause,
    CareLevel,
    ClinicalFlag,
    MeasurementSource,
    QualityStatus,
)
from app.shared.identity_stub import (
    BeneficiaryMintDTO,
    IdentityMintProtocol,
    MintedBeneficiaryResult,
    StubIdentityMinter,
)

REFERENCE_DIR = Path(__file__).resolve().parents[1] / "data" / "reference"
LGD_CSV_PATH = REFERENCE_DIR / "gadchiroli_lgd_hierarchy.csv"

TOTAL_CHILDREN = 6000
DIGIT_HEAPING_AWC_COUNT = 5
SCALE_DRIFT_AWC_COUNT = 2
MIGRANT_CHILD_COUNT = 30
LOCKED_DOB_CHILD_COUNT = 15
OEDEMA_DANGER_CHILD_COUNT = 8

HOOK_EW1_REF = "HOOK-EW1-001"
HOOK_LBW_REF = "HOOK-LBW-001"
HOOK_PW_ANAEMIA_REF = "HOOK-PW-ANAEMIA-001"
HOOK_NRC_DISCHARGE_REF = "HOOK-NRC-DISCHARGE-001"

_CHILD_FIRST_NAMES_F = (
    "Aarohi",
    "Ananya",
    "Diya",
    "Gauri",
    "Ishani",
    "Kavya",
    "Mahi",
    "Nandini",
    "Pooja",
    "Rutuja",
    "Saanvi",
    "Thanusree",
)
_CHILD_FIRST_NAMES_M = (
    "Aarav",
    "Aditya",
    "Atharv",
    "Devansh",
    "Ishaan",
    "Kabir",
    "Omkar",
    "Prakhar",
    "Reyansh",
    "Rudra",
    "Shaurya",
    "Vyom",
)
_MOTHER_FIRST_NAMES = (
    "Anita",
    "Ashwini",
    "Bharti",
    "Chhaya",
    "Deepali",
    "Jyoti",
    "Kalpana",
    "Lata",
    "Mangal",
    "Meena",
    "Pallavi",
    "Priya",
    "Rekha",
    "Savita",
    "Sunita",
    "Vandana",
)
_SURNAMES = (
    "Madavi",
    "Kumbhare",
    "Gota",
    "Pendor",
    "Usendi",
    "Meshram",
    "Atram",
    "Shedge",
    "Kove",
    "Naitam",
    "Veladi",
    "Tumram",
)
_DANGER_SIGNS_POOL = (
    ["NOT_ABLE_TO_DRINK", "LETHARGIC"],
    ["PERSISTENT_VOMITING", "HIGH_FEVER"],
    ["CONVULSIONS", "FAST_BREATHING"],
    ["HYPOTHERMIA", "NOT_ABLE_TO_DRINK"],
)


@dataclass(frozen=True)
class AwcNode:
    district_id: str
    district_name: str
    block_id: str
    block_name: str
    sector_id: str
    sector_name: str
    village_lgd_code: str
    village_name: str
    phc_id: str
    phc_name: str
    awc_id: str


@dataclass
class SeededBeneficiary:
    pseudonym_id: str
    source_child_ref: str
    awc_id: str
    village_lgd_code: str
    sector_id: str
    block_id: str
    district_id: str
    sex: str
    dob: date
    migration_status: str
    school_going_flag: bool
    created_at: datetime
    mint_dto: BeneficiaryMintDTO
    is_mother: bool = False
    is_locked_dob_biv: bool = False
    is_oedema_or_danger: bool = False
    hook_tag: str | None = None


@dataclass
class SeededMotherChildLink:
    link_id: str
    mother_pseudonym_id: str
    child_pseudonym_id: str
    link_method: str
    match_probability: float
    created_at: datetime


@dataclass
class SeededMaternalProfile:
    mother_pseudonym_id: str
    source_ref: str
    awc_id: str
    village_lgd_code: str
    rch_ref_id: str
    lmp_date: date
    edd_date: date
    gestational_week: int
    hb_g_dl: float
    anc_weight_kg: float
    prior_anc_weight_kg: float
    ifa_compliant: bool
    updated_at: datetime


@dataclass
class SeededBirthRecord:
    birth_id: str
    mother_pseudonym_id: str
    child_pseudonym_id: str
    awc_id: str
    delivery_date: date
    birth_weight_kg: float
    gestational_age_weeks: int
    facility_id: str
    uwin_rch_ref_id: str
    created_at: datetime


@dataclass
class SeededMeasurement:
    measurement_id: str
    pseudonym_id: str
    awc_id: str
    measurement_date: date
    poshan_sync_timestamp: datetime
    ingested_at: datetime
    weight_kg: float
    height_cm: float
    posture: str
    muac_cm: float | None
    oedema_grade: str
    feeding_difficulty_flag: bool
    whz: float | None
    waz: float | None
    haz: float | None
    baz: float | None
    quality_status: str
    source: str
    client_event_id: str | None = None
    biv_root_cause: str | None = None
    validation_error_codes: list[str] = field(default_factory=list)


@dataclass
class SeededQualityFlag:
    flag_id: str
    measurement_id: str
    validation_error_codes: list[str]
    biv_root_cause: str | None
    longitudinal_flags: list[str] | None
    created_at: datetime


@dataclass
class SeededClinicalEvaluation:
    eval_id: str
    measurement_id: str
    pseudonym_id: str
    tier1_flags: list[str]
    care_level: str
    danger_signs: list[str]
    appetite_test_dose_g: float | None
    appetite_test_passed: bool | None
    requires_express_lane: bool
    evaluated_at: datetime


@dataclass
class SeededNrcDischargeHook:
    case_id: str
    pseudonym_id: str
    source_child_ref: str
    awc_id: str
    village_lgd_code: str
    sector_id: str
    block_id: str
    phc_id: str
    admission_weight_kg: float
    discharge_weight_kg: float
    target_weight_kg: float
    discharge_date: date


@dataclass
class GadchiroliDataset:
    reference_date: date
    seed: int
    awcs: list[AwcNode]
    children: list[SeededBeneficiary]
    mothers: list[SeededBeneficiary]
    mother_child_links: list[SeededMotherChildLink]
    maternal_profiles: list[SeededMaternalProfile]
    birth_records: list[SeededBirthRecord]
    measurements: list[SeededMeasurement]
    quality_flags: list[SeededQualityFlag]
    clinical_evaluations: list[SeededClinicalEvaluation]
    nrc_discharge_hooks: list[SeededNrcDischargeHook]
    ingestion_batch: dict[str, Any]
    metadata: dict[str, Any]


def load_gadchiroli_awcs(csv_path: Path = LGD_CSV_PATH) -> list[AwcNode]:
    """Load the 150 Gadchiroli AWCs from the locked LGD hierarchy CSV."""
    if not csv_path.exists():
        raise FileNotFoundError(f"Missing reference file: {csv_path}")
    with csv_path.open("r", encoding="utf-8", newline="") as handle:
        return [AwcNode(**row) for row in csv.DictReader(handle)]


def _mint_stub_sync(minter: StubIdentityMinter, dto: BeneficiaryMintDTO) -> MintedBeneficiaryResult:
    """Drive StubIdentityMinter.mint_beneficiary synchronously without opening an event loop."""
    coro = minter.mint_beneficiary(None, dto)
    try:
        coro.send(None)
    except StopIteration as exc:
        return exc.value
    raise RuntimeError("StubIdentityMinter.mint_beneficiary yielded unexpectedly")


def _inverse_lms(z: float, l_val: float, m_val: float, s_val: float) -> float:
    """Inverse Box-Cox LMS transform (with SD23 tail inverse for |Z| > 3)."""
    if z > 3.0:
        sd2pos = m_val * ((1.0 + 2.0 * l_val * s_val) ** (1.0 / l_val))
        sd3pos = m_val * ((1.0 + 3.0 * l_val * s_val) ** (1.0 / l_val))
        return sd3pos + (z - 3.0) * (sd3pos - sd2pos)
    if z < -3.0:
        sd2neg = m_val * ((1.0 - 2.0 * l_val * s_val) ** (1.0 / l_val))
        sd3neg = m_val * ((1.0 - 3.0 * l_val * s_val) ** (1.0 / l_val))
        return sd3neg + (z + 3.0) * (sd2neg - sd3neg)
    if abs(l_val) < 1e-9:
        return m_val * math.exp(s_val * z)
    inner = max(0.05, 1.0 + l_val * s_val * z)
    return m_val * (inner ** (1.0 / l_val))


def _derive_measurement_eval(
    whz: float | None,
    waz: float | None,
    haz: float | None,
    oedema_grade: str,
    danger_signs: list[str],
    quality_status: QualityStatus,
) -> tuple[list[str], str, bool]:
    if quality_status != QualityStatus.VALID:
        return [], CareLevel.ROUTINE_AWC.value, False

    flags: list[str] = []
    requires_express = False

    if oedema_grade != "NONE" or danger_signs:
        flags.append(ClinicalFlag.SAM_COMPLICATED.value)
        requires_express = True
        care_level = CareLevel.EXPRESS_LANE_NRC.value
    elif whz is not None and whz < -3.0:
        flags.append(ClinicalFlag.SAM_UNCOMPLICATED.value)
        care_level = CareLevel.SAM_UNCOMPLICATED_AWC_PHC.value
    elif whz is not None and whz < -2.0:
        flags.append(ClinicalFlag.MAM.value)
        care_level = CareLevel.MAM_SUW_MONITORING.value
    else:
        care_level = CareLevel.ROUTINE_AWC.value

    if waz is not None:
        if waz < -3.0:
            flags.append(ClinicalFlag.SUW.value)
        elif waz < -2.0:
            flags.append(ClinicalFlag.MUW.value)

    if haz is not None and haz < -2.0:
        flags.append(ClinicalFlag.STUNTED.value)

    if not flags:
        flags.append(ClinicalFlag.NORMAL.value)

    return flags, care_level, requires_express


def generate_gadchiroli_dataset(
    reference_date: date | None = None,
    seed: int = 42,
    now_utc: datetime | None = None,
) -> GadchiroliDataset:
    """Pure deterministic generator for the 150-AWC, 6,000-child Gadchiroli synthetic cohort."""
    random.seed(seed)
    np.random.seed(seed)

    if now_utc is None:
        now_utc = (
            datetime.combine(reference_date, time(6, 0, 0), tzinfo=timezone.utc)
            if reference_date is not None
            else get_now()
        )
    if reference_date is None:
        reference_date = now_utc.date()

    awcs = load_gadchiroli_awcs()
    lms = _load_lms_tables()
    age_tables = lms["age_tables"]
    lenhei_tables = lms["lenhei_tables"]
    minter = StubIdentityMinter()

    # Reserve clean vs dirty AWCs deterministically
    digit_heaping_awcs = [awcs[i].awc_id for i in range(DIGIT_HEAPING_AWC_COUNT)]
    scale_drift_pos_awc = awcs[DIGIT_HEAPING_AWC_COUNT].awc_id
    scale_drift_neg_awc = awcs[DIGIT_HEAPING_AWC_COUNT + 1].awc_id
    scale_drift_awcs = [scale_drift_pos_awc, scale_drift_neg_awc]
    dirty_awc_set = set(digit_heaping_awcs) | set(scale_drift_awcs)

    # Clean AWCs starting at index 7 host the 3 continuity hooks
    hook_ew1_awc = awcs[7]
    hook_lbw_awc = awcs[8]
    hook_pw_awc = awcs[9]
    hook_nrc_awc = awcs[10]

    # Pre-assign special indices across the 6,000 children (40 per AWC)
    # 0..5999 -> awc_idx = i // 40, slot = i % 40
    # Put special cohorts in clean AWCs (>= index 11) so dirty-AWC tests remain isolated
    clean_indices = [i for i in range(TOTAL_CHILDREN) if awcs[i // 40].awc_id not in dirty_awc_set]
    hook_ew1_idx = 7 * 40
    hook_lbw_idx = 8 * 40
    hook_nrc_idx = 10 * 40
    reserved_hooks = {hook_ew1_idx, hook_lbw_idx, hook_nrc_idx}

    pool_for_injections = [i for i in clean_indices if i not in reserved_hooks and (i // 40) >= 11]
    # 30 migrant children = 15 paired records across neighboring AWCs
    migrant_out_indices = pool_for_injections[:15]
    migrant_in_indices = [idx + 40 for idx in migrant_out_indices]
    migrant_index_set = set(migrant_out_indices) | set(migrant_in_indices)

    remaining_pool = [i for i in pool_for_injections if i not in migrant_index_set]
    locked_dob_indices = set(remaining_pool[:LOCKED_DOB_CHILD_COUNT])
    oedema_danger_indices = set(
        remaining_pool[LOCKED_DOB_CHILD_COUNT : LOCKED_DOB_CHILD_COUNT + OEDEMA_DANGER_CHILD_COUNT]
    )

    migrant_pair_lookup: dict[int, tuple[int, int]] = {}
    for pair_num, (out_idx, in_idx) in enumerate(zip(migrant_out_indices, migrant_in_indices)):
        migrant_pair_lookup[out_idx] = (pair_num, 0)
        migrant_pair_lookup[in_idx] = (pair_num, 1)

    # Pre-draw vectorized normal traits for baseline calibration
    # Calibrated to ~19.5-20.5% wasting (WHZ < -2) and ~5.0-5.8% severe wasting (WHZ < -3)
    base_whz_draws = np.random.normal(loc=-0.96, scale=1.24, size=TOTAL_CHILDREN)
    base_haz_draws = np.random.normal(loc=-1.15, scale=1.05, size=TOTAL_CHILDREN)
    visit_count_draws = np.random.randint(3, 7, size=TOTAL_CHILDREN)  # 3..6 monthly visits
    age_month_draws = np.random.randint(5, 58, size=TOTAL_CHILDREN)

    children: list[SeededBeneficiary] = []
    mothers: list[SeededBeneficiary] = []
    mother_child_links: list[SeededMotherChildLink] = []
    maternal_profiles: list[SeededMaternalProfile] = []
    birth_records: list[SeededBirthRecord] = []
    measurements: list[SeededMeasurement] = []
    quality_flags: list[SeededQualityFlag] = []
    clinical_evaluations: list[SeededClinicalEvaluation] = []
    nrc_discharge_hooks: list[SeededNrcDischargeHook] = []

    seen_pseudonyms: set[str] = set()
    migrant_pairs_meta: list[dict[str, str]] = []
    pair_out_records: dict[int, dict[str, Any]] = {}

    def _next_unique_mint(dto: BeneficiaryMintDTO) -> tuple[MintedBeneficiaryResult, BeneficiaryMintDTO]:
        base_ref = dto.source_child_ref
        candidate_dto = dto
        attempt = 0
        while True:
            minted = _mint_stub_sync(minter, candidate_dto)
            if minted.pseudonym_id not in seen_pseudonyms:
                seen_pseudonyms.add(minted.pseudonym_id)
                return minted, candidate_dto
            attempt += 1
            candidate_dto = dto.model_copy(update={"source_child_ref": f"{base_ref}-R{attempt}"})

    for i in range(TOTAL_CHILDREN):
        awc = awcs[i // 40]
        sex = "F" if (i % 2 == 0) else "M"
        sex_key = "girls" if sex == "F" else "boys"
        surname = _SURNAMES[i % len(_SURNAMES)]
        first_pool = _CHILD_FIRST_NAMES_F if sex == "F" else _CHILD_FIRST_NAMES_M
        child_name = f"{first_pool[i % len(first_pool)]} {surname}"
        mother_name = f"{_MOTHER_FIRST_NAMES[i % len(_MOTHER_FIRST_NAMES)]} {surname}"

        age_months = int(age_month_draws[i])
        dob = reference_date - timedelta(days=age_months * 30 + int(np.random.randint(0, 28)))
        n_visits = int(visit_count_draws[i])
        migration_status = "RESIDENT"
        abha_raw: str | None = f"91-{1000 + (i % 9000):04d}-{2000 + (i // 10) % 8000:04d}-{1000 + i % 9000:04d}"
        source_child_ref = f"PT-GDC-{i + 1:05d}"
        hook_tag: str | None = None

        # Continuity hooks override demographics/ref
        if i == hook_ew1_idx:
            source_child_ref = HOOK_EW1_REF
            hook_tag = HOOK_EW1_REF
            sex = "F"
            sex_key = "girls"
            dob = reference_date - timedelta(days=365)  # 12 months
            n_visits = 4
        elif i == hook_lbw_idx:
            source_child_ref = HOOK_LBW_REF
            hook_tag = HOOK_LBW_REF
            sex = "M"
            sex_key = "boys"
            dob = reference_date - timedelta(days=1)  # Day-1 newborn
            n_visits = 1
        elif i == hook_nrc_idx:
            source_child_ref = HOOK_NRC_DISCHARGE_REF
            hook_tag = HOOK_NRC_DISCHARGE_REF
            sex = "M"
            sex_key = "boys"
            dob = reference_date - timedelta(days=540)  # 18 months
            n_visits = 4

        # Migrant paired records (30 children total, blank ABHA)
        if i in migrant_pair_lookup:
            pair_num, role_flag = migrant_pair_lookup[i]
            abha_raw = None
            if role_flag == 0:
                migration_status = "MIGRATED_OUT"
                pair_out_records[pair_num] = {
                    "child_name": child_name,
                    "mother_name": mother_name,
                    "dob": dob,
                    "sex": sex,
                    "surname": surname,
                }
            else:
                migration_status = "MIGRANT_IN"
                orig = pair_out_records[pair_num]
                # Slight name + DOB variation for Dev A's Splink matcher
                first, last = orig["child_name"].split(" ", 1)
                child_name = f"{first[:-1]}a {last}" if not first.endswith("a") else f"{first}h {last}"
                mother_name = orig["mother_name"]
                dob = orig["dob"] + timedelta(days=2)
                sex = orig["sex"]
                sex_key = "girls" if sex == "F" else "boys"

        is_locked_dob = i in locked_dob_indices
        if is_locked_dob:
            # Recorded DOB is locked ~59 months earlier while child is physically ~5 months old (WHO Flag 6: HAZ < -6 & WAZ < -6, WHZ normal)
            dob = reference_date - timedelta(days=1800)

        guardian_phone = f"98{70000000 + i:08d}"
        child_dto = BeneficiaryMintDTO(
            source_child_ref=source_child_ref,
            awc_id=awc.awc_id,
            village_lgd_code=awc.village_lgd_code,
            sector_id=awc.sector_id,
            block_id=awc.block_id,
            district_id=awc.district_id,
            sex=sex,
            dob=dob,
            child_name=child_name,
            mother_name=mother_name,
            guardian_phone=guardian_phone,
            abha_raw=abha_raw,
            migration_status=migration_status,
            school_going_flag=(reference_date - dob).days >= 1095 and (i % 3 == 0),
        )
        minted_child, child_dto = _next_unique_mint(child_dto)
        source_child_ref = child_dto.source_child_ref

        if i in migrant_pair_lookup:
            pair_num, role_flag = migrant_pair_lookup[i]
            if role_flag == 0:
                pair_out_records[pair_num]["out_pseudonym_id"] = minted_child.pseudonym_id
                pair_out_records[pair_num]["out_awc_id"] = awc.awc_id
            else:
                migrant_pairs_meta.append(
                    {
                        "out_pseudonym_id": pair_out_records[pair_num]["out_pseudonym_id"],
                        "out_awc_id": pair_out_records[pair_num]["out_awc_id"],
                        "in_pseudonym_id": minted_child.pseudonym_id,
                        "in_awc_id": awc.awc_id,
                    }
                )

        is_oedema_danger = i in oedema_danger_indices
        children.append(
            SeededBeneficiary(
                pseudonym_id=minted_child.pseudonym_id,
                source_child_ref=source_child_ref,
                awc_id=awc.awc_id,
                village_lgd_code=awc.village_lgd_code,
                sector_id=awc.sector_id,
                block_id=awc.block_id,
                district_id=awc.district_id,
                sex=sex,
                dob=dob,
                migration_status=migration_status,
                school_going_flag=child_dto.school_going_flag,
                created_at=now_utc,
                mint_dto=child_dto,
                is_mother=False,
                is_locked_dob_biv=is_locked_dob,
                is_oedema_or_danger=is_oedema_danger,
                hook_tag=hook_tag,
            )
        )

        # Mint linked mother (1 per 2 children + dedicated mothers for hooks)
        if i % 2 == 0 or hook_tag is not None:
            mother_ref = f"MTH-GDC-{i + 1:05d}"
            mother_dob = date(1998, 1, 1) + timedelta(days=(i * 17) % 2500)
            mother_dto = BeneficiaryMintDTO(
                source_child_ref=mother_ref,
                awc_id=awc.awc_id,
                village_lgd_code=awc.village_lgd_code,
                sector_id=awc.sector_id,
                block_id=awc.block_id,
                district_id=awc.district_id,
                sex="F",
                dob=mother_dob,
                child_name=mother_name,
                mother_name=f"Grandmother {surname}",
                guardian_phone=guardian_phone,
                abha_raw=abha_raw,
                migration_status=migration_status,
                school_going_flag=False,
            )
            minted_mother, mother_dto = _next_unique_mint(mother_dto)
            mother_ref = mother_dto.source_child_ref
            mothers.append(
                SeededBeneficiary(
                    pseudonym_id=minted_mother.pseudonym_id,
                    source_child_ref=mother_ref,
                    awc_id=awc.awc_id,
                    village_lgd_code=awc.village_lgd_code,
                    sector_id=awc.sector_id,
                    block_id=awc.block_id,
                    district_id=awc.district_id,
                    sex="F",
                    dob=mother_dob,
                    migration_status=migration_status,
                    school_going_flag=False,
                    created_at=now_utc,
                    mint_dto=mother_dto,
                    is_mother=True,
                )
            )
            current_mother_pid = minted_mother.pseudonym_id

            # Seed pregnant/lactating maternal profile for ~25% of mothers
            if i % 8 == 0:
                gest_week = 16 + (i % 22)
                lmp_date = reference_date - timedelta(days=gest_week * 7)
                edd_date = lmp_date + timedelta(days=280)
                hb_val = round(float(np.clip(np.random.normal(10.8, 1.3), 7.4, 13.5)), 1)
                prior_wt = round(44.0 + (i % 10) * 0.9, 1)
                anc_wt = round(prior_wt + (1.2 if i % 24 != 0 else 0.5), 1)
                maternal_profiles.append(
                    SeededMaternalProfile(
                        mother_pseudonym_id=current_mother_pid,
                        source_ref=mother_ref,
                        awc_id=awc.awc_id,
                        village_lgd_code=awc.village_lgd_code,
                        rch_ref_id=f"RCH-GDC-{i + 1:06d}",
                        lmp_date=lmp_date,
                        edd_date=edd_date,
                        gestational_week=gest_week,
                        hb_g_dl=hb_val,
                        anc_weight_kg=anc_wt,
                        prior_anc_weight_kg=prior_wt,
                        ifa_compliant=(hb_val >= 10.5),
                        updated_at=now_utc,
                    )
                )
        else:
            current_mother_pid = mothers[-1].pseudonym_id

        mother_child_links.append(
            SeededMotherChildLink(
                link_id=f"MCL-{i + 1:05d}",
                mother_pseudonym_id=current_mother_pid,
                child_pseudonym_id=minted_child.pseudonym_id,
                link_method="RCH_PHONE_EXACT",
                match_probability=0.99,
                created_at=now_utc,
            )
        )

        # Birth record for HOOK-LBW-001 (plus sample birth records for infants <= 6m)
        if i == hook_lbw_idx:
            birth_records.append(
                SeededBirthRecord(
                    birth_id="BRT-HOOK-LBW-001",
                    mother_pseudonym_id=current_mother_pid,
                    child_pseudonym_id=minted_child.pseudonym_id,
                    awc_id=awc.awc_id,
                    delivery_date=dob,
                    birth_weight_kg=2.1,
                    gestational_age_weeks=37,
                    facility_id=awc.phc_id,
                    uwin_rch_ref_id="UWIN-HOOK-LBW-001",
                    created_at=now_utc,
                )
            )
        elif (reference_date - dob).days <= 180:
            bw = round(float(np.clip(np.random.normal(2.75, 0.35), 1.9, 3.8)), 2)
            birth_records.append(
                SeededBirthRecord(
                    birth_id=f"BRT-GDC-{i + 1:05d}",
                    mother_pseudonym_id=current_mother_pid,
                    child_pseudonym_id=minted_child.pseudonym_id,
                    awc_id=awc.awc_id,
                    delivery_date=dob,
                    birth_weight_kg=bw,
                    gestational_age_weeks=38 if bw >= 2.3 else 36,
                    facility_id=awc.phc_id,
                    uwin_rch_ref_id=f"UWIN-GDC-{i + 1:05d}",
                    created_at=now_utc,
                )
            )

        # Generate longitudinal measurements (trailing months up to reference_date)
        target_whz = float(base_whz_draws[i])
        target_haz = float(base_haz_draws[i])

        for v_idx in range(n_visits):
            months_ago = n_visits - 1 - v_idx
            m_date = reference_date - timedelta(days=months_ago * 30)
            age_days = (m_date - dob).days
            if age_days < 0:
                age_days = 0
                m_date = dob
            if age_days > 1826:
                age_days = 1826

            posture = "RECUMBENT" if age_days < AGE_CUTOFF_24M_DAYS else "STANDING"
            oedema_grade = "NONE"
            danger_signs: list[str] = []
            feeding_diff = False

            if is_locked_dob:
                # Actual physical child is ~5 months old despite DOB locked 1800 days earlier
                raw_h = round(65.5 + v_idx * 0.2, 1)
                # Keep WHZ normal against WFH table at this height while WAZ < -6 and HAZ < -6 at ~59m
                l_w, m_w, s_w = _interpolate_lenhei_lms(
                    lenhei_tables[f"wfh_{sex_key}"], raw_h, WFH_MIN_CM, WFH_MAX_CM
                )
                raw_w = round(_inverse_lms(-1.0, l_w, m_w, s_w), 1)
                posture = "STANDING"
            elif i == hook_ew1_idx:
                # HOOK-EW1-001: consecutive flat/falling weight (7.6 -> 7.5 -> 7.5 kg)
                ew_weights = (7.4, 7.6, 7.5, 7.5)
                raw_h = round(73.5 + v_idx * 0.6, 1)
                raw_w = ew_weights[v_idx]
            elif i == hook_lbw_idx:
                # HOOK-LBW-001: Day-1 newborn 2.1 kg
                raw_h = 46.5
                raw_w = 2.1
            elif i == hook_nrc_idx:
                # HOOK-NRC-DISCHARGE-001: SAM -> NRC admission 6.2 kg -> discharge 7.1 kg
                nrc_weights = (6.3, 6.2, 6.8, 7.1)
                raw_h = round(77.5 + v_idx * 0.4, 1)
                raw_w = nrc_weights[v_idx]
            else:
                # Inverse WHO 2006 LMS generation with mild visit-to-visit noise
                visit_haz = target_haz + float(np.random.normal(0.0, 0.04))
                visit_whz = target_whz + float(np.random.normal(0.0, 0.08))

                l_h, m_h, s_h = age_tables[f"lhfa_{sex_key}"][age_days]
                raw_h = round(_inverse_lms(visit_haz, l_h, m_h, s_h), 1)
                if age_days < AGE_CUTOFF_24M_DAYS:
                    raw_h = max(WFL_MIN_CM + 0.5, min(WFL_MAX_CM - 0.5, raw_h))
                    l_w, m_w, s_w = _interpolate_lenhei_lms(
                        lenhei_tables[f"wfl_{sex_key}"], raw_h, WFL_MIN_CM, WFL_MAX_CM
                    )
                else:
                    raw_h = max(WFH_MIN_CM + 0.5, min(WFH_MAX_CM - 0.5, raw_h))
                    l_w, m_w, s_w = _interpolate_lenhei_lms(
                        lenhei_tables[f"wfh_{sex_key}"], raw_h, WFH_MIN_CM, WFH_MAX_CM
                    )

                raw_w = round(max(1.8, _inverse_lms(visit_whz, l_w, m_w, s_w)), 1)

                # Dirty data injection 1: 5 AWCs with >50% terminal digit heaping (.0 / .5) in trailing 90d
                if awc.awc_id in digit_heaping_awcs and (reference_date - m_date).days <= 90:
                    if (i + v_idx) % 4 != 0:  # 75% rounded to nearest 0.5 kg
                        raw_w = round(round(raw_w * 2.0) / 2.0, 1)

                # Dirty data injection 2: 2 AWCs with scale drift (+/- 0.4 kg) starting 30 days ago
                if (reference_date - m_date).days <= 30:
                    if awc.awc_id == scale_drift_pos_awc:
                        raw_w = round(raw_w + 0.4, 1)
                    elif awc.awc_id == scale_drift_neg_awc:
                        raw_w = round(max(1.8, raw_w - 0.4), 1)

                # Dirty data injection 5: 8 children with bilateral oedema or medical danger signs on latest visit
                if is_oedema_danger and v_idx == n_visits - 1:
                    danger_idx = sorted(oedema_danger_indices).index(i)
                    if danger_idx < 4:
                        oedema_grade = ("+", "++", "+++", "++")[danger_idx]
                    else:
                        danger_signs = list(_DANGER_SIGNS_POOL[danger_idx - 4])
                        feeding_diff = True

            z_res = calculate_who_zscores(
                sex=sex,
                weight_kg=raw_w,
                height_cm=raw_h,
                posture=posture,
                age_days=age_days,
            )

            # Determine QualityStatus & BIV (explicitly preserve dirty data, never auto-correct)
            q_status = QualityStatus.VALID
            biv_cause: str | None = None
            err_codes: list[str] = []
            if (
                z_res.haz is not None
                and z_res.waz is not None
                and z_res.whz is not None
                and (z_res.haz < -6.0 or z_res.haz > 6.0)
                and (z_res.waz < -6.0 or z_res.waz > 5.0)
                and abs(z_res.whz) <= 5.0
            ):
                q_status = QualityStatus.FLAGGED_BIV
                biv_cause = BivRootCause.SUSPECT_DOB_AGE.value
                err_codes = ["WHO_BIV_FLAG_6_SUSPECT_DOB_AGE"]

            meas_id = f"MEAS-GDC-{i + 1:05d}-{v_idx + 1}"
            sync_ts = datetime.combine(m_date, time(10, 0, 0), tzinfo=timezone.utc)
            muac_cm: float | None = None
            if age_days >= 180:
                base_muac = 13.4 if (z_res.whz or 0.0) >= -2.0 else (11.9 if (z_res.whz or 0.0) >= -3.0 else 11.1)
                muac_cm = round(base_muac, 1)

            measurements.append(
                SeededMeasurement(
                    measurement_id=meas_id,
                    pseudonym_id=minted_child.pseudonym_id,
                    awc_id=awc.awc_id,
                    measurement_date=m_date,
                    poshan_sync_timestamp=sync_ts,
                    ingested_at=now_utc,
                    weight_kg=raw_w,
                    height_cm=raw_h,
                    posture=posture,
                    muac_cm=muac_cm,
                    oedema_grade=oedema_grade,
                    feeding_difficulty_flag=feeding_diff,
                    whz=z_res.whz,
                    waz=z_res.waz,
                    haz=z_res.haz,
                    baz=z_res.baz,
                    quality_status=q_status.value,
                    source=MeasurementSource.POSHAN_EXPORT.value,
                    client_event_id=None,
                    biv_root_cause=biv_cause,
                    validation_error_codes=err_codes,
                )
            )

            if q_status != QualityStatus.VALID:
                quality_flags.append(
                    SeededQualityFlag(
                        flag_id=f"QF-{meas_id}",
                        measurement_id=meas_id,
                        validation_error_codes=err_codes,
                        biv_root_cause=biv_cause,
                        longitudinal_flags=None,
                        created_at=now_utc,
                    )
                )

            # Evaluate Tier 1 clinical flags on latest measurement (or flagged/hook measurements)
            if v_idx == n_visits - 1 and q_status == QualityStatus.VALID:
                if i == hook_ew1_idx:
                    tier1_flags = [ClinicalFlag.FALTERING_WEIGHT_2M.value]
                    care_level = CareLevel.AT_RISK_EARLY_WARNING.value
                    express = False
                elif i == hook_lbw_idx:
                    tier1_flags = [ClinicalFlag.DAY1_LBW_WATCHLIST.value]
                    care_level = CareLevel.HBNC_LBW_WATCHLIST.value
                    express = False
                else:
                    tier1_flags, care_level, express = _derive_measurement_eval(
                        z_res.whz, z_res.waz, z_res.haz, oedema_grade, danger_signs, q_status
                    )

                clinical_evaluations.append(
                    SeededClinicalEvaluation(
                        eval_id=f"EVAL-{meas_id}",
                        measurement_id=meas_id,
                        pseudonym_id=minted_child.pseudonym_id,
                        tier1_flags=tier1_flags,
                        care_level=care_level,
                        danger_signs=danger_signs,
                        appetite_test_dose_g=None,
                        appetite_test_passed=None,
                        requires_express_lane=express,
                        evaluated_at=now_utc,
                    )
                )

        if i == hook_nrc_idx:
            nrc_discharge_hooks.append(
                SeededNrcDischargeHook(
                    case_id="CASE-HOOK-NRC-DISCHARGE-001",
                    pseudonym_id=minted_child.pseudonym_id,
                    source_child_ref=HOOK_NRC_DISCHARGE_REF,
                    awc_id=awc.awc_id,
                    village_lgd_code=awc.village_lgd_code,
                    sector_id=awc.sector_id,
                    block_id=awc.block_id,
                    phc_id=awc.phc_id,
                    admission_weight_kg=6.2,
                    discharge_weight_kg=7.1,
                    target_weight_kg=7.4,
                    discharge_date=reference_date,
                )
            )

    # Continuity Hook: HOOK-PW-ANAEMIA-001 (Pregnant Woman with severe anaemia Hb=6.8 g/dL)
    pw_dob = date(2000, 4, 15)
    pw_dto = BeneficiaryMintDTO(
        source_child_ref=HOOK_PW_ANAEMIA_REF,
        awc_id=hook_pw_awc.awc_id,
        village_lgd_code=hook_pw_awc.village_lgd_code,
        sector_id=hook_pw_awc.sector_id,
        block_id=hook_pw_awc.block_id,
        district_id=hook_pw_awc.district_id,
        sex="F",
        dob=pw_dob,
        child_name="Sunita Madavi",
        mother_name="Mangal Madavi",
        guardian_phone="9899990001",
        abha_raw="91-8888-7777-6666",
        migration_status="RESIDENT",
        school_going_flag=False,
    )
    pw_minted, pw_dto = _next_unique_mint(pw_dto)
    mothers.append(
        SeededBeneficiary(
            pseudonym_id=pw_minted.pseudonym_id,
            source_child_ref=HOOK_PW_ANAEMIA_REF,
            awc_id=hook_pw_awc.awc_id,
            village_lgd_code=hook_pw_awc.village_lgd_code,
            sector_id=hook_pw_awc.sector_id,
            block_id=hook_pw_awc.block_id,
            district_id=hook_pw_awc.district_id,
            sex="F",
            dob=pw_dob,
            migration_status="RESIDENT",
            school_going_flag=False,
            created_at=now_utc,
            mint_dto=pw_dto,
            is_mother=True,
            hook_tag=HOOK_PW_ANAEMIA_REF,
        )
    )
    maternal_profiles.append(
        SeededMaternalProfile(
            mother_pseudonym_id=pw_minted.pseudonym_id,
            source_ref=HOOK_PW_ANAEMIA_REF,
            awc_id=hook_pw_awc.awc_id,
            village_lgd_code=hook_pw_awc.village_lgd_code,
            rch_ref_id="RCH-HOOK-PW-ANAEMIA-001",
            lmp_date=reference_date - timedelta(days=28 * 7),
            edd_date=reference_date + timedelta(days=12 * 7),
            gestational_week=28,
            hb_g_dl=6.8,
            anc_weight_kg=44.5,
            prior_anc_weight_kg=43.8,
            ifa_compliant=False,
            updated_at=now_utc,
        )
    )

    # Compute empirical stats on latest valid measurements per child
    latest_by_child: dict[str, SeededMeasurement] = {}
    for m in measurements:
        latest_by_child[m.pseudonym_id] = m
    valid_latest = [m for m in latest_by_child.values() if m.quality_status == QualityStatus.VALID.value and m.whz is not None]
    wasted_count = sum(1 for m in valid_latest if m.whz < -2.0)
    severe_wasted_count = sum(1 for m in valid_latest if m.whz < -3.0)
    wasting_pct = round(100.0 * wasted_count / max(1, len(valid_latest)), 2)
    severe_wasting_pct = round(100.0 * severe_wasted_count / max(1, len(valid_latest)), 2)

    hook_pseudonyms = {
        HOOK_EW1_REF: children[hook_ew1_idx].pseudonym_id,
        HOOK_LBW_REF: children[hook_lbw_idx].pseudonym_id,
        HOOK_PW_ANAEMIA_REF: pw_minted.pseudonym_id,
        HOOK_NRC_DISCHARGE_REF: children[hook_nrc_idx].pseudonym_id,
    }

    batch_id = f"BATCH-SEED-GDC-{seed}"
    ingestion_batch = {
        "batch_id": batch_id,
        "source_type": MeasurementSource.POSHAN_EXPORT.value,
        "uploaded_by": "seed_gadchiroli",
        "total_rows": len(measurements),
        "new_rows": len(measurements),
        "skipped_duplicates": 0,
        "routed_quality_guardian": len(quality_flags),
        "routed_splink": len(migrant_pairs_meta),
        "row_errors_json": None,
        "created_at": now_utc,
    }

    metadata = {
        "awc_count": len(awcs),
        "child_count": len(children),
        "mother_count": len(mothers),
        "measurement_count": len(measurements),
        "digit_heaping_awc_ids": digit_heaping_awcs,
        "scale_drift_positive_awc_id": scale_drift_pos_awc,
        "scale_drift_negative_awc_id": scale_drift_neg_awc,
        "scale_drift_awc_ids": scale_drift_awcs,
        "migrant_child_count": len(migrant_index_set),
        "splink_migrant_pairs": migrant_pairs_meta,
        "locked_dob_biv_count": len(locked_dob_indices),
        "oedema_danger_count": len(oedema_danger_indices),
        "hook_pseudonym_ids": hook_pseudonyms,
        "empirical_wasting_pct": wasting_pct,
        "empirical_severe_wasting_pct": severe_wasting_pct,
    }

    return GadchiroliDataset(
        reference_date=reference_date,
        seed=seed,
        awcs=awcs,
        children=children,
        mothers=mothers,
        mother_child_links=mother_child_links,
        maternal_profiles=maternal_profiles,
        birth_records=birth_records,
        measurements=measurements,
        quality_flags=quality_flags,
        clinical_evaluations=clinical_evaluations,
        nrc_discharge_hooks=nrc_discharge_hooks,
        ingestion_batch=ingestion_batch,
        metadata=metadata,
    )


async def _chunked_execute(
    session: AsyncSession,
    sql: str,
    rows: list[dict[str, Any]],
    chunk_size: int = 2000,
) -> None:
    if not rows:
        return
    stmt = text(sql)
    for start in range(0, len(rows), chunk_size):
        await session.execute(stmt, rows[start : start + chunk_size])


async def seed_database(
    reset: bool = True,
    seed: int = 42,
    minter: IdentityMintProtocol | None = None,
) -> GadchiroliDataset:
    """Persist the deterministic Gadchiroli cohort to PostgreSQL using get_now()."""
    now_utc = get_now()
    dataset = generate_gadchiroli_dataset(reference_date=now_utc.date(), seed=seed, now_utc=now_utc)
    active_minter = minter or IdentityService()

    async with AsyncSessionLocal() as session:
        async with session.begin():
            await set_system_rls_context(session)
            if reset:
                # Reverse FK deletion order; never UPDATE/DELETE clinical_core.audit_log
                delete_statements = (
                    "DELETE FROM clinical_core.community_muac_screenings",
                    "DELETE FROM clinical_core.frontline_flags",
                    "DELETE FROM clinical_core.vhsnd_mobilizations",
                    "DELETE FROM clinical_core.anc_interventions",
                    "DELETE FROM clinical_core.maternal_anc_visits",
                    "DELETE FROM clinical_core.asha_visits",
                    "DELETE FROM clinical_core.media_objects",
                    "DELETE FROM clinical_core.community_muac_screenings",
                    "DELETE FROM clinical_core.frontline_flags",
                    "DELETE FROM clinical_core.vhsnd_mobilizations",
                    "DELETE FROM clinical_core.anc_interventions",
                    "DELETE FROM clinical_core.maternal_anc_visits",
                    "DELETE FROM clinical_core.asha_visits",
                    "DELETE FROM clinical_core.media_objects",
                    "DELETE FROM clinical_core.community_muac_screenings",
                    "DELETE FROM clinical_core.frontline_flags",
                    "DELETE FROM clinical_core.vhsnd_mobilizations",
                    "DELETE FROM clinical_core.anc_interventions",
                    "DELETE FROM clinical_core.maternal_anc_visits",
                    "DELETE FROM clinical_core.asha_visits",
                    "DELETE FROM clinical_core.media_objects",
                    "DELETE FROM clinical_core.post_discharge_tasks",
                    "DELETE FROM clinical_core.case_events",
                    "DELETE FROM clinical_core.shadow_alert_logs",
                    "DELETE FROM clinical_core.cases",
                    "DELETE FROM clinical_core.quality_flags",
                    "DELETE FROM clinical_core.clinical_evaluations",
                    "DELETE FROM clinical_core.ingestion_fingerprints",
                    "DELETE FROM clinical_core.ingestion_batches",
                    "DELETE FROM clinical_core.measurements",
                    "DELETE FROM clinical_core.ml_risk_scores",
                    "DELETE FROM clinical_core.awc_quality_scores",
                    "DELETE FROM clinical_core.notification_logs",
                    "DELETE FROM clinical_core.birth_records",
                    "DELETE FROM clinical_core.maternal_profiles",
                    "DELETE FROM clinical_core.mother_child_links",
                    "DELETE FROM clinical_core.splink_review_queue",
                    "DELETE FROM clinical_core.handover_anticollusion_alerts",
                    "DELETE FROM clinical_core.handover_events",
                    "DELETE FROM clinical_core.child_qr_cards",
                    "DELETE FROM clinical_core.dpdp_erasure_requests",
                    "UPDATE clinical_core.beneficiaries SET merged_into_pseudonym_id = NULL",
                    "DELETE FROM clinical_core.beneficiaries",
                )
                for stmt in delete_statements:
                    await session.execute(text(stmt))
                if isinstance(active_minter, IdentityService):
                    await active_minter.clear_vault_for_reseed(session)

            all_beneficiaries = dataset.children + dataset.mothers
            if isinstance(active_minter, IdentityService):
                await active_minter.mint_beneficiaries_bulk(
                    session,
                    [(b.pseudonym_id, b.mint_dto, b.created_at) for b in all_beneficiaries],
                )
            elif isinstance(active_minter, StubIdentityMinter):
                # Validate through StubIdentityMinter contract, then bulk insert into clinical_core.beneficiaries
                beneficiary_rows: list[dict[str, Any]] = []
                for b in all_beneficiaries:
                    minted = await active_minter.mint_beneficiary(session, b.mint_dto)
                    beneficiary_rows.append(
                        {
                            "pseudonym_id": minted.pseudonym_id,
                            "source_child_ref": b.source_child_ref,
                            "awc_id": b.awc_id,
                            "village_lgd_code": b.village_lgd_code,
                            "sector_id": b.sector_id,
                            "block_id": b.block_id,
                            "district_id": b.district_id,
                            "sex": b.sex,
                            "dob": b.dob,
                            "migration_status": b.migration_status,
                            "school_going_flag": b.school_going_flag,
                            "created_at": b.created_at,
                        }
                    )
                await _chunked_execute(
                    session,
                    """
                    INSERT INTO clinical_core.beneficiaries (
                        pseudonym_id, source_child_ref, awc_id, village_lgd_code,
                        sector_id, block_id, district_id, sex, dob,
                        migration_status, school_going_flag, created_at
                    ) VALUES (
                        :pseudonym_id, :source_child_ref, :awc_id, :village_lgd_code,
                        :sector_id, :block_id, :district_id, :sex, :dob,
                        :migration_status, :school_going_flag, :created_at
                    )
                    """,
                    beneficiary_rows,
                )
            else:
                for b in all_beneficiaries:
                    await active_minter.mint_beneficiary(session, b.mint_dto)

            await _chunked_execute(
                session,
                """
                INSERT INTO clinical_core.mother_child_links (
                    link_id, mother_pseudonym_id, child_pseudonym_id,
                    link_method, match_probability, created_at
                ) VALUES (
                    :link_id, :mother_pseudonym_id, :child_pseudonym_id,
                    :link_method, :match_probability, :created_at
                )
                """,
                [
                    {
                        "link_id": l.link_id,
                        "mother_pseudonym_id": l.mother_pseudonym_id,
                        "child_pseudonym_id": l.child_pseudonym_id,
                        "link_method": l.link_method,
                        "match_probability": l.match_probability,
                        "created_at": l.created_at,
                    }
                    for l in dataset.mother_child_links
                ],
            )

            await _chunked_execute(
                session,
                """
                INSERT INTO clinical_core.maternal_profiles (
                    mother_pseudonym_id, awc_id, village_lgd_code, rch_ref_id,
                    lmp_date, edd_date, gestational_week, hb_g_dl,
                    anc_weight_kg, prior_anc_weight_kg, ifa_compliant, updated_at
                ) VALUES (
                    :mother_pseudonym_id, :awc_id, :village_lgd_code, :rch_ref_id,
                    :lmp_date, :edd_date, :gestational_week, :hb_g_dl,
                    :anc_weight_kg, :prior_anc_weight_kg, :ifa_compliant, :updated_at
                )
                """,
                [
                    {
                        "mother_pseudonym_id": mp.mother_pseudonym_id,
                        "awc_id": mp.awc_id,
                        "village_lgd_code": mp.village_lgd_code,
                        "rch_ref_id": mp.rch_ref_id,
                        "lmp_date": mp.lmp_date,
                        "edd_date": mp.edd_date,
                        "gestational_week": mp.gestational_week,
                        "hb_g_dl": mp.hb_g_dl,
                        "anc_weight_kg": mp.anc_weight_kg,
                        "prior_anc_weight_kg": mp.prior_anc_weight_kg,
                        "ifa_compliant": mp.ifa_compliant,
                        "updated_at": mp.updated_at,
                    }
                    for mp in dataset.maternal_profiles
                ],
            )

            await _chunked_execute(
                session,
                """
                INSERT INTO clinical_core.birth_records (
                    birth_id, mother_pseudonym_id, child_pseudonym_id, awc_id,
                    delivery_date, birth_weight_kg, gestational_age_weeks,
                    facility_id, uwin_rch_ref_id, created_at
                ) VALUES (
                    :birth_id, :mother_pseudonym_id, :child_pseudonym_id, :awc_id,
                    :delivery_date, :birth_weight_kg, :gestational_age_weeks,
                    :facility_id, :uwin_rch_ref_id, :created_at
                )
                """,
                [
                    {
                        "birth_id": br.birth_id,
                        "mother_pseudonym_id": br.mother_pseudonym_id,
                        "child_pseudonym_id": br.child_pseudonym_id,
                        "awc_id": br.awc_id,
                        "delivery_date": br.delivery_date,
                        "birth_weight_kg": br.birth_weight_kg,
                        "gestational_age_weeks": br.gestational_age_weeks,
                        "facility_id": br.facility_id,
                        "uwin_rch_ref_id": br.uwin_rch_ref_id,
                        "created_at": br.created_at,
                    }
                    for br in dataset.birth_records
                ],
            )

            await session.execute(
                text(
                    """
                    INSERT INTO clinical_core.ingestion_batches (
                        batch_id, source_type, uploaded_by, total_rows, new_rows,
                        skipped_duplicates, routed_quality_guardian, routed_splink,
                        row_errors_json, created_at
                    ) VALUES (
                        :batch_id, :source_type, :uploaded_by, :total_rows, :new_rows,
                        :skipped_duplicates, :routed_quality_guardian, :routed_splink,
                        CAST(:row_errors_json AS jsonb), :created_at
                    )
                    """
                ),
                {
                    **dataset.ingestion_batch,
                    "row_errors_json": json.dumps(dataset.ingestion_batch["row_errors_json"]),
                },
            )

            await _chunked_execute(
                session,
                """
                INSERT INTO clinical_core.measurements (
                    measurement_id, pseudonym_id, awc_id, measurement_date,
                    poshan_sync_timestamp, ingested_at, weight_kg, height_cm,
                    posture, muac_cm, oedema_grade, feeding_difficulty_flag,
                    whz, waz, haz, baz, quality_status, source, client_event_id
                ) VALUES (
                    :measurement_id, :pseudonym_id, :awc_id, :measurement_date,
                    :poshan_sync_timestamp, :ingested_at, :weight_kg, :height_cm,
                    :posture, :muac_cm, :oedema_grade, :feeding_difficulty_flag,
                    :whz, :waz, :haz, :baz, :quality_status, :source, :client_event_id
                )
                """,
                [
                    {
                        "measurement_id": m.measurement_id,
                        "pseudonym_id": m.pseudonym_id,
                        "awc_id": m.awc_id,
                        "measurement_date": m.measurement_date,
                        "poshan_sync_timestamp": m.poshan_sync_timestamp,
                        "ingested_at": m.ingested_at,
                        "weight_kg": m.weight_kg,
                        "height_cm": m.height_cm,
                        "posture": m.posture,
                        "muac_cm": m.muac_cm,
                        "oedema_grade": m.oedema_grade,
                        "feeding_difficulty_flag": m.feeding_difficulty_flag,
                        "whz": m.whz,
                        "waz": m.waz,
                        "haz": m.haz,
                        "baz": m.baz,
                        "quality_status": m.quality_status,
                        "source": m.source,
                        "client_event_id": m.client_event_id,
                    }
                    for m in dataset.measurements
                ],
            )

            await _chunked_execute(
                session,
                """
                INSERT INTO clinical_core.quality_flags (
                    flag_id, measurement_id, validation_error_codes_json,
                    biv_root_cause, longitudinal_flags_json, created_at
                ) VALUES (
                    :flag_id, :measurement_id, CAST(:validation_error_codes_json AS jsonb),
                    :biv_root_cause, CAST(:longitudinal_flags_json AS jsonb), :created_at
                )
                """,
                [
                    {
                        "flag_id": qf.flag_id,
                        "measurement_id": qf.measurement_id,
                        "validation_error_codes_json": json.dumps(qf.validation_error_codes),
                        "biv_root_cause": qf.biv_root_cause,
                        "longitudinal_flags_json": json.dumps(qf.longitudinal_flags)
                        if qf.longitudinal_flags is not None
                        else None,
                        "created_at": qf.created_at,
                    }
                    for qf in dataset.quality_flags
                ],
            )

            await _chunked_execute(
                session,
                """
                INSERT INTO clinical_core.clinical_evaluations (
                    eval_id, measurement_id, pseudonym_id, tier1_flags_json,
                    care_level, danger_signs_json, appetite_test_dose_g,
                    appetite_test_passed, requires_express_lane, evaluated_at
                ) VALUES (
                    :eval_id, :measurement_id, :pseudonym_id, CAST(:tier1_flags_json AS jsonb),
                    :care_level, CAST(:danger_signs_json AS jsonb), :appetite_test_dose_g,
                    :appetite_test_passed, :requires_express_lane, :evaluated_at
                )
                """,
                [
                    {
                        "eval_id": ev.eval_id,
                        "measurement_id": ev.measurement_id,
                        "pseudonym_id": ev.pseudonym_id,
                        "tier1_flags_json": json.dumps(ev.tier1_flags),
                        "care_level": ev.care_level,
                        "danger_signs_json": json.dumps(ev.danger_signs),
                        "appetite_test_dose_g": ev.appetite_test_dose_g,
                        "appetite_test_passed": ev.appetite_test_passed,
                        "requires_express_lane": ev.requires_express_lane,
                        "evaluated_at": ev.evaluated_at,
                    }
                    for ev in dataset.clinical_evaluations
                ],
            )

            # Seed NRC discharge continuity hook case record with admission/discharge/target weights
            for nrc in dataset.nrc_discharge_hooks:
                await session.execute(
                    text(
                        """
                        INSERT INTO clinical_core.cases (
                            case_id, pseudonym_id, awc_id, village_lgd_code,
                            sector_id, block_id, phc_id, status,
                            tier1_primary_flag, care_level, is_express_lane,
                            is_overflow_queue, owner_user_id, owner_role,
                            sla_due_at, escalation_level,
                            admission_weight_kg, discharge_weight_kg, target_weight_kg,
                            created_at
                        ) VALUES (
                            :case_id, :pseudonym_id, :awc_id, :village_lgd_code,
                            :sector_id, :block_id, :phc_id, 'POST_DISCHARGE_FOLLOWUP',
                            'SAM_COMPLICATED', 'EXPRESS_LANE_NRC', true,
                            false, 'stub-phc_mo-01', 'PHC_MO',
                            :sla_due_at, 0,
                            :admission_weight_kg, :discharge_weight_kg, :target_weight_kg,
                            :created_at
                        )
                        """
                    ),
                    {
                        "case_id": nrc.case_id,
                        "pseudonym_id": nrc.pseudonym_id,
                        "awc_id": nrc.awc_id,
                        "village_lgd_code": nrc.village_lgd_code,
                        "sector_id": nrc.sector_id,
                        "block_id": nrc.block_id,
                        "phc_id": nrc.phc_id,
                        "sla_due_at": now_utc + timedelta(days=15),
                        "admission_weight_kg": nrc.admission_weight_kg,
                        "discharge_weight_kg": nrc.discharge_weight_kg,
                        "target_weight_kg": nrc.target_weight_kg,
                        "created_at": now_utc,
                    },
                )

                for day_offset in POST_DISCHARGE_VISIT_DAYS:
                    await session.execute(
                        text(
                            """
                            INSERT INTO clinical_core.post_discharge_tasks (
                                task_id, case_id, pseudonym_id, awc_id,
                                day_offset, due_at, status
                            ) VALUES (
                                :task_id, :case_id, :pseudonym_id, :awc_id,
                                :day_offset, :due_at, 'SCHEDULED'
                            )
                            """
                        ),
                        {
                            "task_id": f"PDT-{nrc.case_id}-{day_offset:02d}",
                            "case_id": nrc.case_id,
                            "pseudonym_id": nrc.pseudonym_id,
                            "awc_id": nrc.awc_id,
                            "day_offset": day_offset,
                            "due_at": now_utc + timedelta(days=day_offset),
                        },
                    )

            seed_users = (
                ("demo-aww-01", "AWW", "Sunita Meshram", "9823011001", "AWC-GDC-001", "538401", "GDC-SEC-01", "GDC-BLK-01", "PHC-GDC-01", "GDC"),
                ("demo-asha-01", "ASHA", "Kavita Madavi", "9823011002", None, "538401", "GDC-SEC-01", "GDC-BLK-01", "PHC-GDC-01", "GDC"),
                ("demo-sup-01", "SUPERVISOR", "Rekha Kulmethe", "9823011003", None, None, "GDC-SEC-01", "GDC-BLK-01", None, "GDC"),
                ("demo-cdpo-01", "CDPO", "Prakash Pawar", "9823011004", None, None, None, "GDC-BLK-01", None, "GDC"),
                ("demo-phc-01", "PHC_MO", "Dr. Ananya Deshmukh", "9823011005", None, None, None, "GDC-BLK-01", "PHC-GDC-01", "GDC"),
                ("demo-mo-01", "PHC_MO", "Dr. Ananya Deshmukh", "9823011006", None, None, None, "GDC-BLK-01", "PHC-GDC-01", "GDC"),
                ("demo-dpo-01", "DPO", "Arvind Kulkarni", "9823011007", None, None, None, None, None, "GDC"),
            )
            for (
                uid,
                role_name,
                full_name,
                mobile_phone,
                awc_id,
                village_lgd_code,
                sector_id,
                block_id,
                phc_id,
                district_id,
            ) in seed_users:
                mpin_hash, mpin_salt = hash_mpin("1234")
                await session.execute(
                    text(
                        """
                        INSERT INTO clinical_core.users (
                            user_id, phone_or_login, mpin_hash, mpin_salt, role,
                            awc_id, village_lgd_code, sector_id, block_id, phc_id, district_id,
                            full_name, mobile_phone, designation_status, pin_reset_required,
                            preferred_locale, is_active, updated_at
                        ) VALUES (
                            :user_id, :phone_or_login, :mpin_hash, :mpin_salt, :role,
                            :awc_id, :village_lgd_code, :sector_id, :block_id, :phc_id, :district_id,
                            :full_name, :mobile_phone, 'ACTIVE', false,
                            'en', true, :now_utc
                        )
                        ON CONFLICT (user_id) DO UPDATE SET
                            phone_or_login = EXCLUDED.phone_or_login,
                            mpin_hash = EXCLUDED.mpin_hash,
                            mpin_salt = EXCLUDED.mpin_salt,
                            role = EXCLUDED.role,
                            awc_id = EXCLUDED.awc_id,
                            village_lgd_code = EXCLUDED.village_lgd_code,
                            sector_id = EXCLUDED.sector_id,
                            block_id = EXCLUDED.block_id,
                            phc_id = EXCLUDED.phc_id,
                            district_id = EXCLUDED.district_id,
                            full_name = COALESCE(clinical_core.users.full_name, EXCLUDED.full_name),
                            mobile_phone = COALESCE(clinical_core.users.mobile_phone, EXCLUDED.mobile_phone),
                            designation_status = 'ACTIVE',
                            pin_reset_required = false,
                            is_active = true,
                            updated_at = EXCLUDED.updated_at
                        """
                    ),
                    {
                        "user_id": uid,
                        "phone_or_login": uid,
                        "mpin_hash": mpin_hash,
                        "mpin_salt": mpin_salt,
                        "role": role_name,
                        "awc_id": awc_id,
                        "village_lgd_code": village_lgd_code,
                        "sector_id": sector_id,
                        "block_id": block_id,
                        "phc_id": phc_id,
                        "district_id": district_id,
                        "full_name": full_name,
                        "mobile_phone": mobile_phone,
                        "now_utc": now_utc,
                    },
                )

            # Seed Phase 2 ASHA / Doctor continuity records idempotently
            hook_pids = dataset.metadata.get("hook_pseudonym_ids", {})
            lbw_pid = hook_pids.get(HOOK_LBW_REF) or dataset.children[0].pseudonym_id
            db_mothers = (
                await session.execute(
                    text("SELECT mother_pseudonym_id FROM clinical_core.maternal_profiles ORDER BY updated_at DESC LIMIT 2")
                )
            ).scalars().all()
            pw_pid = hook_pids.get(HOOK_PW_ANAEMIA_REF) or (db_mothers[0] if db_mothers else dataset.maternal_profiles[0].mother_pseudonym_id)
            second_child_pid = dataset.children[1].pseudonym_id if len(dataset.children) > 1 else lbw_pid
            second_mother_pid = (
                next((m for m in db_mothers if m != pw_pid), pw_pid)
                if db_mothers
                else pw_pid
            )
            session_month = now_utc.strftime("%Y-%m")

            for av_id, pid, vtype, day_off, delta_days in (
                ("SEED-ASHAV-HBNC-D3", lbw_pid, "HBNC", 3, 0),
                ("SEED-ASHAV-HBNC-D7", second_child_pid, "HBNC", 7, 1),
                ("SEED-ASHAV-ANC-HR1", pw_pid, "HIGH_RISK_ANC", None, 0),
            ):
                await session.execute(
                    text(
                        """
                        INSERT INTO clinical_core.asha_visits (
                            asha_visit_id, pseudonym_id, awc_id, village_lgd_code,
                            visit_type, day_offset, due_date, status, created_at
                        ) VALUES (
                            :id, :pid, 'AWC-GDC-001', '538401',
                            :vtype, :day_off, :due_date, 'DUE', :now_utc
                        )
                        ON CONFLICT (asha_visit_id) DO NOTHING
                        """
                    ),
                    {
                        "id": av_id,
                        "pid": pid,
                        "vtype": vtype,
                        "day_off": day_off,
                        "due_date": now_utc.date() + timedelta(days=delta_days),
                        "now_utc": now_utc,
                    },
                )

            for int_id, m_pid, hb, bp, htn, act, clr, note in (
                (
                    "SEED-ANCI-001",
                    pw_pid,
                    6.4,
                    "118/76",
                    False,
                    "IV_IRON_SUCROSE",
                    "REFERRED",
                    "Severe maternal anaemia (Hb 6.4 g/dL); referred for IV Iron Sucrose.",
                ),
                (
                    "SEED-ANCI-002",
                    second_mother_pid,
                    8.2,
                    "152/98",
                    True,
                    "FRU_REFERRAL",
                    "REFERRED",
                    "Pregnancy-induced hypertension (BP 152/98 mmHg); FRU stabilisation required.",
                ),
            ):
                await session.execute(
                    text(
                        """
                        INSERT INTO clinical_core.anc_interventions (
                            intervention_id, mother_pseudonym_id, awc_id, phc_id,
                            gestational_week, hb_g_dl, bp_mmhg, hypertension_flag,
                            action, clearance_status, note, created_at, updated_at
                        ) VALUES (
                            :id, :m_pid, 'AWC-GDC-001', 'PHC-GDC-01',
                            28, :hb, :bp, :htn,
                            :act, :clr, :note, :now_utc, :now_utc
                        )
                        ON CONFLICT (intervention_id) DO NOTHING
                        """
                    ),
                    {
                        "id": int_id,
                        "m_pid": m_pid,
                        "hb": hb,
                        "bp": bp,
                        "htn": htn,
                        "act": act,
                        "clr": clr,
                        "note": note,
                        "now_utc": now_utc,
                    },
                )

            for mob_id, pid, cat, detail, mob in (
                ("SEED-VHSND-001", lbw_pid, "OVERDUE_WEIGHING", "Overdue 18d weighing", False),
                ("SEED-VHSND-002", second_child_pid, "MISSED_VACCINE", "Penta-2 booster due", False),
                ("SEED-VHSND-003", pw_pid, "ANC_CHECK", "3rd trimester Hb & BP check", True),
            ):
                await session.execute(
                    text(
                        """
                        INSERT INTO clinical_core.vhsnd_mobilizations (
                            mobilization_id, session_month, awc_id, village_lgd_code,
                            pseudonym_id, due_category, due_detail, mobilized, created_at
                        ) VALUES (
                            :id, :smonth, 'AWC-GDC-001', '538401',
                            :pid, :cat, :detail, :mob, :now_utc
                        )
                        ON CONFLICT (mobilization_id) DO NOTHING
                        """
                    ),
                    {
                        "id": mob_id,
                        "smonth": session_month,
                        "pid": pid,
                        "cat": cat,
                        "detail": detail,
                        "mob": mob,
                        "now_utc": now_utc,
                    },
                )

            for flg_id, ftype, mname, hname, bw, urgent, notes in (
                ("SEED-FLG-001", "NEW_PREGNANCY", "Savita Gavde", "Ramesh Gavde", None, False, "10 weeks LMP; ready for MCP registration"),
                ("SEED-FLG-002", "HOME_BIRTH", "Lata Usendi", "Suresh Usendi", 2.1, True, "Home delivery 2.1 kg; LBW HBNC started"),
            ):
                await session.execute(
                    text(
                        """
                        INSERT INTO clinical_core.frontline_flags (
                            flag_id, flag_type, awc_id, village_lgd_code,
                            mother_name, husband_name, event_date, birth_weight_kg,
                            notes, urgent, status, flagged_by, created_at
                        ) VALUES (
                            :id, :ftype, 'AWC-GDC-001', '538401',
                            :mname, :hname, :ev_dt, :bw,
                            :notes, :urgent, 'OPEN', 'demo-asha-01', :now_utc
                        )
                        ON CONFLICT (flag_id) DO NOTHING
                        """
                    ),
                    {
                        "id": flg_id,
                        "ftype": ftype,
                        "mname": mname,
                        "hname": hname,
                        "ev_dt": now_utc.date(),
                        "bw": bw,
                        "notes": notes,
                        "urgent": urgent,
                        "now_utc": now_utc,
                    },
                )

            for scr_id, pid, muac_cm, band in (
                ("SEED-MUAC-001", lbw_pid, 12.1, "AMBER"),
                ("SEED-MUAC-002", second_child_pid, 13.4, "GREEN"),
            ):
                await session.execute(
                    text(
                        """
                        INSERT INTO clinical_core.community_muac_screenings (
                            screening_id, pseudonym_id, awc_id, village_lgd_code,
                            muac_cm, band, screened_by, screened_at
                        ) VALUES (
                            :id, :pid, 'AWC-GDC-001', '538401',
                            :muac_cm, :band, 'demo-asha-01', :now_utc
                        )
                        ON CONFLICT (screening_id) DO NOTHING
                        """
                    ),
                    {
                        "id": scr_id,
                        "pid": pid,
                        "muac_cm": muac_cm,
                        "band": band,
                        "now_utc": now_utc,
                    },
                )

    return dataset


async def seed_gadchiroli(reset: bool = True, seed: int = 42) -> GadchiroliDataset:
    """Canonical entrypoint invoked by Dev A's POST /api/v1/demo/reset harness."""
    return await seed_database(reset=reset, seed=seed)


def main() -> None:
    parser = argparse.ArgumentParser(description="Seed synthetic Gadchiroli cohort into clinical_core.")
    parser.add_argument(
        "--reset",
        action="store_true",
        default=True,
        help="Reset clinical_core seeded tables (excluding audit_log) before inserting.",
    )
    parser.add_argument("--seed", type=int, default=42, help="Deterministic RNG seed (default: 42).")
    args = parser.parse_args()

    dataset = asyncio.run(seed_database(reset=args.reset, seed=args.seed))
    print(json.dumps(dataset.metadata, indent=2))


if __name__ == "__main__":
    main()
