"""Add handover anti-collusion and Splink review queue indexes.

Revision ID: 0004_dev_a_handover_splink
Revises: 0003_dev_a_case_idempotency
Create Date: 2026-11-27 17:00:00.000000
"""

from typing import Sequence, Union
from alembic import op

revision: str = "0004_dev_a_handover_splink"
down_revision: Union[str, Sequence[str], None] = "0003_dev_a_case_idempotency"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_index(
        "ix_handover_events_status_initiated",
        "handover_events",
        ["status", "initiated_at"],
        unique=False,
        schema="clinical_core",
    )
    op.create_index(
        "ix_handover_events_aww_path_captured",
        "handover_events",
        ["aww_user_id", "verification_path", "captured_at_device_utc"],
        unique=False,
        schema="clinical_core",
    )
    op.create_index(
        "ix_handover_events_ack_token_hash",
        "handover_events",
        ["ack_token_hash"],
        unique=False,
        schema="clinical_core",
    )
    op.create_index(
        "ix_splink_review_queue_status_pair",
        "splink_review_queue",
        ["status", "left_pseudonym_id", "right_pseudonym_id"],
        unique=False,
        schema="clinical_core",
    )


def downgrade() -> None:
    op.drop_index(
        "ix_splink_review_queue_status_pair",
        table_name="splink_review_queue",
        schema="clinical_core",
        if_exists=True,
    )
    op.drop_index(
        "ix_handover_events_ack_token_hash",
        table_name="handover_events",
        schema="clinical_core",
        if_exists=True,
    )
    op.drop_index(
        "ix_handover_events_aww_path_captured",
        table_name="handover_events",
        schema="clinical_core",
        if_exists=True,
    )
    op.drop_index(
        "ix_handover_events_status_initiated",
        table_name="handover_events",
        schema="clinical_core",
        if_exists=True,
    )
