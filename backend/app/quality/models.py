from datetime import date, datetime
from typing import Any
from sqlalchemy import Boolean, Date, DateTime, Float, ForeignKey, String, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column
from app.cases.models import MeasurementReadOnly  # noqa: F401
from app.shared.db import Base


class QualityFlag(Base):
    """ORM model for clinical_core.quality_flags."""

    __tablename__ = "quality_flags"
    __table_args__ = {"schema": "clinical_core"}

    flag_id: Mapped[str] = mapped_column(String, primary_key=True)
    measurement_id: Mapped[str] = mapped_column(
        String,
        ForeignKey("clinical_core.measurements.measurement_id", ondelete="CASCADE"),
        nullable=False,
    )
    validation_error_codes_json: Mapped[list[str]] = mapped_column(JSONB, nullable=False)
    biv_root_cause: Mapped[str | None] = mapped_column(String, nullable=True)
    longitudinal_flags_json: Mapped[list[Any] | None] = mapped_column(JSONB, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )


class AwcQualityScore(Base):
    """ORM model for clinical_core.awc_quality_scores."""

    __tablename__ = "awc_quality_scores"
    __table_args__ = {"schema": "clinical_core"}

    score_id: Mapped[str] = mapped_column(String, primary_key=True)
    awc_id: Mapped[str] = mapped_column(String, nullable=False)
    sector_id: Mapped[str] = mapped_column(String, nullable=False)
    computed_date: Mapped[date] = mapped_column(Date, nullable=False)
    quality_score: Mapped[float] = mapped_column(Float, nullable=False)
    digit_heaping_pct: Mapped[float] = mapped_column(Float, nullable=False)
    digit_heaping_alert: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("false")
    )
    scale_drift_alert: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("false")
    )
    mean_whz_shift: Mapped[float | None] = mapped_column(Float, nullable=True)
