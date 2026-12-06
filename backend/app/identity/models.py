from datetime import date, datetime
from sqlalchemy import Boolean, Date, DateTime, Float, ForeignKey, Integer, LargeBinary, String, Text, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column
from app.cases.models import CaseRecord  # noqa: F401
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
    beneficiary_type: Mapped[str] = mapped_column(
        String, nullable=False, server_default=text("'CHILD'")
    )
    status: Mapped[str] = mapped_column(
        String, nullable=False, server_default=text("'ACTIVE'")
    )
    lactating_since: Mapped[date | None] = mapped_column(Date, nullable=True)
    baby_pseudonym_id: Mapped[str | None] = mapped_column(String, nullable=True)
    aged_out_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    deleted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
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
    aadhaar_hmac_token: Mapped[str | None] = mapped_column(String, nullable=True)
    aadhaar_last4: Mapped[str | None] = mapped_column(String(4), nullable=True)
    ekyc_verified_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    frs_enrolled_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    frs_embedding_hash: Mapped[str | None] = mapped_column(String, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )
    updated_at: Mapped[datetime] = mapped_column(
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
    dpdp_erasure_requested_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    dpdp_erased_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    sms_prefs_json: Mapped[dict | None] = mapped_column(JSONB, nullable=True)


class MotherChildLink(Base):
    __tablename__ = "mother_child_links"
    __table_args__ = {"schema": "clinical_core"}

    link_id: Mapped[str] = mapped_column(String, primary_key=True)
    mother_pseudonym_id: Mapped[str] = mapped_column(String, nullable=False)
    child_pseudonym_id: Mapped[str] = mapped_column(
        String,
        ForeignKey("clinical_core.beneficiaries.pseudonym_id"),
        nullable=False,
    )
    link_method: Mapped[str] = mapped_column(String, nullable=False)
    match_probability: Mapped[float | None] = mapped_column(Float, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )


class SplinkReviewQueue(Base):
    __tablename__ = "splink_review_queue"
    __table_args__ = {"schema": "clinical_core"}

    review_id: Mapped[str] = mapped_column(String, primary_key=True)
    left_pseudonym_id: Mapped[str] = mapped_column(String, nullable=False)
    right_pseudonym_id: Mapped[str] = mapped_column(String, nullable=False)
    match_probability: Mapped[float] = mapped_column(Float, nullable=False)
    comparison_payload_json: Mapped[dict] = mapped_column(JSONB, nullable=False)
    status: Mapped[str] = mapped_column(
        String, nullable=False, server_default=text("'PENDING'")
    )
    resolved_by: Mapped[str | None] = mapped_column(String, nullable=True)
    resolved_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )


class MaternalProfile(Base):
    __tablename__ = "maternal_profiles"
    __table_args__ = {"schema": "clinical_core"}

    mother_pseudonym_id: Mapped[str] = mapped_column(String, primary_key=True)
    awc_id: Mapped[str] = mapped_column(String, nullable=False)
    village_lgd_code: Mapped[str] = mapped_column(String, nullable=False)
    rch_ref_id: Mapped[str | None] = mapped_column(String, nullable=True)
    lmp_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    edd_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    gestational_week: Mapped[int | None] = mapped_column(Integer, nullable=True)
    hb_g_dl: Mapped[float | None] = mapped_column(Float, nullable=True)
    anc_weight_kg: Mapped[float | None] = mapped_column(Float, nullable=True)
    prior_anc_weight_kg: Mapped[float | None] = mapped_column(Float, nullable=True)
    ifa_compliant: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    status: Mapped[str] = mapped_column(
        String, nullable=False, server_default=text("'PREGNANT'")
    )
    delivery_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    miscarriage_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    outcome_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    last_bp_mmhg: Mapped[str | None] = mapped_column(String, nullable=True)
    hypertension_flag: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("false")
    )
    photo_object_id: Mapped[str | None] = mapped_column(String, nullable=True)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )


class BirthRecord(Base):
    __tablename__ = "birth_records"
    __table_args__ = {"schema": "clinical_core"}

    birth_id: Mapped[str] = mapped_column(String, primary_key=True)
    mother_pseudonym_id: Mapped[str | None] = mapped_column(String, nullable=True)
    child_pseudonym_id: Mapped[str | None] = mapped_column(String, nullable=True)
    awc_id: Mapped[str] = mapped_column(String, nullable=False)
    delivery_date: Mapped[date] = mapped_column(Date, nullable=False)
    birth_weight_kg: Mapped[float] = mapped_column(Float, nullable=False)
    gestational_age_weeks: Mapped[int | None] = mapped_column(Integer, nullable=True)
    facility_id: Mapped[str | None] = mapped_column(String, nullable=True)
    uwin_rch_ref_id: Mapped[str | None] = mapped_column(String, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )


class DpdpErasureRequest(Base):
    __tablename__ = "dpdp_erasure_requests"
    __table_args__ = {"schema": "clinical_core"}

    erasure_id: Mapped[str] = mapped_column(String, primary_key=True)
    pseudonym_id: Mapped[str] = mapped_column(
        String,
        ForeignKey("clinical_core.beneficiaries.pseudonym_id", ondelete="CASCADE"),
        nullable=False,
    )
    requested_by: Mapped[str] = mapped_column(String, nullable=False)
    requested_role: Mapped[str] = mapped_column(String, nullable=False)
    reason: Mapped[str | None] = mapped_column(String, nullable=True)
    status: Mapped[str] = mapped_column(
        String, nullable=False, server_default=text("'REQUESTED'")
    )
    requested_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )
    executed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
