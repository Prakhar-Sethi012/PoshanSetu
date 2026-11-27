from datetime import date, datetime
from sqlalchemy import Boolean, Date, DateTime, Float, ForeignKey, Integer, LargeBinary, String, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column
from app.shared.db import Base


class Beneficiary(Base):
    __tablename__ = "beneficiaries"
    __table_args__ = {"schema": "clinical_core"}

    pseudonym_id: Mapped[str] = mapped_column(String, primary_key=True)
    source_child_ref: Mapped[str] = mapped_column(String, nullable=False)
    awc_id: Mapped[str] = mapped_column(String, nullable=False)
    village_lgd_code: Mapped[str] = mapped_column(String, nullable=False)
    sector_id: Mapped[str] = mapped_column(String, nullable=False)
    block_id: Mapped[str] = mapped_column(String, nullable=False)
    district_id: Mapped[str] = mapped_column(String, nullable=False)
    sex: Mapped[str] = mapped_column(String(1), nullable=False)
    dob: Mapped[date] = mapped_column(Date, nullable=False)
    migration_status: Mapped[str] = mapped_column(
        String, nullable=False, server_default=text("'RESIDENT'")
    )
    school_going_flag: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("false")
    )
    merged_into_pseudonym_id: Mapped[str | None] = mapped_column(
        String, ForeignKey("clinical_core.beneficiaries.pseudonym_id"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )


class CaseRecord(Base):
    __tablename__ = "cases"
    __table_args__ = {"schema": "clinical_core"}

    case_id: Mapped[str] = mapped_column(String, primary_key=True)
    pseudonym_id: Mapped[str] = mapped_column(
        String, ForeignKey("clinical_core.beneficiaries.pseudonym_id"), nullable=False
    )
    awc_id: Mapped[str] = mapped_column(String, nullable=False)
    village_lgd_code: Mapped[str] = mapped_column(String, nullable=False)
    sector_id: Mapped[str] = mapped_column(String, nullable=False)
    block_id: Mapped[str] = mapped_column(String, nullable=False)
    phc_id: Mapped[str | None] = mapped_column(String, nullable=True)
    status: Mapped[str] = mapped_column(String, nullable=False)
    tier1_primary_flag: Mapped[str] = mapped_column(String, nullable=False)
    care_level: Mapped[str] = mapped_column(String, nullable=False)
    is_express_lane: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("false")
    )
    is_overflow_queue: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("false")
    )
    owner_user_id: Mapped[str] = mapped_column(String, nullable=False)
    owner_role: Mapped[str] = mapped_column(String, nullable=False)
    sla_due_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    escalation_level: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default=text("0")
    )
    acknowledged_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    referral_qr_sig8: Mapped[str | None] = mapped_column(String(8), nullable=True)
    arrival_verified_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    buddy_mother_ref: Mapped[str | None] = mapped_column(String, nullable=True)
    admission_weight_kg: Mapped[float | None] = mapped_column(Float, nullable=True)
    discharge_weight_kg: Mapped[float | None] = mapped_column(Float, nullable=True)
    target_weight_kg: Mapped[float | None] = mapped_column(Float, nullable=True)
    closure_outcome: Mapped[str | None] = mapped_column(String, nullable=True)
    closure_proof_json: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )
    closed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )


class BeneficiaryPii(Base):
    __tablename__ = "beneficiary_pii"
    __table_args__ = {"schema": "pii_vault"}

    pseudonym_id: Mapped[str] = mapped_column(String, primary_key=True)
    child_name_enc: Mapped[bytes] = mapped_column(LargeBinary, nullable=False)
    mother_name_enc: Mapped[bytes] = mapped_column(LargeBinary, nullable=False)
    father_name_enc: Mapped[bytes | None] = mapped_column(LargeBinary, nullable=True)
    address_enc: Mapped[bytes | None] = mapped_column(LargeBinary, nullable=True)
    dob_enc: Mapped[bytes] = mapped_column(LargeBinary, nullable=False)
    village_lgd_code: Mapped[str] = mapped_column(String, nullable=False)
    phonetic_surname: Mapped[str | None] = mapped_column(String, nullable=True)
    dob_year: Mapped[int | None] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )


class GuardianContact(Base):
    __tablename__ = "guardian_contacts"
    __table_args__ = {"schema": "pii_vault"}

    contact_id: Mapped[str] = mapped_column(String, primary_key=True)
    pseudonym_id: Mapped[str] = mapped_column(
        String,
        ForeignKey("pii_vault.beneficiary_pii.pseudonym_id", ondelete="CASCADE"),
        nullable=False,
    )
    phone_enc: Mapped[bytes] = mapped_column(LargeBinary, nullable=False)
    phone_last4: Mapped[str | None] = mapped_column(String(4), nullable=True)
    preferred_locale: Mapped[str] = mapped_column(
        String(5), nullable=False, server_default=text("'mr'")
    )


class AbhaToken(Base):
    __tablename__ = "abha_tokens"
    __table_args__ = {"schema": "pii_vault"}

    token_id: Mapped[str] = mapped_column(String, primary_key=True)
    pseudonym_id: Mapped[str] = mapped_column(
        String,
        ForeignKey("pii_vault.beneficiary_pii.pseudonym_id", ondelete="CASCADE"),
        nullable=False,
    )
    abha_hmac_token: Mapped[str] = mapped_column(String, unique=True, nullable=False)
    abha_display_enc: Mapped[bytes | None] = mapped_column(LargeBinary, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )


class ConsentGrant(Base):
    __tablename__ = "consent_grants"
    __table_args__ = {"schema": "pii_vault"}

    consent_id: Mapped[str] = mapped_column(String, primary_key=True)
    pseudonym_id: Mapped[str] = mapped_column(
        String,
        ForeignKey("pii_vault.beneficiary_pii.pseudonym_id", ondelete="CASCADE"),
        nullable=False,
    )
    phc_referral_sharing: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("false")
    )
    abdm_record_sync: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("false")
    )
    sms_notifications: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("false")
    )
    channel: Mapped[str] = mapped_column(String, nullable=False)
    otp_hash: Mapped[str | None] = mapped_column(String, nullable=True)
    verified_phone_token: Mapped[str | None] = mapped_column(String, nullable=True)
    signature_hash: Mapped[str | None] = mapped_column(String, nullable=True)
    witness_name: Mapped[str | None] = mapped_column(String, nullable=True)
    aww_user_id: Mapped[str | None] = mapped_column(String, nullable=True)
    notice_version: Mapped[str] = mapped_column(String, nullable=False)
    locale: Mapped[str] = mapped_column(String(5), nullable=False)
    status: Mapped[str] = mapped_column(String, nullable=False)
    granted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    retention_expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    revoked_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
