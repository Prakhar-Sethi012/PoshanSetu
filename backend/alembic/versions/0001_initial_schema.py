"""Initial dual-schema contract lock (pii_vault + clinical_core).

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-11-26 00:00:00.000000
"""

from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "0001_initial_schema"
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("CREATE SCHEMA IF NOT EXISTS pii_vault")
    op.execute("CREATE SCHEMA IF NOT EXISTS clinical_core")

    # =========================================================================
    # Schema 1: pii_vault (4 tables — Dev A owned)
    # =========================================================================
    op.create_table(
        "beneficiary_pii",
        sa.Column("pseudonym_id", sa.String(), primary_key=True),
        sa.Column("child_name_enc", sa.LargeBinary(), nullable=False),
        sa.Column("mother_name_enc", sa.LargeBinary(), nullable=False),
        sa.Column("father_name_enc", sa.LargeBinary(), nullable=True),
        sa.Column("address_enc", sa.LargeBinary(), nullable=True),
        sa.Column("dob_enc", sa.LargeBinary(), nullable=False),
        sa.Column("village_lgd_code", sa.String(), nullable=False),
        sa.Column("phonetic_surname", sa.String(), nullable=True),
        sa.Column("dob_year", sa.Integer(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        schema="pii_vault",
    )
    op.create_index(
        "ix_pii_vault_beneficiary_pii_phonetic_surname",
        "beneficiary_pii",
        ["phonetic_surname"],
        schema="pii_vault",
    )
    op.create_index(
        "ix_pii_vault_beneficiary_pii_dob_year",
        "beneficiary_pii",
        ["dob_year"],
        schema="pii_vault",
    )

    op.create_table(
        "guardian_contacts",
        sa.Column("contact_id", sa.String(), primary_key=True),
        sa.Column(
            "pseudonym_id",
            sa.String(),
            sa.ForeignKey("pii_vault.beneficiary_pii.pseudonym_id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("phone_enc", sa.LargeBinary(), nullable=False),
        sa.Column("phone_last4", sa.String(4), nullable=True),
        sa.Column(
            "preferred_locale",
            sa.String(5),
            nullable=False,
            server_default=sa.text("'mr'"),
        ),
        schema="pii_vault",
    )
    op.create_index(
        "ix_pii_vault_guardian_contacts_phone_last4",
        "guardian_contacts",
        ["phone_last4"],
        schema="pii_vault",
    )

    op.create_table(
        "abha_tokens",
        sa.Column("token_id", sa.String(), primary_key=True),
        sa.Column(
            "pseudonym_id",
            sa.String(),
            sa.ForeignKey("pii_vault.beneficiary_pii.pseudonym_id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("abha_hmac_token", sa.String(), nullable=False, unique=True),
        sa.Column("abha_display_enc", sa.LargeBinary(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        schema="pii_vault",
    )

    op.create_table(
        "consent_grants",
        sa.Column("consent_id", sa.String(), primary_key=True),
        sa.Column(
            "pseudonym_id",
            sa.String(),
            sa.ForeignKey("pii_vault.beneficiary_pii.pseudonym_id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "phc_referral_sharing",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("false"),
        ),
        sa.Column(
            "abdm_record_sync",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("false"),
        ),
        sa.Column(
            "sms_notifications",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("false"),
        ),
        sa.Column("channel", sa.String(), nullable=False),
        sa.Column("otp_hash", sa.String(), nullable=True),
        sa.Column("verified_phone_token", sa.String(), nullable=True),
        sa.Column("signature_hash", sa.String(), nullable=True),
        sa.Column("witness_name", sa.String(), nullable=True),
        sa.Column("aww_user_id", sa.String(), nullable=True),
        sa.Column("notice_version", sa.String(), nullable=False),
        sa.Column("locale", sa.String(5), nullable=False),
        sa.Column("status", sa.String(), nullable=False),
        sa.Column("granted_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("retention_expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        schema="pii_vault",
    )

    # =========================================================================
    # Schema 2: clinical_core — Dev A Owned Tables (14 tables)
    # =========================================================================
    op.create_table(
        "users",
        sa.Column("user_id", sa.String(), primary_key=True),
        sa.Column("phone_or_login", sa.String(), nullable=False, unique=True),
        sa.Column("mpin_hash", sa.String(), nullable=False),
        sa.Column("mpin_salt", sa.String(), nullable=False),
        sa.Column("role", sa.String(), nullable=False),
        sa.Column("awc_id", sa.String(), nullable=True),
        sa.Column("village_lgd_code", sa.String(), nullable=True),
        sa.Column("sector_id", sa.String(), nullable=True),
        sa.Column("block_id", sa.String(), nullable=True),
        sa.Column("phc_id", sa.String(), nullable=True),
        sa.Column("district_id", sa.String(), nullable=True),
        sa.Column(
            "preferred_locale",
            sa.String(5),
            nullable=False,
            server_default=sa.text("'mr'"),
        ),
        sa.Column(
            "is_active",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("true"),
        ),
        schema="clinical_core",
    )

    op.create_table(
        "auth_sessions",
        sa.Column("session_id", sa.String(), primary_key=True),
        sa.Column(
            "user_id",
            sa.String(),
            sa.ForeignKey("clinical_core.users.user_id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("refresh_token_hash", sa.String(), nullable=False),
        sa.Column("token_family_id", sa.String(), nullable=False),
        sa.Column(
            "revoked",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("false"),
        ),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        schema="clinical_core",
    )

    op.create_table(
        "sync_processed_events",
        sa.Column("client_event_id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("user_id", sa.String(), nullable=False),
        sa.Column("event_type", sa.String(), nullable=False),
        sa.Column("captured_at_device_utc", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "processed_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column("status", sa.String(), nullable=False),
        schema="clinical_core",
    )

    op.create_table(
        "beneficiaries",
        sa.Column("pseudonym_id", sa.String(), primary_key=True),
        sa.Column("source_child_ref", sa.String(), nullable=False),
        sa.Column("awc_id", sa.String(), nullable=False),
        sa.Column("village_lgd_code", sa.String(), nullable=False),
        sa.Column("sector_id", sa.String(), nullable=False),
        sa.Column("block_id", sa.String(), nullable=False),
        sa.Column("district_id", sa.String(), nullable=False),
        sa.Column("sex", sa.String(1), nullable=False),
        sa.Column("dob", sa.Date(), nullable=False),
        sa.Column(
            "migration_status",
            sa.String(),
            nullable=False,
            server_default=sa.text("'RESIDENT'"),
        ),
        sa.Column(
            "school_going_flag",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("false"),
        ),
        sa.Column(
            "merged_into_pseudonym_id",
            sa.String(),
            sa.ForeignKey("clinical_core.beneficiaries.pseudonym_id"),
            nullable=True,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        schema="clinical_core",
    )

    op.create_table(
        "mother_child_links",
        sa.Column("link_id", sa.String(), primary_key=True),
        sa.Column("mother_pseudonym_id", sa.String(), nullable=False),
        sa.Column(
            "child_pseudonym_id",
            sa.String(),
            sa.ForeignKey("clinical_core.beneficiaries.pseudonym_id"),
            nullable=False,
        ),
        sa.Column("link_method", sa.String(), nullable=False),
        sa.Column("match_probability", sa.Float(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        schema="clinical_core",
    )

    op.create_table(
        "splink_review_queue",
        sa.Column("review_id", sa.String(), primary_key=True),
        sa.Column("left_pseudonym_id", sa.String(), nullable=False),
        sa.Column("right_pseudonym_id", sa.String(), nullable=False),
        sa.Column("match_probability", sa.Float(), nullable=False),
        sa.Column("comparison_payload_json", postgresql.JSONB(), nullable=False),
        sa.Column(
            "status",
            sa.String(),
            nullable=False,
            server_default=sa.text("'PENDING'"),
        ),
        sa.Column("resolved_by", sa.String(), nullable=True),
        sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
        schema="clinical_core",
    )

    op.create_table(
        "cases",
        sa.Column("case_id", sa.String(), primary_key=True),
        sa.Column(
            "pseudonym_id",
            sa.String(),
            sa.ForeignKey("clinical_core.beneficiaries.pseudonym_id"),
            nullable=False,
        ),
        sa.Column("awc_id", sa.String(), nullable=False),
        sa.Column("village_lgd_code", sa.String(), nullable=False),
        sa.Column("sector_id", sa.String(), nullable=False),
        sa.Column("block_id", sa.String(), nullable=False),
        sa.Column("phc_id", sa.String(), nullable=True),
        sa.Column("status", sa.String(), nullable=False),
        sa.Column("tier1_primary_flag", sa.String(), nullable=False),
        sa.Column("care_level", sa.String(), nullable=False),
        sa.Column(
            "is_express_lane",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("false"),
        ),
        sa.Column(
            "is_overflow_queue",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("false"),
        ),
        sa.Column("owner_user_id", sa.String(), nullable=False),
        sa.Column("owner_role", sa.String(), nullable=False),
        sa.Column("sla_due_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "escalation_level",
            sa.Integer(),
            nullable=False,
            server_default=sa.text("0"),
        ),
        sa.Column("acknowledged_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("referral_qr_sig8", sa.String(8), nullable=True),
        sa.Column("arrival_verified_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("buddy_mother_ref", sa.String(), nullable=True),
        sa.Column("admission_weight_kg", sa.Float(), nullable=True),
        sa.Column("discharge_weight_kg", sa.Float(), nullable=True),
        sa.Column("target_weight_kg", sa.Float(), nullable=True),
        sa.Column("closure_outcome", sa.String(), nullable=True),
        sa.Column("closure_proof_json", postgresql.JSONB(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column("closed_at", sa.DateTime(timezone=True), nullable=True),
        schema="clinical_core",
    )

    op.create_table(
        "case_events",
        sa.Column("event_id", sa.String(), primary_key=True),
        sa.Column(
            "case_id",
            sa.String(),
            sa.ForeignKey("clinical_core.cases.case_id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("from_status", sa.String(), nullable=True),
        sa.Column("to_status", sa.String(), nullable=False),
        sa.Column("actor_id", sa.String(), nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("metadata_json", postgresql.JSONB(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        schema="clinical_core",
    )

    op.create_table(
        "post_discharge_tasks",
        sa.Column("task_id", sa.String(), primary_key=True),
        sa.Column(
            "case_id",
            sa.String(),
            sa.ForeignKey("clinical_core.cases.case_id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("pseudonym_id", sa.String(), nullable=False),
        sa.Column("awc_id", sa.String(), nullable=False),
        sa.Column("day_offset", sa.Integer(), nullable=False),
        sa.Column("due_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "status",
            sa.String(),
            nullable=False,
            server_default=sa.text("'SCHEDULED'"),
        ),
        sa.Column("completed_measurement_id", sa.String(), nullable=True),
        sa.Column("escalated_at", sa.DateTime(timezone=True), nullable=True),
        schema="clinical_core",
    )

    op.create_table(
        "handover_events",
        sa.Column("handover_id", sa.String(), primary_key=True),
        sa.Column(
            "pseudonym_id",
            sa.String(),
            sa.ForeignKey("clinical_core.beneficiaries.pseudonym_id"),
            nullable=False,
        ),
        sa.Column("awc_id", sa.String(), nullable=False),
        sa.Column("aww_user_id", sa.String(), nullable=False),
        sa.Column("batch_id", sa.String(), nullable=False),
        sa.Column("item_type", sa.String(), nullable=False),
        sa.Column("status", sa.String(), nullable=False),
        sa.Column("verification_path", sa.String(), nullable=True),
        sa.Column("ack_token_hash", sa.String(), nullable=True),
        sa.Column("signature_hash", sa.String(), nullable=True),
        sa.Column(
            "audio_played_flag",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("false"),
        ),
        sa.Column("captured_at_device_utc", sa.DateTime(timezone=True), nullable=False),
        sa.Column("initiated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("verified_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("verified_by_user_id", sa.String(), nullable=True),
        schema="clinical_core",
    )

    op.create_table(
        "qr_batches",
        sa.Column("batch_id", sa.String(), primary_key=True),
        sa.Column("awc_id", sa.String(), nullable=False),
        sa.Column("item_type", sa.String(), nullable=False),
        sa.Column("exp_yymm", sa.String(4), nullable=False),
        sa.Column("qr_sig8", sa.String(8), nullable=False),
        sa.Column("issued_by", sa.String(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        schema="clinical_core",
    )

    op.create_table(
        "shadow_alert_logs",
        sa.Column("shadow_id", sa.String(), primary_key=True),
        sa.Column(
            "case_id",
            sa.String(),
            sa.ForeignKey("clinical_core.cases.case_id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("block_id", sa.String(), nullable=False),
        sa.Column("target_mo_id", sa.String(), nullable=False),
        sa.Column("trigger_reason", sa.Text(), nullable=False),
        sa.Column("would_have_sent_at", sa.DateTime(timezone=True), nullable=False),
        schema="clinical_core",
    )

    op.create_table(
        "block_triage_state",
        sa.Column("block_id", sa.String(), primary_key=True),
        sa.Column("shadow_mode_until", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "batch_triage_active",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("false"),
        ),
        sa.Column("batch_triage_expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("toggled_by", sa.String(), nullable=True),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        schema="clinical_core",
    )

    op.create_table(
        "audit_log",
        sa.Column("seq_id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column(
            "timestamp_utc",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column("actor_id", sa.String(), nullable=False),
        sa.Column("action", sa.String(), nullable=False),
        sa.Column("target_id", sa.String(), nullable=False),
        sa.Column("payload_hash", sa.String(64), nullable=False),
        sa.Column("prev_hash", sa.String(64), nullable=False),
        sa.Column("row_hash", sa.String(64), nullable=False),
        schema="clinical_core",
    )

    op.execute(
        """
        CREATE OR REPLACE FUNCTION clinical_core.prevent_audit_log_mutation()
        RETURNS TRIGGER AS $$
        BEGIN
            RAISE EXCEPTION 'clinical_core.audit_log is strictly append-only; % is prohibited', TG_OP;
        END;
        $$ LANGUAGE plpgsql;
        """
    )
    op.execute(
        """
        CREATE TRIGGER trg_audit_log_append_only
        BEFORE UPDATE OR DELETE ON clinical_core.audit_log
        FOR EACH ROW EXECUTE FUNCTION clinical_core.prevent_audit_log_mutation();
        """
    )
    op.execute(
        """
        CREATE TRIGGER trg_audit_log_no_truncate
        BEFORE TRUNCATE ON clinical_core.audit_log
        FOR EACH STATEMENT EXECUTE FUNCTION clinical_core.prevent_audit_log_mutation();
        """
    )
    op.execute("REVOKE UPDATE, DELETE, TRUNCATE ON clinical_core.audit_log FROM PUBLIC;")
    op.execute(
        """
        DO $$
        BEGIN
            IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'poshan_app') THEN
                EXECUTE 'REVOKE UPDATE, DELETE, TRUNCATE ON clinical_core.audit_log FROM poshan_app';
            END IF;
        END
        $$;
        """
    )

    # =========================================================================
    # Schema 2: clinical_core — Dev B Owned Tables (10 tables)
    # =========================================================================
    op.create_table(
        "ingestion_batches",
        sa.Column("batch_id", sa.String(), primary_key=True),
        sa.Column("source_type", sa.String(), nullable=False),
        sa.Column("uploaded_by", sa.String(), nullable=False),
        sa.Column("total_rows", sa.Integer(), nullable=False),
        sa.Column("new_rows", sa.Integer(), nullable=False),
        sa.Column("skipped_duplicates", sa.Integer(), nullable=False),
        sa.Column("routed_quality_guardian", sa.Integer(), nullable=False),
        sa.Column("routed_splink", sa.Integer(), nullable=False),
        sa.Column("row_errors_json", postgresql.JSONB(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        schema="clinical_core",
    )

    op.create_table(
        "ingestion_fingerprints",
        sa.Column("row_sha256", sa.String(64), primary_key=True),
        sa.Column(
            "batch_id",
            sa.String(),
            sa.ForeignKey("clinical_core.ingestion_batches.batch_id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("measurement_id", sa.String(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        schema="clinical_core",
    )

    op.create_table(
        "measurements",
        sa.Column("measurement_id", sa.String(), primary_key=True),
        sa.Column(
            "pseudonym_id",
            sa.String(),
            sa.ForeignKey("clinical_core.beneficiaries.pseudonym_id"),
            nullable=False,
        ),
        sa.Column("awc_id", sa.String(), nullable=False),
        sa.Column("measurement_date", sa.Date(), nullable=False),
        sa.Column("poshan_sync_timestamp", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "ingested_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column("weight_kg", sa.Float(), nullable=False),
        sa.Column("height_cm", sa.Float(), nullable=True),
        sa.Column("posture", sa.String(), nullable=True),
        sa.Column("muac_cm", sa.Float(), nullable=True),
        sa.Column(
            "oedema_grade",
            sa.String(),
            nullable=False,
            server_default=sa.text("'NONE'"),
        ),
        sa.Column(
            "feeding_difficulty_flag",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("false"),
        ),
        sa.Column("whz", sa.Float(), nullable=True),
        sa.Column("waz", sa.Float(), nullable=True),
        sa.Column("haz", sa.Float(), nullable=True),
        sa.Column("baz", sa.Float(), nullable=True),
        sa.Column("quality_status", sa.String(), nullable=False),
        sa.Column(
            "source",
            sa.String(32),
            nullable=False,
            server_default=sa.text("'POSHAN_EXPORT'"),
        ),
        sa.Column("client_event_id", postgresql.UUID(as_uuid=True), nullable=True),
        schema="clinical_core",
    )
    op.create_index(
        "uq_clinical_core_measurements_client_event_id",
        "measurements",
        ["client_event_id"],
        unique=True,
        schema="clinical_core",
    )

    op.create_table(
        "quality_flags",
        sa.Column("flag_id", sa.String(), primary_key=True),
        sa.Column(
            "measurement_id",
            sa.String(),
            sa.ForeignKey("clinical_core.measurements.measurement_id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("validation_error_codes_json", postgresql.JSONB(), nullable=False),
        sa.Column("biv_root_cause", sa.String(), nullable=True),
        sa.Column("longitudinal_flags_json", postgresql.JSONB(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        schema="clinical_core",
    )

    op.create_table(
        "awc_quality_scores",
        sa.Column("score_id", sa.String(), primary_key=True),
        sa.Column("awc_id", sa.String(), nullable=False),
        sa.Column("sector_id", sa.String(), nullable=False),
        sa.Column("computed_date", sa.Date(), nullable=False),
        sa.Column("quality_score", sa.Float(), nullable=False),
        sa.Column("digit_heaping_pct", sa.Float(), nullable=False),
        sa.Column(
            "digit_heaping_alert",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("false"),
        ),
        sa.Column(
            "scale_drift_alert",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("false"),
        ),
        sa.Column("mean_whz_shift", sa.Float(), nullable=True),
        schema="clinical_core",
    )

    op.create_table(
        "maternal_profiles",
        sa.Column("mother_pseudonym_id", sa.String(), primary_key=True),
        sa.Column("awc_id", sa.String(), nullable=False),
        sa.Column("village_lgd_code", sa.String(), nullable=False),
        sa.Column("rch_ref_id", sa.String(), nullable=True),
        sa.Column("lmp_date", sa.Date(), nullable=True),
        sa.Column("edd_date", sa.Date(), nullable=True),
        sa.Column("gestational_week", sa.Integer(), nullable=True),
        sa.Column("hb_g_dl", sa.Float(), nullable=True),
        sa.Column("anc_weight_kg", sa.Float(), nullable=True),
        sa.Column("prior_anc_weight_kg", sa.Float(), nullable=True),
        sa.Column("ifa_compliant", sa.Boolean(), nullable=True),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        schema="clinical_core",
    )

    op.create_table(
        "birth_records",
        sa.Column("birth_id", sa.String(), primary_key=True),
        sa.Column("mother_pseudonym_id", sa.String(), nullable=True),
        sa.Column("child_pseudonym_id", sa.String(), nullable=True),
        sa.Column("awc_id", sa.String(), nullable=False),
        sa.Column("delivery_date", sa.Date(), nullable=False),
        sa.Column("birth_weight_kg", sa.Float(), nullable=False),
        sa.Column("gestational_age_weeks", sa.Integer(), nullable=True),
        sa.Column("facility_id", sa.String(), nullable=True),
        sa.Column("uwin_rch_ref_id", sa.String(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        schema="clinical_core",
    )

    op.create_table(
        "clinical_evaluations",
        sa.Column("eval_id", sa.String(), primary_key=True),
        sa.Column(
            "measurement_id",
            sa.String(),
            sa.ForeignKey("clinical_core.measurements.measurement_id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("pseudonym_id", sa.String(), nullable=False),
        sa.Column("tier1_flags_json", postgresql.JSONB(), nullable=False),
        sa.Column("care_level", sa.String(), nullable=False),
        sa.Column("danger_signs_json", postgresql.JSONB(), nullable=False),
        sa.Column("appetite_test_dose_g", sa.Float(), nullable=True),
        sa.Column("appetite_test_passed", sa.Boolean(), nullable=True),
        sa.Column(
            "requires_express_lane",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("false"),
        ),
        sa.Column(
            "evaluated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        schema="clinical_core",
    )

    op.create_table(
        "ml_risk_scores",
        sa.Column("score_id", sa.String(), primary_key=True),
        sa.Column("pseudonym_id", sa.String(), nullable=False),
        sa.Column("priority_rank_score", sa.Float(), nullable=False),
        sa.Column("referral_dropout_prob", sa.Float(), nullable=False),
        sa.Column("shap_reasons_json", postgresql.JSONB(), nullable=False),
        sa.Column("model_version", sa.String(), nullable=False),
        sa.Column("mode", sa.String(), nullable=False),
        sa.Column(
            "scored_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        schema="clinical_core",
    )

    op.create_table(
        "notification_logs",
        sa.Column("notif_id", sa.String(), primary_key=True),
        sa.Column("recipient_user_id", sa.String(), nullable=True),
        sa.Column("beneficiary_pseudonym_id", sa.String(), nullable=True),
        sa.Column("channel", sa.String(), nullable=False),
        sa.Column("template_key", sa.String(), nullable=False),
        sa.Column("locale", sa.String(5), nullable=False),
        sa.Column("urgency", sa.String(), nullable=False),
        sa.Column("rendered_body", sa.Text(), nullable=False),
        sa.Column("delivery_status", sa.String(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column("sent_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("delivered_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("clicked_at", sa.DateTime(timezone=True), nullable=True),
        schema="clinical_core",
    )


def downgrade() -> None:
    op.execute("DROP TRIGGER IF EXISTS trg_audit_log_no_truncate ON clinical_core.audit_log")
    op.execute("DROP TRIGGER IF EXISTS trg_audit_log_append_only ON clinical_core.audit_log")
    op.execute("DROP FUNCTION IF EXISTS clinical_core.prevent_audit_log_mutation()")

    # clinical_core Dev B tables
    op.drop_table("notification_logs", schema="clinical_core")
    op.drop_table("ml_risk_scores", schema="clinical_core")
    op.drop_table("clinical_evaluations", schema="clinical_core")
    op.drop_table("birth_records", schema="clinical_core")
    op.drop_table("maternal_profiles", schema="clinical_core")
    op.drop_table("awc_quality_scores", schema="clinical_core")
    op.drop_table("quality_flags", schema="clinical_core")
    op.drop_index(
        "uq_clinical_core_measurements_client_event_id",
        table_name="measurements",
        schema="clinical_core",
        if_exists=True,
    )
    op.drop_table("measurements", schema="clinical_core")
    op.drop_table("ingestion_fingerprints", schema="clinical_core")
    op.drop_table("ingestion_batches", schema="clinical_core")

    # clinical_core Dev A tables
    op.drop_table("audit_log", schema="clinical_core")
    op.drop_table("block_triage_state", schema="clinical_core")
    op.drop_table("shadow_alert_logs", schema="clinical_core")
    op.drop_table("qr_batches", schema="clinical_core")
    op.drop_table("handover_events", schema="clinical_core")
    op.drop_table("post_discharge_tasks", schema="clinical_core")
    op.drop_table("case_events", schema="clinical_core")
    op.drop_table("cases", schema="clinical_core")
    op.drop_table("splink_review_queue", schema="clinical_core")
    op.drop_table("mother_child_links", schema="clinical_core")
    op.drop_table("beneficiaries", schema="clinical_core")
    op.drop_table("sync_processed_events", schema="clinical_core")
    op.drop_table("auth_sessions", schema="clinical_core")
    op.drop_table("users", schema="clinical_core")

    # pii_vault tables
    op.drop_table("consent_grants", schema="pii_vault")
    op.drop_table("abha_tokens", schema="pii_vault")
    op.drop_index(
        "ix_pii_vault_guardian_contacts_phone_last4",
        table_name="guardian_contacts",
        schema="pii_vault",
    )
    op.drop_table("guardian_contacts", schema="pii_vault")
    op.drop_index(
        "ix_pii_vault_beneficiary_pii_dob_year",
        table_name="beneficiary_pii",
        schema="pii_vault",
    )
    op.drop_index(
        "ix_pii_vault_beneficiary_pii_phonetic_surname",
        table_name="beneficiary_pii",
        schema="pii_vault",
    )
    op.drop_table("beneficiary_pii", schema="pii_vault")

    op.execute("DROP SCHEMA IF EXISTS clinical_core CASCADE")
    op.execute("DROP SCHEMA IF EXISTS pii_vault CASCADE")
