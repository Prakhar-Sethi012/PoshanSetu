from __future__ import annotations

from datetime import date, datetime, timedelta
from pydantic import BaseModel, Field, model_validator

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

_ID_PATTERN = r"^[A-Za-z0-9_.:-]+$"


class NewbornBirthInput(BaseModel):
    pseudonym_id: str = Field(min_length=3, max_length=64, pattern=_ID_PATTERN)
    source_record_id: str = Field(min_length=2, max_length=64, pattern=_ID_PATTERN)
    awc_id: str = Field(min_length=3, max_length=64, pattern=_ID_PATTERN)
    village_lgd_code: str = Field(min_length=3, max_length=32, pattern=_ID_PATTERN)
    delivery_date: date
    birth_weight_kg: float = Field(ge=0.3, le=7.0)
    gestational_age_weeks: int | None = Field(default=None, ge=20, le=45)
    facility_id: str | None = Field(default=None, max_length=64, pattern=_ID_PATTERN)

    @model_validator(mode="after")
    def _validate_delivery_date(self) -> "NewbornBirthInput":
        if self.delivery_date > get_now().date():
            raise ValueError("delivery_date cannot be in the future")
        return self


def validate_maternal_lmp_and_week(
    *,
    lmp_date: date | None,
    gestational_week: int | None,
    visit_date: date,
) -> None:
    """Enforce 4–43 week LMP window before visit_date and ±1 week consistency with gestational_week."""
    if lmp_date is None:
        return
    days_elapsed = (visit_date - lmp_date).days
    if lmp_date >= visit_date or days_elapsed < 28 or days_elapsed > 301:
        raise ValueError("lmp_date must be between 4 and 43 weeks before visit_date")
    if gestational_week is not None:
        expected_weeks = days_elapsed / 7.0
        if abs(expected_weeks - gestational_week) > 1.0:
            raise ValueError(
                "gestational_week / pregnancy_week conflicts with lmp_date (must be within ±1 week)"
            )


class MaternalAncInput(BaseModel):
    mother_pseudonym_id: str = Field(min_length=3, max_length=64, pattern=_ID_PATTERN)
    source_record_id: str = Field(min_length=2, max_length=64, pattern=_ID_PATTERN)
    awc_id: str = Field(min_length=3, max_length=64, pattern=_ID_PATTERN)
    village_lgd_code: str = Field(min_length=3, max_length=32, pattern=_ID_PATTERN)
    visit_date: date
    gestational_week: int | None = Field(default=None, ge=1, le=45)
    pregnancy_week: int | None = Field(default=None, ge=1, le=45)
    hb_g_dl: float | None = Field(default=None, ge=2.0, le=25.0)
    anc_weight_kg: float | None = Field(default=None, ge=30.0, le=150.0)
    prior_anc_weight_kg: float | None = Field(default=None, ge=30.0, le=150.0)
    prior_visit_date: date | None = None
    lmp_date: date | None = None
    ifa_compliant: bool | None = None
    bp_systolic: int | None = Field(default=None, ge=60, le=260)
    bp_diastolic: int | None = Field(default=None, ge=30, le=160)

    @model_validator(mode="after")
    def _validate_anc_dates(self) -> "MaternalAncInput":
        if (self.bp_systolic is None) != (self.bp_diastolic is None):
            raise ValueError("Both bp_systolic and bp_diastolic must be provided together")
        if (
            self.bp_systolic is not None
            and self.bp_diastolic is not None
            and self.bp_systolic <= self.bp_diastolic
        ):
            raise ValueError("BP systolic must be greater than diastolic (e.g. 120/80)")
        today = get_now().date()
        if self.visit_date > today:
            raise ValueError("visit_date cannot be in the future")
        if self.lmp_date is not None and self.lmp_date > today:
            raise ValueError("lmp_date cannot be in the future")
        if self.prior_visit_date is not None and self.prior_visit_date > today:
            raise ValueError("prior_visit_date cannot be in the future")
        if self.prior_visit_date is not None and self.prior_visit_date > self.visit_date:
            raise ValueError("prior_visit_date cannot be after visit_date")
        effective_week = (
            self.gestational_week if self.gestational_week is not None else self.pregnancy_week
        )
        self.gestational_week = effective_week
        validate_maternal_lmp_and_week(
            lmp_date=self.lmp_date,
            gestational_week=effective_week,
            visit_date=self.visit_date,
        )
        if self.anc_weight_kg is not None and self.prior_anc_weight_kg is not None:
            if abs(self.anc_weight_kg - self.prior_anc_weight_kg) > 20.0:
                raise ValueError(
                    "Implausible maternal weight change (>20 kg difference between visits) — re-check scale reading"
                )
        return self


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
    """Evaluate pregnant woman Hb, blood pressure, and gestational weight gain into EvaluatedMeasurementDTO."""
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

    if payload.bp_systolic is not None or payload.bp_diastolic is not None:
        bp_sys = payload.bp_systolic or 0
        bp_dia = payload.bp_diastolic or 0
        if bp_sys >= 160 or bp_dia >= 110:
            flags.append(ClinicalFlag.PW_SEVERE_HYPERTENSION)
            care_level = CareLevel.PW_EXPRESS_PHC
            requires_express = True
        elif bp_sys >= 140 or bp_dia >= 90:
            flags.append(ClinicalFlag.PW_HYPERTENSION)
            if care_level == CareLevel.ROUTINE_AWC:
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
