from datetime import date, datetime
from typing import Any

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.shared.db import Base


class AwcDailyStatus(Base):
    """ORM model for clinical_core.awc_daily_status."""

    __tablename__ = "awc_daily_status"
    __table_args__ = (
        UniqueConstraint("awc_id", "session_date", name="uq_awc_daily_status_awc_date"),
        {"schema": "clinical_core"},
    )

    status_id: Mapped[str] = mapped_column(String, primary_key=True)
    awc_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    session_date: Mapped[date] = mapped_column(Date, nullable=False)
    is_open: Mapped[bool] = mapped_column(Boolean, nullable=False)
    photo_media_id: Mapped[str | None] = mapped_column(String, nullable=True)
    gps_lat: Mapped[float | None] = mapped_column(Float, nullable=True)
    gps_lon: Mapped[float | None] = mapped_column(Float, nullable=True)
    recorded_by: Mapped[str] = mapped_column(String, nullable=False)
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )


class AwcDailyTrack(Base):
    """ORM model for clinical_core.awc_daily_tracks."""

    __tablename__ = "awc_daily_tracks"
    __table_args__ = (
        UniqueConstraint(
            "awc_id", "pseudonym_id", "track_date", name="uq_awc_daily_tracks_awc_pid_date"
        ),
        {"schema": "clinical_core"},
    )

    track_id: Mapped[str] = mapped_column(String, primary_key=True)
    awc_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    pseudonym_id: Mapped[str] = mapped_column(
        String,
        ForeignKey("clinical_core.beneficiaries.pseudonym_id", ondelete="CASCADE"),
        nullable=False,
    )
    track_date: Mapped[date] = mapped_column(Date, nullable=False)
    verified_by: Mapped[str] = mapped_column(String, nullable=False)
    attendance: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("false")
    )
    morning_snack: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("false")
    )
    hot_cooked_meal: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("false")
    )
    updated_by: Mapped[str] = mapped_column(String, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )


class HomeVisit(Base):
    """ORM model for clinical_core.home_visits."""

    __tablename__ = "home_visits"
    __table_args__ = {"schema": "clinical_core"}

    visit_id: Mapped[str] = mapped_column(String, primary_key=True)
    case_id: Mapped[str | None] = mapped_column(
        String,
        ForeignKey("clinical_core.cases.case_id", ondelete="SET NULL"),
        nullable=True,
    )
    pseudonym_id: Mapped[str] = mapped_column(
        String,
        ForeignKey("clinical_core.beneficiaries.pseudonym_id", ondelete="CASCADE"),
        nullable=False,
    )
    awc_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    actor_user_id: Mapped[str] = mapped_column(String, nullable=False)
    visited_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    checklist_json: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, server_default=text("'{}'::jsonb")
    )
    photo_media_id: Mapped[str | None] = mapped_column(String, nullable=True)
    gps_lat: Mapped[float | None] = mapped_column(Float, nullable=True)
    gps_lon: Mapped[float | None] = mapped_column(Float, nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )


class AdolescentAssessment(Base):
    """ORM model for clinical_core.adolescent_assessments."""

    __tablename__ = "adolescent_assessments"
    __table_args__ = {"schema": "clinical_core"}

    assessment_id: Mapped[str] = mapped_column(String, primary_key=True)
    pseudonym_id: Mapped[str] = mapped_column(
        String,
        ForeignKey("clinical_core.beneficiaries.pseudonym_id", ondelete="CASCADE"),
        nullable=False,
    )
    awc_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    assessed_date: Mapped[date] = mapped_column(Date, nullable=False)
    weight_kg: Mapped[float] = mapped_column(Float, nullable=False)
    height_cm: Mapped[float] = mapped_column(Float, nullable=False)
    bmi: Mapped[float] = mapped_column(Float, nullable=False)
    hb_g_dl: Mapped[float | None] = mapped_column(Float, nullable=True)
    ifa_tablets_given: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default=text("0")
    )
    school_going_flag: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("true")
    )
    recorded_by: Mapped[str] = mapped_column(String, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )
