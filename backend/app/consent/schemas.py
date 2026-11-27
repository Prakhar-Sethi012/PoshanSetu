from datetime import datetime
from typing import Literal
from pydantic import BaseModel, Field, model_validator


class InitiateOtpRequest(BaseModel):
    pseudonym_id: str
    phc_referral_sharing: bool = False
    abdm_record_sync: bool = False
    sms_notifications: bool = False
    locale: Literal["en", "mr", "hi"] = "mr"
    notice_version: str = "DPDP-2025-v1"
    guardian_phone: str | None = None


class InitiateOtpResponse(BaseModel):
    pseudonym_id: str
    expires_in_seconds: int = 900
    notif_id: str
    debug_otp: str | None = None


class VerifyOtpRequest(BaseModel):
    pseudonym_id: str
    otp: str = Field(min_length=6, max_length=6, pattern=r"^\d{6}$")


class OfflineWitnessConsentRequest(BaseModel):
    pseudonym_id: str
    phc_referral_sharing: bool = False
    abdm_record_sync: bool = False
    sms_notifications: bool = False
    locale: Literal["en", "mr", "hi"] = "mr"
    notice_version: str = "DPDP-2025-v1"
    verbal_affirmation: bool
    signature_payload_b64: str | None = None
    signature_hash: str | None = None
    witness_name: str | None = None
    captured_at_device_utc: datetime

    @model_validator(mode="after")
    def _validate_witness_evidence(self) -> "OfflineWitnessConsentRequest":
        if not self.verbal_affirmation:
            raise ValueError("verbal_affirmation must be True for offline witnessed consent")
        if not self.signature_payload_b64 and not self.signature_hash:
            raise ValueError("Either signature_payload_b64 or signature_hash is required")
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
