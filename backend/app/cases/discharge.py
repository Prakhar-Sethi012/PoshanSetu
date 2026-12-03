from __future__ import annotations

from datetime import timedelta
from uuid import uuid4

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.cases.fsm import CLOSURE_OUTCOME_TO_STATUS, validate_transition
from app.cases.intake import _resolve_role_owner
from app.cases.models import CaseEvent, CaseRecord, MeasurementReadOnly, PostDischargeTask
from app.cases.projection import (
    OEDEMA_POSITIVE,
    fetch_scoped_case,
    has_text,
    project_case_detail,
)
from app.cases.schemas import (
    CaseCloseRequest,
    CaseDetailProjection,
    CaseDischargeRequest,
    PostDischargeFollowupRequest,
    PostDischargeFollowupResponse,
    PostDischargeTaskItem,
)
from app.cases.triage_controls import apply_express_lane_routing
from app.handovers.qr import sign_referral_slip_qr
from app.notifications.digest import is_life_threatening_emergency
from app.shared import clock
from app.shared.audit_stub import log_audit_event
from app.shared.auth_stub import Principal, set_system_rls_context
from app.shared.enums import (
    POST_DISCHARGE_VISIT_DAYS,
    CareLevel,
    CaseStatus,
    ClinicalFlag,
    ClosureOutcome,
    QualityStatus,
    Role,
)


async def spawn_post_discharge_tasks_for_case(
    db: AsyncSession, case: CaseRecord, *, now=None
) -> list[PostDischargeTask]:
    base_time = now or clock.get_now()
    existing_offsets = set(
        (
            await db.scalars(
                select(PostDischargeTask.day_offset).where(
                    PostDischargeTask.case_id == case.case_id
                )
            )
        ).all()
    )
    created: list[PostDischargeTask] = []
    for day_offset in POST_DISCHARGE_VISIT_DAYS:
        if day_offset in existing_offsets:
            continue
        task = PostDischargeTask(
            task_id=f"pdt-{uuid4().hex[:12]}",
            case_id=case.case_id,
            pseudonym_id=case.pseudonym_id,
            awc_id=case.awc_id,
            day_offset=day_offset,
            due_at=base_time + timedelta(days=day_offset),
            status="SCHEDULED",
        )
        db.add(task)
        created.append(task)
    await db.flush()
    return created


