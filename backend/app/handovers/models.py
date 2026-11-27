from datetime import datetime
from sqlalchemy import Boolean, DateTime, ForeignKey, String, text
from sqlalchemy.orm import Mapped, mapped_column
from app.shared.db import Base


class HandoverEvent(Base):
    __tablename__ = "handover_events"
    __table_args__ = {"schema": "clinical_core"}

    handover_id: Mapped[str] = mapped_column(String, primary_key=True)
    pseudonym_id: Mapped[str] = mapped_column(
        String,
        ForeignKey("clinical_core.beneficiaries.pseudonym_id"),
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
