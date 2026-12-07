from datetime import date, datetime
from typing import Annotated, Any, Literal
from pydantic import BaseModel, ConfigDict, Field, model_validator
from app.shared.enums import CaseStatus, ClosureOutcome, Role

_ID_PATTERN = r"^[A-Za-z0-9_.:-]+$"


def _require_view_in_schema(schema: dict[str, Any]) -> None:
    req = list(schema.get("required") or [])
    if "view" not in req:
        req.append("view")
    schema["required"] = req


class CaseNamedResponse(BaseModel):
    model_config = ConfigDict(json_schema_extra=_require_view_in_schema)

    view: Literal["named"] = Field(
        default="named",
        description="Role-projected discriminator always emitted in JSON responses.",
    )
    case_id: str
    pseudonym_id: str
    awc_id: str
    village_lgd_code: str
    sector_id: str
    block_id: str
    phc_id: str | None = None
    status: str
    tier1_primary_flag: str
    care_level: str
    is_express_lane: bool
    is_overflow_queue: bool = False
    owner_user_id: str | None = None
    owner_role: str | None = None
    sla_due_at: datetime | None = None
    escalation_level: int
    acknowledged_at: datetime | None = None
    child_name: str | None = None
    mother_name: str | None = None
    admission_weight_kg: float | None = None
    discharge_weight_kg: float | None = None
    target_weight_kg: float | None = None
    nrc_facility_id: str | None = None
    nrc_admission_date: date | None = None
    cmam_regimen_json: dict[str, Any] | None = None
    cmam_next_followup_at: datetime | None = None
    triage_appetite_passed: bool | None = None
    escort_status: str | None = None
    escort_barrier_reason: str | None = None
    escort_notes: str | None = None
    counter_referral_note: str | None = None
    counter_referral_feeding_plan: str | None = None
    counter_referral_signed_by: str | None = None
    counter_referral_signed_at: datetime | None = None
    closure_outcome: str | None = None
    closed_at: datetime | None = None
    idempotent_replay: bool = False
    maternal_risk_watch: dict[str, Any] | None = None


class CasePseudonymisedResponse(BaseModel):
    """CDPO view: zero PII fields permitted."""

    model_config = ConfigDict(json_schema_extra=_require_view_in_schema)

    view: Literal["pseudonymised"] = Field(
        default="pseudonymised",
        description="Role-projected discriminator always emitted in JSON responses.",
    )
    case_id: str
    pseudonym_id: str
    awc_id: str
    village_lgd_code: str
    sector_id: str
    block_id: str
    phc_id: str | None = None
    status: str
    tier1_primary_flag: str
    care_level: str
    is_express_lane: bool
    is_overflow_queue: bool = False
    owner_user_id: str | None = None
    owner_role: str | None = None
    sla_due_at: datetime | None = None
    escalation_level: int
    acknowledged_at: datetime | None = None
    closure_outcome: str | None = None
    closed_at: datetime | None = None
    idempotent_replay: bool = False
    maternal_risk_watch: dict[str, Any] | None = None


class CasePhcConsentedResponse(BaseModel):
    model_config = ConfigDict(json_schema_extra=_require_view_in_schema)

    view: Literal["phc_consented"] = Field(
        default="phc_consented",
        description="Role-projected discriminator always emitted in JSON responses.",
    )
    case_id: str
    pseudonym_id: str
    awc_id: str
    phc_id: str | None = None
    consent_active: bool
    status: str
    tier1_primary_flag: str
    care_level: str
    is_express_lane: bool
    is_overflow_queue: bool = False
    sla_due_at: datetime | None = None
    escalation_level: int = 0
    acknowledged_at: datetime | None = None
    child_name: str | None = None
    mother_name: str | None = None
    admission_weight_kg: float | None = None
    discharge_weight_kg: float | None = None
    target_weight_kg: float | None = None
    nrc_facility_id: str | None = None
    nrc_admission_date: date | None = None
    cmam_regimen_json: dict[str, Any] | None = None
    cmam_next_followup_at: datetime | None = None
    triage_appetite_passed: bool | None = None
    escort_status: str | None = None
    escort_barrier_reason: str | None = None
    escort_notes: str | None = None
    counter_referral_note: str | None = None
    counter_referral_feeding_plan: str | None = None
    counter_referral_signed_by: str | None = None
    counter_referral_signed_at: datetime | None = None
    closure_outcome: str | None = None
    closed_at: datetime | None = None
    idempotent_replay: bool = False
    maternal_risk_watch: dict[str, Any] | None = None


CaseDetailProjection = Annotated[
    CaseNamedResponse | CasePseudonymisedResponse | CasePhcConsentedResponse,
    Field(discriminator="view"),
]


