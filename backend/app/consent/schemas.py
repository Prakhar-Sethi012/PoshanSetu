from datetime import datetime, timedelta
from typing import Literal
from pydantic import AwareDatetime, BaseModel, Field, model_validator

from app.shared.clock import get_now

_ID_PATTERN = r"^[A-Za-z0-9_.:-]+$"
_PHONE_PATTERN = r"^(?:(?:\+91)?[6-9]\d{9}|\+[1-9]\d{7,14})$"


class InitiateOtpRequest(BaseModel):
    pseudonym_id: str = Field(min_length=4, max_length=64, pattern=_ID_PATTERN)
    phc_referral_sharing: bool = False
    abdm_record_sync: bool = False
    sms_notifications: bool = False
    locale: Literal["en", "mr", "hi"] = "mr"
    notice_version: str = Field(default="DPDP-2025-v1", min_length=2, max_length=32)
    guardian_phone: str | None = Field(default=None, max_length=20, pattern=_PHONE_PATTERN)


class InitiateOtpResponse(BaseModel):
    pseudonym_id: str
    expires_in_seconds: int = 900
    notif_id: str
    debug_otp: str | None = None


class VerifyOtpRequest(BaseModel):
    pseudonym_id: str = Field(min_length=4, max_length=64, pattern=_ID_PATTERN)
    otp: str = Field(min_length=6, max_length=6, pattern=r"^\d{6}$")


class ConsentRevokeRequest(BaseModel):
    reason: str | None = Field(default=None, max_length=500)
    verification_mode: Literal["OTP", "OFFLINE_WITNESS", "BENEFICIARY_SELF"] | None = None
    otp: str | None = Field(default=None, min_length=6, max_length=6, pattern=r"^\d{6}$")
    guardian_present: bool | None = None
    signature_payload_b64: str | None = Field(default=None, max_length=200_000)
    signature_hash: str | None = Field(default=None, max_length=128)


class OfflineWitnessConsentRequest(BaseModel):
    pseudonym_id: str = Field(min_length=4, max_length=64, pattern=_ID_PATTERN)
    phc_referral_sharing: bool = False
    abdm_record_sync: bool = False
    sms_notifications: bool = False
    locale: Literal["en", "mr", "hi"] = "mr"
    notice_version: str = Field(default="DPDP-2025-v1", min_length=2, max_length=32)
    verbal_affirmation: bool
    signature_payload_b64: str | None = Field(default=None, max_length=200_000)
    signature_hash: str | None = Field(default=None, max_length=128)
    witness_name: str | None = Field(default=None, max_length=120)
    captured_at_device_utc: AwareDatetime

    @model_validator(mode="after")
    def _validate_witness_evidence(self) -> "OfflineWitnessConsentRequest":
        if not self.verbal_affirmation:
            raise ValueError("verbal_affirmation must be True for offline witnessed consent")
        if not self.signature_payload_b64 and not self.signature_hash:
            raise ValueError("Either signature_payload_b64 or signature_hash is required")
        if self.captured_at_device_utc > (get_now() + timedelta(minutes=5)):
            raise ValueError("captured_at_device_utc cannot exceed server clock + 5 minutes")
        return self


class ConsentGrantResponse(BaseModel):
    consent_id: str
    pseudonym_id: str
    phc_referral_sharing: bool
    abdm_record_sync: bool
    sms_notifications: bool
    channel: str
    notice_version: str
    locale: str
    status: str
    granted_at: datetime
    retention_expires_at: datetime
    revoked_at: datetime | None = None
    witness_name: str | None = None
    aww_user_id: str | None = None


class ConsentHistoryResponse(BaseModel):
    pseudonym_id: str
    active_consent: ConsentGrantResponse | None = None
    history: list[ConsentGrantResponse]