class CaseDischargeService:
    async def discharge_case(
        self,
        db: AsyncSession,
        principal: Principal,
        case_id: str,
        req: CaseDischargeRequest,
    ) -> CaseDetailProjection:
        case = await fetch_scoped_case(db, principal, case_id)
        if req.transition_key:
            existing_event = await db.scalar(
                select(CaseEvent).where(
                    CaseEvent.case_id == case_id,
                    CaseEvent.to_status == CaseStatus.POST_DISCHARGE_FOLLOWUP.value,
                    CaseEvent.transition_key == req.transition_key,
                )
            )
            if existing_event is not None:
                return await project_case_detail(
                    db, principal, case, idempotent_replay=True
                )

        from_status = CaseStatus(case.status)
        validate_transition(from_status, CaseStatus.POST_DISCHARGE_FOLLOWUP)

        now = clock.get_now()
        aww_id = await _resolve_role_owner(
            db,
            Role.AWW,
            awc_id=case.awc_id,
            village_lgd_code=case.village_lgd_code,
            sector_id=case.sector_id,
            block_id=case.block_id,
            phc_id=case.phc_id or "PHC-GDC-01",
        )
        case.admission_weight_kg = req.admission_weight_kg
        case.discharge_weight_kg = req.discharge_weight_kg
        case.target_weight_kg = req.target_weight_kg or round(
            req.admission_weight_kg * 1.15, 3
        )
        case.status = CaseStatus.POST_DISCHARGE_FOLLOWUP.value
        case.owner_role = Role.AWW.value
        case.owner_user_id = aww_id
        case.sla_due_at = now + timedelta(days=POST_DISCHARGE_VISIT_DAYS[0])
        case.is_express_lane = False
        case.is_overflow_queue = False
        case.closed_at = None

        await spawn_post_discharge_tasks_for_case(db, case, now=now)

        db.add(
            CaseEvent(
                event_id=f"ce-{uuid4().hex[:12]}",
                case_id=case.case_id,
                from_status=from_status.value,
                to_status=CaseStatus.POST_DISCHARGE_FOLLOWUP.value,
                actor_id=principal.user_id,
                notes=req.notes or "Discharged to 15/30/45/60-day post-discharge follow-up",
                metadata_json={
                    "admission_weight_kg": case.admission_weight_kg,
                    "discharge_weight_kg": case.discharge_weight_kg,
                    "target_weight_kg": case.target_weight_kg,
                    "visit_days": list(POST_DISCHARGE_VISIT_DAYS),
                },
                transition_key=req.transition_key,
            )
        )
        await log_audit_event(
            db,
            actor_id=principal.user_id,
            action="CASE_DISCHARGED_TO_FOLLOWUP",
            target_id=case.case_id,
            payload={
                "discharge_weight_kg": case.discharge_weight_kg,
                "target_weight_kg": case.target_weight_kg,
            },
        )
        await db.commit()
        return await project_case_detail(db, principal, case)

    async def record_post_discharge_followup(
        self,
        db: AsyncSession,
        principal: Principal,
        case_id: str,
        req: PostDischargeFollowupRequest,
    ) -> PostDischargeFollowupResponse:
        case = await fetch_scoped_case(db, principal, case_id)

        stmt = select(PostDischargeTask).where(PostDischargeTask.case_id == case.case_id)
        if req.task_id:
            stmt = stmt.where(PostDischargeTask.task_id == req.task_id)
        else:
            stmt = stmt.where(PostDischargeTask.day_offset == req.day_offset)
        task = await db.scalar(stmt)
        if task is None:
            raise HTTPException(status_code=404, detail="Post-discharge task not found")

        task.status = "COMPLETED"
        task.completed_measurement_id = req.measurement_id

        weight_dropped = (
            case.discharge_weight_kg is not None
            and req.weight_kg < case.discharge_weight_kg
        )
        relapse_detected = (
            weight_dropped
            or req.oedema_grade.upper() in OEDEMA_POSITIVE
            or bool(req.danger_signs)
        )

        now = clock.get_now()
        routed_express = False
        if relapse_detected:
            from_status = CaseStatus(case.status)
            if from_status != CaseStatus.REFERRED:
                validate_transition(from_status, CaseStatus.REFERRED)

            await set_system_rls_context(db)
            supervisor_id = await _resolve_role_owner(
                db,
                Role.SUPERVISOR,
                awc_id=case.awc_id,
                village_lgd_code=case.village_lgd_code,
                sector_id=case.sector_id,
                block_id=case.block_id,
                phc_id=case.phc_id or "PHC-GDC-01",
            )
            mo_id = await _resolve_role_owner(
                db,
                Role.PHC_MO,
                awc_id=case.awc_id,
                village_lgd_code=case.village_lgd_code,
                sector_id=case.sector_id,
                block_id=case.block_id,
                phc_id=case.phc_id or "PHC-GDC-01",
            )
            case.status = CaseStatus.REFERRED.value
            case.tier1_primary_flag = ClinicalFlag.POST_DISCHARGE_RELAPSE.value
            case.care_level = CareLevel.EXPRESS_LANE_NRC.value
            _, case.referral_qr_sig8 = sign_referral_slip_qr(case.case_id, case.pseudonym_id)
            await apply_express_lane_routing(
                db,
                case,
                trigger_reason="POST_DISCHARGE_RELAPSE",
                now=now,
                supervisor_id=supervisor_id,
                mo_id=mo_id,
                actor_id=principal.user_id,
                life_threatening=is_life_threatening_emergency(
                    clinical_flag=ClinicalFlag.POST_DISCHARGE_RELAPSE.value,
                    danger_signs=req.danger_signs,
                    oedema_grade=req.oedema_grade,
                ),
            )
            routed_express = True
            db.add(
                CaseEvent(
                    event_id=f"ce-{uuid4().hex[:12]}",
                    case_id=case.case_id,
                    from_status=from_status.value,
                    to_status=CaseStatus.REFERRED.value,
                    actor_id=principal.user_id,
                    notes=f"Post-discharge relapse on Day {task.day_offset}",
                    metadata_json={
                        "weight_kg": req.weight_kg,
                        "discharge_weight_kg": case.discharge_weight_kg,
                        "oedema_grade": req.oedema_grade,
                        "danger_signs": req.danger_signs,
                    },
                    transition_key=f"pdt-relapse-{task.task_id}",
                )
            )
            await log_audit_event(
                db,
                actor_id=principal.user_id,
                action="POST_DISCHARGE_RELAPSE_EXPRESS",
                target_id=case.case_id,
                payload={"task_id": task.task_id, "weight_kg": req.weight_kg},
            )
        else:
            db.add(
                CaseEvent(
                    event_id=f"ce-{uuid4().hex[:12]}",
                    case_id=case.case_id,
                    from_status=case.status,
                    to_status=case.status,
                    actor_id=principal.user_id,
                    notes=f"Post-discharge Day {task.day_offset} visit completed",
                    metadata_json={"weight_kg": req.weight_kg, "whz": req.whz},
                    transition_key=f"pdt-ok-{task.task_id}",
                )
            )
            await log_audit_event(
                db,
                actor_id=principal.user_id,
                action="POST_DISCHARGE_FOLLOWUP_COMPLETED",
                target_id=case.case_id,
                payload={"task_id": task.task_id, "weight_kg": req.weight_kg},
            )

        await db.commit()
        return PostDischargeFollowupResponse(
            task=PostDischargeTaskItem(
                task_id=task.task_id,
                case_id=task.case_id,
                pseudonym_id=task.pseudonym_id,
                awc_id=task.awc_id,
                day_offset=task.day_offset,
                due_at=task.due_at,
                status=task.status,
                completed_measurement_id=task.completed_measurement_id,
                escalated_at=task.escalated_at,
            ),
            case_status=case.status,
            tier1_primary_flag=case.tier1_primary_flag,
            relapse_detected=relapse_detected,
            routed_to_express_lane=routed_express,
        )

    async def validate_closure_proof(
        self,
        db: AsyncSession,
        case: CaseRecord,
        req: CaseCloseRequest,
    ) -> None:
        proof = req.closure_proof
        outcome = req.closure_outcome

        async def _validate_measurement(*, require_recovery_thresholds: bool) -> None:
            if not has_text(proof.measurement_id):
                raise HTTPException(
                    status_code=422,
                    detail=f"{outcome.value} requires a VALID measurement_id in closure_proof",
                )
            meas = await db.scalar(
                select(MeasurementReadOnly).where(
                    MeasurementReadOnly.measurement_id == proof.measurement_id,
                    MeasurementReadOnly.pseudonym_id == case.pseudonym_id,
                )
            )
            if meas is None or meas.quality_status != QualityStatus.VALID.value:
                raise HTTPException(
                    status_code=422,
                    detail="closure_proof.measurement_id must reference an existing VALID measurement for this beneficiary",
                )
            if require_recovery_thresholds:
                has_whz_recovery = meas.whz is not None and meas.whz >= -2.0
                has_weight_gain = (
                    case.admission_weight_kg is not None
                    and meas.weight_kg >= case.admission_weight_kg * 1.15
                )
                if meas.oedema_grade != "NONE" or not (has_whz_recovery or has_weight_gain):
                    raise HTTPException(
                        status_code=422,
                        detail="Recovery measurement proof requires oedema_grade='NONE' and (WHZ >= -2.0 or >= 15% weight gain)",
                    )

        def _validate_structured_proof(
            *, require_counselling: bool = False, allow_location_note: bool = False
        ) -> None:
            has_place = has_text(proof.facility_id) or (
                allow_location_note and has_text(proof.location_note)
            )
            if not has_place or proof.outcome_date is None or not has_text(proof.verifier_id):
                raise HTTPException(
                    status_code=422,
                    detail=f"{outcome.value} requires facility_id/location_note, outcome_date, and verifier_id",
                )
            if require_counselling and not has_text(proof.counselling_notes):
                raise HTTPException(
                    status_code=422,
                    detail="FAMILY_REFUSED_COUNSELLED requires counselling_notes",
                )

        if outcome == ClosureOutcome.RECOVERED_AT_AWC:
            await _validate_measurement(require_recovery_thresholds=True)
        elif outcome == ClosureOutcome.FALSE_POSITIVE_REMEASURED:
            await _validate_measurement(require_recovery_thresholds=False)
        elif outcome == ClosureOutcome.NRC_DISCHARGED_RECOVERED:
            if has_text(proof.measurement_id):
                await _validate_measurement(require_recovery_thresholds=True)
            else:
                _validate_structured_proof()
        elif outcome == ClosureOutcome.FAMILY_REFUSED_COUNSELLED:
            _validate_structured_proof(require_counselling=True)
        elif outcome == ClosureOutcome.MIGRATED_OUT:
            _validate_structured_proof(allow_location_note=True)
        elif outcome in {ClosureOutcome.PHC_OUTPATIENT_TREATED, ClosureOutcome.DIED}:
            _validate_structured_proof()

    async def close_case(
        self,
        db: AsyncSession,
        principal: Principal,
        case_id: str,
        req: CaseCloseRequest,
        *,
        auto_commit: bool = True,
    ) -> CaseDetailProjection:
        case = await fetch_scoped_case(db, principal, case_id)
        target_status = CLOSURE_OUTCOME_TO_STATUS[req.closure_outcome]

        if req.transition_key:
            existing_event = await db.scalar(
                select(CaseEvent).where(
                    CaseEvent.case_id == case_id,
                    CaseEvent.to_status == target_status.value,
                    CaseEvent.transition_key == req.transition_key,
                )
            )
            if existing_event is not None:
                return await project_case_detail(
                    db, principal, case, idempotent_replay=True
                )

        current_status = CaseStatus(case.status)
        validate_transition(current_status, target_status)
        await self.validate_closure_proof(db, case, req)

        now = clock.get_now()
        case.status = target_status.value
        case.closure_outcome = req.closure_outcome.value
        case.closure_proof_json = req.closure_proof.model_dump(
            mode="json", exclude_none=True
        )
        case.closed_at = now
        case.is_express_lane = False
        case.is_overflow_queue = False

        db.add(
            CaseEvent(
                event_id=f"ce-{uuid4().hex[:12]}",
                case_id=case.case_id,
                from_status=current_status.value,
                to_status=target_status.value,
                actor_id=principal.user_id,
                notes=req.notes or f"Closed with outcome {req.closure_outcome.value}",
                metadata_json={
                    "closure_outcome": req.closure_outcome.value,
                    "closure_proof": case.closure_proof_json,
                },
                transition_key=req.transition_key,
            )
        )
        await log_audit_event(
            db,
            actor_id=principal.user_id,
            action="CASE_CLOSED_WITH_PROOF",
            target_id=case.case_id,
            payload={
                "from_status": current_status.value,
                "to_status": target_status.value,
                "closure_outcome": req.closure_outcome.value,
            },
        )
        if auto_commit:
            await db.commit()
        else:
            await db.flush()
        return await project_case_detail(db, principal, case)
