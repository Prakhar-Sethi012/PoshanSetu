from datetime import date, datetime, timedelta
from typing import Any, Literal

from pydantic import BaseModel, Field, model_validator

from app.clinical.maternal_newborn import validate_maternal_lmp_and_week
from app.shared.clock import get_now


class HouseholdMemberSummary(BaseModel):
    link_id: str
    pseudonym_id: str
    relation: str
    category: str
    full_name: str | None = None
    awc_id: str | None = None
    awc_name: str | None = None
    worker_name: str | None = None
    worker_role: str | None = None
    dob: date | None = None
    sex: str | None = None
    qr_payload: str | None = None


class SmsPrefsModel(BaseModel):
    complaint_updates: bool = True
    ration_reminders: bool = True
    vaccine_reminders: bool = True
    checkup_reminders: bool = True


class BeneficiaryLoginRequest(BaseModel):
    phone: str = Field(min_length=10, max_length=15)
    mpin: str = Field(min_length=4, max_length=4, pattern=r"^\d{4}$")


class BeneficiaryForgotMpinInitiateRequest(BaseModel):
    phone: str = Field(min_length=10, max_length=15)


class BeneficiaryResetMpinRequest(BaseModel):
    phone: str = Field(min_length=10, max_length=15)
    otp: str = Field(min_length=6, max_length=6, pattern=r"^\d{6}$")
    new_mpin: str = Field(min_length=4, max_length=4, pattern=r"^\d{4}$")


class BeneficiaryRegisterAccountInitiateRequest(BaseModel):
    phone: str = Field(min_length=10, max_length=15)


class BeneficiaryRegisterAccountRequest(BaseModel):
    phone: str = Field(min_length=10, max_length=15)
    mpin: str = Field(min_length=4, max_length=4, pattern=r"^\d{4}$")
    otp: str = Field(min_length=6, max_length=6, pattern=r"^\d{6}$")
    preferred_locale: Literal["en", "mr", "hi"] = "mr"


