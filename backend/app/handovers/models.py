from datetime import datetime
from typing import Any
from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column
from app.shared.db import Base


class HandoverEvent(Base):
    __tablename__ = "handover_events"
    __table_args__ = {"schema": "clinical_core"}

    handover_id: Mapped[str] = mapped_column(String, primary_key=True)
    pseudonym_id: Mapped[str] = mapped_column(
        String,
        ForeignKey("clinical_core.beneficiaries.pseudonym_id", ondelete="CASCADE"),
        nullable=False,
    )
    awc_id: Mapped[str] = mapped_column(String, nullable=False)
    aww_user_id: Mapped[str] = mapped_column(String, nullable=False)
    batch_id: Mapped[str] = mapped_column(String, nullable=False)
    item_type: Mapped[str] = mapped_column(String, nullable=False)
    status: Mapped[str] = mapped_column(String, nullable=False)
    verification_path: Mapped[str | None] = mapped_column(String, nullable=True)
    ack_token_hash: Mapped[str | None] = mapped_column(String, nullable=True)
    signature_hash: Mapped[str | None] = mapped_column(String, nullable=True)
    audio_played_flag: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("false")
    )
    captured_at_device_utc: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    initiated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    verified_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    verified_by_user_id: Mapped[str | None] = mapped_column(String, nullable=True)
    child_qr_present: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("true")
    )
    no_qr_reason: Mapped[str | None] = mapped_column(String, nullable=True)
    aww_device_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    asha_device_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    asha_user_id: Mapped[str | None] = mapped_column(String, nullable=True)
    cosigned_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    acknowledgement_method: Mapped[str | None] = mapped_column(String, nullable=True)
    assurance_level: Mapped[str | None] = mapped_column(String, nullable=True)
    flagged_for_review: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("false")
    )
    dispatched_stock_moved: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("false")
    )


class QrBatch(Base):
    __tablename__ = "qr_batches"
    __table_args__ = {"schema": "clinical_core"}

    batch_id: Mapped[str] = mapped_column(String, primary_key=True)
    awc_id: Mapped[str] = mapped_column(String, nullable=False)
    item_type: Mapped[str] = mapped_column(String, nullable=False)
    exp_yymm: Mapped[str] = mapped_column(String(4), nullable=False)
    qr_sig8: Mapped[str] = mapped_column(String(8), nullable=False)
    issued_by: Mapped[str] = mapped_column(String, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )


class ChildQrCard(Base):
    """Versioned child unique QR card registry supporting lost-card revocation."""

    __tablename__ = "child_qr_cards"
    __table_args__ = {"schema": "clinical_core"}

    card_id: Mapped[str] = mapped_column(String, primary_key=True)
    pseudonym_id: Mapped[str] = mapped_column(
        String,
        ForeignKey("clinical_core.beneficiaries.pseudonym_id", ondelete="CASCADE"),
        nullable=False,
    )
    awc_id: Mapped[str] = mapped_column(String, nullable=False)
    card_version: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default=text("1")
    )
    qr_sig8: Mapped[str] = mapped_column(String(8), nullable=False)
    status: Mapped[str] = mapped_column(
        String, nullable=False, server_default=text("'ACTIVE'")
    )
    revoked_reason: Mapped[str | None] = mapped_column(String, nullable=True)
    issued_by: Mapped[str] = mapped_column(String, nullable=False)
    issued_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )
    revoked_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )


class HandoverAnticollusionAlert(Base):
    """Persisted handover anti-collusion anomalies & supervisor triage state."""

    __tablename__ = "handover_anticollusion_alerts"
    __table_args__ = {"schema": "clinical_core"}

    alert_id: Mapped[str] = mapped_column(String, primary_key=True)
    handover_id: Mapped[str | None] = mapped_column(
        String,
        ForeignKey("clinical_core.handover_events.handover_id", ondelete="SET NULL"),
        nullable=True,
    )
    aww_user_id: Mapped[str] = mapped_column(String, nullable=False)
    pseudonym_id: Mapped[str | None] = mapped_column(String, nullable=True)
    awc_id: Mapped[str] = mapped_column(String, nullable=False)
    indicator_code: Mapped[str] = mapped_column(String, nullable=False)
    severity: Mapped[str] = mapped_column(String, nullable=False)
    details_json: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    status: Mapped[str] = mapped_column(
        String, nullable=False, server_default=text("'OPEN'")
    )
    resolved_by: Mapped[str | None] = mapped_column(String, nullable=True)
    resolution_how: Mapped[str | None] = mapped_column(String, nullable=True)
    resolution_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    photo_object_id: Mapped[str | None] = mapped_column(String, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )
    resolved_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
