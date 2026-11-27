from __future__ import annotations

from datetime import date, datetime, timedelta
from pydantic import BaseModel

from app.shared.clinical_dto import EvaluatedMeasurementDTO
from app.shared.clock import get_now
from app.shared.enums import (
    CareLevel,
    ClinicalFlag,
    EvaluationSourceType,
    FACILITY_CARE_LBW_KG,
    HBNC_VISIT_DAYS,
    LBW_THRESHOLD_KG,
    QualityStatus,
    VLBW_THRESHOLD_KG,
)


class NewbornBirthInput(BaseModel):
    pseudonym_id: str
    source_record_id: str
    awc_id: str
    village_lgd_code: str
    delivery_date: date
    birth_weight_kg: float
    gestational_age_weeks: int | None = None
    facility_id: str | None = None


class MaternalAncInput(BaseModel):
    mother_pseudonym_id: str
    source_record_id: str
    awc_id: str
    village_lgd_code: str
    visit_date: date
    gestational_week: int | None = None
    hb_g_dl: float | None = None
    anc_weight_kg: float | None = None
    prior_anc_weight_kg: float | None = None
    prior_visit_date: date | None = None
    ifa_compliant: bool | None = None


def build_hbnc_schedule(delivery_date: date) -> list[tuple[int, date]]:
    """Return locked HBNC Day 3/7/14/21/28/42 visit schedule."""
    return [(offset, delivery_date + timedelta(days=offset)) for offset in HBNC_VISIT_DAYS]


def evaluate_newborn_birth(
    payload: NewbornBirthInput,
    ingested_at: datetime | None = None,
) -> EvaluatedMeasurementDTO:
    """Evaluate Day-1 newborn birth weight and prematurity into EvaluatedMeasurementDTO."""
    flags: list[ClinicalFlag] = []
    care_level = CareLevel.ROUTINE_AWC
    requires_express = False

    bw = payload.birth_weight_kg
    if bw < VLBW_THRESHOLD_KG:
        flags.extend(
            [
                ClinicalFlag.DAY1_VLBW_URGENT,
                ClinicalFlag.DAY1_FACILITY_CARE_LBW,
                ClinicalFlag.DAY1_LBW_WATCHLIST,
            ]
        )
        care_level = CareLevel.SNCU_FACILITY_REFERRAL
        requires_express = True
    elif bw < FACILITY_CARE_LBW_KG:
        flags.extend(
            [
                ClinicalFlag.DAY1_FACILITY_CARE_LBW,
                ClinicalFlag.DAY1_LBW_WATCHLIST,
            ]
        )
        care_level = CareLevel.SNCU_FACILITY_REFERRAL
        requires_express = True
    elif bw < LBW_THRESHOLD_KG:
        flags.append(ClinicalFlag.DAY1_LBW_WATCHLIST)
        care_level = CareLevel.HBNC_LBW_WATCHLIST

    if payload.gestational_age_weeks is not None and payload.gestational_age_weeks < 37:
        flags.append(ClinicalFlag.DAY1_PRETERM)
        if care_level == CareLevel.ROUTINE_AWC:
            care_level = CareLevel.HBNC_LBW_WATCHLIST

    if not flags:
        flags.append(ClinicalFlag.NORMAL)

    return EvaluatedMeasurementDTO(
        pseudonym_id=payload.pseudonym_id,
        awc_id=payload.awc_id,
        village_lgd_code=payload.village_lgd_code,
        source_type=EvaluationSourceType.BIRTH,
        source_record_id=payload.source_record_id,
        measurement_id=None,
        measurement_date=payload.delivery_date,
        ingested_at=ingested_at or get_now(),
        quality_status=QualityStatus.VALID,
        tier1_flags=flags,
        care_level=care_level,
        requires_express_lane=requires_express,
    )


def evaluate_maternal_anc(
    payload: MaternalAncInput,
    ingested_at: datetime | None = None,
) -> EvaluatedMeasurementDTO:
    """Evaluate pregnant woman Hb and gestational weight gain into EvaluatedMeasurementDTO."""
    flags: list[ClinicalFlag] = []
    care_level = CareLevel.ROUTINE_AWC
    requires_express = False

    if payload.hb_g_dl is not None:
        if payload.hb_g_dl < 7.0:
            flags.append(ClinicalFlag.PW_SEVERE_ANAEMIA)
            care_level = CareLevel.PW_EXPRESS_PHC
            requires_express = True
        elif payload.hb_g_dl < 11.0:
            flags.append(ClinicalFlag.PW_ANAEMIA)
            care_level = CareLevel.PW_ROUTINE_JOINT

    if (
        payload.gestational_week is not None
        and payload.gestational_week >= 14
        and payload.anc_weight_kg is not None
        and payload.prior_anc_weight_kg is not None
    ):
        raw_gain = payload.anc_weight_kg - payload.prior_anc_weight_kg
        if payload.prior_visit_date is not None and payload.visit_date > payload.prior_visit_date:
            days = (payload.visit_date - payload.prior_visit_date).days
            monthly_gain = raw_gain * (30.4375 / days)
        else:
            monthly_gain = raw_gain
        if monthly_gain < 1.0:
            flags.append(ClinicalFlag.PW_POOR_GWG)
            if care_level == CareLevel.ROUTINE_AWC:
                care_level = CareLevel.PW_ROUTINE_JOINT

    if not flags:
        flags.append(ClinicalFlag.NORMAL)

    return EvaluatedMeasurementDTO(
        pseudonym_id=payload.mother_pseudonym_id,
        awc_id=payload.awc_id,
        village_lgd_code=payload.village_lgd_code,
        source_type=EvaluationSourceType.MATERNAL,
        source_record_id=payload.source_record_id,
        measurement_id=None,
        measurement_date=payload.visit_date,
        ingested_at=ingested_at or get_now(),
        quality_status=QualityStatus.VALID,
        tier1_flags=flags,
        care_level=care_level,
        requires_express_lane=requires_express,
    )