class BeneficiaryAuthResponse(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"
    expires_in: int
    account_id: str
    phone_last4: str
    mobile_phone: str | None = None
    preferred_locale: str
    sms_prefs: dict[str, Any]
    members: list[HouseholdMemberSummary]


class BeneficiaryProfileResponse(BaseModel):
    account_id: str
    phone_last4: str
    mobile_phone: str | None = None
    preferred_locale: str
    sms_prefs: dict[str, Any]
    members: list[HouseholdMemberSummary]
    member_count: int
    max_members: int = 5
    primary_awc_id: str | None = None
    primary_awc_name: str | None = None
    primary_worker_name: str | None = None


class BeneficiaryProfileUpdateRequest(BaseModel):
    preferred_locale: Literal["en", "mr", "hi"] | None = None
    sms_prefs: dict[str, bool] | None = None


class MobileChangeInitiateRequest(BaseModel):
    new_phone: str = Field(min_length=10, max_length=15)


class MobileChangeVerifyRequest(BaseModel):
    new_phone: str = Field(min_length=10, max_length=15)
    otp: str = Field(min_length=6, max_length=6, pattern=r"^\d{6}$")


class OtpChallengeResponse(BaseModel):
    otp_sent: bool = True
    expires_in_seconds: int = 900
    debug_otp: str | None = None


class BeneficiaryDpdpEraseRequest(BaseModel):
    pseudonym_id: str = Field(min_length=3, max_length=64)
    reason: str = Field(default="Citizen self-service DPDP erasure", max_length=500)


class MemberDashboardCard(BaseModel):
    pseudonym_id: str
    full_name: str
    awc_id: str
    awc_name: str | None = None
    worker_name: str | None = None
    worker_role: str | None = None
    category: str
    relation: str
    dob: date
    sex: str
    qr_payload: str | None = None
    latest_measurement: dict[str, Any] | None = None
    recent_measurements: list[dict[str, Any]] = Field(default_factory=list)
    recent_cases: list[dict[str, Any]] = Field(default_factory=list)
    post_discharge_tasks: list[dict[str, Any]] = Field(default_factory=list)
    recent_handovers: list[dict[str, Any]] = Field(default_factory=list)
    maternal_profile: dict[str, Any] | None = None
    recent_anc_visits: list[dict[str, Any]] = Field(default_factory=list)
    birth_records: list[dict[str, Any]] = Field(default_factory=list)
    daily_track_summary: dict[str, int] | None = None
    latest_adolescent_assessment: dict[str, Any] | None = None


class BeneficiaryDashboardResponse(BaseModel):
    account_id: str
    member_count: int
    members: list[MemberDashboardCard]


class FamilyRegOtpInitiateRequest(BaseModel):
    phone: str = Field(min_length=10, max_length=15)


class FamilyRegistrationCreateRequest(BaseModel):
    awc_id: str = Field(min_length=3, max_length=64)
    category: Literal[
        "PREGNANT",
        "LACTATING",
        "CHILD_0_6M",
        "CHILD_6M_3Y",
        "CHILD_3_6Y",
        "ADOLESCENT",
    ]
    beneficiary_name: str = Field(min_length=1, max_length=120)
    guardian_name: str | None = Field(default=None, max_length=120)
    phone: str = Field(min_length=10, max_length=15)
    otp_code: str | None = Field(default=None, min_length=6, max_length=6, pattern=r"^\d{6}$")
    dob: date | None = None
    sex: Literal["M", "F"] | None = None
    gestational_week: int | None = Field(default=None, ge=1, le=45)
    lmp_date: date | None = None
    anc_weight_kg: float | None = Field(default=None, ge=30.0, le=150.0)
    edd: date | None = None
    delivery_date: date | None = None
    baby_details: dict[str, Any] | None = None

    @model_validator(mode="after")
    def _validate_family_registration_dates(self) -> "FamilyRegistrationCreateRequest":
        today = get_now().date()
        if self.lmp_date is not None:
            validate_maternal_lmp_and_week(
                lmp_date=self.lmp_date,
                gestational_week=self.gestational_week,
                visit_date=today,
            )
        if self.category == "LACTATING" and self.delivery_date is not None:
            if self.delivery_date > today or self.delivery_date < today - timedelta(days=183):
                raise ValueError(
                    "delivery_date must be within the last 6 months (not in the future)"
                )
        return self


class FamilyRegistrationResponse(BaseModel):
    request_id: str
    account_id: str | None = None
    awc_id: str
    category: str
    phone_last4: str
    status: str
    review_notes: str | None = None
    created_pseudonym_id: str | None = None
    created_at: datetime
    reviewed_at: datetime | None = None


class KycInitiateOtpRequest(BaseModel):
    id_type: Literal["AADHAAR", "ABHA"]
    id_number: str = Field(min_length=12, max_length=20)
    pseudonym_id: str | None = None


class KycVerifyOtpRequest(BaseModel):
    id_type: Literal["AADHAAR", "ABHA"]
    id_number: str = Field(min_length=12, max_length=20)
    otp: str = Field(min_length=6, max_length=6, pattern=r"^\d{6}$")
    pseudonym_id: str | None = None


class FrsEnrollRequest(BaseModel):
    frs_media_id: str = Field(min_length=3, max_length=64)
    biometric_consent_given: bool
    pseudonym_id: str | None = None


class NomineeCreateRequest(BaseModel):
    nominee_name: str = Field(min_length=1, max_length=120)
    nominee_phone: str = Field(min_length=10, max_length=15)
    relation: str = Field(min_length=2, max_length=64)
    pseudonym_id: str | None = None


class NomineeResponse(BaseModel):
    nominee_id: str
    account_id: str
    pseudonym_id: str | None = None
    nominee_name: str
    nominee_phone_last4: str
    relation: str
    verified_at: datetime | None = None
    is_active: bool
    created_at: datetime


class KycStatusResponse(BaseModel):
    account_id: str
    id_type: str | None = None
    id_last4: str | None = None
    ekyc_verified_at: datetime | None = None
    frs_media_id: str | None = None
    frs_enrolled_at: datetime | None = None
    biometric_consent_given: bool = False
    nominees: list[NomineeResponse] = Field(default_factory=list)


class GrievanceCreateRequest(BaseModel):
    category: Literal[
        "THR_SHORTAGE",
        "QUALITY_ISSUE",
        "BEHAVIOUR",
        "CENTRE_CLOSED",
        "GROWTH_MONITORING",
        "OTHER",
    ]
    description: str = Field(min_length=5, max_length=2000)
    pseudonym_id: str | None = None
    awc_id: str | None = None
    photo_media_id: str | None = None
    sms_updates: bool = True


class GrievanceTicketResponse(BaseModel):
    ticket_id: str
    account_id: str | None = None
    pseudonym_id: str | None = None
    awc_id: str
    sector_id: str | None = None
    category: str
    description: str
    photo_media_id: str | None = None
    sms_updates: bool
    status: str
    assigned_to_user_id: str | None = None
    resolution_notes: str | None = None
    timeline_json: list[dict[str, Any]]
    created_at: datetime
    resolved_at: datetime | None = None


class ActiveOtpItem(BaseModel):
    purpose: str
    code: str
    requested_by: str
    expires_at: datetime
