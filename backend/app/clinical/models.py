from datetime import datetime
from sqlalchemy import Boolean, DateTime, Float, ForeignKey, String, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column
from app.cases.models import MeasurementReadOnly  # noqa: F401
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
