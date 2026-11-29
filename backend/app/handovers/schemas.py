from datetime import datetime
from typing import Literal
from pydantic import AwareDatetime, BaseModel, Field

_ID_PATTERN = r"^[A-Za-z0-9_.:-]+$"


class QrBatchSignRequest(BaseModel):
    batch_id: str | None = Field(default=None, min_length=2, max_length=64, pattern=_ID_PATTERN)
    awc_id: str | None = Field(default=None, min_length=3, max_length=64, pattern=_ID_PATTERN)
    item_type: str = Field(min_length=2, max_length=64, pattern=_ID_PATTERN)
    exp_yymm: str = Field(min_length=4, max_length=4, pattern=r"^\d{4}$")


class QrBatchSignResponse(BaseModel):
    batch_id: str
    awc_id: str
    item_type: str
    exp_yymm: str
    qr_sig8: str
    qr_payload: str
    issued_by: str
    created_at: datetime


class QrChildCardSignRequest(BaseModel):
    pseudonym_id: str = Field(min_length=3, max_length=64, pattern=_ID_PATTERN)
    awc_id: str | None = Field(default=None, min_length=3, max_length=64, pattern=_ID_PATTERN)


class QrChildCardSignResponse(BaseModel):
    pseudonym_id: str
    awc_id: str
    qr_sig8: str
    qr_payload: str


class QrVerifyRequest(BaseModel):
    qr_payload: str = Field(min_length=5, max_length=256)


class QrVerifyResponse(BaseModel):
    valid: bool
    qr_type: str
    sig8: str
    pseudonym_id: str | None = None
    awc_id: str | None = None
    batch_id: str | None = None
    item_type: str | None = None
    exp_yymm: str | None = None
    case_id: str | None = None


class HandoverInitiateRequest(BaseModel):
    child_qr: str = Field(min_length=5, max_length=256)
    batch_qr: str = Field(min_length=5, max_length=256)
    audio_played_flag: bool = False
    captured_at_device_utc: AwareDatetime | None = None


class HandoverEventResponse(BaseModel):
    handover_id: str
    pseudonym_id: str
    awc_id: str
    aww_user_id: str
    batch_id: str
    item_type: str
    status: str
    verification_path: str | None = None
    audio_played_flag: bool
    captured_at_device_utc: datetime
    initiated_at: datetime
    verified_at: datetime | None = None
    verified_by_user_id: str | None = None


class HandoverInitiateResponse(HandoverEventResponse):
    debug_otp: str | None = None
    debug_ack_token: str | None = None


class HandoverOtpConfirmRequest(BaseModel):
    otp: str = Field(min_length=4, max_length=4, pattern=r"^\d{4}$")


class HandoverOfflineConfirmRequest(BaseModel):
    handover_id: str | None = Field(default=None, min_length=3, max_length=64, pattern=_ID_PATTERN)
    child_qr: str | None = Field(default=None, min_length=5, max_length=256)
    batch_qr: str | None = Field(default=None, min_length=5, max_length=256)
    pseudonym_id: str | None = Field(default=None, min_length=3, max_length=64, pattern=_ID_PATTERN)
    awc_id: str | None = Field(default=None, min_length=3, max_length=64, pattern=_ID_PATTERN)
    batch_id: str | None = Field(default=None, min_length=2, max_length=64, pattern=_ID_PATTERN)
    item_type: str | None = Field(default=None, min_length=2, max_length=64, pattern=_ID_PATTERN)
    signature_hash: str | None = Field(default=None, max_length=128)
    signature_payload_b64: str | None = Field(default=None, max_length=200_000)
    audio_played_flag: bool = False
    captured_at_device_utc: AwareDatetime | None = None


class HandoverAshaCosignRequest(BaseModel):
    handover_id: str = Field(min_length=3, max_length=64, pattern=_ID_PATTERN)
    child_qr: str = Field(min_length=5, max_length=256)
    batch_qr: str = Field(min_length=5, max_length=256)
    notes: str | None = Field(default=None, max_length=1000)


class HandoverKpiResponse(BaseModel):
    verified_deliveries: int
    pending_ack: int
    disputed: int
    expired_unconfirmed: int
    total_handovers: int


class HandoverListResponse(BaseModel):
    items: list[HandoverEventResponse]
    total: int
    limit: int
    offset: int


class HandoverAckViewResponse(BaseModel):
    """Zero-PII 1-tap caregiver acknowledgment prompt."""

    handover_id: str
    awc_id: str
    batch_id: str
    item_type: str
    status: str
    initiated_at: datetime
    can_respond: bool


class HandoverAckSubmitRequest(BaseModel):
    choice: Literal["CONFIRMED", "DISPUTED"]


class HandoverAckSubmitResponse(BaseModel):
    """Zero-PII response returned to unauthenticated 1-tap SMS link."""

    handover_id: str
    status: str
    verification_path: str
    verified_at: datetime
