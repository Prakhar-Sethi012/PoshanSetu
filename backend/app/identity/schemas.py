from datetime import date, datetime
from typing import Annotated, Any, Literal
from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.shared.clock import get_now
from app.shared.identity_stub import BeneficiaryMintDTO

_ID_PATTERN = r"^[A-Za-z0-9_.:-]+$"
_PHONE_PATTERN = r"^(?:(?:\+91)?[6-9]\d{9}|\+[1-9]\d{7,14})$"
_ABHA_PATTERN = r"^(?:\d{14}|\d{2}-\d{4}-\d{4}-\d{4}|\d{2}\s\d{4}\s\d{4}\s\d{4})$"


def _require_view_in_schema(schema: dict[str, Any]) -> None:
    req = list(schema.get("required") or [])
    if "view" not in req:
        req.append("view")
    schema["required"] = req


class IdentityMintRequest(BeneficiaryMintDTO):
    """API-facing mint payload validating strict demographics, IDs, ABHA, phone, and child DOB."""

    source_child_ref: str = Field(min_length=2, max_length=64, pattern=_ID_PATTERN)
    awc_id: str = Field(min_length=3, max_length=64, pattern=_ID_PATTERN)
    village_lgd_code: str = Field(min_length=3, max_length=32, pattern=_ID_PATTERN)
    sector_id: str = Field(min_length=2, max_length=64, pattern=_ID_PATTERN)
    block_id: str = Field(min_length=2, max_length=64, pattern=_ID_PATTERN)
    district_id: str = Field(min_length=2, max_length=32, pattern=_ID_PATTERN)
    sex: Literal["M", "F"]
    child_name: str = Field(min_length=1, max_length=120)
    mother_name: str = Field(min_length=1, max_length=120)
    guardian_phone: str | None = Field(default=None, max_length=20, pattern=_PHONE_PATTERN)
    abha_raw: str | None = Field(default=None, max_length=24, pattern=_ABHA_PATTERN)
    migration_status: Literal["RESIDENT", "MIGRANT_IN", "MIGRANT_OUT", "SEASONAL"] = "RESIDENT"

    @model_validator(mode="after")
    def _validate_child_dob(self) -> "IdentityMintRequest":
        today = get_now().date()
        if self.dob > today:
            raise ValueError("dob cannot be in the future")
        completed_months = (
            (today.year - self.dob.year) * 12
            + today.month
            - self.dob.month
            - (1 if today.day < self.dob.day else 0)
        )
        if completed_months >= 72:
            raise ValueError("Child dob must be within 0 to 72 months")
        return self


class BeneficiaryDetailNamedResponse(BaseModel):
    model_config = ConfigDict(json_schema_extra=_require_view_in_schema)

    view: Literal["named"] = Field(
        default="named",
        description="Role-projected discriminator always emitted in JSON responses.",
    )
    pseudonym_id: str
    source_child_ref: str
    awc_id: str
    village_lgd_code: str
    sector_id: str
    block_id: str
    district_id: str
    sex: str
    dob: date
    migration_status: str
    school_going_flag: bool
    child_name: str
    mother_name: str
    guardian_phone: str | None = None


class BeneficiaryDetailPseudonymisedResponse(BaseModel):
    """CDPO view: zero PII attributes permitted on model."""

    model_config = ConfigDict(json_schema_extra=_require_view_in_schema)

    view: Literal["pseudonymised"] = Field(
        default="pseudonymised",
        description="Role-projected discriminator always emitted in JSON responses.",
    )
    pseudonym_id: str
    awc_id: str
    village_lgd_code: str
    sector_id: str
    block_id: str
    district_id: str
    sex: str
    dob_year: int
    migration_status: str
    school_going_flag: bool


class BeneficiaryPhcConsentedResponse(BaseModel):
    model_config = ConfigDict(json_schema_extra=_require_view_in_schema)

    view: Literal["phc_consented"] = Field(
        default="phc_consented",
        description="Role-projected discriminator always emitted in JSON responses.",
    )
    pseudonym_id: str
    awc_id: str
    village_lgd_code: str
    sector_id: str
    block_id: str
    sex: str
    consent_active: bool
    child_name: str | None = None
    mother_name: str | None = None
    guardian_phone: str | None = None
    dob: date | None = None
    clinical_summary: str | None = None


BeneficiaryDetailProjection = Annotated[
    BeneficiaryDetailNamedResponse
    | BeneficiaryDetailPseudonymisedResponse
    | BeneficiaryPhcConsentedResponse,
    Field(discriminator="view"),
]


class SplinkRunRequest(BaseModel):
    block_id: str | None = Field(default=None, max_length=64, pattern=_ID_PATTERN)
    include_mother_child: bool = True


class SplinkAutoMergeItem(BaseModel):
    canonical_pseudonym_id: str
    merged_pseudonym_id: str
    match_probability: float


class SplinkQueueCreatedItem(BaseModel):
    review_id: str
    left_pseudonym_id: str
    right_pseudonym_id: str
    match_probability: float
    status: str


class MotherChildLinkResultItem(BaseModel):
    link_id: str
    mother_pseudonym_id: str
    child_pseudonym_id: str
    link_method: str
    match_probability: float | None = None


class SplinkRunResponse(BaseModel):
    records_evaluated: int
    auto_merged_count: int
    queued_for_review_count: int
    mother_child_links_created: int
    auto_merged: list[SplinkAutoMergeItem] = Field(default_factory=list)
    queued_reviews: list[SplinkQueueCreatedItem] = Field(default_factory=list)
    mother_child_links: list[MotherChildLinkResultItem] = Field(default_factory=list)


