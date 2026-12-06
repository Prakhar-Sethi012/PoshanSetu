"""Phase 1 core schema parity, anti-collusion, QR versioning, and DPO RLS policies.

Revision ID: 0005_phase1_core_parity
Revises: 0004_dev_a_handover_splink
Create Date: 2026-12-06 07:30:00.000000
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "0005_phase1_core_parity"
down_revision: Union[str, Sequence[str], None] = "0004_dev_a_handover_splink"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

_PHASE1_RLS_TABLES: tuple[str, ...] = (
    "measurements",
    "awc_quality_scores",
    "clinical_evaluations",
    "quality_flags",
    "ml_risk_scores",
    "ingestion_batches",
    "child_qr_cards",
    "handover_anticollusion_alerts",
)


def upgrade() -> None:
    # -------------------------------------------------------------------------
    # 1. Column additions to existing tables
    # -------------------------------------------------------------------------
    op.add_column("users", sa.Column("full_name", sa.String(), nullable=True), schema="clinical_core")
    op.add_column("users", sa.Column("mobile_phone", sa.String(20), nullable=True), schema="clinical_core")
    op.add_column("users", sa.Column("photo_object_id", sa.String(), nullable=True), schema="clinical_core")
    op.add_column("users", sa.Column("abha_display_enc", sa.LargeBinary(), nullable=True), schema="clinical_core")
    op.add_column("users", sa.Column("abha_hmac", sa.String(), nullable=True), schema="clinical_core")
    op.add_column("users", sa.Column("address_enc", sa.LargeBinary(), nullable=True), schema="clinical_core")
    op.add_column("users", sa.Column("pin_code", sa.String(10), nullable=True), schema="clinical_core")
    op.add_column(
        "users",
        sa.Column("designation_status", sa.String(), nullable=False, server_default=sa.text("'ACTIVE'")),
        schema="clinical_core",
    )
    op.add_column("users", sa.Column("relief_for_user_id", sa.String(), nullable=True), schema="clinical_core")
    op.add_column(
        "users",
        sa.Column("pin_reset_required", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        schema="clinical_core",
    )
    op.add_column(
        "users",
        sa.Column("deactivated_at", sa.DateTime(timezone=True), nullable=True),
        schema="clinical_core",
    )
    op.add_column(
        "users",
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        schema="clinical_core",
    )

    op.add_column(
        "beneficiaries",
        sa.Column("beneficiary_type", sa.String(), nullable=False, server_default=sa.text("'CHILD'")),
        schema="clinical_core",
    )
    op.add_column(
        "beneficiaries",
        sa.Column("status", sa.String(), nullable=False, server_default=sa.text("'ACTIVE'")),
        schema="clinical_core",
    )
    op.add_column("beneficiaries", sa.Column("lactating_since", sa.Date(), nullable=True), schema="clinical_core")
    op.add_column("beneficiaries", sa.Column("baby_pseudonym_id", sa.String(), nullable=True), schema="clinical_core")
    op.add_column(
        "beneficiaries",
        sa.Column("aged_out_at", sa.DateTime(timezone=True), nullable=True),
        schema="clinical_core",
    )
    op.add_column(
        "beneficiaries",
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        schema="clinical_core",
    )
    op.add_column(
        "beneficiaries",
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        schema="clinical_core",
    )

    op.add_column("beneficiary_pii", sa.Column("aadhaar_hmac_token", sa.String(), nullable=True), schema="pii_vault")
    op.add_column("beneficiary_pii", sa.Column("aadhaar_last4", sa.String(4), nullable=True), schema="pii_vault")
    op.add_column(
        "beneficiary_pii",
        sa.Column("ekyc_verified_at", sa.DateTime(timezone=True), nullable=True),
        schema="pii_vault",
    )
    op.add_column(
        "beneficiary_pii",
        sa.Column("frs_enrolled_at", sa.DateTime(timezone=True), nullable=True),
        schema="pii_vault",
    )
    op.add_column("beneficiary_pii", sa.Column("frs_embedding_hash", sa.String(), nullable=True), schema="pii_vault")
    op.add_column(
        "beneficiary_pii",
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        schema="pii_vault",
    )
    op.create_index(
        "ix_pii_vault_beneficiary_pii_aadhaar_hmac",
        "beneficiary_pii",
        ["aadhaar_hmac_token"],
        unique=False,
        schema="pii_vault",
    )

    op.add_column(
        "consent_grants",
        sa.Column("dpdp_erasure_requested_at", sa.DateTime(timezone=True), nullable=True),
        schema="pii_vault",
    )
    op.add_column(
        "consent_grants",
        sa.Column("dpdp_erased_at", sa.DateTime(timezone=True), nullable=True),
        schema="pii_vault",
    )
    op.add_column(
        "consent_grants",
        sa.Column("sms_prefs_json", postgresql.JSONB(), nullable=True),
        schema="pii_vault",
    )

    op.add_column(
        "handover_events",
        sa.Column("child_qr_present", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        schema="clinical_core",
    )
    op.add_column("handover_events", sa.Column("no_qr_reason", sa.String(), nullable=True), schema="clinical_core")
    op.add_column("handover_events", sa.Column("aww_device_id", sa.String(128), nullable=True), schema="clinical_core")
    op.add_column("handover_events", sa.Column("asha_device_id", sa.String(128), nullable=True), schema="clinical_core")
    op.add_column("handover_events", sa.Column("asha_user_id", sa.String(), nullable=True), schema="clinical_core")
    op.add_column(
        "handover_events",
        sa.Column("cosigned_at", sa.DateTime(timezone=True), nullable=True),
        schema="clinical_core",
    )
    op.add_column("handover_events", sa.Column("acknowledgement_method", sa.String(), nullable=True), schema="clinical_core")
    op.add_column("handover_events", sa.Column("assurance_level", sa.String(), nullable=True), schema="clinical_core")
    op.add_column(
        "handover_events",
        sa.Column("flagged_for_review", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        schema="clinical_core",
    )
    op.add_column(
        "handover_events",
        sa.Column("dispatched_stock_moved", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        schema="clinical_core",
    )
    # Backfill legacy NO_QR markers encoded in signature_hash
    op.execute(
        """
        UPDATE clinical_core.handover_events
        SET child_qr_present = false,
            no_qr_reason = NULLIF(substr(signature_hash, 7), '')
        WHERE signature_hash LIKE 'NO_QR:%'
        """
    )

    op.add_column(
        "sync_processed_events",
        sa.Column("attempt_count", sa.Integer(), nullable=False, server_default=sa.text("1")),
        schema="clinical_core",
    )
    op.add_column(
        "sync_processed_events",
        sa.Column("last_error_code", sa.String(), nullable=True),
        schema="clinical_core",
    )
    op.add_column(
        "sync_processed_events",
        sa.Column("retryable", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        schema="clinical_core",
    )

    op.add_column("ingestion_batches", sa.Column("sector_id", sa.String(), nullable=True), schema="clinical_core")
    op.add_column("ingestion_batches", sa.Column("block_id", sa.String(), nullable=True), schema="clinical_core")
    op.add_column("ingestion_batches", sa.Column("awc_id", sa.String(), nullable=True), schema="clinical_core")
    op.create_index(
        "ix_clinical_core_ingestion_batches_scope",
        "ingestion_batches",
        ["block_id", "sector_id", "awc_id"],
        unique=False,
        schema="clinical_core",
    )

    op.add_column("measurements", sa.Column("temperature_c", sa.Float(), nullable=True), schema="clinical_core")
    op.add_column("measurements", sa.Column("recorded_by_user_id", sa.String(), nullable=True), schema="clinical_core")
    op.add_column("measurements", sa.Column("recorded_by_role", sa.String(), nullable=True), schema="clinical_core")
    op.add_column("measurements", sa.Column("photo_object_id", sa.String(), nullable=True), schema="clinical_core")

    # -------------------------------------------------------------------------
    # 2. New Phase 1 tables
    # -------------------------------------------------------------------------
    op.create_table(
        "child_qr_cards",
        sa.Column("card_id", sa.String(), primary_key=True),
        sa.Column(
            "pseudonym_id",
            sa.String(),
            sa.ForeignKey("clinical_core.beneficiaries.pseudonym_id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("awc_id", sa.String(), nullable=False),
        sa.Column("card_version", sa.Integer(), nullable=False, server_default=sa.text("1")),
        sa.Column("qr_sig8", sa.String(8), nullable=False),
        sa.Column("status", sa.String(), nullable=False, server_default=sa.text("'ACTIVE'")),
        sa.Column("revoked_reason", sa.String(), nullable=True),
        sa.Column("issued_by", sa.String(), nullable=False),
        sa.Column("issued_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        schema="clinical_core",
    )
    op.create_index(
        "ix_child_qr_cards_pseudonym_status",
        "child_qr_cards",
        ["pseudonym_id", "status", "card_version"],
        unique=False,
        schema="clinical_core",
    )

    op.create_table(
        "handover_anticollusion_alerts",
        sa.Column("alert_id", sa.String(), primary_key=True),
        sa.Column(
            "handover_id",
            sa.String(),
            sa.ForeignKey("clinical_core.handover_events.handover_id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("aww_user_id", sa.String(), nullable=False),
        sa.Column("pseudonym_id", sa.String(), nullable=True),
        sa.Column("awc_id", sa.String(), nullable=False),
        sa.Column("indicator_code", sa.String(), nullable=False),
        sa.Column("severity", sa.String(), nullable=False),
        sa.Column("details_json", postgresql.JSONB(), nullable=True),
        sa.Column("status", sa.String(), nullable=False, server_default=sa.text("'OPEN'")),
        sa.Column("resolved_by", sa.String(), nullable=True),
        sa.Column("resolution_how", sa.String(), nullable=True),
        sa.Column("resolution_note", sa.Text(), nullable=True),
        sa.Column("photo_object_id", sa.String(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
        schema="clinical_core",
    )
    op.create_index(
        "ix_handover_anticollusion_alerts_awc_status",
        "handover_anticollusion_alerts",
        ["awc_id", "status", "created_at"],
        unique=False,
        schema="clinical_core",
    )

    op.create_table(
        "system_runtime_config",
        sa.Column("config_key", sa.String(), primary_key=True),
        sa.Column("value_json", postgresql.JSONB(), nullable=False),
        sa.Column("updated_by", sa.String(), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        schema="clinical_core",
    )

    op.create_table(
        "dpdp_erasure_requests",
        sa.Column("erasure_id", sa.String(), primary_key=True),
        sa.Column(
            "pseudonym_id",
            sa.String(),
            sa.ForeignKey("clinical_core.beneficiaries.pseudonym_id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("requested_by", sa.String(), nullable=False),
        sa.Column("requested_role", sa.String(), nullable=False),
        sa.Column("reason", sa.String(), nullable=True),
        sa.Column("status", sa.String(), nullable=False, server_default=sa.text("'REQUESTED'")),
        sa.Column("requested_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column("executed_at", sa.DateTime(timezone=True), nullable=True),
        schema="clinical_core",
    )
    op.create_index(
        "ix_dpdp_erasure_requests_pseudonym",
        "dpdp_erasure_requests",
        ["pseudonym_id", "status"],
        unique=False,
        schema="clinical_core",
    )

    # -------------------------------------------------------------------------
    # 3. RLS Policies: ingestion_batches & new Phase 1 tables
    #    (DPO stays denied on individual beneficiaries/cases/pii_vault via FORCE RLS)
    # -------------------------------------------------------------------------

    for tbl in _PHASE1_RLS_TABLES:
        op.execute(f"ALTER TABLE clinical_core.{tbl} ENABLE ROW LEVEL SECURITY;")
        op.execute(f"ALTER TABLE clinical_core.{tbl} FORCE ROW LEVEL SECURITY;")

    # Shared beneficiary-linked read/write policy template (DPO excluded from writes)
    for tbl, col in (
        ("measurements", "pseudonym_id"),
        ("clinical_evaluations", "pseudonym_id"),
        ("ml_risk_scores", "pseudonym_id"),
        ("child_qr_cards", "pseudonym_id"),
    ):
        op.execute(
            f"""
            CREATE POLICY rls_{tbl}_access ON clinical_core.{tbl}
            FOR ALL
            USING (
                COALESCE(current_setting('app.role', true), '') IN ('', 'SYSTEM')
                OR (
                    current_setting('app.role', true) IN ('AWW', 'ASHA', 'SUPERVISOR', 'CDPO', 'PHC_MO', 'DPO')
                    AND EXISTS (
                        SELECT 1 FROM clinical_core.beneficiaries b
                        WHERE b.pseudonym_id = clinical_core.{tbl}.{col}
                    )
                )
            )
            WITH CHECK (
                COALESCE(current_setting('app.role', true), '') IN ('', 'SYSTEM')
                OR (
                    current_setting('app.role', true) IN ('AWW', 'ASHA', 'SUPERVISOR', 'CDPO', 'PHC_MO')
                    AND EXISTS (
                        SELECT 1 FROM clinical_core.beneficiaries b
                        WHERE b.pseudonym_id = clinical_core.{tbl}.{col}
                    )
                )
            );
            """
        )

    op.execute(
        """
        CREATE POLICY rls_quality_flags_access ON clinical_core.quality_flags
        FOR ALL
        USING (
            COALESCE(current_setting('app.role', true), '') IN ('', 'SYSTEM')
            OR EXISTS (
                SELECT 1 FROM clinical_core.measurements m
                WHERE m.measurement_id = clinical_core.quality_flags.measurement_id
            )
        )
        WITH CHECK (
            COALESCE(current_setting('app.role', true), '') IN ('', 'SYSTEM')
            OR current_setting('app.role', true) IN ('AWW', 'ASHA', 'SUPERVISOR', 'CDPO', 'PHC_MO')
        );
        """
    )

    op.execute(
        """
        CREATE POLICY rls_awc_quality_scores_access ON clinical_core.awc_quality_scores
        FOR ALL
        USING (
            COALESCE(current_setting('app.role', true), '') IN ('', 'SYSTEM')
            OR (
                current_setting('app.role', true) = 'AWW'
                AND awc_id = current_setting('app.scope_id', true)
            )
            OR (
                current_setting('app.role', true) = 'SUPERVISOR'
                AND sector_id = current_setting('app.scope_id', true)
            )
            OR (
                current_setting('app.role', true) IN ('CDPO', 'PHC_MO', 'ASHA', 'DPO')
                AND (
                    EXISTS (
                        SELECT 1 FROM clinical_core.beneficiaries b
                        WHERE b.awc_id = clinical_core.awc_quality_scores.awc_id
                    )
                    OR (
                        current_setting('app.role', true) = 'DPO'
                        AND sector_id LIKE current_setting('app.scope_id', true) || '-%'
                    )
                )
            )
        )
        WITH CHECK (
            COALESCE(current_setting('app.role', true), '') IN ('', 'SYSTEM')
            OR current_setting('app.role', true) IN ('AWW', 'SUPERVISOR', 'CDPO')
        );
        """
    )

    op.execute(
        """
        CREATE POLICY rls_ingestion_batches_access ON clinical_core.ingestion_batches
        FOR ALL
        USING (
            COALESCE(current_setting('app.role', true), '') IN ('', 'SYSTEM')
            OR (
                current_setting('app.role', true) = 'AWW'
                AND (
                    awc_id = current_setting('app.scope_id', true)
                    OR EXISTS (
                        SELECT 1
                        FROM clinical_core.ingestion_fingerprints inf
                        JOIN clinical_core.measurements m ON m.measurement_id = inf.measurement_id
                        WHERE inf.batch_id = clinical_core.ingestion_batches.batch_id
                          AND m.awc_id = current_setting('app.scope_id', true)
                    )
                )
            )
            OR (
                current_setting('app.role', true) = 'SUPERVISOR'
                AND (
                    sector_id = current_setting('app.scope_id', true)
                    OR EXISTS (
                        SELECT 1
                        FROM clinical_core.ingestion_fingerprints inf
                        JOIN clinical_core.measurements m ON m.measurement_id = inf.measurement_id
                        JOIN clinical_core.beneficiaries b ON b.pseudonym_id = m.pseudonym_id
                        WHERE inf.batch_id = clinical_core.ingestion_batches.batch_id
                    )
                )
            )
            OR (
                current_setting('app.role', true) = 'CDPO'
                AND (
                    block_id = current_setting('app.scope_id', true)
                    OR EXISTS (
                        SELECT 1
                        FROM clinical_core.ingestion_fingerprints inf
                        JOIN clinical_core.measurements m ON m.measurement_id = inf.measurement_id
                        JOIN clinical_core.beneficiaries b ON b.pseudonym_id = m.pseudonym_id
                        WHERE inf.batch_id = clinical_core.ingestion_batches.batch_id
                    )
                )
            )
            OR (
                current_setting('app.role', true) = 'DPO'
                AND (
                    block_id LIKE current_setting('app.scope_id', true) || '-%'
                    OR sector_id LIKE current_setting('app.scope_id', true) || '-%'
                    OR uploaded_by = 'seed_gadchiroli'
                )
            )
        )
        WITH CHECK (
            COALESCE(current_setting('app.role', true), '') IN ('', 'SYSTEM')
            OR current_setting('app.role', true) IN ('AWW', 'SUPERVISOR', 'CDPO')
        );
        """
    )

    op.execute(
        """
        CREATE POLICY rls_handover_anticollusion_alerts_access ON clinical_core.handover_anticollusion_alerts
        FOR ALL
        USING (
            COALESCE(current_setting('app.role', true), '') IN ('', 'SYSTEM')
            OR (
                current_setting('app.role', true) = 'AWW'
                AND awc_id = current_setting('app.scope_id', true)
            )
            OR (
                current_setting('app.role', true) IN ('ASHA', 'SUPERVISOR', 'CDPO', 'DPO')
                AND (
                    pseudonym_id IS NULL
                    OR EXISTS (
                        SELECT 1 FROM clinical_core.beneficiaries b
                        WHERE b.pseudonym_id = clinical_core.handover_anticollusion_alerts.pseudonym_id
                    )
                )
            )
        )
        WITH CHECK (
            COALESCE(current_setting('app.role', true), '') IN ('', 'SYSTEM')
            OR current_setting('app.role', true) IN ('AWW', 'ASHA', 'SUPERVISOR', 'CDPO')
        );
        """
    )


def downgrade() -> None:
    op.execute("DROP POLICY IF EXISTS rls_handover_anticollusion_alerts_access ON clinical_core.handover_anticollusion_alerts;")
    op.execute("DROP POLICY IF EXISTS rls_ingestion_batches_access ON clinical_core.ingestion_batches;")
    op.execute("DROP POLICY IF EXISTS rls_awc_quality_scores_access ON clinical_core.awc_quality_scores;")
    op.execute("DROP POLICY IF EXISTS rls_quality_flags_access ON clinical_core.quality_flags;")
    for tbl in ("measurements", "clinical_evaluations", "ml_risk_scores", "child_qr_cards"):
        op.execute(f"DROP POLICY IF EXISTS rls_{tbl}_access ON clinical_core.{tbl};")

    for tbl in reversed(_PHASE1_RLS_TABLES):
        op.execute(f"ALTER TABLE clinical_core.{tbl} NO FORCE ROW LEVEL SECURITY;")
        op.execute(f"ALTER TABLE clinical_core.{tbl} DISABLE ROW LEVEL SECURITY;")

    op.drop_index("ix_dpdp_erasure_requests_pseudonym", table_name="dpdp_erasure_requests", schema="clinical_core")
    op.drop_table("dpdp_erasure_requests", schema="clinical_core")
    op.drop_table("system_runtime_config", schema="clinical_core")
    op.drop_index("ix_handover_anticollusion_alerts_awc_status", table_name="handover_anticollusion_alerts", schema="clinical_core")
    op.drop_table("handover_anticollusion_alerts", schema="clinical_core")
    op.drop_index("ix_child_qr_cards_pseudonym_status", table_name="child_qr_cards", schema="clinical_core")
    op.drop_table("child_qr_cards", schema="clinical_core")

    for col in ("photo_object_id", "recorded_by_role", "recorded_by_user_id", "temperature_c"):
        op.drop_column("measurements", col, schema="clinical_core")

    op.drop_index("ix_clinical_core_ingestion_batches_scope", table_name="ingestion_batches", schema="clinical_core")
    for col in ("awc_id", "block_id", "sector_id"):
        op.drop_column("ingestion_batches", col, schema="clinical_core")

    for col in ("retryable", "last_error_code", "attempt_count"):
        op.drop_column("sync_processed_events", col, schema="clinical_core")

    for col in (
        "dispatched_stock_moved",
        "flagged_for_review",
        "assurance_level",
        "acknowledgement_method",
        "cosigned_at",
        "asha_user_id",
        "asha_device_id",
        "aww_device_id",
        "no_qr_reason",
        "child_qr_present",
    ):
        op.drop_column("handover_events", col, schema="clinical_core")

    for col in ("sms_prefs_json", "dpdp_erased_at", "dpdp_erasure_requested_at"):
        op.drop_column("consent_grants", col, schema="pii_vault")

    op.drop_index("ix_pii_vault_beneficiary_pii_aadhaar_hmac", table_name="beneficiary_pii", schema="pii_vault")
    for col in ("updated_at", "frs_embedding_hash", "frs_enrolled_at", "ekyc_verified_at", "aadhaar_last4", "aadhaar_hmac_token"):
        op.drop_column("beneficiary_pii", col, schema="pii_vault")

    for col in ("updated_at", "deleted_at", "aged_out_at", "baby_pseudonym_id", "lactating_since", "status", "beneficiary_type"):
        op.drop_column("beneficiaries", col, schema="clinical_core")

    for col in (
        "updated_at",
        "deactivated_at",
        "pin_reset_required",
        "relief_for_user_id",
        "designation_status",
        "pin_code",
        "address_enc",
        "abha_hmac",
        "abha_display_enc",
        "photo_object_id",
        "mobile_phone",
        "full_name",
    ):
        op.drop_column("users", col, schema="clinical_core")
