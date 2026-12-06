from datetime import datetime
from typing import Any

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text, UniqueConstraint, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.shared.db import Base


class AwcDirectory(Base):
    __tablename__ = "awc_directory"
    __table_args__ = {"schema": "clinical_core"}

    awc_id: Mapped[str] = mapped_column(String, primary_key=True)
    awc_name: Mapped[str] = mapped_column(String, nullable=False)
    village_lgd_code: Mapped[str] = mapped_column(String, nullable=False, index=True)
    sector_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    block_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    phc_id: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    district_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("true"))
    created_by: Mapped[str | None] = mapped_column(String, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=text("now()"))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=text("now()"))


class CdpoWatchAction(Base):
    __tablename__ = "cdpo_watch_actions"
    __table_args__ = {"schema": "clinical_core"}

    action_id: Mapped[str] = mapped_column(String, primary_key=True)
    block_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    awc_id: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    case_id: Mapped[str | None] = mapped_column(ForeignKey("clinical_core.cases.case_id"), nullable=True)
    handover_id: Mapped[str | None] = mapped_column(ForeignKey("clinical_core.handover_events.handover_id"), nullable=True)
    target_user_id: Mapped[str | None] = mapped_column(String, nullable=True)
    action_type: Mapped[str] = mapped_column(String, nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    metadata_json: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, server_default=text("'{}'::jsonb"))
    actor_user_id: Mapped[str] = mapped_column(String, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=text("now()"))


class IncentiveApproval(Base):
    __tablename__ = "incentive_approvals"
    __table_args__ = (
        UniqueConstraint("cycle_month", "worker_user_id", name="uq_incentive_approvals_cycle_month_worker_user_id"),
        {"schema": "clinical_core"},
    )

    approval_id: Mapped[str] = mapped_column(String, primary_key=True)
    cycle_month: Mapped[str] = mapped_column(String(7), nullable=False, index=True)
    block_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    awc_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    worker_user_id: Mapped[str] = mapped_column(ForeignKey("clinical_core.users.user_id"), nullable=False)
    worker_role: Mapped[str] = mapped_column(String, nullable=False)
    growth_coverage_pct: Mapped[float] = mapped_column(Float, nullable=False, server_default=text("0"))
    home_visit_pct: Mapped[float] = mapped_column(Float, nullable=False, server_default=text("0"))
    eligible: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("false"))
    amount_inr: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("500"))
    status: Mapped[str] = mapped_column(String, nullable=False, server_default=text("'PENDING'"))
    approved_by: Mapped[str | None] = mapped_column(String, nullable=True)
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=text("now()"))
