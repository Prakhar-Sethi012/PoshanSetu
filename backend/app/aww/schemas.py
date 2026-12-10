from datetime import date, datetime
from typing import Any, Literal

from pydantic import BaseModel, Field, model_validator

from app.clinical.maternal_newborn import validate_maternal_lmp_and_week
from app.shared.clock import get_now


class CentreStatusRequest(BaseModel):
    session_date: date | None = None
    is_open: bool = True
    photo_media_id: str | None = None
    gps_lat: float | None = Field(default=None, ge=-90.0, le=90.0)
    gps_lon: float | None = Field(default=None, ge=-180.0, le=180.0)


class CentreStatusResponse(BaseModel):
    status_id: str
    awc_id: str
    session_date: date
    is_open: bool
    photo_media_id: str | None = None
    gps_lat: float | None = None
    gps_lon: float | None = None
    recorded_by: str
    recorded_at: datetime


class DailyTrackItemInput(BaseModel):
    pseudonym_id: str = Field(min_length=3, max_length=64)
    verified_by: Literal["CARD", "PARENT"]
    qr_payload: str | None = None
    attendance: bool = False
    morning_snack: bool = False
    hot_cooked_meal: bool = False

    @model_validator(mode="after")
    def _check_card_qr(self) -> "DailyTrackItemInput":
        if self.verified_by == "CARD" and not (self.qr_payload and self.qr_payload.strip()):
            raise ValueError("qr_payload is required when verified_by is CARD")
        return self


class DailyTrackBatchRequest(BaseModel):
    track_date: date | None = None
    items: list[DailyTrackItemInput] = Field(min_length=1, max_length=200)


class DailyTrackChildRow(BaseModel):
    pseudonym_id: str
    child_name: str
    dob: date
    sex: str
    attendance: bool = False
    morning_snack: bool = False
    hot_cooked_meal: bool = False
    verified_by: str | None = None
    updated_at: datetime | None = None


class DailyTrackResponse(BaseModel):
    date: date
    awc_id: str
    is_centre_open: bool
    is_past_locked: bool
    children: list[DailyTrackChildRow]


class HomeVisitCreateRequest(BaseModel):
    pseudonym_id: str = Field(min_length=3, max_length=64)
    case_id: str | None = None
    visited_at: datetime | None = None
    checklist_json: dict[str, bool]
    weight_kg: float | None = Field(default=None, ge=0.3, le=60.0)
    photo_media_id: str | None = None
    gps_lat: float | None = Field(default=None, ge=-90.0, le=90.0)
    gps_lon: float | None = Field(default=None, ge=-180.0, le=180.0)
    notes: str | None = Field(default=None, max_length=1000)


class HomeVisitResponse(BaseModel):
    visit_id: str
    case_id: str | None = None
    pseudonym_id: str
    awc_id: str
    actor_user_id: str
    visited_at: datetime
    checklist_json: dict[str, Any]
    photo_media_id: str | None = None
    gps_lat: float | None = None
    gps_lon: float | None = None
    notes: str | None = None
    created_at: datetime


class WomanRegisterRequest(BaseModel):
    full_name: str = Field(min_length=1, max_length=120)
    husband_or_guardian_name: str = Field(default="Guardian", min_length=1, max_length=120)
    dob: date
    category: Literal["PREGNANT", "LACTATING"] = "PREGNANT"
    guardian_phone: str | None = Field(default=None, max_length=20)
    village_lgd_code: str | None = None
    rch_ref_id: str | None = None
    lmp_date: date | None = None
    edd_date: date | None = None
    gestational_week: int | None = Field(default=None, ge=1, le=45)
    pregnancy_week: int | None = Field(default=None, ge=1, le=45)
    visit_date: date | None = None
    hb_g_dl: float | None = Field(default=None, ge=2.0, le=25.0)
    anc_weight_kg: float | None = Field(default=None, ge=30.0, le=150.0)
    weight_kg: float | None = Field(default=None, ge=30.0, le=150.0)
    ifa_compliant: bool | None = None

    @model_validator(mode="after")
    def _validate_pregnancy_fields(self) -> "WomanRegisterRequest":
        if self.anc_weight_kg is None and self.weight_kg is not None:
            self.anc_weight_kg = self.weight_kg
        if self.gestational_week is None and self.pregnancy_week is not None:
            self.gestational_week = self.pregnancy_week
        ref_date = self.visit_date or get_now().date()
        validate_maternal_lmp_and_week(
            lmp_date=self.lmp_date,
            gestational_week=self.gestational_week,
            visit_date=ref_date,
        )
        return self


class AdolescentRegisterRequest(BaseModel):
    full_name: str = Field(min_length=1, max_length=120)
    guardian_name: str = Field(default="Guardian", min_length=1, max_length=120)
    dob: date
    guardian_phone: str | None = Field(default=None, max_length=20)
    village_lgd_code: str | None = None
    school_going_flag: bool = True


class AdolescentAssessmentCreateRequest(BaseModel):
    assessed_date: date | None = None
    weight_kg: float = Field(gt=10.0, le=150.0)
    height_cm: float = Field(gt=80.0, le=220.0)
    hb_g_dl: float | None = Field(default=None, ge=2.0, le=25.0)
    ifa_tablets_given: int = Field(default=0, ge=0, le=365)
    school_going_flag: bool = True


class AdolescentAssessmentResponse(BaseModel):
    assessment_id: str
    pseudonym_id: str
    awc_id: str
    assessed_date: date
    weight_kg: float
    height_cm: float
    bmi: float
    hb_g_dl: float | None = None
    ifa_tablets_given: int
    school_going_flag: bool
    severe_anaemia_flag: bool
    recorded_by: str
    created_at: datetime


class WomanAdolescentRecord(BaseModel):
    pseudonym_id: str
    category: str
    full_name: str
    dob: date
    awc_id: str
    village_lgd_code: str
    status: str
    school_going_flag: bool = False
    gestational_week: int | None = None
    hb_g_dl: float | None = None
    edd_date: date | None = None
    lmp_date: date | None = None
    maternal_status: str | None = None
    latest_bmi: float | None = None
    latest_assessed_date: date | None = None


class AwwRegistrationRequestItem(BaseModel):
    request_id: str
    account_id: str | None = None
    awc_id: str
    category: str
    beneficiary_name: str
    guardian_name: str | None = None
    phone: str
    phone_last4: str
    payload_json: dict[str, Any]
    status: str
    review_notes: str | None = None
    created_pseudonym_id: str | None = None
    created_at: datetime
    reviewed_at: datetime | None = None


class AwwRegistrationDecisionRequest(BaseModel):
    review_notes: str | None = Field(default=None, max_length=500)
