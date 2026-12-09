"""Add persistent otp_challenges table for auth, consent, and handover OTPs.

Revision ID: 0009_otp_challenges
Revises: 0008_phase4_governance
Create Date: 2026-12-09
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "0009_otp_challenges"
down_revision: Union[str, Sequence[str], None] = "0008_phase4_governance"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "otp_challenges",
        sa.Column("challenge_id", sa.String(), primary_key=True),
        sa.Column("purpose", sa.String(), nullable=False),
        sa.Column("ref_id", sa.String(), nullable=False),
        sa.Column("beneficiary_id", sa.String(), nullable=True),
        sa.Column("target_phone", sa.String(), nullable=True),
        sa.Column("code", sa.String(length=12), nullable=True),
        sa.Column("otp_hash", sa.String(), nullable=False),
        sa.Column(
            "payload_json",
            postgresql.JSONB(),
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
        sa.Column("requested_by_awc", sa.String(), nullable=True),
        sa.Column("attempts", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("consumed_at", sa.DateTime(timezone=True), nullable=True),
        schema="clinical_core",
    )
    op.create_index("ix_otp_challenges_purpose", "otp_challenges", ["purpose"], schema="clinical_core")
    op.create_index("ix_otp_challenges_ref_id", "otp_challenges", ["ref_id"], schema="clinical_core")
    op.create_index("ix_otp_challenges_beneficiary_id", "otp_challenges", ["beneficiary_id"], schema="clinical_core")
    op.create_index("ix_otp_challenges_target_phone", "otp_challenges", ["target_phone"], schema="clinical_core")
    op.create_index("ix_otp_challenges_expires_at", "otp_challenges", ["expires_at"], schema="clinical_core")


def downgrade() -> None:
    for idx in (
        "ix_otp_challenges_expires_at",
        "ix_otp_challenges_target_phone",
        "ix_otp_challenges_beneficiary_id",
        "ix_otp_challenges_ref_id",
        "ix_otp_challenges_purpose",
    ):
        op.drop_index(idx, table_name="otp_challenges", schema="clinical_core")
    op.drop_table("otp_challenges", schema="clinical_core")
