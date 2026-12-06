from datetime import date, datetime
from typing import Any

from sqlalchemy import Boolean, Date, DateTime, Float, Integer, String, Text, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.shared.db import Base


class SupervisionVisit(Base):
    """ORM model for clinical_core.supervision_visits."""

    __tablename__ = "supervision_visits"
    __table_args__ = {"schema": "clinical_core"}

    visit_id: Mapped[str] = mapped_column(String, primary_key=True)
    awc_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    sector_id: Mapped[str | None] = mapped_column(String, nullable=True)
    block_id: Mapped[str | None] = mapped_column(String, nullable=True)
    inspector_user_id: Mapped[str] = mapped_column(String, nullable=False)
    inspector_role: Mapped[str] = mapped_column(String, nullable=False)
    visited_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    checklist_json: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, server_default=text("'{}'::jsonb")
    )
    score_pct: Mapped[int] = mapped_column(Integer, nullable=False)
    audit_remeasures_json: Mapped[list[Any] | dict[str, Any] | None] = mapped_column(
        JSONB, nullable=True
    )
    photo_media_id: Mapped[str | None] = mapped_column(String, nullable=True)
    gps_lat: Mapped[float | None] = mapped_column(Float, nullable=True)
    gps_lon: Mapped[float | None] = mapped_column(Float, nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )


class WorkerTask(Base):
    """ORM model for clinical_core.worker_tasks."""

    __tablename__ = "worker_tasks"
    __table_args__ = {"schema": "clinical_core"}

    task_id: Mapped[str] = mapped_column(String, primary_key=True)
    awc_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    from_user_id: Mapped[str] = mapped_column(String, nullable=False)
    from_role: Mapped[str] = mapped_column(String, nullable=False)
    to_user_id: Mapped[str | None] = mapped_column(String, nullable=True)
    to_role: Mapped[str] = mapped_column(String, nullable=False)
    case_id: Mapped[str | None] = mapped_column(String, nullable=True)
    note_text: Mapped[str] = mapped_column(Text, nullable=False)
    due_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    done: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("false")
    )
    done_by: Mapped[str | None] = mapped_column(String, nullable=True)
    done_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )
