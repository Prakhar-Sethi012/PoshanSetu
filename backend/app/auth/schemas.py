from datetime import date, datetime
from typing import Any, Literal
from uuid import UUID
from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, model_validator
from app.shared.enums import ClosureOutcome, Role

_ID_PATTERN = r"^[A-Za-z0-9_.:-]+$"


class LoginRequest(BaseModel):
    phone_or_login: str = Field(min_length=1, max_length=64)
    mpin: str = Field(min_length=4, max_length=4, pattern=r"^\d{4}$")


class OfflineVerifierPayload(BaseModel):
    mpin_salt: str
    verifier_hash: str
    algorithm: Literal["PBKDF2-HMAC-SHA256"] = "PBKDF2-HMAC-SHA256"
    iterations: int


class PrincipalWithPrefs(BaseModel):
    user_id: str
    role: Role
    awc_id: str | None = None
    village_lgd_code: str | None = None
    sector_id: str | None = None
    block_id: str | None = None
    phc_id: str | None = None
    district_id: str | None = None
    preferred_locale: str = "mr"
    full_name: str | None = None
    mobile_phone: str | None = None
    photo_object_id: str | None = None
    abha_masked: str | None = None
    address: str | None = None
    pin_code: str | None = None
    designation_status: str = "ACTIVE"
    relief_for_user_id: str | None = None
    pin_reset_required: bool = False
    preferred_mode: str = "quick_entry"


