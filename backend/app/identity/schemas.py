from datetime import date
from pydantic import BaseModel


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
