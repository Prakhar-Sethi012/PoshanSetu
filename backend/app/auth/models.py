from datetime import datetime
from typing import Any
from uuid import UUID
from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, LargeBinary, String, text
from sqlalchemy.dialects.postgresql import JSONB, UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column
from app.shared.db import Base


class User(Base):
    __tablename__ = "users"
    __table_args__ = {"schema": "clinical_core"}

    user_id: Mapped[str] = mapped_column(String, primary_key=True)
    phone_or_login: Mapped[str] = mapped_column(String, unique=True, nullable=False)
    mpin_hash: Mapped[str] = mapped_column(String, nullable=False)
    mpin_salt: Mapped[str] = mapped_column(String, nullable=False)
    role: Mapped[str] = mapped_column(String, nullable=False)
    awc_id: Mapped[str | None] = mapped_column(String, nullable=True)
    village_lgd_code: Mapped[str | None] = mapped_column(String, nullable=True)
    sector_id: Mapped[str | None] = mapped_column(String, nullable=True)
    block_id: Mapped[str | None] = mapped_column(String, nullable=True)
    phc_id: Mapped[str | None] = mapped_column(String, nullable=True)
    district_id: Mapped[str | None] = mapped_column(String, nullable=True)
    preferred_locale: Mapped[str] = mapped_column(
        String(5), nullable=False, server_default=text("'mr'")
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("true")
    )
    full_name: Mapped[str | None] = mapped_column(String, nullable=True)
    mobile_phone: Mapped[str | None] = mapped_column(String(20), nullable=True)
    photo_object_id: Mapped[str | None] = mapped_column(String, nullable=True)
    abha_display_enc: Mapped[bytes | None] = mapped_column(LargeBinary, nullable=True)
    abha_hmac: Mapped[str | None] = mapped_column(String, nullable=True)
    address_enc: Mapped[bytes | None] = mapped_column(LargeBinary, nullable=True)
    pin_code: Mapped[str | None] = mapped_column(String(10), nullable=True)
    designation_status: Mapped[str] = mapped_column(
        String, nullable=False, server_default=text("'ACTIVE'")
    )
    relief_for_user_id: Mapped[str | None] = mapped_column(String, nullable=True)
    pin_reset_required: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("false")
    )
    deactivated_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )


class AuthSession(Base):
    __tablename__ = "auth_sessions"
    __table_args__ = {"schema": "clinical_core"}

    session_id: Mapped[str] = mapped_column(String, primary_key=True)
    user_id: Mapped[str] = mapped_column(
        String,
        ForeignKey("clinical_core.users.user_id", ondelete="CASCADE"),
        nullable=False,
    )
    refresh_token_hash: Mapped[str] = mapped_column(String, nullable=False)
    token_family_id: Mapped[str] = mapped_column(String, nullable=False)
    revoked: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("false")
    )
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class SyncProcessedEvent(Base):
    __tablename__ = "sync_processed_events"
    __table_args__ = {"schema": "clinical_core"}

    client_event_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True)
    user_id: Mapped[str] = mapped_column(String, nullable=False)
    event_type: Mapped[str] = mapped_column(String, nullable=False)
    captured_at_device_utc: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    processed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )
    status: Mapped[str] = mapped_column(String, nullable=False)
    attempt_count: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default=text("1")
    )
    last_error_code: Mapped[str | None] = mapped_column(String, nullable=True)
    retryable: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("false")
    )


class OtpChallenge(Base):
    __tablename__ = "otp_challenges"
    __table_args__ = {"schema": "clinical_core"}

    challenge_id: Mapped[str] = mapped_column(String, primary_key=True)
    purpose: Mapped[str] = mapped_column(String, nullable=False, index=True)
    ref_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    beneficiary_id: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    target_phone: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    code: Mapped[str | None] = mapped_column(String(12), nullable=True)
    otp_hash: Mapped[str] = mapped_column(String, nullable=False)
    payload_json: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, server_default=text("'{}'::jsonb")
    )
    requested_by_awc: Mapped[str | None] = mapped_column(String, nullable=True)
    attempts: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default=text("0")
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )
    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, index=True
    )
    consumed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