class CaseTransitionRequest(BaseModel):
    to_status: CaseStatus
    owner_user_id: str | None = Field(default=None, max_length=64, pattern=_ID_PATTERN)
    owner_role: Role | None = None
    sla_due_at: datetime | None = None
    admission_weight_kg: float | None = Field(default=None, gt=0, le=50.0)
    notes: str | None = Field(default=None, max_length=1000)
    transition_key: str | None = Field(default=None, max_length=128)


class CaseAcknowledgeRequest(BaseModel):
    notes: str | None = Field(default=None, max_length=1000)
    transition_key: str | None = Field(default=None, max_length=128)


class CaseDischargeRequest(BaseModel):
    admission_weight_kg: float | None = Field(default=None, gt=0, le=50.0)
    discharge_weight_kg: float = Field(gt=0, le=50.0)
    target_weight_kg: float | None = Field(default=None, gt=0, le=50.0)
    counter_referral_note: str | None = Field(default=None, max_length=2000)
    counter_referral_feeding_plan: str | None = Field(default=None, max_length=2000)
    notes: str | None = Field(default=None, max_length=1000)
    transition_key: str | None = Field(default=None, max_length=128)

    @model_validator(mode="after")
    def _validate_weight_progression(self) -> "CaseDischargeRequest":
        if self.admission_weight_kg is not None and self.discharge_weight_kg < self.admission_weight_kg:
            raise ValueError("discharge_weight_kg must be >= admission_weight_kg")
        if self.target_weight_kg is not None and self.target_weight_kg < self.discharge_weight_kg:
            raise ValueError("target_weight_kg must be >= discharge_weight_kg")
        return self


class CaseTriageRequest(BaseModel):
    disposition: Literal["OUTPATIENT_CMAM", "INPATIENT_NRC", "SNCU_NEWBORN"]
    arrival_weight_kg: float | None = Field(default=None, gt=0, le=50.0)
    oedema_grade: Literal["NONE", "+", "++", "+++"] | None = None
    complications: list[str] = Field(default_factory=list, max_length=20)
    appetite_consumed_g: float | None = Field(default=None, ge=0.0, le=500.0)
    appetite_passed: bool | None = None
    cmam_regimen: dict[str, Any] | None = None
    cmam_next_followup_at: datetime | None = None
    nrc_facility_id: str | None = Field(default=None, max_length=64)
    nrc_admission_date: date | None = None
    notes: str | None = Field(default=None, max_length=1000)
    transition_key: str | None = Field(default=None, max_length=128)


class CaseCmamExitRequest(BaseModel):
    final_weight_kg: float = Field(gt=0, le=50.0)
    final_muac_cm: float | None = Field(default=None, ge=5.0, le=30.0)
    outcome: Literal["CURED", "ESCALATE_NRC"] = "CURED"
    nrc_facility_id: str | None = Field(default=None, max_length=64)
    notes: str | None = Field(default=None, max_length=1000)
    transition_key: str | None = Field(default=None, max_length=128)


class CaseEscortRequest(BaseModel):
    escort_status: Literal["PENDING", "ACCOMPANIED", "DELAYED"]
    escort_barrier_reason: Literal[
        "TRANSPORT_UNAVAILABLE",
        "FAMILY_WAGE_WORK",
        "REFUSAL_HESITATION",
        "OTHER",
    ] | None = None
    escort_notes: str | None = Field(default=None, max_length=1000)


class EscortBarrierItem(BaseModel):
    case_id: str
    pseudonym_id: str
    awc_id: str
    village_lgd_code: str
    sector_id: str
    block_id: str
    status: str
    tier1_primary_flag: str
    escort_status: str
    escort_barrier_reason: str | None = None
    escort_notes: str | None = None
    escort_updated_at: datetime | None = None
    sla_due_at: datetime | None = None


class PostDischargeTaskItem(BaseModel):
    task_id: str
    case_id: str
    pseudonym_id: str
    awc_id: str
    day_offset: int
    due_at: datetime
    status: str
    completed_measurement_id: str | None = None
    escalated_at: datetime | None = None


class PostDischargeMeasurementItem(BaseModel):
    measurement_id: str
    measurement_date: date
    weight_kg: float
    whz: float | None = None
    oedema_grade: str
    quality_status: str
    source: str


class PostDischargeTimelineResponse(BaseModel):
    case_id: str
    pseudonym_id: str
    status: str
    admission_weight_kg: float | None = None
    discharge_weight_kg: float | None = None
    target_weight_kg: float | None = None
    counter_referral_note: str | None = None
    counter_referral_feeding_plan: str | None = None
    counter_referral_signed_by: str | None = None
    counter_referral_signed_at: datetime | None = None
    tasks: list[PostDischargeTaskItem]
    measurements: list[PostDischargeMeasurementItem]


