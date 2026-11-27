from datetime import date, datetime
from typing import Any, Literal
from pydantic import BaseModel, Field


class BeneficiaryDetailNamedResponse(BaseModel):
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


class SplinkRunRequest(BaseModel):
    block_id: str | None = None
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

    review_id: str
    left_pseudonym_id: str
    right_pseudonym_id: str
    match_probability: float
    comparison_scores: dict[str, Any]
    status: str
    resolved_by: str | None = None
    resolved_at: datetime | None = None


class SplinkQueueSupervisorItem(SplinkQueuePseudonymisedItem):
    """Supervisor RLS-scoped decrypted comparison view."""

    left_child_name: str | None = None
    left_mother_name: str | None = None
    left_dob: date | None = None
    right_child_name: str | None = None
    right_mother_name: str | None = None
    right_dob: date | None = None


class SplinkQueueResponse(BaseModel):
    items: list[SplinkQueueSupervisorItem | SplinkQueuePseudonymisedItem]
    total: int


class SplinkResolveRequest(BaseModel):
    decision: Literal[
        "CONFIRMED_MERGE",
        "CONFIRM_MERGE",
        "KEPT_SEPARATE",
        "KEEP_SEPARATE",
    ]
    canonical_pseudonym_id: str | None = None
    notes: str | None = None


class SplinkResolveResponse(BaseModel):
    review_id: str
    left_pseudonym_id: str
    right_pseudonym_id: str
    status: str
    merged_into_pseudonym_id: str | None = None
    canonical_pseudonym_id: str | None = None
    resolved_by: str
    resolved_at: datetime
