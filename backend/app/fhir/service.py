from typing import Any

from fastapi import HTTPException
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.cases.models import CaseEvent, CaseRecord, MeasurementReadOnly, PostDischargeTask
from app.consent.service import active_consent_filters
from app.fhir.builder import build_discharge_bundle, build_referral_bundle
from app.identity.models import AbhaToken, Beneficiary, ConsentGrant
from app.shared import clock
from app.shared.audit_stub import log_audit_event
from app.shared.auth_stub import Principal, apply_rls_context, set_system_rls_context
from app.shared.enums import QualityStatus, Role


class FhirService:
    async def _authorize_and_fetch_case_bundle_inputs(
        self,
        db: AsyncSession,
        principal: Principal,
        case_id: str,
    ) -> tuple[CaseRecord, Beneficiary, ConsentGrant, AbhaToken | None, MeasurementReadOnly | None]:
        if principal.role == Role.DPO:
            raise HTTPException(
                status_code=403,
                detail="DPO role is not permitted to export individual FHIR bundles",
            )

        await apply_rls_context(db, principal)
        case = await db.scalar(select(CaseRecord).where(CaseRecord.case_id == case_id))
        if case is None:
            raise HTTPException(status_code=404, detail="Case not found or outside RLS scope")

        await set_system_rls_context(db)
        consent = await db.scalar(
            select(ConsentGrant)
            .where(
                ConsentGrant.pseudonym_id == case.pseudonym_id,
                ConsentGrant.phc_referral_sharing.is_(True),
                *active_consent_filters(clock.get_now()),
            )
            .order_by(ConsentGrant.granted_at.desc())
            .limit(1)
        )
        if consent is None:
            raise HTTPException(
                status_code=403,
                detail="Active phc_referral_sharing consent required for FHIR export",
            )

        beneficiary = await db.scalar(
            select(Beneficiary).where(Beneficiary.pseudonym_id == case.pseudonym_id)
        )
        if beneficiary is None:
            raise HTTPException(status_code=404, detail="Beneficiary not found")

        abha_token: AbhaToken | None = None
        if consent.abdm_record_sync:
            abha_token = await db.scalar(
                select(AbhaToken)
                .where(AbhaToken.pseudonym_id == case.pseudonym_id)
                .order_by(AbhaToken.created_at.desc())
                .limit(1)
            )

        latest_valid_meas = await db.scalar(
            select(MeasurementReadOnly)
            .where(
                MeasurementReadOnly.pseudonym_id == case.pseudonym_id,
                MeasurementReadOnly.quality_status == QualityStatus.VALID.value,
            )
            .order_by(
                MeasurementReadOnly.measurement_date.desc(),
                MeasurementReadOnly.ingested_at.desc(),
            )
            .limit(1)
        )

        return case, beneficiary, consent, abha_token, latest_valid_meas

    async def get_referral_bundle(
        self,
        db: AsyncSession,
        principal: Principal,
        case_id: str,
    ) -> dict[str, Any]:
        (
            case,
            beneficiary,
            consent,
            abha_token,
            latest_valid_meas,
        ) = await self._authorize_and_fetch_case_bundle_inputs(db, principal, case_id)

        clinical_eval_summary: dict[str, Any] | None = None
        if latest_valid_meas is None:
            eval_row = (
                await db.execute(
                    text(
                        "SELECT tier1_flags_json, care_level FROM clinical_core.clinical_evaluations "
                        "WHERE pseudonym_id = :pid ORDER BY evaluated_at DESC LIMIT 1"
                    ),
                    {"pid": case.pseudonym_id},
                )
            ).first()
            if eval_row is not None:
                clinical_eval_summary = {
                    "tier1_flags_json": eval_row[0],
                    "care_level": eval_row[1],
                }

        now = clock.get_now()
        bundle_json = build_referral_bundle(
            case=case,
            beneficiary=beneficiary,
            consent=consent,
            abha_token=abha_token,
            measurement=latest_valid_meas,
            clinical_eval_summary=clinical_eval_summary,
            now=now,
        )

        await log_audit_event(
            db,
            actor_id=principal.user_id,
            action="FHIR_REFERRAL_BUNDLE_EXPORTED",
            target_id=case.case_id,
            payload={
                "pseudonym_id": case.pseudonym_id,
                "consent_id": consent.consent_id,
                "abdm_record_sync": consent.abdm_record_sync,
                "measurement_id": latest_valid_meas.measurement_id if latest_valid_meas else None,
            },
        )
        await db.commit()
        return bundle_json

    async def get_discharge_bundle(
        self,
        db: AsyncSession,
        principal: Principal,
        case_id: str,
    ) -> dict[str, Any]:
        (
            case,
            beneficiary,
            consent,
            abha_token,
            latest_valid_meas,
        ) = await self._authorize_and_fetch_case_bundle_inputs(db, principal, case_id)

        tasks = list(
            (
                await db.scalars(
                    select(PostDischargeTask)
                    .where(PostDischargeTask.case_id == case.case_id)
                    .order_by(PostDischargeTask.day_offset.asc())
                )
            ).all()
        )
        discharge_ev = await db.scalar(
            select(CaseEvent)
            .where(CaseEvent.case_id == case.case_id)
            .order_by(CaseEvent.created_at.desc())
            .limit(1)
        )

        now = clock.get_now()
        bundle_json = build_discharge_bundle(
            case=case,
            beneficiary=beneficiary,
            consent=consent,
            abha_token=abha_token,
            latest_measurement=latest_valid_meas,
            post_discharge_tasks=tasks,
            discharge_notes=discharge_ev.notes if discharge_ev else None,
            now=now,
        )

        await log_audit_event(
            db,
            actor_id=principal.user_id,
            action="FHIR_DISCHARGE_BUNDLE_EXPORTED",
            target_id=case.case_id,
            payload={
                "pseudonym_id": case.pseudonym_id,
                "consent_id": consent.consent_id,
                "task_count": len(tasks),
            },
        )
        await db.commit()
        return bundle_json