class TokenResponse(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"
    expires_in: int
    refresh_token: str
    principal: PrincipalWithPrefs
    offline_verifier: OfflineVerifierPayload | None = None


class RefreshRequest(BaseModel):
    refresh_token: str | None = Field(default=None, max_length=512)


class LogoutRequest(BaseModel):
    refresh_token: str | None = Field(default=None, max_length=512)


class ConsentOfflineWitnessPayload(BaseModel):
    model_config = ConfigDict(extra="allow")
    pseudonym_id: str = Field(min_length=4, max_length=64, pattern=_ID_PATTERN)
    phc_referral_sharing: bool = False
    abdm_record_sync: bool = False
    sms_notifications: bool = False
    locale: Literal["en", "mr", "hi"] = "mr"
    notice_version: str = Field(default="DPDP-2025-v1", max_length=32)
    verbal_affirmation: bool = True
    signature_payload_b64: str | None = Field(default=None, max_length=200_000)
    signature_hash: str | None = Field(default=None, max_length=128)
    witness_name: str | None = Field(default=None, max_length=120)
    captured_at_device_utc: AwareDatetime | None = None


class HandoverOfflineConfirmPayload(BaseModel):
    model_config = ConfigDict(extra="allow")
    handover_id: str | None = Field(default=None, max_length=64)
    child_qr_present: bool = True
    child_qr_payload: str | None = Field(default=None, max_length=256)
    pseudonym_id: str | None = Field(default=None, max_length=64)
    awc_id: str | None = Field(default=None, max_length=64)
    batch_id: str | None = Field(default=None, max_length=64)
    item_type: str | None = Field(default=None, max_length=64)
    signature_hash: str | None = Field(default=None, max_length=128)
    signature_payload_b64: str | None = Field(default=None, max_length=200_000)
    audio_played_flag: bool = False
    captured_at_device_utc: AwareDatetime | None = None


class MeasurementRemeasurePayload(BaseModel):
    model_config = ConfigDict(extra="allow")
    pseudonym_id: str = Field(min_length=3, max_length=64, pattern=_ID_PATTERN)
    weight_kg: float = Field(ge=0.3, le=60.0)
    height_cm: float | None = Field(default=None, ge=30.0, le=150.0)
    muac_cm: float | None = Field(default=None, ge=5.0, le=30.0)
    posture: Literal["RECUMBENT", "STANDING"] | None = None
    oedema_grade: Literal["NONE", "+", "++", "+++"] = "NONE"
    feeding_difficulty_flag: bool = False
    measurement_date: date | None = None
    danger_signs: list[str] = Field(default_factory=list, max_length=20)
    appetite_test_passed: bool | None = None
    temperature_c: float | None = Field(default=None, ge=30.0, le=45.0)


class CaseClosureProofPayload(BaseModel):
    model_config = ConfigDict(extra="allow")
    case_id: str = Field(min_length=3, max_length=64, pattern=_ID_PATTERN)
    closure_outcome: ClosureOutcome
    closure_proof: dict[str, Any]
    notes: str | None = Field(default=None, max_length=1000)
    transition_key: str | None = Field(default=None, max_length=128)


class AshaVisitOutboxPayload(BaseModel):
    model_config = ConfigDict(extra="allow")
    asha_visit_id: str | None = Field(default=None, max_length=64)
    pseudonym_id: str | None = Field(default=None, max_length=64)
    case_id: str | None = Field(default=None, max_length=64)
    visit_type: Literal["HBNC", "HIGH_RISK_ANC"] = "HBNC"
    day_offset: int | None = Field(default=None, ge=1, le=90)
    vitals: dict[str, Any] = Field(default_factory=dict)
    breastfeeding_ok: bool | None = None
    cord_care_ok: bool | None = None
    danger_signs: list[str] = Field(default_factory=list, max_length=20)
    pnc_danger_signs: list[str] = Field(default_factory=list, max_length=20)
    ifa_adherence: Literal["REGULAR", "MISSED_DOSES", "NOT_STARTED"] | None = None
    urgent_phc_referred: bool = False
    notes: str | None = Field(default=None, max_length=1000)


class AshaCosignOutboxPayload(BaseModel):
    model_config = ConfigDict(extra="allow")
    handover_id: str = Field(min_length=3, max_length=64)
    asha_device_id: str | None = Field(default=None, max_length=128)
    device_id: str | None = Field(default=None, max_length=128)
    notes: str | None = Field(default=None, max_length=500)


class OutboxEventItem(BaseModel):
    client_event_id: UUID
    event_type: Literal[
        "CONSENT_OFFLINE_WITNESS",
        "HANDOVER_OFFLINE_CONFIRM",
        "MEASUREMENT_REMEASURE",
        "CASE_CLOSURE_PROOF",
        "ASHA_VISIT",
        "ASHA_COSIGN",
    ]
    captured_at_device_utc: AwareDatetime
    payload: dict[str, Any]

    @model_validator(mode="after")
    def _validate_typed_payload(self) -> "OutboxEventItem":
        model_map: dict[str, type[BaseModel]] = {
            "CONSENT_OFFLINE_WITNESS": ConsentOfflineWitnessPayload,
            "HANDOVER_OFFLINE_CONFIRM": HandoverOfflineConfirmPayload,
            "MEASUREMENT_REMEASURE": MeasurementRemeasurePayload,
            "CASE_CLOSURE_PROOF": CaseClosureProofPayload,
            "ASHA_VISIT": AshaVisitOutboxPayload,
            "ASHA_COSIGN": AshaCosignOutboxPayload,
        }
        model_map[self.event_type].model_validate(self.payload)
        return self


class OutboxBatchRequest(BaseModel):
    events: list[OutboxEventItem] = Field(..., min_length=1, max_length=100)


class OutboxEventResult(BaseModel):
    client_event_id: UUID
    status: Literal["APPLIED", "DUPLICATE_SKIPPED", "CONFLICT"]
    detail: str
    retryable: bool = False
    attempt_count: int = 1
    error_code: str | None = None


class OutboxBatchResponse(BaseModel):
    results: list[OutboxEventResult]


class ForgotMpinInitiateRequest(BaseModel):
    phone_or_login: str = Field(min_length=1, max_length=64)
    locale: Literal["en", "mr", "hi"] = "mr"


class ForgotMpinInitiateResponse(BaseModel):
    otp_sent: bool = True
    expires_in_seconds: int = 900
    cooldown_seconds: int = 30
    debug_otp: str | None = None


class ResetMpinRequest(BaseModel):
    phone_or_login: str = Field(min_length=1, max_length=64)
    otp: str = Field(min_length=6, max_length=6, pattern=r"^\d{6}$")
    new_mpin: str = Field(min_length=4, max_length=4, pattern=r"^\d{4}$")


class ResetMpinResponse(BaseModel):
    status: Literal["mpin_reset"] = "mpin_reset"
    user_id: str
    sessions_revoked: int = 0


class ResendOtpRequest(BaseModel):
    purpose: Literal["reset_mpin", "mobile_update", "consent", "handover"]
    phone_or_login: str | None = Field(default=None, max_length=64)
    new_mobile_phone: str | None = Field(default=None, pattern=r"^[6-9]\d{9}$")
    pseudonym_id: str | None = Field(default=None, max_length=64, pattern=_ID_PATTERN)
    handover_id: str | None = Field(default=None, max_length=64, pattern=_ID_PATTERN)
    locale: Literal["en", "mr", "hi"] = "mr"


class ResendOtpResponse(BaseModel):
    purpose: Literal["reset_mpin", "mobile_update", "consent", "handover"]
    otp_sent: bool = True
    expires_in_seconds: int = 900
    cooldown_seconds: int = 30
    debug_otp: str | None = None


class ProfileUpdateRequest(BaseModel):
    full_name: str | None = Field(default=None, min_length=1, max_length=120)
    preferred_locale: Literal["en", "mr", "hi"] | None = None
    preferred_language: Literal["en", "mr", "hi"] | None = None
    preferred_mode: Literal["quick_entry", "standard"] | None = None
    address: str | None = Field(default=None, max_length=256)
    pin_code: str | None = Field(default=None, pattern=r"^\d{6}$")
    photo_object_id: str | None = Field(default=None, max_length=256)
    abha_id: str | None = Field(default=None, min_length=14, max_length=20)


class MobileUpdateInitiateRequest(BaseModel):
    new_mobile_phone: str = Field(pattern=r"^[6-9]\d{9}$")
    locale: Literal["en", "mr", "hi"] = "mr"


class MobileUpdateInitiateResponse(BaseModel):
    otp_sent: bool = True
    masked_mobile: str
    expires_in_seconds: int = 900
    cooldown_seconds: int = 30
    debug_otp: str | None = None


class MobileUpdateVerifyRequest(BaseModel):
    otp: str = Field(min_length=6, max_length=6, pattern=r"^\d{6}$")
    new_mobile_phone: str | None = Field(default=None, pattern=r"^[6-9]\d{9}$")
