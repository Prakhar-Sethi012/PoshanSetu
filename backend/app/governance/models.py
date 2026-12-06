from datetime import datetime
from typing import Any
from sqlalchemy import BigInteger, Boolean, DateTime, String, Text, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column
from app.shared.db import Base


class AuditLog(Base):
    """Append-only SHA-256 hash-chained audit trail (clinical_core.audit_log)."""

    __tablename__ = "audit_log"
    __table_args__ = {"schema": "clinical_core"}

    seq_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    timestamp_utc: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )
    actor_id: Mapped[str] = mapped_column(String, nullable=False)
    action: Mapped[str] = mapped_column(String, nullable=False)
    target_id: Mapped[str] = mapped_column(String, nullable=False)
    payload_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    prev_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    row_hash: Mapped[str] = mapped_column(String(64), nullable=False)


class SystemRuntimeConfig(Base):
    """Durable cluster-wide runtime configuration flags (clinical_core.system_runtime_config)."""

    __tablename__ = "system_runtime_config"
    __table_args__ = {"schema": "clinical_core"}

    config_key: Mapped[str] = mapped_column(String, primary_key=True)
    value_json: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    updated_by: Mapped[str | None] = mapped_column(String, nullable=True)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )


class SecurityIncident(Base):
    """Security incident response record (clinical_core.security_incidents)."""

    __tablename__ = "security_incidents"
    __table_args__ = {"schema": "clinical_core"}

    incident_id: Mapped[str] = mapped_column(String, primary_key=True)
    district_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    incident_type: Mapped[str] = mapped_column(String, nullable=False)
    audit_seq_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    expected_hash: Mapped[str | None] = mapped_column(String, nullable=True)
    actual_hash: Mapped[str | None] = mapped_column(String, nullable=True)
    severity: Mapped[str] = mapped_column(String, nullable=False, server_default=text("'CRITICAL'"))
    status: Mapped[str] = mapped_column(String, nullable=False, server_default=text("'OPEN'"))
    exports_frozen: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("false"))
    reported_by: Mapped[str] = mapped_column(String, nullable=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    resolution_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    resolved_by: Mapped[str | None] = mapped_column(String, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=text("now()"))
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
