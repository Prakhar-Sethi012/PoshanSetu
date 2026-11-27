"""Add case_events transition idempotency and Case/Watchdog performance indexes.

Revision ID: 0003_dev_a_case_idempotency
Revises: 0002_dev_a_rls_and_constraints
Create Date: 2026-11-27 12:00:00.000000
"""

from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = "0003_dev_a_case_idempotency"
down_revision: Union[str, Sequence[str], None] = "0002_dev_a_rls_and_constraints"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "case_events",
        sa.Column("transition_key", sa.String(128), nullable=True),
        schema="clinical_core",
    )
    op.create_index(
        "uq_case_events_idempotent_transition",
        "case_events",
        ["case_id", "to_status", "transition_key"],
        unique=True,
        schema="clinical_core",
        postgresql_where=sa.text("transition_key IS NOT NULL"),
    )
    op.create_index(
        "ix_cases_status_sla_due",
        "cases",
        ["status", "sla_due_at"],
        unique=False,
        schema="clinical_core",
    )
    op.create_index(
        "ix_cases_phc_express_overflow",
        "cases",
        ["phc_id", "is_express_lane", "is_overflow_queue"],
        unique=False,
        schema="clinical_core",
    )
    op.create_index(
        "ix_post_discharge_tasks_status_due",
        "post_discharge_tasks",
        ["status", "due_at"],
        unique=False,
        schema="clinical_core",
    )


def downgrade() -> None:
    op.drop_index(
        "ix_post_discharge_tasks_status_due",
        table_name="post_discharge_tasks",
        schema="clinical_core",
        if_exists=True,
    )
    op.drop_index(
        "ix_cases_phc_express_overflow",
        table_name="cases",
        schema="clinical_core",
        if_exists=True,
    )
    op.drop_index(
        "ix_cases_status_sla_due",
        table_name="cases",
        schema="clinical_core",
        if_exists=True,
    )
    op.drop_index(
        "uq_case_events_idempotent_transition",
        table_name="case_events",
        schema="clinical_core",
        if_exists=True,
    )
    op.drop_column("case_events", "transition_key", schema="clinical_core")
