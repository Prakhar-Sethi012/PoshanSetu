from datetime import datetime
from uuid import UUID
from sqlalchemy import Boolean, DateTime, ForeignKey, String, text
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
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
