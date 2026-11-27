from pydantic import BaseModel


class AuditVerifyResponse(BaseModel):
    verified: bool
    records_checked: int
    latest_seq_id: int | None = None
    head_hash: str | None = None
    tampered_at_seq: int | None = None
    expected_hash: str | None = None
    actual_hash: str | None = None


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