class PostDischargeFollowupRequest(BaseModel):
    task_id: str | None = Field(default=None, max_length=64, pattern=_ID_PATTERN)
    day_offset: int | None = Field(default=None, ge=1, le=365)
    measurement_id: str | None = Field(default=None, max_length=64, pattern=_ID_PATTERN)
    weight_kg: float = Field(gt=0, le=50.0)
    whz: float | None = Field(default=None, ge=-10.0, le=10.0)
    oedema_grade: Literal["NONE", "+", "++", "+++"] = "NONE"
    danger_signs: list[str] = Field(default_factory=list, max_length=20)

    @model_validator(mode="after")
    def _require_task_locator(self) -> "PostDischargeFollowupRequest":
        if not self.task_id and self.day_offset is None:
            raise ValueError("Either task_id or day_offset must be provided")
        return self


class PostDischargeFollowupResponse(BaseModel):
    task: PostDischargeTaskItem
    case_status: str
    tier1_primary_flag: str
    relapse_detected: bool
    routed_to_express_lane: bool


class ClosureProofPayload(BaseModel):
    measurement_id: str | None = Field(default=None, max_length=64, pattern=_ID_PATTERN)
    facility_id: str | None = Field(default=None, max_length=64, pattern=_ID_PATTERN)
    location_note: str | None = Field(default=None, max_length=500)
    outcome_date: date | None = None
    verifier_id: str | None = Field(default=None, max_length=64, pattern=_ID_PATTERN)
    counselling_notes: str | None = Field(default=None, max_length=1000)
    notes: str | None = Field(default=None, max_length=1000)


class CaseCloseRequest(BaseModel):
    closure_outcome: ClosureOutcome
    closure_proof: ClosureProofPayload
    notes: str | None = Field(default=None, max_length=1000)
    transition_key: str | None = Field(default=None, max_length=128)

    @model_validator(mode="after")
    def _reject_empty_proof(self) -> "CaseCloseRequest":
        dumped = self.closure_proof.model_dump(exclude_none=True)
        if not dumped:
            raise ValueError("closure_proof cannot be empty")
        return self


class PhcInboxItem(BaseModel):
    case_id: str
    pseudonym_id: str
    awc_id: str
    phc_id: str | None = None
    status: str
    tier1_primary_flag: str
    care_level: str
    is_express_lane: bool
    is_overflow_queue: bool
    sla_due_at: datetime
    escalation_level: int
    acknowledged_at: datetime | None = None
    consent_active: bool | None = None
    child_name: str | None = None
    mother_name: str | None = None


class PhcInboxResponse(BaseModel):
    express_lane: list[PhcInboxItem]
    same_day_overflow: list[PhcInboxItem]
    routine_referrals: list[PhcInboxItem]
    shadow_alerts_count: int
    daily_cap_used: int
    daily_cap_limit: int
    batch_triage_active: bool
    shadow_mode_until: datetime | None = None
    shadow_mode_active: bool = False


class ShadowModeToggleRequest(BaseModel):
    block_id: str | None = Field(default=None, max_length=64, pattern=_ID_PATTERN)
    enabled: bool
    duration_days: int = Field(default=14, ge=1, le=90)
    reason: str | None = Field(default=None, max_length=300)


class BatchTriageToggleRequest(BaseModel):
    block_id: str | None = Field(default=None, max_length=64, pattern=_ID_PATTERN)
    active: bool
    duration_hours: int = Field(default=24, ge=1, le=72)
    reason: str | None = Field(default=None, max_length=300)


class BlockTriageStateResponse(BaseModel):
    block_id: str
    shadow_mode_until: datetime | None = None
    batch_triage_active: bool
    batch_triage_expires_at: datetime | None = None
    toggled_by: str | None = None
    reason: str | None = None
    updated_at: datetime


class CdpoEscalationAckResponse(BaseModel):
    case_id: str
    escalation_acknowledged: bool
    acknowledged_by: str
    available_actions: list[str]


class CaseWatchActionRequest(BaseModel):
    action_type: Literal["NUDGE_SUPERVISOR", "NUDGE_PHC", "LOG_WATCH_ACTION"]
    notes: str = Field(..., min_length=1, max_length=500)


class CaseWatchActionResponse(BaseModel):
    case_id: str
    action_type: str
    logged_by: str
    event_id: str


