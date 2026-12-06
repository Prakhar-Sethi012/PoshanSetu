from datetime import datetime
from typing import Any

from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    String,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.shared.db import Base


class BeneficiaryAuthAccount(Base):
    """ORM model for pii_vault.beneficiary_auth_accounts."""

    __tablename__ = "beneficiary_auth_accounts"
    __table_args__ = {"schema": "pii_vault"}

    account_id: Mapped[str] = mapped_column(String, primary_key=True)
    phone_hmac: Mapped[str] = mapped_column(String, nullable=False, unique=True, index=True)
    phone_enc: Mapped[str] = mapped_column(Text, nullable=False)
    phone_last4: Mapped[str] = mapped_column(String(4), nullable=False)
    mpin_hash: Mapped[str] = mapped_column(String, nullable=False)
    mpin_salt: Mapped[str] = mapped_column(String, nullable=False)
    preferred_locale: Mapped[str] = mapped_column(
        String, nullable=False, server_default=text("'en'")
    )
    sms_prefs_json: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, server_default=text("'{}'::jsonb")
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("true")
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )


class BeneficiaryKycFrs(Base):
    """ORM model for pii_vault.beneficiary_kyc_frs."""

    __tablename__ = "beneficiary_kyc_frs"
    __table_args__ = {"schema": "pii_vault"}

    kyc_id: Mapped[str] = mapped_column(String, primary_key=True)
    account_id: Mapped[str] = mapped_column(
        String,
        ForeignKey("pii_vault.beneficiary_auth_accounts.account_id", ondelete="CASCADE"),
        nullable=False,
    )
    pseudonym_id: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    id_type: Mapped[str] = mapped_column(String, nullable=False)
    id_hmac_token: Mapped[str] = mapped_column(String, nullable=False)
    id_last4: Mapped[str] = mapped_column(String(4), nullable=False)
    ekyc_verified_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    frs_media_id: Mapped[str | None] = mapped_column(String, nullable=True)
    frs_enrolled_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    biometric_consent_given: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("false")
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )


class AuthorizedNominee(Base):
    """ORM model for pii_vault.authorized_nominees."""

    __tablename__ = "authorized_nominees"
    __table_args__ = {"schema": "pii_vault"}

    nominee_id: Mapped[str] = mapped_column(String, primary_key=True)
    account_id: Mapped[str] = mapped_column(
        String,
        ForeignKey("pii_vault.beneficiary_auth_accounts.account_id", ondelete="CASCADE"),
        nullable=False,
    )
    pseudonym_id: Mapped[str | None] = mapped_column(String, nullable=True)
    nominee_name_enc: Mapped[str] = mapped_column(Text, nullable=False)
    nominee_phone_enc: Mapped[str] = mapped_column(Text, nullable=False)
    nominee_phone_last4: Mapped[str] = mapped_column(String(4), nullable=False)
    relation: Mapped[str] = mapped_column(String, nullable=False)
    verified_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("true")
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )


class HouseholdMember(Base):
    """ORM model for clinical_core.household_members."""

    __tablename__ = "household_members"
    __table_args__ = (
        UniqueConstraint("account_id", "pseudonym_id", name="uq_household_members_account_pid"),
        {"schema": "clinical_core"},
    )

    link_id: Mapped[str] = mapped_column(String, primary_key=True)
    account_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    pseudonym_id: Mapped[str] = mapped_column(
        String,
        ForeignKey("clinical_core.beneficiaries.pseudonym_id", ondelete="CASCADE"),
        nullable=False,
    )
    relation: Mapped[str] = mapped_column(String, nullable=False)
    category: Mapped[str] = mapped_column(String, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )


class FamilyRegistrationRequest(Base):
    """ORM model for clinical_core.family_registration_requests."""

    __tablename__ = "family_registration_requests"
    __table_args__ = {"schema": "clinical_core"}

    request_id: Mapped[str] = mapped_column(String, primary_key=True)
    account_id: Mapped[str | None] = mapped_column(String, nullable=True)
    awc_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    category: Mapped[str] = mapped_column(String, nullable=False)
    beneficiary_name_enc: Mapped[str] = mapped_column(Text, nullable=False)
    guardian_name_enc: Mapped[str | None] = mapped_column(Text, nullable=True)
    phone_last4: Mapped[str] = mapped_column(String(4), nullable=False)
    phone_enc: Mapped[str] = mapped_column(Text, nullable=False)
    payload_json: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, server_default=text("'{}'::jsonb")
    )
    status: Mapped[str] = mapped_column(
        String, nullable=False, server_default=text("'PENDING'")
    )
    reviewed_by: Mapped[str | None] = mapped_column(String, nullable=True)
    review_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_pseudonym_id: Mapped[str | None] = mapped_column(String, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )
    reviewed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )


class GrievanceTicket(Base):
    """ORM model for clinical_core.grievance_tickets."""

    __tablename__ = "grievance_tickets"
    __table_args__ = {"schema": "clinical_core"}

    ticket_id: Mapped[str] = mapped_column(String, primary_key=True)
    account_id: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    pseudonym_id: Mapped[str | None] = mapped_column(String, nullable=True)
    awc_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    sector_id: Mapped[str | None] = mapped_column(String, nullable=True)
    category: Mapped[str] = mapped_column(String, nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    photo_media_id: Mapped[str | None] = mapped_column(String, nullable=True)
    sms_updates: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("true")
    )
    status: Mapped[str] = mapped_column(
        String, nullable=False, server_default=text("'OPEN'")
    )
    assigned_to_user_id: Mapped[str | None] = mapped_column(String, nullable=True)
    resolution_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    timeline_json: Mapped[list[Any]] = mapped_column(
        JSONB, nullable=False, server_default=text("'[]'::jsonb")
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )
    resolved_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