class SplinkQueuePseudonymisedItem(BaseModel):
    """CDPO view: zero PII permitted."""

    model_config = ConfigDict(json_schema_extra=_require_view_in_schema)

    view: Literal["pseudonymised"] = Field(
        default="pseudonymised",
        description="Role-projected discriminator always emitted in JSON responses.",
    )
    review_id: str
    left_pseudonym_id: str
    right_pseudonym_id: str
    match_probability: float
    comparison_scores: dict[str, Any]
    match_reasons: list[str] = Field(default_factory=list)
    status: str
    resolved_by: str | None = None
    resolved_at: datetime | None = None


class SplinkQueueSupervisorItem(BaseModel):
    """Supervisor RLS-scoped decrypted comparison view."""

    model_config = ConfigDict(json_schema_extra=_require_view_in_schema)

    view: Literal["supervisor"] = Field(
        default="supervisor",
        description="Role-projected discriminator always emitted in JSON responses.",
    )
    review_id: str
    left_pseudonym_id: str
    right_pseudonym_id: str
    match_probability: float
    comparison_scores: dict[str, Any]
    match_reasons: list[str] = Field(default_factory=list)
    status: str
    resolved_by: str | None = None
    resolved_at: datetime | None = None
    left_child_name: str | None = None
    left_mother_name: str | None = None
    left_dob: date | None = None
    right_child_name: str | None = None
    right_mother_name: str | None = None
    right_dob: date | None = None


SplinkQueueItemProjection = Annotated[
    SplinkQueueSupervisorItem | SplinkQueuePseudonymisedItem,
    Field(discriminator="view"),
]


class SplinkQueueResponse(BaseModel):
    items: list[SplinkQueueItemProjection]
    total: int


class SplinkResolveRequest(BaseModel):
    decision: Literal[
        "CONFIRMED_MERGE",
        "CONFIRM_MERGE",
        "KEPT_SEPARATE",
        "KEEP_SEPARATE",
    ]
    canonical_pseudonym_id: str | None = Field(default=None, max_length=64, pattern=_ID_PATTERN)
    notes: str | None = Field(default=None, max_length=1000)


class SplinkResolveResponse(BaseModel):
    review_id: str
    left_pseudonym_id: str
    right_pseudonym_id: str
    status: str
    canonical_pseudonym_id: str | None = Field(
        default=None,
        description="Surviving canonical beneficiary pseudonym_id retained after merge.",
    )
    merged_duplicate_pseudonym_id: str | None = Field(
        default=None,
        description="Retired duplicate beneficiary pseudonym_id that was merged into canonical_pseudonym_id.",
    )
    resolved_by: str
    resolved_at: datetime


class BeneficiaryListResponse(BaseModel):
    items: list[BeneficiaryDetailProjection]
    total: int
    limit: int
    offset: int


class BeneficiaryUpdateRequest(BaseModel):
    awc_id: str | None = Field(default=None, min_length=3, max_length=64, pattern=_ID_PATTERN)
    village_lgd_code: str | None = Field(default=None, min_length=3, max_length=32, pattern=_ID_PATTERN)
    sector_id: str | None = Field(default=None, min_length=2, max_length=64, pattern=_ID_PATTERN)
    block_id: str | None = Field(default=None, min_length=2, max_length=64, pattern=_ID_PATTERN)
    district_id: str | None = Field(default=None, min_length=2, max_length=32, pattern=_ID_PATTERN)
    migration_status: Literal["RESIDENT", "SEASONAL_MIGRANT"] | None = None
    school_going_flag: bool | None = None
    beneficiary_type: Literal["CHILD", "PREGNANT_WOMAN", "LACTATING_MOTHER"] | None = None
    status: Literal["ACTIVE", "AGED_OUT", "MIGRATED_OUT"] | None = None
    lactating_since: date | None = None
    baby_pseudonym_id: str | None = Field(default=None, max_length=64, pattern=_ID_PATTERN)
    child_name: str | None = Field(default=None, min_length=1, max_length=120)
    mother_name: str | None = Field(default=None, min_length=1, max_length=120)
    guardian_phone: str | None = Field(default=None, pattern=r"^[6-9]\d{9}$")


class BeneficiaryIdsBindRequest(BaseModel):
    abha_id: str | None = Field(default=None, min_length=14, max_length=20)
    aadhaar_number: str | None = Field(default=None, pattern=r"^(\d{12}|\d{4}\s?\d{4}\s?\d{4})$")

    @model_validator(mode="after")
    def _require_at_least_one(self) -> "BeneficiaryIdsBindRequest":
        if not self.abha_id and not self.aadhaar_number:
            raise ValueError("Provide at least one of abha_id or aadhaar_number")
        return self


class BeneficiaryIdsBindResponse(BaseModel):
    pseudonym_id: str
    abha_masked: str | None = None
    aadhaar_last4: str | None = None
    ekyc_verified_at: datetime | None = None


class DpdpErasureRequestPayload(BaseModel):
    reason: str = Field(
        default="GUARDIAN_DPDP_SECTION_12_REQUEST",
        min_length=3,
        max_length=256,
    )


class DpdpErasureResponse(BaseModel):
    erasure_id: str
    pseudonym_id: str
    status: str
    requested_at: datetime
    executed_at: datetime | None = None
    anonymized_vault_rows: int = 0