class CaseReferralQrResponse(BaseModel):
    case_id: str
    pseudonym_id: str
    status: str
    qr_sig8: str
    qr_payload: str


class CaseVerifyArrivalRequest(BaseModel):
    qr_payload: str | None = Field(default=None, min_length=5, max_length=256)
    sig8: str | None = Field(default=None, min_length=8, max_length=8, pattern=r"^[A-Fa-f0-9]{8}$")
    notes: str | None = Field(default=None, max_length=1000)
    transition_key: str | None = Field(default=None, max_length=128)

    @model_validator(mode="after")
    def _require_qr_or_sig8(self) -> "CaseVerifyArrivalRequest":
        if not self.qr_payload and not self.sig8:
            raise ValueError("Either qr_payload or sig8 must be provided")
        return self


class CaseVerifyArrivalResponse(BaseModel):
    case_id: str
    pseudonym_id: str
    status: str
    referral_qr_sig8: str
    arrival_verified_at: datetime
    arrival_latency_hours: float
    idempotent_replay: bool = False


class CaseNamedListItem(BaseModel):
    model_config = ConfigDict(json_schema_extra=_require_view_in_schema)

    view: Literal["named"] = Field(
        default="named",
        description="Role-projected discriminator always emitted in JSON responses.",
    )
    case_id: str
    pseudonym_id: str
    awc_id: str
    village_lgd_code: str
    sector_id: str
    block_id: str
    phc_id: str | None = None
    status: str
    tier1_primary_flag: str
    care_level: str
    is_express_lane: bool
    is_overflow_queue: bool = False
    owner_user_id: str | None = None
    owner_role: str | None = None
    sla_due_at: datetime | None = None
    escalation_level: int = 0
    acknowledged_at: datetime | None = None
    created_at: datetime
    child_name: str | None = None
    mother_name: str | None = None
    admission_weight_kg: float | None = None
    discharge_weight_kg: float | None = None
    target_weight_kg: float | None = None
    nrc_facility_id: str | None = None
    nrc_admission_date: date | None = None
    cmam_regimen_json: dict[str, Any] | None = None
    triage_appetite_passed: bool | None = None
    escort_status: str | None = None
    escort_barrier_reason: str | None = None
    counter_referral_note: str | None = None
    counter_referral_feeding_plan: str | None = None


class CasePseudonymisedListItem(BaseModel):
    """CDPO list item: zero PII attributes permitted."""

    model_config = ConfigDict(json_schema_extra=_require_view_in_schema)

    view: Literal["pseudonymised"] = Field(
        default="pseudonymised",
        description="Role-projected discriminator always emitted in JSON responses.",
    )
    case_id: str
    pseudonym_id: str
    awc_id: str
    village_lgd_code: str
    sector_id: str
    block_id: str
    phc_id: str | None = None
    status: str
    tier1_primary_flag: str
    care_level: str
    is_express_lane: bool
    is_overflow_queue: bool = False
    owner_user_id: str | None = None
    owner_role: str | None = None
    sla_due_at: datetime | None = None
    escalation_level: int = 0
    acknowledged_at: datetime | None = None
    created_at: datetime


class CasePhcConsentedListItem(BaseModel):
    model_config = ConfigDict(json_schema_extra=_require_view_in_schema)

    view: Literal["phc_consented"] = Field(
        default="phc_consented",
        description="Role-projected discriminator always emitted in JSON responses.",
    )
    case_id: str
    pseudonym_id: str
    awc_id: str
    phc_id: str | None = None
    consent_active: bool
    status: str
    tier1_primary_flag: str
    care_level: str
    is_express_lane: bool
    is_overflow_queue: bool = False
    owner_role: str | None = None
    sla_due_at: datetime | None = None
    escalation_level: int = 0
    acknowledged_at: datetime | None = None
    created_at: datetime
    child_name: str | None = None
    mother_name: str | None = None
    admission_weight_kg: float | None = None
    discharge_weight_kg: float | None = None
    target_weight_kg: float | None = None
    nrc_facility_id: str | None = None
    nrc_admission_date: date | None = None
    cmam_regimen_json: dict[str, Any] | None = None
    triage_appetite_passed: bool | None = None
    escort_status: str | None = None
    escort_barrier_reason: str | None = None
    counter_referral_note: str | None = None
    counter_referral_feeding_plan: str | None = None


CaseListItemProjection = Annotated[
    CaseNamedListItem | CasePseudonymisedListItem | CasePhcConsentedListItem,
    Field(discriminator="view"),
]


class CaseListResponse(BaseModel):
    items: list[CaseListItemProjection]
    total: int
    limit: int
    offset: int
    next_cursor: str | None = None
