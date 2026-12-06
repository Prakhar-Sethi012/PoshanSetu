from datetime import date, datetime
from typing import Any
from sqlalchemy import Boolean, Date, DateTime, Float, ForeignKey, Integer, String, Text, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column
from app.cases.models import MeasurementReadOnly  # noqa: F401
from app.identity.models import MaternalProfile  # noqa: F401
from app.shared.db import Base


class ClinicalEvaluation(Base):
    """ORM model for clinical_core.clinical_evaluations."""

    __tablename__ = "clinical_evaluations"
    __table_args__ = {"schema": "clinical_core"}

    eval_id: Mapped[str] = mapped_column(String, primary_key=True)
    measurement_id: Mapped[str] = mapped_column(
        String,
        ForeignKey("clinical_core.measurements.measurement_id", ondelete="CASCADE"),
        nullable=False,
    )
    pseudonym_id: Mapped[str] = mapped_column(String, nullable=False)
    tier1_flags_json: Mapped[list[str]] = mapped_column(JSONB, nullable=False)
    care_level: Mapped[str] = mapped_column(String, nullable=False)
    danger_signs_json: Mapped[list[str]] = mapped_column(JSONB, nullable=False)
    appetite_test_dose_g: Mapped[float | None] = mapped_column(Float, nullable=True)
    appetite_test_passed: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    requires_express_lane: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("false")
    )
    evaluated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )


class MaternalAncVisit(Base):
    """ORM model for clinical_core.maternal_anc_visits."""

    __tablename__ = "maternal_anc_visits"
    __table_args__ = {"schema": "clinical_core"}

    anc_visit_id: Mapped[str] = mapped_column(String, primary_key=True)
    mother_pseudonym_id: Mapped[str] = mapped_column(
        String,
        ForeignKey("clinical_core.maternal_profiles.mother_pseudonym_id", ondelete="CASCADE"),
        nullable=False,
    )
    awc_id: Mapped[str] = mapped_column(String, nullable=False)
    visit_date: Mapped[date] = mapped_column(Date, nullable=False)
    gestational_week: Mapped[int | None] = mapped_column(Integer, nullable=True)
    hb_g_dl: Mapped[float | None] = mapped_column(Float, nullable=True)
    weight_kg: Mapped[float | None] = mapped_column(Float, nullable=True)
    bp_mmhg: Mapped[str | None] = mapped_column(String, nullable=True)
    ifa_compliant: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    danger_signs_json: Mapped[list[Any] | None] = mapped_column(JSONB, nullable=True)
    photo_object_id: Mapped[str | None] = mapped_column(String, nullable=True)
    recorded_by: Mapped[str] = mapped_column(String, nullable=False)
    recorded_role: Mapped[str] = mapped_column(String, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )


class AncIntervention(Base):
    """ORM model for clinical_core.anc_interventions."""

    __tablename__ = "anc_interventions"
    __table_args__ = {"schema": "clinical_core"}

    intervention_id: Mapped[str] = mapped_column(String, primary_key=True)
    mother_pseudonym_id: Mapped[str] = mapped_column(
        String,
        ForeignKey("clinical_core.maternal_profiles.mother_pseudonym_id", ondelete="CASCADE"),
        nullable=False,
    )
    awc_id: Mapped[str] = mapped_column(String, nullable=False)
    phc_id: Mapped[str] = mapped_column(String, nullable=False)
    gestational_week: Mapped[int | None] = mapped_column(Integer, nullable=True)
    hb_g_dl: Mapped[float | None] = mapped_column(Float, nullable=True)
    bp_mmhg: Mapped[str | None] = mapped_column(String, nullable=True)
    hypertension_flag: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("false")
    )
    action: Mapped[str] = mapped_column(String, nullable=False)
    clearance_status: Mapped[str] = mapped_column(String, nullable=False)
    doctor_user_id: Mapped[str | None] = mapped_column(String, nullable=True)
    note: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )
