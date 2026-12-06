from typing import Literal

from pydantic import BaseModel, Field, field_validator


class AuditVerifyResponse(BaseModel):
    verified: bool
    records_checked: int
    latest_seq_id: int | None = None
    head_hash: str | None = None
    tampered_at_seq: int | None = None
    expected_hash: str | None = None
    actual_hash: str | None = None
    incident_id: str | None = None


class SecurityIncidentCreate(BaseModel):
    incident_type: Literal["AUDIT_HASH_TAMPER", "UNAUTHORIZED_ACCESS", "DATA_INTEGRITY"]
    audit_seq_id: int | None = Field(default=None, ge=1)
    expected_hash: str | None = Field(default=None, max_length=128)
    actual_hash: str | None = Field(default=None, max_length=128)
    severity: str = Field(default="CRITICAL", min_length=1, max_length=32)
    exports_frozen: bool = False
    notes: str | None = Field(default=None, max_length=4000)

    @field_validator("notes")
    @classmethod
    def strip_notes(cls, value: str | None) -> str | None:
        return value.strip() if value is not None else None


class SecurityIncidentUpdate(BaseModel):
    status: Literal["OPEN", "INVESTIGATING", "RESOLVED"] | None = None
    exports_frozen: bool | None = None
    notes: str | None = Field(default=None, max_length=4000)
    resolution_notes: str | None = Field(default=None, max_length=4000)

    @field_validator("notes", "resolution_notes")
    @classmethod
    def strip_optional_notes(cls, value: str | None) -> str | None:
        return value.strip() if value is not None else None


class NdgfpMetadata(BaseModel):
    policy_framework: str
    dataset_version: str
    lgd_scope: str
    suppression_rule: str
    avg_awc_quality_score: float | None = None
    generated_at_utc: str
    pii_contained: bool = False


class NdgfpExportRow(BaseModel):
    block_id: str
    sector_id: str
    village_lgd_code: str
    total_beneficiaries: int | str
    active_cases: int | str
    express_lane_cases: int | str
    sam_cases: int | str
    mam_cases: int | str
    recovered_cases: int | str
    avg_awc_quality_score: float | None = None


class NdgfpExportResponse(BaseModel):
    metadata: NdgfpMetadata
    rows: list[NdgfpExportRow]
