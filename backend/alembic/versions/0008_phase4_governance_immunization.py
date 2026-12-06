"""Phase 4 governance and immunization schema.

Revision ID: 0008_phase4_governance
Revises: 0007_phase3_ops_citizen
Create Date: 2026-12-06
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "0008_phase4_governance"
down_revision: Union[str, Sequence[str], None] = "0007_phase3_ops_citizen"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

_TABLES = (
    "awc_directory",
    "cdpo_watch_actions",
    "incentive_approvals",
    "security_incidents",
    "immunization_records",
)


def upgrade() -> None:
    op.create_table(
        "awc_directory",
        sa.Column("awc_id", sa.String(), primary_key=True),
        sa.Column("awc_name", sa.String(), nullable=False),
        sa.Column("village_lgd_code", sa.String(), nullable=False),
        sa.Column("sector_id", sa.String(), nullable=False),
        sa.Column("block_id", sa.String(), nullable=False),
        sa.Column("phc_id", sa.String(), nullable=True),
        sa.Column("district_id", sa.String(), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("created_by", sa.String(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        schema="clinical_core",
    )
    op.create_index("ix_awc_directory_village_lgd_code", "awc_directory", ["village_lgd_code"], schema="clinical_core")
    op.create_index("ix_awc_directory_sector_id", "awc_directory", ["sector_id"], schema="clinical_core")
    op.create_index("ix_awc_directory_block_id", "awc_directory", ["block_id"], schema="clinical_core")
    op.create_index("ix_awc_directory_phc_id", "awc_directory", ["phc_id"], schema="clinical_core")
    op.create_index("ix_awc_directory_district_id", "awc_directory", ["district_id"], schema="clinical_core")

    op.create_table(
        "cdpo_watch_actions",
        sa.Column("action_id", sa.String(), primary_key=True),
        sa.Column("block_id", sa.String(), nullable=False),
        sa.Column("awc_id", sa.String(), nullable=True),
        sa.Column("case_id", sa.String(), nullable=True),
        sa.Column("handover_id", sa.String(), nullable=True),
        sa.Column("target_user_id", sa.String(), nullable=True),
        sa.Column("action_type", sa.String(), nullable=False),
        sa.Column("reason", sa.Text(), nullable=False),
        sa.Column("metadata_json", postgresql.JSONB(), nullable=False, server_default=sa.text("'{}'::jsonb")),
        sa.Column("actor_user_id", sa.String(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.ForeignKeyConstraint(["case_id"], ["clinical_core.cases.case_id"], name="fk_cdpo_watch_actions_case_id_cases"),
        sa.ForeignKeyConstraint(["handover_id"], ["clinical_core.handover_events.handover_id"], name="fk_cdpo_watch_actions_handover_id_handover_events"),
        schema="clinical_core",
    )
    op.create_index("ix_cdpo_watch_actions_block_id", "cdpo_watch_actions", ["block_id"], schema="clinical_core")
    op.create_index("ix_cdpo_watch_actions_awc_id", "cdpo_watch_actions", ["awc_id"], schema="clinical_core")

    op.create_table(
        "incentive_approvals",
        sa.Column("approval_id", sa.String(), primary_key=True),
        sa.Column("cycle_month", sa.String(length=7), nullable=False),
        sa.Column("block_id", sa.String(), nullable=False),
        sa.Column("awc_id", sa.String(), nullable=False),
        sa.Column("worker_user_id", sa.String(), nullable=False),
        sa.Column("worker_role", sa.String(), nullable=False),
        sa.Column("growth_coverage_pct", sa.Float(), nullable=False, server_default=sa.text("0")),
        sa.Column("home_visit_pct", sa.Float(), nullable=False, server_default=sa.text("0")),
        sa.Column("eligible", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("amount_inr", sa.Integer(), nullable=False, server_default=sa.text("500")),
        sa.Column("status", sa.String(), nullable=False, server_default=sa.text("'PENDING'")),
        sa.Column("approved_by", sa.String(), nullable=True),
        sa.Column("approved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.ForeignKeyConstraint(["worker_user_id"], ["clinical_core.users.user_id"], name="fk_incentive_approvals_worker_user_id_users"),
        sa.UniqueConstraint("cycle_month", "worker_user_id", name="uq_incentive_approvals_cycle_month_worker_user_id"),
        schema="clinical_core",
    )
    op.create_index("ix_incentive_approvals_cycle_month", "incentive_approvals", ["cycle_month"], schema="clinical_core")
    op.create_index("ix_incentive_approvals_block_id", "incentive_approvals", ["block_id"], schema="clinical_core")
    op.create_index("ix_incentive_approvals_awc_id", "incentive_approvals", ["awc_id"], schema="clinical_core")

    op.create_table(
        "security_incidents",
        sa.Column("incident_id", sa.String(), primary_key=True),
        sa.Column("district_id", sa.String(), nullable=False),
        sa.Column("incident_type", sa.String(), nullable=False),
        sa.Column("audit_seq_id", sa.BigInteger(), nullable=True),
        sa.Column("expected_hash", sa.String(), nullable=True),
        sa.Column("actual_hash", sa.String(), nullable=True),
        sa.Column("severity", sa.String(), nullable=False, server_default=sa.text("'CRITICAL'")),
        sa.Column("status", sa.String(), nullable=False, server_default=sa.text("'OPEN'")),
        sa.Column("exports_frozen", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("reported_by", sa.String(), nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("resolution_notes", sa.Text(), nullable=True),
        sa.Column("resolved_by", sa.String(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
        schema="clinical_core",
    )
    op.create_index("ix_security_incidents_district_id", "security_incidents", ["district_id"], schema="clinical_core")

    op.create_table(
        "immunization_records",
        sa.Column("immunization_id", sa.String(), primary_key=True),
        sa.Column("pseudonym_id", sa.String(), nullable=False),
        sa.Column("awc_id", sa.String(), nullable=False),
        sa.Column("vaccine_code", sa.String(), nullable=False),
        sa.Column("dose_number", sa.Integer(), nullable=False, server_default=sa.text("1")),
        sa.Column("due_date", sa.Date(), nullable=False),
        sa.Column("administered_date", sa.Date(), nullable=True),
        sa.Column("status", sa.String(), nullable=False, server_default=sa.text("'DUE'")),
        sa.Column("facility_or_awc_id", sa.String(), nullable=True),
        sa.Column("batch_number", sa.String(), nullable=True),
        sa.Column("source", sa.String(), nullable=False, server_default=sa.text("'MANUAL'")),
        sa.Column("recorded_by", sa.String(), nullable=True),
        sa.Column("recorded_role", sa.String(), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.ForeignKeyConstraint(["pseudonym_id"], ["clinical_core.beneficiaries.pseudonym_id"], name="fk_immunization_records_pseudonym_id_beneficiaries"),
        sa.UniqueConstraint("pseudonym_id", "vaccine_code", "dose_number", name="uq_immunization_records_pseudonym_vaccine_dose"),
        schema="clinical_core",
    )
    op.create_index("ix_immunization_records_pseudonym_id", "immunization_records", ["pseudonym_id"], schema="clinical_core")
    op.create_index("ix_immunization_records_awc_id", "immunization_records", ["awc_id"], schema="clinical_core")
    op.create_index("ix_immunization_records_due_date", "immunization_records", ["due_date"], schema="clinical_core")

    for table in _TABLES:
        op.execute(f"ALTER TABLE clinical_core.{table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE clinical_core.{table} FORCE ROW LEVEL SECURITY")

    op.execute(
        """
        CREATE POLICY rls_awc_directory_access ON clinical_core.awc_directory
        FOR ALL
        USING (
            COALESCE(current_setting('app.role', true), '') IN ('', 'SYSTEM', 'AWW', 'ASHA', 'SUPERVISOR', 'CDPO', 'PHC_MO', 'DPO')
        )
        WITH CHECK (
            COALESCE(current_setting('app.role', true), '') IN ('', 'SYSTEM', 'CDPO', 'DPO')
        )
        """
    )
    op.execute(
        """
        CREATE POLICY rls_cdpo_watch_actions_access ON clinical_core.cdpo_watch_actions
        FOR ALL
        USING (
            COALESCE(current_setting('app.role', true), '') IN ('', 'SYSTEM', 'CDPO', 'DPO')
        )
        WITH CHECK (
            COALESCE(current_setting('app.role', true), '') IN ('', 'SYSTEM', 'CDPO')
        )
        """
    )
    op.execute(
        """
        CREATE POLICY rls_incentive_approvals_access ON clinical_core.incentive_approvals
        FOR ALL
        USING (
            COALESCE(current_setting('app.role', true), '') IN ('', 'SYSTEM', 'CDPO', 'DPO')
        )
        WITH CHECK (
            COALESCE(current_setting('app.role', true), '') IN ('', 'SYSTEM', 'CDPO')
        )
        """
    )
    op.execute(
        """
        CREATE POLICY rls_security_incidents_access ON clinical_core.security_incidents
        FOR ALL
        USING (
            COALESCE(current_setting('app.role', true), '') IN ('', 'SYSTEM', 'CDPO', 'DPO')
        )
        WITH CHECK (
            COALESCE(current_setting('app.role', true), '') IN ('', 'SYSTEM', 'DPO')
        )
        """
    )
    op.execute(
        """
        CREATE POLICY rls_immunization_records_access ON clinical_core.immunization_records
        FOR ALL
        USING (
            COALESCE(current_setting('app.role', true), '') IN ('', 'SYSTEM')
            OR (
                current_setting('app.role', true) = 'BENEFICIARY'
                AND EXISTS (
                    SELECT 1 FROM clinical_core.household_members hm
                    WHERE hm.account_id = current_setting('app.scope_id', true)
                      AND hm.pseudonym_id = clinical_core.immunization_records.pseudonym_id
                )
            )
            OR (
                current_setting('app.role', true) = 'AWW'
                AND awc_id = current_setting('app.scope_id', true)
            )
            OR current_setting('app.role', true) IN ('ASHA', 'SUPERVISOR', 'CDPO', 'PHC_MO', 'DPO')
        )
        WITH CHECK (
            COALESCE(current_setting('app.role', true), '') IN ('', 'SYSTEM')
            OR current_setting('app.role', true) IN ('AWW', 'ASHA', 'SUPERVISOR', 'CDPO', 'PHC_MO')
        )
        """
    )


def downgrade() -> None:
    for table in reversed(_TABLES):
        op.execute(f"DROP POLICY IF EXISTS rls_{table}_access ON clinical_core.{table}")
        op.execute(f"ALTER TABLE clinical_core.{table} NO FORCE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE clinical_core.{table} DISABLE ROW LEVEL SECURITY")
    op.drop_table("immunization_records", schema="clinical_core")
    op.drop_table("security_incidents", schema="clinical_core")
    op.drop_table("incentive_approvals", schema="clinical_core")
    op.drop_table("cdpo_watch_actions", schema="clinical_core")
    op.drop_table("awc_directory", schema="clinical_core")
