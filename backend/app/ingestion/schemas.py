from __future__ import annotations

from datetime import date, datetime
from typing import Any, Literal
from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field

from app.shared.clinical_dto import EvaluatedMeasurementDTO
from app.shared.enums import MeasurementSource

_ID_PATTERN = r"^[A-Za-z0-9_.:-]+$"


class ParsedChildRow(BaseModel):
    row_index: int
    awc_id: str
    village_lgd_code: str = "538401"
    sector_id: str = "GDC-SEC-01"
    block_id: str = "GDC-BLK-01"
    district_id: str = "GDC"
    source_child_ref: str
    child_name: str
    mother_name: str
    sex: str
    dob: date
    measurement_date: date
    weight_kg: float
    height_cm: float | None = None
    posture: str | None = None
    muac_cm: float | None = None
    oedema_grade: str = "NONE"
    feeding_difficulty_flag: bool = False
    temperature_c: float | None = Field(default=None, ge=30.0, le=45.0)
    guardian_phone: str | None = None
    abha_raw: str | None = None
    migration_status: str = "RESIDENT"
    school_going_flag: bool = False
    poshan_sync_timestamp: datetime | None = None
    source: MeasurementSource = MeasurementSource.POSHAN_EXPORT
    danger_signs: list[str] = Field(default_factory=list)
    appetite_test_passed: bool | None = None
    client_event_id: str | None = None


class RegisterBulkRow(BaseModel):
    """Typed single row for POST /api/v1/ingest/register-bulk (preserves column alias compatibility)."""

    model_config = ConfigDict(extra="allow")

    awc_id: str | None = Field(default=None, max_length=64)
    source_child_ref: str | None = Field(default=None, max_length=64)
    child_name: str | None = Field(default=None, max_length=120)
    mother_name: str | None = Field(default=None, max_length=120)
    sex: str | None = Field(default=None, max_length=8)
    dob: date | str | None = None
    measurement_date: date | str | None = None
    poshan_sync_timestamp: datetime | str | None = None
    weight_kg: float | str | None = None
    height_cm: float | str | None = None
    posture: str | None = Field(default=None, max_length=16)
    muac_cm: float | str | None = None
    oedema_grade: str | None = Field(default=None, max_length=8)
    temperature_c: float | str | None = None
    school_going_flag: bool | str | None = None
    client_event_id: UUID | None = None


class RegisterBulkRequest(BaseModel):
    rows: list[RegisterBulkRow] = Field(..., min_length=1, max_length=5000)


class IngestionReceiptDTO(BaseModel):
    batch_id: str
    source_type: Literal["POSHAN_CSV", "POSHAN_EXPORT", "RCH_CSV", "RCH_FHIR", "REGISTER_BULK"]
    total_rows: int
    new_rows: int
    skipped_duplicates: int
    routed_quality_guardian: int
    routed_clinical_valid: int
    routed_express_lane: int
    routed_splink: int
    row_errors: list[dict[str, Any]] = Field(default_factory=list)
    evaluations: list[EvaluatedMeasurementDTO] = Field(default_factory=list)
    created_at: datetime


class MeasurementHistoryItem(BaseModel):
    measurement_id: str
    pseudonym_id: str
    awc_id: str
    measurement_date: date
    poshan_sync_timestamp: datetime | None = None
    ingested_at: datetime
    weight_kg: float | None = None
    height_cm: float | None = None
    posture: str | None = None
    muac_cm: float | None = None
    oedema_grade: str | None = None
    feeding_difficulty_flag: bool
    temperature_c: float | None = None
    whz: float | None = None
    waz: float | None = None
    haz: float | None = None
    baz: float | None = None
    quality_status: str
    source: str
    client_event_id: str | None = None
    consent_active: bool | None = None


class MeasurementListResponse(BaseModel):
    items: list[MeasurementHistoryItem]
    total: int
    limit: int
    offset: int
    next_cursor: str | None = None
