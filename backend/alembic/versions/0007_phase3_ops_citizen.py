"""Phase 3 operational workflows, stock ledger, oversight, and citizen portal.

Revision ID: 0007_phase3_ops_citizen
Revises: 0006_phase2_clinical_continuity
Create Date: 2026-12-06 09:55:00.000000
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "0007_phase3_ops_citizen"
down_revision: Union[str, Sequence[str], None] = "0006_phase2_clinical_continuity"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

_PII_VAULT_TABLES: tuple[str, ...] = (
    "beneficiary_auth_accounts",
    "beneficiary_kyc_frs",
    "authorized_nominees",
)

_CLINICAL_CORE_TABLES: tuple[str, ...] = (
    "household_members",
    "family_registration_requests",
    "awc_daily_status",
    "awc_daily_tracks",
    "home_visits",
    "adolescent_assessments",
    "stock_ledger",
    "stock_orders",
    "supervision_visits",
    "worker_tasks",
    "grievance_tickets",
)


def upgrade() -> None:
    # -------------------------------------------------------------------------
    # 1. pii_vault tables (3 tables)
    # -------------------------------------------------------------------------
    op.create_table(
        "beneficiary_auth_accounts",
        sa.Column("account_id", sa.String(), primary_key=True),
        sa.Column("phone_hmac", sa.String(), nullable=False, unique=True),
        sa.Column("phone_enc", sa.Text(), nullable=False),
        sa.Column("phone_last4", sa.String(4), nullable=False),
        sa.Column("mpin_hash", sa.String(), nullable=False),
        sa.Column("mpin_salt", sa.String(), nullable=False),
        sa.Column("preferred_locale", sa.String(), nullable=False, server_default=sa.text("'en'")),
        sa.Column(
            "sms_prefs_json",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        schema="pii_vault",
    )
    op.create_index(
        "ix_beneficiary_auth_accounts_phone_hmac",
        "beneficiary_auth_accounts",
        ["phone_hmac"],
        unique=True,
        schema="pii_vault",
    )

    op.create_table(
        "beneficiary_kyc_frs",
        sa.Column("kyc_id", sa.String(), primary_key=True),
        sa.Column(
            "account_id",
            sa.String(),
            sa.ForeignKey("pii_vault.beneficiary_auth_accounts.account_id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("pseudonym_id", sa.String(), nullable=True),
        sa.Column("id_type", sa.String(), nullable=False),
        sa.Column("id_hmac_token", sa.String(), nullable=False),
        sa.Column("id_last4", sa.String(4), nullable=False),
        sa.Column("ekyc_verified_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("frs_media_id", sa.String(), nullable=True),
        sa.Column("frs_enrolled_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("biometric_consent_given", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        schema="pii_vault",
    )
    op.create_index(
        "ix_beneficiary_kyc_frs_pseudonym_id",
        "beneficiary_kyc_frs",
        ["pseudonym_id"],
        schema="pii_vault",
    )

    op.create_table(
        "authorized_nominees",
        sa.Column("nominee_id", sa.String(), primary_key=True),
        sa.Column(
            "account_id",
            sa.String(),
            sa.ForeignKey("pii_vault.beneficiary_auth_accounts.account_id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("pseudonym_id", sa.String(), nullable=True),
        sa.Column("nominee_name_enc", sa.Text(), nullable=False),
        sa.Column("nominee_phone_enc", sa.Text(), nullable=False),
        sa.Column("nominee_phone_last4", sa.String(4), nullable=False),
        sa.Column("relation", sa.String(), nullable=False),
        sa.Column("verified_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        schema="pii_vault",
    )

    # -------------------------------------------------------------------------
    # 2. clinical_core tables (11 tables)
    # -------------------------------------------------------------------------
    op.create_table(
        "household_members",
        sa.Column("link_id", sa.String(), primary_key=True),
        sa.Column("account_id", sa.String(), nullable=False),
        sa.Column(
            "pseudonym_id",
            sa.String(),
            sa.ForeignKey("clinical_core.beneficiaries.pseudonym_id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("relation", sa.String(), nullable=False),
        sa.Column("category", sa.String(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.UniqueConstraint("account_id", "pseudonym_id", name="uq_household_members_account_pid"),
        schema="clinical_core",
    )
    op.create_index(
        "ix_household_members_account_id",
        "household_members",
        ["account_id"],
        schema="clinical_core",
    )

    op.create_table(
        "family_registration_requests",
        sa.Column("request_id", sa.String(), primary_key=True),
        sa.Column("account_id", sa.String(), nullable=True),
        sa.Column("awc_id", sa.String(), nullable=False),
        sa.Column("category", sa.String(), nullable=False),
        sa.Column("beneficiary_name_enc", sa.Text(), nullable=False),
        sa.Column("guardian_name_enc", sa.Text(), nullable=True),
        sa.Column("phone_last4", sa.String(4), nullable=False),
        sa.Column("phone_enc", sa.Text(), nullable=False),
        sa.Column(
            "payload_json",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
        sa.Column("status", sa.String(), nullable=False, server_default=sa.text("'PENDING'")),
        sa.Column("reviewed_by", sa.String(), nullable=True),
        sa.Column("review_notes", sa.Text(), nullable=True),
        sa.Column("created_pseudonym_id", sa.String(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
        schema="clinical_core",
    )
    op.create_index(
        "ix_family_registration_requests_awc_id",
        "family_registration_requests",
        ["awc_id"],
        schema="clinical_core",
    )

    op.create_table(
        "awc_daily_status",
        sa.Column("status_id", sa.String(), primary_key=True),
        sa.Column("awc_id", sa.String(), nullable=False),
        sa.Column("session_date", sa.Date(), nullable=False),
        sa.Column("is_open", sa.Boolean(), nullable=False),
        sa.Column("photo_media_id", sa.String(), nullable=True),
        sa.Column("gps_lat", sa.Float(), nullable=True),
        sa.Column("gps_lon", sa.Float(), nullable=True),
        sa.Column("recorded_by", sa.String(), nullable=False),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.UniqueConstraint("awc_id", "session_date", name="uq_awc_daily_status_awc_date"),
        schema="clinical_core",
    )
    op.create_index(
        "ix_awc_daily_status_awc_id",
        "awc_daily_status",
        ["awc_id"],
        schema="clinical_core",
    )

    op.create_table(
        "awc_daily_tracks",
        sa.Column("track_id", sa.String(), primary_key=True),
        sa.Column("awc_id", sa.String(), nullable=False),
        sa.Column(
            "pseudonym_id",
            sa.String(),
            sa.ForeignKey("clinical_core.beneficiaries.pseudonym_id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("track_date", sa.Date(), nullable=False),
        sa.Column("verified_by", sa.String(), nullable=False),
        sa.Column("attendance", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("morning_snack", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("hot_cooked_meal", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("updated_by", sa.String(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.UniqueConstraint("awc_id", "pseudonym_id", "track_date", name="uq_awc_daily_tracks_awc_pid_date"),
        schema="clinical_core",
    )
    op.create_index(
        "ix_awc_daily_tracks_awc_id",
        "awc_daily_tracks",
        ["awc_id"],
        schema="clinical_core",
    )

    op.create_table(
        "home_visits",
        sa.Column("visit_id", sa.String(), primary_key=True),
        sa.Column(
            "case_id",
            sa.String(),
            sa.ForeignKey("clinical_core.cases.case_id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "pseudonym_id",
            sa.String(),
            sa.ForeignKey("clinical_core.beneficiaries.pseudonym_id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("awc_id", sa.String(), nullable=False),
        sa.Column("actor_user_id", sa.String(), nullable=False),
        sa.Column("visited_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "checklist_json",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
        sa.Column("photo_media_id", sa.String(), nullable=True),
        sa.Column("gps_lat", sa.Float(), nullable=True),
        sa.Column("gps_lon", sa.Float(), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        schema="clinical_core",
    )
    op.create_index(
        "ix_home_visits_awc_id",
        "home_visits",
        ["awc_id"],
        schema="clinical_core",
    )

    op.create_table(
        "adolescent_assessments",
        sa.Column("assessment_id", sa.String(), primary_key=True),
        sa.Column(
            "pseudonym_id",
            sa.String(),
            sa.ForeignKey("clinical_core.beneficiaries.pseudonym_id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("awc_id", sa.String(), nullable=False),
        sa.Column("assessed_date", sa.Date(), nullable=False),
        sa.Column("weight_kg", sa.Float(), nullable=False),
        sa.Column("height_cm", sa.Float(), nullable=False),
        sa.Column("bmi", sa.Float(), nullable=False),
        sa.Column("hb_g_dl", sa.Float(), nullable=True),
        sa.Column("ifa_tablets_given", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("school_going_flag", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("recorded_by", sa.String(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        schema="clinical_core",
    )
    op.create_index(
        "ix_adolescent_assessments_awc_id",
        "adolescent_assessments",
        ["awc_id"],
        schema="clinical_core",
    )

    op.create_table(
        "stock_ledger",
        sa.Column("entry_id", sa.String(), primary_key=True),
        sa.Column("scope_type", sa.String(), nullable=False),
        sa.Column("scope_id", sa.String(), nullable=False),
        sa.Column("item_type", sa.String(), nullable=False),
        sa.Column("txn_type", sa.String(), nullable=False),
        sa.Column("delta_units", sa.Integer(), nullable=False),
        sa.Column("balance_after", sa.Integer(), nullable=False),
        sa.Column("ref_handover_id", sa.String(), nullable=True),
        sa.Column("batch_id", sa.String(), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("recorded_by", sa.String(), nullable=False),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        schema="clinical_core",
    )
    op.create_index(
        "ix_stock_ledger_scope_id",
        "stock_ledger",
        ["scope_id"],
        schema="clinical_core",
    )

    op.create_table(
        "stock_orders",
        sa.Column("order_id", sa.String(), primary_key=True),
        sa.Column("scope_type", sa.String(), nullable=False),
        sa.Column("scope_id", sa.String(), nullable=False),
        sa.Column("item_type", sa.String(), nullable=False),
        sa.Column("requested_qty", sa.Integer(), nullable=False),
        sa.Column("received_qty", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("status", sa.String(), nullable=False, server_default=sa.text("'ORDERED'")),
        sa.Column("ordered_by", sa.String(), nullable=False),
        sa.Column("received_by", sa.String(), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("ordered_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column("received_at", sa.DateTime(timezone=True), nullable=True),
        schema="clinical_core",
    )
    op.create_index(
        "ix_stock_orders_scope_id",
        "stock_orders",
        ["scope_id"],
        schema="clinical_core",
    )

    op.create_table(
        "supervision_visits",
        sa.Column("visit_id", sa.String(), primary_key=True),
        sa.Column("awc_id", sa.String(), nullable=False),
        sa.Column("sector_id", sa.String(), nullable=True),
        sa.Column("block_id", sa.String(), nullable=True),
        sa.Column("inspector_user_id", sa.String(), nullable=False),
        sa.Column("inspector_role", sa.String(), nullable=False),
        sa.Column("visited_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "checklist_json",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
        sa.Column("score_pct", sa.Integer(), nullable=False),
        sa.Column("audit_remeasures_json", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("photo_media_id", sa.String(), nullable=True),
        sa.Column("gps_lat", sa.Float(), nullable=True),
        sa.Column("gps_lon", sa.Float(), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        schema="clinical_core",
    )
    op.create_index(
        "ix_supervision_visits_awc_id",
        "supervision_visits",
        ["awc_id"],
        schema="clinical_core",
    )

    op.create_table(
        "worker_tasks",
        sa.Column("task_id", sa.String(), primary_key=True),
        sa.Column("awc_id", sa.String(), nullable=False),
        sa.Column("from_user_id", sa.String(), nullable=False),
        sa.Column("from_role", sa.String(), nullable=False),
        sa.Column("to_user_id", sa.String(), nullable=True),
        sa.Column("to_role", sa.String(), nullable=False),
        sa.Column("case_id", sa.String(), nullable=True),
        sa.Column("note_text", sa.Text(), nullable=False),
        sa.Column("due_date", sa.Date(), nullable=True),
        sa.Column("done", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("done_by", sa.String(), nullable=True),
        sa.Column("done_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        schema="clinical_core",
    )
    op.create_index(
        "ix_worker_tasks_awc_id",
        "worker_tasks",
        ["awc_id"],
        schema="clinical_core",
    )

    op.create_table(
        "grievance_tickets",
        sa.Column("ticket_id", sa.String(), primary_key=True),
        sa.Column("account_id", sa.String(), nullable=True),
        sa.Column("pseudonym_id", sa.String(), nullable=True),
        sa.Column("awc_id", sa.String(), nullable=False),
        sa.Column("sector_id", sa.String(), nullable=True),
        sa.Column("category", sa.String(), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("photo_media_id", sa.String(), nullable=True),
        sa.Column("sms_updates", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("status", sa.String(), nullable=False, server_default=sa.text("'OPEN'")),
        sa.Column("assigned_to_user_id", sa.String(), nullable=True),
        sa.Column("resolution_notes", sa.Text(), nullable=True),
        sa.Column(
            "timeline_json",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default=sa.text("'[]'::jsonb"),
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
        schema="clinical_core",
    )
    op.create_index(
        "ix_grievance_tickets_account_id",
        "grievance_tickets",
        ["account_id"],
        schema="clinical_core",
    )
    op.create_index(
        "ix_grievance_tickets_awc_id",
        "grievance_tickets",
        ["awc_id"],
        schema="clinical_core",
    )

    # -------------------------------------------------------------------------
    # 3. RLS Policies on pii_vault tables (strictly denied to CDPO and DPO)
    # -------------------------------------------------------------------------
    for tbl in _PII_VAULT_TABLES:
        op.execute(f"ALTER TABLE pii_vault.{tbl} ENABLE ROW LEVEL SECURITY;")
        op.execute(f"ALTER TABLE pii_vault.{tbl} FORCE ROW LEVEL SECURITY;")
        op.execute(
            f"""
            CREATE POLICY rls_{tbl}_access ON pii_vault.{tbl}
            FOR ALL
            USING (
                COALESCE(current_setting('app.role', true), '') IN ('', 'SYSTEM')
                OR (
                    current_setting('app.role', true) = 'BENEFICIARY'
                    AND account_id = current_setting('app.scope_id', true)
                )
                OR (
                    current_setting('app.role', true) IN ('AWW', 'ASHA', 'SUPERVISOR', 'PHC_MO')
                )
            )
            WITH CHECK (
                COALESCE(current_setting('app.role', true), '') IN ('', 'SYSTEM')
                OR (
                    current_setting('app.role', true) = 'BENEFICIARY'
                    AND account_id = current_setting('app.scope_id', true)
                )
                OR (
                    current_setting('app.role', true) IN ('AWW', 'ASHA', 'SUPERVISOR', 'PHC_MO')
                )
            );
            """
        )

    # -------------------------------------------------------------------------
    # 4. RLS Policies on clinical_core Phase 3 tables
    # -------------------------------------------------------------------------
    for tbl in _CLINICAL_CORE_TABLES:
        op.execute(f"ALTER TABLE clinical_core.{tbl} ENABLE ROW LEVEL SECURITY;")
        op.execute(f"ALTER TABLE clinical_core.{tbl} FORCE ROW LEVEL SECURITY;")

    # Citizen-linked tables (BENEFICIARY scoped by account_id or linked pseudonym_id)
    for tbl in ("household_members", "family_registration_requests", "grievance_tickets"):
        op.execute(
            f"""
            CREATE POLICY rls_{tbl}_access ON clinical_core.{tbl}
            FOR ALL
            USING (
                COALESCE(current_setting('app.role', true), '') IN ('', 'SYSTEM')
                OR (
                    current_setting('app.role', true) = 'BENEFICIARY'
                    AND account_id = current_setting('app.scope_id', true)
                )
                OR (
                    current_setting('app.role', true) IN ('AWW', 'ASHA', 'SUPERVISOR', 'CDPO', 'PHC_MO', 'DPO')
                )
            )
            WITH CHECK (
                COALESCE(current_setting('app.role', true), '') IN ('', 'SYSTEM')
                OR (
                    current_setting('app.role', true) = 'BENEFICIARY'
                    AND account_id = current_setting('app.scope_id', true)
                )
                OR (
                    current_setting('app.role', true) IN ('AWW', 'ASHA', 'SUPERVISOR', 'CDPO', 'PHC_MO')
                )
            );
            """
        )

    # Tables with pseudonym_id where BENEFICIARY can read their own linked household members
    for tbl in ("awc_daily_tracks", "home_visits", "adolescent_assessments"):
        op.execute(
            f"""
            CREATE POLICY rls_{tbl}_access ON clinical_core.{tbl}
            FOR ALL
            USING (
                COALESCE(current_setting('app.role', true), '') IN ('', 'SYSTEM')
                OR (
                    current_setting('app.role', true) = 'BENEFICIARY'
                    AND EXISTS (
                        SELECT 1 FROM clinical_core.household_members hm
                        WHERE hm.account_id = current_setting('app.scope_id', true)
                          AND hm.pseudonym_id = clinical_core.{tbl}.pseudonym_id
                    )
                )
                OR (
                    current_setting('app.role', true) = 'AWW'
                    AND awc_id = current_setting('app.scope_id', true)
                )
                OR (
                    current_setting('app.role', true) IN ('ASHA', 'SUPERVISOR', 'CDPO', 'PHC_MO', 'DPO')
                )
            )
            WITH CHECK (
                COALESCE(current_setting('app.role', true), '') IN ('', 'SYSTEM')
                OR current_setting('app.role', true) IN ('AWW', 'ASHA', 'SUPERVISOR', 'CDPO', 'PHC_MO')
            );
            """
        )

    # AWC operational & oversight tables
    for tbl in ("awc_daily_status", "supervision_visits", "worker_tasks"):
        op.execute(
            f"""
            CREATE POLICY rls_{tbl}_access ON clinical_core.{tbl}
            FOR ALL
            USING (
                COALESCE(current_setting('app.role', true), '') IN ('', 'SYSTEM')
                OR (
                    current_setting('app.role', true) = 'AWW'
                    AND awc_id = current_setting('app.scope_id', true)
                )
                OR (
                    current_setting('app.role', true) IN ('ASHA', 'SUPERVISOR', 'CDPO', 'PHC_MO', 'DPO', 'BENEFICIARY')
                )
            )
            WITH CHECK (
                COALESCE(current_setting('app.role', true), '') IN ('', 'SYSTEM')
                OR current_setting('app.role', true) IN ('AWW', 'ASHA', 'SUPERVISOR', 'CDPO', 'PHC_MO')
            );
            """
        )

    # Stock tables (scope_type/scope_id)
    for tbl in ("stock_ledger", "stock_orders"):
        op.execute(
            f"""
            CREATE POLICY rls_{tbl}_access ON clinical_core.{tbl}
            FOR ALL
            USING (
                COALESCE(current_setting('app.role', true), '') IN ('', 'SYSTEM')
                OR (
                    current_setting('app.role', true) = 'AWW'
                    AND scope_type = 'AWC'
                    AND scope_id = current_setting('app.scope_id', true)
                )
                OR (
                    current_setting('app.role', true) IN ('ASHA', 'SUPERVISOR', 'CDPO', 'PHC_MO', 'DPO')
                )
            )
            WITH CHECK (
                COALESCE(current_setting('app.role', true), '') IN ('', 'SYSTEM')
                OR (
                    current_setting('app.role', true) = 'AWW'
                    AND scope_type = 'AWC'
                    AND scope_id = current_setting('app.scope_id', true)
                )
                OR current_setting('app.role', true) IN ('SUPERVISOR', 'CDPO', 'PHC_MO')
            );
            """
        )


def downgrade() -> None:
    for tbl in reversed(_CLINICAL_CORE_TABLES):
        op.execute(f"DROP POLICY IF EXISTS rls_{tbl}_access ON clinical_core.{tbl};")
        op.execute(f"ALTER TABLE clinical_core.{tbl} NO FORCE ROW LEVEL SECURITY;")
        op.execute(f"ALTER TABLE clinical_core.{tbl} DISABLE ROW LEVEL SECURITY;")

    for tbl in reversed(_PII_VAULT_TABLES):
        op.execute(f"DROP POLICY IF EXISTS rls_{tbl}_access ON pii_vault.{tbl};")
        op.execute(f"ALTER TABLE pii_vault.{tbl} NO FORCE ROW LEVEL SECURITY;")
        op.execute(f"ALTER TABLE pii_vault.{tbl} DISABLE ROW LEVEL SECURITY;")

    op.drop_index("ix_grievance_tickets_awc_id", table_name="grievance_tickets", schema="clinical_core")
    op.drop_index("ix_grievance_tickets_account_id", table_name="grievance_tickets", schema="clinical_core")
    op.drop_table("grievance_tickets", schema="clinical_core")

    op.drop_index("ix_worker_tasks_awc_id", table_name="worker_tasks", schema="clinical_core")
    op.drop_table("worker_tasks", schema="clinical_core")

    op.drop_index("ix_supervision_visits_awc_id", table_name="supervision_visits", schema="clinical_core")
    op.drop_table("supervision_visits", schema="clinical_core")

    op.drop_index("ix_stock_orders_scope_id", table_name="stock_orders", schema="clinical_core")
    op.drop_table("stock_orders", schema="clinical_core")

    op.drop_index("ix_stock_ledger_scope_id", table_name="stock_ledger", schema="clinical_core")
    op.drop_table("stock_ledger", schema="clinical_core")

    op.drop_index("ix_adolescent_assessments_awc_id", table_name="adolescent_assessments", schema="clinical_core")
    op.drop_table("adolescent_assessments", schema="clinical_core")

    op.drop_index("ix_home_visits_awc_id", table_name="home_visits", schema="clinical_core")
    op.drop_table("home_visits", schema="clinical_core")

    op.drop_index("ix_awc_daily_tracks_awc_id", table_name="awc_daily_tracks", schema="clinical_core")
    op.drop_table("awc_daily_tracks", schema="clinical_core")

    op.drop_index("ix_awc_daily_status_awc_id", table_name="awc_daily_status", schema="clinical_core")
    op.drop_table("awc_daily_status", schema="clinical_core")

    op.drop_index("ix_family_registration_requests_awc_id", table_name="family_registration_requests", schema="clinical_core")
    op.drop_table("family_registration_requests", schema="clinical_core")

    op.drop_index("ix_household_members_account_id", table_name="household_members", schema="clinical_core")
    op.drop_table("household_members", schema="clinical_core")

    op.drop_table("authorized_nominees", schema="pii_vault")

    op.drop_index("ix_beneficiary_kyc_frs_pseudonym_id", table_name="beneficiary_kyc_frs", schema="pii_vault")
    op.drop_table("beneficiary_kyc_frs", schema="pii_vault")

    op.drop_index("ix_beneficiary_auth_accounts_phone_hmac", table_name="beneficiary_auth_accounts", schema="pii_vault")
    op.drop_table("beneficiary_auth_accounts", schema="pii_vault")
