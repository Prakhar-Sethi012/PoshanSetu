from datetime import datetime
from typing import Literal
from pydantic import AwareDatetime, BaseModel, Field, model_validator

_ID_PATTERN = r"^[A-Za-z0-9_.:-]+$"
NoQrReason = Literal["CARD_FORGOTTEN", "CARD_LOST", "NOT_ISSUED_YET"]


def _validate_child_qr_choice(
    *,
    child_qr_present: bool,
    child_qr_payload: str | None,
    no_qr_reason: NoQrReason | None,
) -> None:
    if child_qr_present:
        if not child_qr_payload or not child_qr_payload.strip():
            raise ValueError("child_qr_payload is required when child_qr_present is True")
    else:
        if child_qr_payload is not None:
            raise ValueError("child_qr_payload must be None when child_qr_present is False")
        if no_qr_reason is None:
            raise ValueError("no_qr_reason is required when child_qr_present is False")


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
    reissue: bool = False
    reason: str | None = Field(default=None, max_length=256)


class QrChildCardSignResponse(BaseModel):
    card_id: str | None = None
    pseudonym_id: str
    awc_id: str
    card_version: int = 1
    status: str = "ACTIVE"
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
    card_version: int | None = None


class StockMovementRecordSchema(BaseModel):
    event_type: Literal["INVENTORY_STOCK_DEDUCTED"] = "INVENTORY_STOCK_DEDUCTED"
    handover_id: str
    awc_id: str
    batch_id: str | None = None
    item_type: str
    deducted_by_user_id: str
    device_id: str | None = None
    deducted_at: datetime


class BeneficiaryAckRecordSchema(BaseModel):
    event_type: Literal["BENEFICIARY_ACKNOWLEDGEMENT"] = "BENEFICIARY_ACKNOWLEDGEMENT"
    acknowledged: bool
    acknowledgement_method: str
    assurance_level: str
    verified_by_user_id: str | None = None
    device_id: str | None = None
    acknowledged_at: datetime | None = None


class AntiCollusionIndicatorSchema(BaseModel):
    indicator: str
    severity: Literal["HIGH", "MEDIUM"]
    action: str
    detail: str | None = None
    subject_id: str | None = None
    value: float | None = None


class HandoverInitiateRequest(BaseModel):
    pseudonym_id: str = Field(min_length=3, max_length=64, pattern=_ID_PATTERN)
    awc_id: str = Field(min_length=3, max_length=64, pattern=_ID_PATTERN)
    item_type: str = Field(min_length=2, max_length=64, pattern=_ID_PATTERN)
    child_qr_present: bool
    child_qr_payload: str | None = Field(default=None, max_length=256)
    no_qr_reason: NoQrReason | None = None
    batch_id: str | None = Field(default=None, max_length=64)
    device_id: str | None = Field(default=None, max_length=128)
    audio_played_flag: bool = False
    captured_at_device_utc: AwareDatetime | None = None

    @model_validator(mode="after")
    def _check_child_qr_flow(self) -> "HandoverInitiateRequest":
        _validate_child_qr_choice(
            child_qr_present=self.child_qr_present,
            child_qr_payload=self.child_qr_payload,
            no_qr_reason=self.no_qr_reason,
        )
        return self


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
    child_qr_present: bool = True
    no_qr_reason: str | None = None
    qr_reissue_recommended: bool = False
    allowed_verification_paths: list[str] = Field(
        default_factory=lambda: ["MOTHER_OTP", "ONE_TAP_SMS", "OFFLINE_CANVAS", "ASHA_COSIGN"]
    )
    flagged_for_review: bool = False
    aww_device_id: str | None = None
    asha_user_id: str | None = None
    asha_device_id: str | None = None
    cosigned_at: datetime | None = None
    acknowledgement_method: str | None = None
    assurance_level: str | None = None
    dispatched_stock_moved: bool = False
    stock_movement_record: StockMovementRecordSchema | None = None
    beneficiary_ack_record: BeneficiaryAckRecordSchema | None = None


class HandoverInitiateResponse(HandoverEventResponse):
    debug_otp: str | None = None
    debug_ack_token: str | None = None


class HandoverOtpConfirmRequest(BaseModel):
    otp: str = Field(min_length=4, max_length=4, pattern=r"^\d{4}$")
    device_id: str | None = Field(default=None, max_length=128)


class HandoverOfflineConfirmRequest(BaseModel):
    handover_id: str | None = Field(default=None, min_length=3, max_length=64, pattern=_ID_PATTERN)
    child_qr_present: bool = True
    child_qr_payload: str | None = Field(default=None, max_length=256)
    pseudonym_id: str | None = Field(default=None, min_length=3, max_length=64, pattern=_ID_PATTERN)
    awc_id: str | None = Field(default=None, min_length=3, max_length=64, pattern=_ID_PATTERN)
    batch_id: str | None = Field(default=None, max_length=64)
    item_type: str | None = Field(default=None, min_length=2, max_length=64, pattern=_ID_PATTERN)
    signature_hash: str | None = Field(default=None, max_length=128)
    signature_payload_b64: str | None = Field(default=None, max_length=200_000)
    device_id: str | None = Field(default=None, max_length=128)
    audio_played_flag: bool = False
    captured_at_device_utc: AwareDatetime | None = None


class HandoverAshaCosignRequest(BaseModel):
    handover_id: str = Field(min_length=3, max_length=64, pattern=_ID_PATTERN)
    child_qr_present: bool = True
    child_qr_payload: str | None = Field(default=None, max_length=256)
    no_qr_reason: NoQrReason | None = None
    device_id: str | None = Field(default=None, max_length=128)
    notes: str | None = Field(default=None, max_length=1000)

    @model_validator(mode="after")
    def _check_child_qr_flow(self) -> "HandoverAshaCosignRequest":
        _validate_child_qr_choice(
            child_qr_present=self.child_qr_present,
            child_qr_payload=self.child_qr_payload,
            no_qr_reason=self.no_qr_reason,
        )
        return self


class HandoverKpiResponse(BaseModel):
    verified_deliveries: int
    pending_ack: int
    disputed: int
    expired_unconfirmed: int
    total_handovers: int
    no_qr_handovers: int = 0
    no_qr_rate_pct: float = 0.0
    no_qr_anomaly_alert: bool = False
    flagged_for_review_count: int = 0
    fallback_completed_count: int = 0
    low_assurance_canvas_count: int = 0
    anti_collusion_indicators: list[AntiCollusionIndicatorSchema] = Field(default_factory=list)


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
