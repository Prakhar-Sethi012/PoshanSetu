from datetime import date, datetime
from sqlalchemy import Boolean, Date, DateTime, Float, ForeignKey, Integer, String, Text, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column
from app.shared.db import Base


class CaseRecord(Base):
    __tablename__ = "cases"
    __table_args__ = {"schema": "clinical_core"}

    case_id: Mapped[str] = mapped_column(String, primary_key=True)
    pseudonym_id: Mapped[str] = mapped_column(
        String, ForeignKey("clinical_core.beneficiaries.pseudonym_id"), nullable=False
    )
    awc_id: Mapped[str] = mapped_column(String, nullable=False)
    village_lgd_code: Mapped[str] = mapped_column(String, nullable=False)
    sector_id: Mapped[str] = mapped_column(String, nullable=False)
    block_id: Mapped[str] = mapped_column(String, nullable=False)
    phc_id: Mapped[str | None] = mapped_column(String, nullable=True)
    status: Mapped[str] = mapped_column(String, nullable=False)
    tier1_primary_flag: Mapped[str] = mapped_column(String, nullable=False)
    care_level: Mapped[str] = mapped_column(String, nullable=False)
    is_express_lane: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("false")
    )
    is_overflow_queue: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("false")
    )
    owner_user_id: Mapped[str] = mapped_column(String, nullable=False)
    owner_role: Mapped[str] = mapped_column(String, nullable=False)
    sla_due_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    escalation_level: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default=text("0")
    )
    acknowledged_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    referral_qr_sig8: Mapped[str | None] = mapped_column(String(8), nullable=True)
    arrival_verified_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    buddy_mother_ref: Mapped[str | None] = mapped_column(String, nullable=True)
    admission_weight_kg: Mapped[float | None] = mapped_column(Float, nullable=True)
    discharge_weight_kg: Mapped[float | None] = mapped_column(Float, nullable=True)
    target_weight_kg: Mapped[float | None] = mapped_column(Float, nullable=True)
    closure_outcome: Mapped[str | None] = mapped_column(String, nullable=True)
    closure_proof_json: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    nrc_facility_id: Mapped[str | None] = mapped_column(String, nullable=True)
    nrc_admission_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    cmam_regimen_json: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    cmam_next_followup_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    triage_complications_json: Mapped[list[str] | dict | None] = mapped_column(
        JSONB, nullable=True
    )
    triage_oedema_grade: Mapped[str | None] = mapped_column(String, nullable=True)
    triage_appetite_passed: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    counter_referral_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    counter_referral_feeding_plan: Mapped[str | None] = mapped_column(Text, nullable=True)
    counter_referral_signed_by: Mapped[str | None] = mapped_column(String, nullable=True)
    counter_referral_signed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    escort_status: Mapped[str | None] = mapped_column(String, nullable=True)
    escort_barrier_reason: Mapped[str | None] = mapped_column(String, nullable=True)
    escort_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    escort_updated_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )
    closed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )


class CaseEvent(Base):
    __tablename__ = "case_events"
    __table_args__ = {"schema": "clinical_core"}

    event_id: Mapped[str] = mapped_column(String, primary_key=True)
    case_id: Mapped[str] = mapped_column(
        String, ForeignKey("clinical_core.cases.case_id", ondelete="CASCADE"), nullable=False
    )
    from_status: Mapped[str | None] = mapped_column(String, nullable=True)
    to_status: Mapped[str] = mapped_column(String, nullable=False)
    actor_id: Mapped[str] = mapped_column(String, nullable=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    metadata_json: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    transition_key: Mapped[str | None] = mapped_column(String(128), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )


class PostDischargeTask(Base):
    __tablename__ = "post_discharge_tasks"
    __table_args__ = {"schema": "clinical_core"}

    task_id: Mapped[str] = mapped_column(String, primary_key=True)
    case_id: Mapped[str] = mapped_column(
        String, ForeignKey("clinical_core.cases.case_id", ondelete="CASCADE"), nullable=False
    )
    pseudonym_id: Mapped[str] = mapped_column(String, nullable=False)
    awc_id: Mapped[str] = mapped_column(String, nullable=False)
    day_offset: Mapped[int] = mapped_column(Integer, nullable=False)
    due_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    status: Mapped[str] = mapped_column(
        String, nullable=False, server_default=text("'SCHEDULED'")
    )
    completed_measurement_id: Mapped[str | None] = mapped_column(String, nullable=True)
    escalated_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )


class ShadowAlertLog(Base):
    __tablename__ = "shadow_alert_logs"
    __table_args__ = {"schema": "clinical_core"}

    shadow_id: Mapped[str] = mapped_column(String, primary_key=True)
    case_id: Mapped[str] = mapped_column(
        String, ForeignKey("clinical_core.cases.case_id", ondelete="CASCADE"), nullable=False
    )
    block_id: Mapped[str] = mapped_column(String, nullable=False)
    target_mo_id: Mapped[str] = mapped_column(String, nullable=False)
    trigger_reason: Mapped[str] = mapped_column(Text, nullable=False)
    would_have_sent_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


class BlockTriageState(Base):
    __tablename__ = "block_triage_state"
    __table_args__ = {"schema": "clinical_core"}

    block_id: Mapped[str] = mapped_column(String, primary_key=True)
    shadow_mode_until: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    batch_triage_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("false")
    )
    batch_triage_expires_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    toggled_by: Mapped[str | None] = mapped_column(String, nullable=True)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )


class MeasurementReadOnly(Base):
    """Read-only ORM mapping to clinical_core.measurements for Closure Proof Gate & Relapse checks."""

    __tablename__ = "measurements"
    __table_args__ = {"schema": "clinical_core"}

    measurement_id: Mapped[str] = mapped_column(String, primary_key=True)
    pseudonym_id: Mapped[str] = mapped_column(
        String, ForeignKey("clinical_core.beneficiaries.pseudonym_id"), nullable=False
    )
    awc_id: Mapped[str] = mapped_column(String, nullable=False)
    measurement_date: Mapped[date] = mapped_column(Date, nullable=False)
    poshan_sync_timestamp: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    ingested_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )
    weight_kg: Mapped[float] = mapped_column(Float, nullable=False)
    height_cm: Mapped[float | None] = mapped_column(Float, nullable=True)
    posture: Mapped[str | None] = mapped_column(String, nullable=True)
    muac_cm: Mapped[float | None] = mapped_column(Float, nullable=True)
    oedema_grade: Mapped[str] = mapped_column(
        String, nullable=False, server_default=text("'NONE'")
    )
    feeding_difficulty_flag: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("false")
    )
    whz: Mapped[float | None] = mapped_column(Float, nullable=True)
    waz: Mapped[float | None] = mapped_column(Float, nullable=True)
    haz: Mapped[float | None] = mapped_column(Float, nullable=True)
    baz: Mapped[float | None] = mapped_column(Float, nullable=True)
    quality_status: Mapped[str] = mapped_column(String, nullable=False)
    source: Mapped[str] = mapped_column(
        String(32), nullable=False, server_default=text("'POSHAN_EXPORT'")
    )
    client_event_id: Mapped[str | None] = mapped_column(
        PG_UUID(as_uuid=True), nullable=True
    )
    temperature_c: Mapped[float | None] = mapped_column(Float, nullable=True)
    recorded_by_user_id: Mapped[str | None] = mapped_column(String, nullable=True)
    recorded_by_role: Mapped[str | None] = mapped_column(String, nullable=True)
    photo_object_id: Mapped[str | None] = mapped_column(String, nullable=True)
