from datetime import date, datetime
from typing import Any

from sqlalchemy import Boolean, Date, DateTime, Float, ForeignKey, Integer, String, Text, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.shared.db import Base


class AshaVisit(Base):
    """ORM model for clinical_core.asha_visits."""

    __tablename__ = "asha_visits"
    __table_args__ = {"schema": "clinical_core"}

    asha_visit_id: Mapped[str] = mapped_column(String, primary_key=True)
    pseudonym_id: Mapped[str | None] = mapped_column(String, nullable=True)
    case_id: Mapped[str | None] = mapped_column(
        String, ForeignKey("clinical_core.cases.case_id", ondelete="SET NULL"), nullable=True
    )
    awc_id: Mapped[str] = mapped_column(String, nullable=False)
    village_lgd_code: Mapped[str] = mapped_column(String, nullable=False)
    visit_type: Mapped[str] = mapped_column(String, nullable=False)
    day_offset: Mapped[int | None] = mapped_column(Integer, nullable=True)
    due_date: Mapped[date] = mapped_column(Date, nullable=False)
    status: Mapped[str] = mapped_column(
        String, nullable=False, server_default=text("'DUE'")
    )
    vitals_json: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    breastfeeding_ok: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    cord_care_ok: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    danger_signs_json: Mapped[list[str] | None] = mapped_column(JSONB, nullable=True)
    pnc_danger_signs_json: Mapped[list[str] | None] = mapped_column(JSONB, nullable=True)
    ifa_adherence: Mapped[str | None] = mapped_column(String, nullable=True)
    clinical_flags_json: Mapped[list[str] | None] = mapped_column(JSONB, nullable=True)
    urgent_phc_referred: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("false")
    )
    asha_user_id: Mapped[str | None] = mapped_column(String, nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )


class VhsndMobilization(Base):
    """ORM model for clinical_core.vhsnd_mobilizations."""

    __tablename__ = "vhsnd_mobilizations"
    __table_args__ = {"schema": "clinical_core"}

    mobilization_id: Mapped[str] = mapped_column(String, primary_key=True)
    session_month: Mapped[str] = mapped_column(String(7), nullable=False)
    awc_id: Mapped[str] = mapped_column(String, nullable=False)
    village_lgd_code: Mapped[str] = mapped_column(String, nullable=False)
    pseudonym_id: Mapped[str] = mapped_column(String, nullable=False)
    due_category: Mapped[str] = mapped_column(String, nullable=False)
    due_detail: Mapped[str | None] = mapped_column(String, nullable=True)
    mobilized: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("false")
    )
    mobilized_by: Mapped[str | None] = mapped_column(String, nullable=True)
    mobilized_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )


class FrontlineFlag(Base):
    """ORM model for clinical_core.frontline_flags."""

    __tablename__ = "frontline_flags"
    __table_args__ = {"schema": "clinical_core"}

    flag_id: Mapped[str] = mapped_column(String, primary_key=True)
    flag_type: Mapped[str] = mapped_column(String, nullable=False)
    awc_id: Mapped[str] = mapped_column(String, nullable=False)
    village_lgd_code: Mapped[str] = mapped_column(String, nullable=False)
    pseudonym_id: Mapped[str | None] = mapped_column(String, nullable=True)
    mother_name: Mapped[str | None] = mapped_column(String, nullable=True)
    husband_name: Mapped[str | None] = mapped_column(String, nullable=True)
    event_date: Mapped[date] = mapped_column(Date, nullable=False)
    birth_weight_kg: Mapped[float | None] = mapped_column(Float, nullable=True)
    muac_cm: Mapped[float | None] = mapped_column(Float, nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    urgent: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("false")
    )
    status: Mapped[str] = mapped_column(
        String, nullable=False, server_default=text("'OPEN'")
    )
    flagged_by: Mapped[str] = mapped_column(String, nullable=False)
    acknowledged_by: Mapped[str | None] = mapped_column(String, nullable=True)
    acknowledged_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )


class CommunityMuacScreening(Base):
    """ORM model for clinical_core.community_muac_screenings."""

    __tablename__ = "community_muac_screenings"
    __table_args__ = {"schema": "clinical_core"}

    screening_id: Mapped[str] = mapped_column(String, primary_key=True)
    pseudonym_id: Mapped[str] = mapped_column(
        String,
        ForeignKey("clinical_core.beneficiaries.pseudonym_id", ondelete="CASCADE"),
        nullable=False,
    )
    awc_id: Mapped[str] = mapped_column(String, nullable=False)
    village_lgd_code: Mapped[str] = mapped_column(String, nullable=False)
    muac_cm: Mapped[float] = mapped_column(Float, nullable=False)
    band: Mapped[str] = mapped_column(String, nullable=False)
    urgent_flag_id: Mapped[str | None] = mapped_column(
        String,
        ForeignKey("clinical_core.frontline_flags.flag_id", ondelete="SET NULL"),
        nullable=True,
    )
    screened_by: Mapped[str] = mapped_column(String, nullable=False)
    screened_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )
