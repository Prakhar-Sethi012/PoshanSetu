"""Phase 2 clinical continuity, ASHA/Doctor persistence, and media storage.

Revision ID: 0006_phase2_clinical_continuity
Revises: 0005_phase1_core_parity
Create Date: 2026-12-06 09:05:00.000000
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "0006_phase2_clinical_continuity"
down_revision: Union[str, Sequence[str], None] = "0005_phase1_core_parity"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

_PHASE2_RLS_TABLES: tuple[str, ...] = (
    "media_objects",
    "asha_visits",
    "maternal_anc_visits",
    "anc_interventions",
    "vhsnd_mobilizations",
    "frontline_flags",
    "community_muac_screenings",
)


def upgrade() -> None:
    # -------------------------------------------------------------------------
    # 1. Column additions to clinical_core.cases and clinical_core.maternal_profiles
    # -------------------------------------------------------------------------
    op.add_column("cases", sa.Column("nrc_facility_id", sa.String(), nullable=True), schema="clinical_core")
    op.add_column("cases", sa.Column("nrc_admission_date", sa.Date(), nullable=True), schema="clinical_core")
    op.add_column(
        "cases",
        sa.Column("cmam_regimen_json", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        schema="clinical_core",
    )
    op.add_column("cases", sa.Column("cmam_next_followup_at", sa.DateTime(timezone=True), nullable=True), schema="clinical_core")
    op.add_column(
        "cases",
        sa.Column("triage_complications_json", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        schema="clinical_core",
    )
    op.add_column("cases", sa.Column("triage_oedema_grade", sa.String(), nullable=True), schema="clinical_core")
    op.add_column("cases", sa.Column("triage_appetite_passed", sa.Boolean(), nullable=True), schema="clinical_core")
    op.add_column("cases", sa.Column("counter_referral_note", sa.Text(), nullable=True), schema="clinical_core")
    op.add_column("cases", sa.Column("counter_referral_feeding_plan", sa.Text(), nullable=True), schema="clinical_core")
    op.add_column("cases", sa.Column("counter_referral_signed_by", sa.String(), nullable=True), schema="clinical_core")
    op.add_column("cases", sa.Column("counter_referral_signed_at", sa.DateTime(timezone=True), nullable=True), schema="clinical_core")
    op.add_column("cases", sa.Column("escort_status", sa.String(), nullable=True), schema="clinical_core")
    op.add_column("cases", sa.Column("escort_barrier_reason", sa.String(), nullable=True), schema="clinical_core")
    op.add_column("cases", sa.Column("escort_notes", sa.Text(), nullable=True), schema="clinical_core")
    op.add_column("cases", sa.Column("escort_updated_at", sa.DateTime(timezone=True), nullable=True), schema="clinical_core")

    op.add_column(
        "maternal_profiles",
        sa.Column("status", sa.String(), nullable=False, server_default=sa.text("'PREGNANT'")),
        schema="clinical_core",
    )
    op.add_column("maternal_profiles", sa.Column("delivery_date", sa.Date(), nullable=True), schema="clinical_core")
    op.add_column("maternal_profiles", sa.Column("miscarriage_date", sa.Date(), nullable=True), schema="clinical_core")
    op.add_column("maternal_profiles", sa.Column("outcome_notes", sa.Text(), nullable=True), schema="clinical_core")
    op.add_column("maternal_profiles", sa.Column("last_bp_mmhg", sa.String(), nullable=True), schema="clinical_core")
    op.add_column(
        "maternal_profiles",
        sa.Column("hypertension_flag", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        schema="clinical_core",
    )
    op.add_column("maternal_profiles", sa.Column("photo_object_id", sa.String(), nullable=True), schema="clinical_core")

    # -------------------------------------------------------------------------
    # 2. New Phase 2 tables in clinical_core
    # -------------------------------------------------------------------------
    op.create_table(
        "media_objects",
        sa.Column("media_id", sa.String(), primary_key=True),
        sa.Column("owner_user_id", sa.String(), nullable=False),
        sa.Column("pseudonym_id", sa.String(), nullable=True),
        sa.Column("entity_type", sa.String(), nullable=False),
        sa.Column("entity_id", sa.String(), nullable=False),
        sa.Column("purpose", sa.String(), nullable=False),
        sa.Column("storage_uri", sa.String(), nullable=False),
        sa.Column("content_type", sa.String(), nullable=False),
        sa.Column("byte_size", sa.Integer(), nullable=False),
        sa.Column("sha256", sa.String(64), nullable=False),
        sa.Column("gps_lat", sa.Float(), nullable=True),
        sa.Column("gps_lon", sa.Float(), nullable=True),
        sa.Column("captured_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        schema="clinical_core",
    )
    op.create_index("ix_media_objects_entity", "media_objects", ["entity_type", "entity_id"], schema="clinical_core")

    op.create_table(
        "asha_visits",
        sa.Column("asha_visit_id", sa.String(), primary_key=True),
        sa.Column("pseudonym_id", sa.String(), nullable=True),
        sa.Column(
            "case_id",
            sa.String(),
            sa.ForeignKey("clinical_core.cases.case_id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("awc_id", sa.String(), nullable=False),
        sa.Column("village_lgd_code", sa.String(), nullable=False),
        sa.Column("visit_type", sa.String(), nullable=False),
        sa.Column("day_offset", sa.Integer(), nullable=True),
        sa.Column("due_date", sa.Date(), nullable=False),
        sa.Column("status", sa.String(), nullable=False, server_default=sa.text("'DUE'")),
        sa.Column("vitals_json", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("breastfeeding_ok", sa.Boolean(), nullable=True),
        sa.Column("cord_care_ok", sa.Boolean(), nullable=True),
        sa.Column("danger_signs_json", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("pnc_danger_signs_json", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("ifa_adherence", sa.String(), nullable=True),
        sa.Column("clinical_flags_json", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("urgent_phc_referred", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("asha_user_id", sa.String(), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        schema="clinical_core",
    )
    op.create_index("ix_asha_visits_scope_status", "asha_visits", ["awc_id", "village_lgd_code", "status"], schema="clinical_core")

    op.create_table(
        "maternal_anc_visits",
        sa.Column("anc_visit_id", sa.String(), primary_key=True),
        sa.Column(
            "mother_pseudonym_id",
            sa.String(),
            sa.ForeignKey("clinical_core.maternal_profiles.mother_pseudonym_id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("awc_id", sa.String(), nullable=False),
        sa.Column("visit_date", sa.Date(), nullable=False),
        sa.Column("gestational_week", sa.Integer(), nullable=True),
        sa.Column("hb_g_dl", sa.Float(), nullable=True),
        sa.Column("weight_kg", sa.Float(), nullable=True),
        sa.Column("bp_mmhg", sa.String(), nullable=True),
        sa.Column("ifa_compliant", sa.Boolean(), nullable=True),
        sa.Column("danger_signs_json", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("photo_object_id", sa.String(), nullable=True),
        sa.Column("recorded_by", sa.String(), nullable=False),
        sa.Column("recorded_role", sa.String(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        schema="clinical_core",
    )
    op.create_index("ix_maternal_anc_visits_mother", "maternal_anc_visits", ["mother_pseudonym_id", "visit_date"], schema="clinical_core")

    op.create_table(
        "anc_interventions",
        sa.Column("intervention_id", sa.String(), primary_key=True),
        sa.Column(
            "mother_pseudonym_id",
            sa.String(),
            sa.ForeignKey("clinical_core.maternal_profiles.mother_pseudonym_id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("awc_id", sa.String(), nullable=False),
        sa.Column("phc_id", sa.String(), nullable=False),
        sa.Column("gestational_week", sa.Integer(), nullable=True),
        sa.Column("hb_g_dl", sa.Float(), nullable=True),
        sa.Column("bp_mmhg", sa.String(), nullable=True),
        sa.Column("hypertension_flag", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("action", sa.String(), nullable=False),
        sa.Column("clearance_status", sa.String(), nullable=False),
        sa.Column("doctor_user_id", sa.String(), nullable=True),
        sa.Column("note", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        schema="clinical_core",
    )
    op.create_index("ix_anc_interventions_phc_status", "anc_interventions", ["phc_id", "clearance_status"], schema="clinical_core")

    op.create_table(
        "vhsnd_mobilizations",
        sa.Column("mobilization_id", sa.String(), primary_key=True),
        sa.Column("session_month", sa.String(7), nullable=False),
        sa.Column("awc_id", sa.String(), nullable=False),
        sa.Column("village_lgd_code", sa.String(), nullable=False),
        sa.Column("pseudonym_id", sa.String(), nullable=False),
        sa.Column("due_category", sa.String(), nullable=False),
        sa.Column("due_detail", sa.String(), nullable=True),
        sa.Column("mobilized", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("mobilized_by", sa.String(), nullable=True),
        sa.Column("mobilized_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        schema="clinical_core",
    )
    op.create_index("ix_vhsnd_mobilizations_month_awc", "vhsnd_mobilizations", ["session_month", "awc_id"], schema="clinical_core")

    op.create_table(
        "frontline_flags",
        sa.Column("flag_id", sa.String(), primary_key=True),
        sa.Column("flag_type", sa.String(), nullable=False),
        sa.Column("awc_id", sa.String(), nullable=False),
        sa.Column("village_lgd_code", sa.String(), nullable=False),
        sa.Column("pseudonym_id", sa.String(), nullable=True),
        sa.Column("mother_name", sa.String(), nullable=True),
        sa.Column("husband_name", sa.String(), nullable=True),
        sa.Column("event_date", sa.Date(), nullable=False),
        sa.Column("birth_weight_kg", sa.Float(), nullable=True),
        sa.Column("muac_cm", sa.Float(), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("urgent", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("status", sa.String(), nullable=False, server_default=sa.text("'OPEN'")),
        sa.Column("flagged_by", sa.String(), nullable=False),
        sa.Column("acknowledged_by", sa.String(), nullable=True),
        sa.Column("acknowledged_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        schema="clinical_core",
    )
    op.create_index("ix_frontline_flags_awc_status", "frontline_flags", ["awc_id", "status"], schema="clinical_core")

    op.create_table(
        "community_muac_screenings",
        sa.Column("screening_id", sa.String(), primary_key=True),
        sa.Column(
            "pseudonym_id",
            sa.String(),
            sa.ForeignKey("clinical_core.beneficiaries.pseudonym_id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("awc_id", sa.String(), nullable=False),
        sa.Column("village_lgd_code", sa.String(), nullable=False),
        sa.Column("muac_cm", sa.Float(), nullable=False),
        sa.Column("band", sa.String(), nullable=False),
        sa.Column(
            "urgent_flag_id",
            sa.String(),
            sa.ForeignKey("clinical_core.frontline_flags.flag_id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("screened_by", sa.String(), nullable=False),
        sa.Column("screened_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        schema="clinical_core",
    )
    op.create_index("ix_community_muac_screenings_pid", "community_muac_screenings", ["pseudonym_id", "screened_at"], schema="clinical_core")

    # -------------------------------------------------------------------------
    # 3. RLS Policies on Phase 2 clinical_core tables
    # -------------------------------------------------------------------------
    for tbl in _PHASE2_RLS_TABLES:
        op.execute(f"ALTER TABLE clinical_core.{tbl} ENABLE ROW LEVEL SECURITY;")
        op.execute(f"ALTER TABLE clinical_core.{tbl} FORCE ROW LEVEL SECURITY;")

    op.execute(
        """
        CREATE POLICY rls_media_objects_access ON clinical_core.media_objects
        FOR ALL
        USING (
            COALESCE(current_setting('app.role', true), '') IN ('', 'SYSTEM')
            OR (
                current_setting('app.role', true) NOT IN ('DPO', 'CDPO')
                AND (
                    pseudonym_id IS NULL
                    OR EXISTS (
                        SELECT 1 FROM clinical_core.beneficiaries b
                        WHERE b.pseudonym_id = clinical_core.media_objects.pseudonym_id
                    )
                )
            )
            OR (
                current_setting('app.role', true) IN ('DPO', 'CDPO')
                AND purpose IN ('CENTRE_OPEN', 'GRIEVANCE')
            )
        )
        WITH CHECK (
            COALESCE(current_setting('app.role', true), '') IN ('', 'SYSTEM')
            OR current_setting('app.role', true) IN ('AWW', 'ASHA', 'SUPERVISOR', 'PHC_MO', 'CDPO')
        );
        """
    )

    for tbl in ("asha_visits", "vhsnd_mobilizations", "frontline_flags"):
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
                    current_setting('app.role', true) = 'ASHA'
                    AND village_lgd_code = current_setting('app.scope_id', true)
                )
                OR (
                    current_setting('app.role', true) IN ('SUPERVISOR', 'CDPO', 'PHC_MO')
                    AND EXISTS (
                        SELECT 1 FROM clinical_core.beneficiaries b
                        WHERE b.awc_id = clinical_core.{tbl}.awc_id
                    )
                )
            )
            WITH CHECK (
                COALESCE(current_setting('app.role', true), '') IN ('', 'SYSTEM')
                OR current_setting('app.role', true) IN ('AWW', 'ASHA', 'SUPERVISOR', 'CDPO', 'PHC_MO')
            );
            """
        )

    for tbl in ("maternal_anc_visits", "anc_interventions"):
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
                    current_setting('app.role', true) IN ('ASHA', 'SUPERVISOR', 'CDPO', 'PHC_MO')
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
        CREATE POLICY rls_community_muac_screenings_access ON clinical_core.community_muac_screenings
        FOR ALL
        USING (
            COALESCE(current_setting('app.role', true), '') IN ('', 'SYSTEM')
            OR (
                current_setting('app.role', true) IN ('AWW', 'ASHA', 'SUPERVISOR', 'CDPO', 'PHC_MO')
                AND EXISTS (
                    SELECT 1 FROM clinical_core.beneficiaries b
                    WHERE b.pseudonym_id = clinical_core.community_muac_screenings.pseudonym_id
                )
            )
        )
        WITH CHECK (
            COALESCE(current_setting('app.role', true), '') IN ('', 'SYSTEM')
            OR (
                current_setting('app.role', true) IN ('AWW', 'ASHA', 'SUPERVISOR', 'CDPO', 'PHC_MO')
                AND EXISTS (
                    SELECT 1 FROM clinical_core.beneficiaries b
                    WHERE b.pseudonym_id = clinical_core.community_muac_screenings.pseudonym_id
                )
            )
        );
        """
    )


def downgrade() -> None:
    op.execute("DROP POLICY IF EXISTS rls_community_muac_screenings_access ON clinical_core.community_muac_screenings;")
    for tbl in ("anc_interventions", "maternal_anc_visits", "frontline_flags", "vhsnd_mobilizations", "asha_visits"):
        op.execute(f"DROP POLICY IF EXISTS rls_{tbl}_access ON clinical_core.{tbl};")
    op.execute("DROP POLICY IF EXISTS rls_media_objects_access ON clinical_core.media_objects;")

    for tbl in reversed(_PHASE2_RLS_TABLES):
        op.execute(f"ALTER TABLE clinical_core.{tbl} NO FORCE ROW LEVEL SECURITY;")
        op.execute(f"ALTER TABLE clinical_core.{tbl} DISABLE ROW LEVEL SECURITY;")

    op.drop_index("ix_community_muac_screenings_pid", table_name="community_muac_screenings", schema="clinical_core")
    op.drop_table("community_muac_screenings", schema="clinical_core")
    op.drop_index("ix_frontline_flags_awc_status", table_name="frontline_flags", schema="clinical_core")
    op.drop_table("frontline_flags", schema="clinical_core")
    op.drop_index("ix_vhsnd_mobilizations_month_awc", table_name="vhsnd_mobilizations", schema="clinical_core")
    op.drop_table("vhsnd_mobilizations", schema="clinical_core")
    op.drop_index("ix_anc_interventions_phc_status", table_name="anc_interventions", schema="clinical_core")
    op.drop_table("anc_interventions", schema="clinical_core")
    op.drop_index("ix_maternal_anc_visits_mother", table_name="maternal_anc_visits", schema="clinical_core")
    op.drop_table("maternal_anc_visits", schema="clinical_core")
    op.drop_index("ix_asha_visits_scope_status", table_name="asha_visits", schema="clinical_core")
    op.drop_table("asha_visits", schema="clinical_core")
    op.drop_index("ix_media_objects_entity", table_name="media_objects", schema="clinical_core")
    op.drop_table("media_objects", schema="clinical_core")

    for col in (
        "photo_object_id",
        "hypertension_flag",
        "last_bp_mmhg",
        "outcome_notes",
        "miscarriage_date",
        "delivery_date",
        "status",
    ):
        op.drop_column("maternal_profiles", col, schema="clinical_core")

    for col in (
        "escort_updated_at",
        "escort_notes",
        "escort_barrier_reason",
        "escort_status",
        "counter_referral_signed_at",
        "counter_referral_signed_by",
        "counter_referral_feeding_plan",
        "counter_referral_note",
        "triage_appetite_passed",
        "triage_oedema_grade",
        "triage_complications_json",
        "cmam_next_followup_at",
        "cmam_regimen_json",
        "nrc_admission_date",
        "nrc_facility_id",
    ):
        op.drop_column("cases", col, schema="clinical_core")
