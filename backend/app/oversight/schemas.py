from datetime import date, datetime
from typing import Any, Literal

from pydantic import BaseModel, Field


class AuditRemeasureItem(BaseModel):
    pseudonym_id: str
    weight_kg: float | None = None
    height_cm: float | None = None
    muac_cm: float | None = None


class SupervisionVisitCreateRequest(BaseModel):
    awc_id: str = Field(min_length=3, max_length=64)
    visited_at: datetime | None = None
    checklist_json: dict[str, bool]
    score_pct: int | None = Field(default=None, ge=0, le=100)
    audit_remeasures_json: list[AuditRemeasureItem] | None = None
    photo_media_id: str | None = None
    gps_lat: float | None = Field(default=None, ge=-90.0, le=90.0)
    gps_lon: float | None = Field(default=None, ge=-180.0, le=180.0)
    notes: str | None = Field(default=None, max_length=2000)


class SupervisionVisitResponse(BaseModel):
    visit_id: str
    awc_id: str
    sector_id: str | None = None
    block_id: str | None = None
    inspector_user_id: str
    inspector_role: str
    visited_at: datetime
    checklist_json: dict[str, Any]
    score_pct: int
    audit_remeasures_json: list[Any] | dict[str, Any] | None = None
    photo_media_id: str | None = None
    gps_lat: float | None = None
    gps_lon: float | None = None
    notes: str | None = None
    created_at: datetime


class CentreWorkerItem(BaseModel):
    user_id: str
    full_name: str | None = None
    role: str
    awc_id: str | None = None
    village_lgd_code: str | None = None


class WorkerTaskCreateRequest(BaseModel):
    awc_id: str = Field(min_length=3, max_length=64)
    to_role: Literal["AWW", "ASHA"]
    to_user_id: str | None = None
    case_id: str | None = None
    note_text: str = Field(min_length=5, max_length=2000)
    due_date: date | None = None


class WorkerTaskResponse(BaseModel):
    task_id: str
    awc_id: str
    from_user_id: str
    from_role: str
    to_user_id: str | None = None
    to_role: str
    case_id: str | None = None
    note_text: str
    due_date: date | None = None
    done: bool
    done_by: str | None = None
    done_at: datetime | None = None
    created_at: datetime


class FraudAlertItem(BaseModel):
    alert_id: str
    handover_id: str | None = None
    aww_user_id: str
    pseudonym_id: str | None = None
    awc_id: str
    indicator_code: str
    severity: str
    details_json: dict[str, Any] | None = None
    status: str
    resolved_by: str | None = None
    resolution_how: str | None = None
    resolution_note: str | None = None
    photo_object_id: str | None = None
    created_at: datetime
    resolved_at: datetime | None = None


class FraudAlertResolveRequest(BaseModel):
    resolution_how: Literal["VERIFIED_IN_PERSON", "ASSIGNED_TO_WORKER"]
    resolution_note: str = Field(min_length=3, max_length=2000)
    photo_object_id: str | None = None
    to_user_id: str | None = None
    to_role: Literal["AWW", "ASHA"] = "AWW"
    due_date: date | None = None


class OversightGrievanceUpdateRequest(BaseModel):
    status: Literal["OPEN", "IN_PROGRESS", "RESOLVED"] | None = None
    assigned_to_user_id: str | None = None
    resolution_notes: str | None = Field(default=None, max_length=2000)
