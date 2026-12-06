from datetime import datetime
from typing import Any
from sqlalchemy import DateTime, ForeignKey, Integer, String, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column
from app.cases.models import MeasurementReadOnly
from app.shared.db import Base

Measurement = MeasurementReadOnly


class IngestionBatch(Base):
    """ORM model for clinical_core.ingestion_batches."""

    __tablename__ = "ingestion_batches"
    __table_args__ = {"schema": "clinical_core"}

    batch_id: Mapped[str] = mapped_column(String, primary_key=True)
    source_type: Mapped[str] = mapped_column(String, nullable=False)
    uploaded_by: Mapped[str] = mapped_column(String, nullable=False)
    total_rows: Mapped[int] = mapped_column(Integer, nullable=False)
    new_rows: Mapped[int] = mapped_column(Integer, nullable=False)
    skipped_duplicates: Mapped[int] = mapped_column(Integer, nullable=False)
    routed_quality_guardian: Mapped[int] = mapped_column(Integer, nullable=False)
    routed_splink: Mapped[int] = mapped_column(Integer, nullable=False)
    row_errors_json: Mapped[list[dict[str, Any]] | None] = mapped_column(JSONB, nullable=True)
    sector_id: Mapped[str | None] = mapped_column(String, nullable=True)
    block_id: Mapped[str | None] = mapped_column(String, nullable=True)
    awc_id: Mapped[str | None] = mapped_column(String, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )


class IngestionFingerprint(Base):
    """ORM model for clinical_core.ingestion_fingerprints."""

    __tablename__ = "ingestion_fingerprints"
    __table_args__ = {"schema": "clinical_core"}

    row_sha256: Mapped[str] = mapped_column(String(64), primary_key=True)
    batch_id: Mapped[str] = mapped_column(
        String,
        ForeignKey("clinical_core.ingestion_batches.batch_id", ondelete="CASCADE"),
        nullable=False,
    )
    measurement_id: Mapped[str | None] = mapped_column(String, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )


__all__ = ["IngestionBatch", "IngestionFingerprint", "Measurement", "MeasurementReadOnly"]
