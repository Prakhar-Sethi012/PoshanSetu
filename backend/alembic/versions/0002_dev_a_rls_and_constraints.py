"""Enable PostgreSQL Row-Level Security (RLS) on Dev A tables.

Revision ID: 0002_dev_a_rls_and_constraints
Revises: 0001_initial_schema
Create Date: 2026-11-27 00:00:00.000000
"""

from typing import Sequence, Union
from alembic import op

revision: str = "0002_dev_a_rls_and_constraints"
down_revision: Union[str, Sequence[str], None] = "0001_initial_schema"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

_RLS_TABLES: tuple[tuple[str, str], ...] = (
    ("clinical_core", "beneficiaries"),
    ("clinical_core", "cases"),
    ("clinical_core", "handover_events"),
    ("pii_vault", "beneficiary_pii"),
    ("pii_vault", "guardian_contacts"),
    ("pii_vault", "consent_grants"),
)


def upgrade() -> None:
    for schema, table in _RLS_TABLES:
        op.execute(f"ALTER TABLE {schema}.{table} ENABLE ROW LEVEL SECURITY;")
        op.execute(f"ALTER TABLE {schema}.{table} FORCE ROW LEVEL SECURITY;")

    # 1. clinical_core.beneficiaries
    op.execute(
        """
        CREATE POLICY rls_beneficiaries_access ON clinical_core.beneficiaries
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
                current_setting('app.role', true) = 'SUPERVISOR'
                AND sector_id = current_setting('app.scope_id', true)
            )
            OR (
                current_setting('app.role', true) = 'CDPO'
                AND block_id = current_setting('app.scope_id', true)
            )
            OR (
                current_setting('app.role', true) = 'PHC_MO'
                AND EXISTS (
                    SELECT 1 FROM clinical_core.cases c
                    WHERE c.pseudonym_id = clinical_core.beneficiaries.pseudonym_id
                      AND c.phc_id = current_setting('app.scope_id', true)
                )
            )
        )
        WITH CHECK (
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
                current_setting('app.role', true) = 'SUPERVISOR'
                AND sector_id = current_setting('app.scope_id', true)
            )
            OR (
                current_setting('app.role', true) = 'CDPO'
                AND block_id = current_setting('app.scope_id', true)
            )
        );
        """
    )

    # 2. clinical_core.cases
    op.execute(
        """
        CREATE POLICY rls_cases_access ON clinical_core.cases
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
                current_setting('app.role', true) = 'SUPERVISOR'
                AND sector_id = current_setting('app.scope_id', true)
            )
            OR (
                current_setting('app.role', true) = 'CDPO'
                AND block_id = current_setting('app.scope_id', true)
            )
            OR (
                current_setting('app.role', true) = 'PHC_MO'
                AND phc_id = current_setting('app.scope_id', true)
            )
        )
        WITH CHECK (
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
                current_setting('app.role', true) = 'SUPERVISOR'
                AND sector_id = current_setting('app.scope_id', true)
            )
            OR (
                current_setting('app.role', true) = 'CDPO'
                AND block_id = current_setting('app.scope_id', true)
            )
            OR (
                current_setting('app.role', true) = 'PHC_MO'
                AND phc_id = current_setting('app.scope_id', true)
            )
        );
        """
    )

    # 3. clinical_core.handover_events
    op.execute(
        """
        CREATE POLICY rls_handover_events_access ON clinical_core.handover_events
        FOR ALL
        USING (
            COALESCE(current_setting('app.role', true), '') IN ('', 'SYSTEM')
            OR (
                current_setting('app.role', true) = 'AWW'
                AND awc_id = current_setting('app.scope_id', true)
            )
            OR (
                current_setting('app.role', true) IN ('ASHA', 'SUPERVISOR', 'CDPO')
                AND EXISTS (
                    SELECT 1 FROM clinical_core.beneficiaries b
                    WHERE b.pseudonym_id = clinical_core.handover_events.pseudonym_id
                )
            )
        )
        WITH CHECK (
            COALESCE(current_setting('app.role', true), '') IN ('', 'SYSTEM')
            OR (
                current_setting('app.role', true) = 'AWW'
                AND awc_id = current_setting('app.scope_id', true)
            )
            OR (
                current_setting('app.role', true) IN ('ASHA', 'SUPERVISOR', 'CDPO')
                AND EXISTS (
                    SELECT 1 FROM clinical_core.beneficiaries b
                    WHERE b.pseudonym_id = clinical_core.handover_events.pseudonym_id
                )
            )
        );
        """
    )

    # 4. pii_vault.beneficiary_pii (CDPO and DPO strictly denied at DB layer)
    op.execute(
        """
        CREATE POLICY rls_beneficiary_pii_access ON pii_vault.beneficiary_pii
        FOR ALL
        USING (
            COALESCE(current_setting('app.role', true), '') IN ('', 'SYSTEM')
            OR (
                current_setting('app.role', true) IN ('AWW', 'ASHA', 'SUPERVISOR')
                AND EXISTS (
                    SELECT 1 FROM clinical_core.beneficiaries b
                    WHERE b.pseudonym_id = pii_vault.beneficiary_pii.pseudonym_id
                )
            )
            OR (
                current_setting('app.role', true) = 'PHC_MO'
                AND EXISTS (
                    SELECT 1 FROM pii_vault.consent_grants cg
                    WHERE cg.pseudonym_id = pii_vault.beneficiary_pii.pseudonym_id
                      AND cg.status = 'ACTIVE'
                      AND cg.phc_referral_sharing = TRUE
                )
                AND EXISTS (
                    SELECT 1 FROM clinical_core.cases c
                    WHERE c.pseudonym_id = pii_vault.beneficiary_pii.pseudonym_id
                      AND c.phc_id = current_setting('app.scope_id', true)
                )
            )
        )
        WITH CHECK (
            COALESCE(current_setting('app.role', true), '') IN ('', 'SYSTEM')
            OR (
                current_setting('app.role', true) IN ('AWW', 'ASHA', 'SUPERVISOR')
                AND EXISTS (
                    SELECT 1 FROM clinical_core.beneficiaries b
                    WHERE b.pseudonym_id = pii_vault.beneficiary_pii.pseudonym_id
                )
            )
        );
        """
    )

    # 5. pii_vault.guardian_contacts (CDPO and DPO strictly denied at DB layer)
    op.execute(
        """
        CREATE POLICY rls_guardian_contacts_access ON pii_vault.guardian_contacts
        FOR ALL
        USING (
            COALESCE(current_setting('app.role', true), '') IN ('', 'SYSTEM')
            OR (
                current_setting('app.role', true) IN ('AWW', 'ASHA', 'SUPERVISOR')
                AND EXISTS (
                    SELECT 1 FROM clinical_core.beneficiaries b
                    WHERE b.pseudonym_id = pii_vault.guardian_contacts.pseudonym_id
                )
            )
            OR (
                current_setting('app.role', true) = 'PHC_MO'
                AND EXISTS (
                    SELECT 1 FROM pii_vault.consent_grants cg
                    WHERE cg.pseudonym_id = pii_vault.guardian_contacts.pseudonym_id
                      AND cg.status = 'ACTIVE'
                      AND cg.phc_referral_sharing = TRUE
                )
                AND EXISTS (
                    SELECT 1 FROM clinical_core.cases c
                    WHERE c.pseudonym_id = pii_vault.guardian_contacts.pseudonym_id
                      AND c.phc_id = current_setting('app.scope_id', true)
                )
            )
        )
        WITH CHECK (
            COALESCE(current_setting('app.role', true), '') IN ('', 'SYSTEM')
            OR (
                current_setting('app.role', true) IN ('AWW', 'ASHA', 'SUPERVISOR')
                AND EXISTS (
                    SELECT 1 FROM clinical_core.beneficiaries b
                    WHERE b.pseudonym_id = pii_vault.guardian_contacts.pseudonym_id
                )
            )
        );
        """
    )

    # 6. pii_vault.consent_grants (scoped for AWW/ASHA/SUPERVISOR/CDPO/PHC_MO + SYSTEM; deny DPO)
    op.execute(
        """
        CREATE POLICY rls_consent_grants_access ON pii_vault.consent_grants
        FOR ALL
        USING (
            COALESCE(current_setting('app.role', true), '') IN ('', 'SYSTEM')
            OR (
                current_setting('app.role', true) IN ('AWW', 'ASHA', 'SUPERVISOR', 'CDPO', 'PHC_MO')
                AND EXISTS (
                    SELECT 1 FROM clinical_core.beneficiaries b
                    WHERE b.pseudonym_id = pii_vault.consent_grants.pseudonym_id
                )
            )
        )
        WITH CHECK (
            COALESCE(current_setting('app.role', true), '') IN ('', 'SYSTEM')
            OR (
                current_setting('app.role', true) IN ('AWW', 'ASHA', 'SUPERVISOR', 'CDPO', 'PHC_MO')
                AND EXISTS (
                    SELECT 1 FROM clinical_core.beneficiaries b
                    WHERE b.pseudonym_id = pii_vault.consent_grants.pseudonym_id
                )
            )
        );
        """
    )


def downgrade() -> None:
    op.execute("DROP POLICY IF EXISTS rls_consent_grants_access ON pii_vault.consent_grants;")
    op.execute("DROP POLICY IF EXISTS rls_guardian_contacts_access ON pii_vault.guardian_contacts;")
    op.execute("DROP POLICY IF EXISTS rls_beneficiary_pii_access ON pii_vault.beneficiary_pii;")
    op.execute("DROP POLICY IF EXISTS rls_handover_events_access ON clinical_core.handover_events;")
    op.execute("DROP POLICY IF EXISTS rls_cases_access ON clinical_core.cases;")
    op.execute("DROP POLICY IF EXISTS rls_beneficiaries_access ON clinical_core.beneficiaries;")

    for schema, table in reversed(_RLS_TABLES):
        op.execute(f"ALTER TABLE {schema}.{table} NO FORCE ROW LEVEL SECURITY;")
        op.execute(f"ALTER TABLE {schema}.{table} DISABLE ROW LEVEL SECURITY;")
