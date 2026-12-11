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
    CaseCmamExitRequest,
    CaseDetailProjection,
    CaseDischargeRequest,
    CaseEscortRequest,
    CaseTriageRequest,
    PostDischargeFollowupRequest,
    PostDischargeFollowupResponse,
    PostDischargeTaskItem,
)
from app.cases.triage_controls import apply_express_lane_routing
from app.clinical.protocol_2023 import evaluate_appetite_test
from app.quality.who_lms import calculate_who_zscores
from app.handovers.qr import sign_referral_slip_qr
from app.identity.models import Beneficiary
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


def _validate_discharge_weight_plausibility(
    discharge_weight_kg: float,
    *,
    age_days: int | None,
    sex: str | None,
) -> None:
    """Reject physically impossible or extreme outlier discharge weights (e.g. grams typed as kg)."""
    age_months = (
        round(age_days / 30.4375, 2) if age_days is not None and age_days >= 0 else None
    )
    max_weight_kg = 30.0 if (age_months is None or age_months <= 60.0) else 35.0
    implausible = discharge_weight_kg <= 0 or discharge_weight_kg < 1.0 or discharge_weight_kg > max_weight_kg
    if (
        not implausible
        and age_days is not None
        and 0 <= age_days <= 1856
        and sex in ("M", "F")
    ):
        zscores = calculate_who_zscores(
            sex=sex, weight_kg=discharge_weight_kg, age_days=age_days
        )
        if zscores.waz is not None and zscores.waz > 5.0:
            implausible = True
    if implausible:
        raise HTTPException(
            status_code=422,
            detail="Implausible weight for age — check kg vs grams",
            headers={"X-Error-Code": "ERR_IMPLAUSIBLE_WEIGHT_FOR_AGE"},
        )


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
        ben = await db.scalar(
            select(Beneficiary).where(Beneficiary.pseudonym_id == case.pseudonym_id)
        )
        age_days = (
            (now.date() - ben.dob).days
            if ben is not None and ben.dob is not None
            else None
        )
        # Check age-specific weight plausibility BEFORE checking progression vs admission weight.
        _validate_discharge_weight_plausibility(
            req.discharge_weight_kg,
            age_days=age_days,
            sex=ben.sex if ben is not None else None,
        )

        effective_admission = (
            req.admission_weight_kg
            if req.admission_weight_kg is not None
            else case.admission_weight_kg
        )
        if effective_admission is None:
            raise HTTPException(
                status_code=422,
                detail="admission_weight_kg is required when case has no prior admission weight",
            )
        clinical_warnings: list[str] = []
        if req.discharge_weight_kg < effective_admission:
            has_override = has_text(req.clinical_override_note) or has_text(
                req.counter_referral_note
            )
            if not has_override:
                raise HTTPException(
                    status_code=422,
                    detail=(
                        "discharge_weight_kg is below admission_weight_kg; "
                        "provide clinical_override_note or counter_referral_note"
                    ),
                )
            clinical_warnings.append("DISCHARGE_WEIGHT_BELOW_ADMISSION")

        aww_id = await _resolve_role_owner(
            db,
            Role.AWW,
            awc_id=case.awc_id,
            village_lgd_code=case.village_lgd_code,
            sector_id=case.sector_id,
            block_id=case.block_id,
            phc_id=case.phc_id or "PHC-GDC-01",
        )
        case.admission_weight_kg = effective_admission
        case.discharge_weight_kg = req.discharge_weight_kg
        case.target_weight_kg = req.target_weight_kg or round(
            effective_admission * 1.15, 3
        )
        effective_counter_note = (
            req.counter_referral_note
            if req.counter_referral_note is not None
            else req.clinical_override_note
        )
        if effective_counter_note is not None:
            case.counter_referral_note = effective_counter_note
        if req.counter_referral_feeding_plan is not None:
            case.counter_referral_feeding_plan = req.counter_referral_feeding_plan
        if effective_counter_note is not None or req.counter_referral_feeding_plan is not None:
            case.counter_referral_signed_by = principal.user_id
            case.counter_referral_signed_at = now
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
                    "clinical_warnings": clinical_warnings,
                    "clinical_override_note": req.clinical_override_note,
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
                "clinical_warnings": clinical_warnings,
            },
        )
        await db.commit()
        return await project_case_detail(
            db, principal, case, clinical_warnings=clinical_warnings
        )

    async def record_post_discharge_followup(
        self,
        db: AsyncSession,
        principal: Principal,
        case_id: str,
        req: PostDischargeFollowupRequest,
    ) -> PostDischargeFollowupResponse:
        case = await fetch_scoped_case(db, principal, case_id)

        all_tasks = (
            await db.scalars(
                select(PostDischargeTask)
                .where(PostDischargeTask.case_id == case.case_id)
                .order_by(PostDischargeTask.day_offset.asc())
            )
        ).all()
        if req.task_id:
            task = next((t for t in all_tasks if t.task_id == req.task_id), None)
        else:
            task = next((t for t in all_tasks if t.day_offset == req.day_offset), None)
        if task is None:
            raise HTTPException(status_code=404, detail="Post-discharge task not found")
        if task.status in {"COMPLETED", "MISSED"}:
            raise HTTPException(
                status_code=409,
                detail=f"Day {task.day_offset} follow-up has already been recorded ({task.status}).",
            )

        prior_unresolved = next(
            (
                t
                for t in all_tasks
                if t.day_offset < task.day_offset and t.status not in {"COMPLETED", "MISSED"}
            ),
            None,
        )
        if prior_unresolved is not None:
            raise HTTPException(
                status_code=422,
                detail=f"Complete Day {prior_unresolved.day_offset} first before recording Day {task.day_offset}.",
            )

        now = clock.get_now()
        if task.day_offset > 15 and task.due_at.date() > now.date():
            raise HTTPException(
                status_code=422,
                detail=f"Day {task.day_offset} follow-up unlocks on {task.due_at.date().isoformat()} and cannot be submitted early.",
            )

        if req.action == "MARK_MISSED":
            task.status = "MISSED"
            reason = (req.missed_reason or "").strip()
            db.add(
                CaseEvent(
                    event_id=f"ce-{uuid4().hex[:12]}",
                    case_id=case.case_id,
                    from_status=case.status,
                    to_status=case.status,
                    actor_id=principal.user_id,
                    notes=f"Day {task.day_offset} post-discharge check marked missed: {reason}",
                    metadata_json={
                        "task_id": task.task_id,
                        "day_offset": task.day_offset,
                        "missed_reason": reason,
                    },
                    transition_key=f"pdt-missed-{task.task_id}",
                )
            )
            await log_audit_event(
                db,
                actor_id=principal.user_id,
                action="POST_DISCHARGE_FOLLOWUP_MISSED",
                target_id=case.case_id,
                payload={
                    "task_id": task.task_id,
                    "day_offset": task.day_offset,
                    "reason": reason,
                },
            )
            await db.commit()
            await db.refresh(task)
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
                relapse_detected=False,
                routed_to_express_lane=False,
            )

        assert req.weight_kg is not None
        meas_id = req.measurement_id or f"MEAS-PDF-{uuid4().hex[:10].upper()}"
        existing_meas = await db.scalar(
            select(MeasurementReadOnly).where(
                MeasurementReadOnly.measurement_id == meas_id
            )
        )
        if existing_meas is None:
            db.add(
                MeasurementReadOnly(
                    measurement_id=meas_id,
                    pseudonym_id=case.pseudonym_id,
                    awc_id=case.awc_id,
                    measurement_date=now.date(),
                    ingested_at=now,
                    weight_kg=req.weight_kg,
                    whz=req.whz,
                    oedema_grade=req.oedema_grade,
                    quality_status=QualityStatus.VALID.value,
                    source="POST_DISCHARGE_FOLLOWUP",
                    recorded_by_user_id=principal.user_id,
                    recorded_by_role=principal.role.value,
                )
            )
            await db.flush()
        task.status = "COMPLETED"
        task.completed_measurement_id = meas_id

        weight_dropped = (
            case.discharge_weight_kg is not None
            and req.weight_kg < case.discharge_weight_kg
        )
        relapse_detected = (
            weight_dropped
            or req.oedema_grade.upper() in OEDEMA_POSITIVE
            or bool(req.danger_signs)
        )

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

        if case.tier1_primary_flag == ClinicalFlag.PW_MISSED_ANC.value:
            from app.clinical.models import MaternalAncVisit
            from app.identity.models import Beneficiary, BirthRecord, MaternalProfile

            has_anc_visit = await db.scalar(
                select(MaternalAncVisit.anc_visit_id).where(
                    MaternalAncVisit.mother_pseudonym_id == case.pseudonym_id,
                    MaternalAncVisit.created_at > case.created_at,
                )
            )
            has_meas = await db.scalar(
                select(MeasurementReadOnly.measurement_id).where(
                    MeasurementReadOnly.pseudonym_id == case.pseudonym_id,
                    MeasurementReadOnly.ingested_at > case.created_at,
                )
            )
            has_profile_update = await db.scalar(
                select(MaternalProfile.mother_pseudonym_id).where(
                    MaternalProfile.mother_pseudonym_id == case.pseudonym_id,
                    MaternalProfile.updated_at > case.created_at,
                )
            )
            has_birth = await db.scalar(
                select(BirthRecord.birth_id).where(
                    BirthRecord.mother_pseudonym_id == case.pseudonym_id,
                )
            )
            is_migrated = outcome == ClosureOutcome.MIGRATED_OUT or (
                await db.scalar(
                    select(Beneficiary.pseudonym_id).where(
                        Beneficiary.pseudonym_id == case.pseudonym_id,
                        Beneficiary.status == "MIGRATED_OUT",
                    )
                )
                is not None
            )
            if (
                outcome in {ClosureOutcome.FAMILY_REFUSED_COUNSELLED, ClosureOutcome.PHC_OUTPATIENT_TREATED}
                and has_text(proof.facility_id)
                and proof.outcome_date is not None
                and has_text(proof.verifier_id)
            ):
                if outcome == ClosureOutcome.FAMILY_REFUSED_COUNSELLED and not has_text(
                    proof.counselling_notes
                ):
                    raise HTTPException(
                        status_code=422,
                        detail="FAMILY_REFUSED_COUNSELLED requires counselling_notes",
                    )
                return
            if not (has_anc_visit or has_meas or has_profile_update or has_birth or is_migrated):
                raise HTTPException(
                    status_code=422,
                    detail=(
                        "CLOSURE_PROOF_REQUIRED: PW_MISSED_ANC closure requires a new ANC/weight/Hb update, "
                        "a birth_records delivery entry, or MIGRATED_OUT status"
                    ),
                )
            return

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
        if principal.role == Role.ASHA:
            is_clinical_sam_recovery = (
                case.status == CaseStatus.IN_NRC_CARE.value
                or (
                    case.tier1_primary_flag == ClinicalFlag.SAM_COMPLICATED.value
                    and req.closure_outcome
                    in {
                        ClosureOutcome.RECOVERED_AT_AWC,
                        ClosureOutcome.NRC_DISCHARGED_RECOVERED,
                        ClosureOutcome.FALSE_POSITIVE_REMEASURED,
                    }
                )
            )
            if is_clinical_sam_recovery:
                raise HTTPException(
                    status_code=403,
                    detail="Clinical SAM/NRC case closure requires PHC Medical Officer authorization",
                )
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

    async def triage_case(
        self,
        db: AsyncSession,
        principal: Principal,
        case_id: str,
        req: CaseTriageRequest,
    ) -> CaseDetailProjection:
        case = await fetch_scoped_case(db, principal, case_id)
        target_status = (
            CaseStatus.IN_FOLLOWUP
            if req.disposition == "OUTPATIENT_CMAM"
            else CaseStatus.IN_NRC_CARE
        )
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

        from_status = CaseStatus(case.status)
        if from_status != target_status:
            validate_transition(from_status, target_status)

        now = clock.get_now()
        ben = await db.scalar(
            select(Beneficiary).where(Beneficiary.pseudonym_id == case.pseudonym_id)
        )
        age_months = (
            round((now.date() - ben.dob).days / 30.4375, 2)
            if ben is not None and ben.dob is not None
            else 12.0
        )

        appetite_passed = req.appetite_passed
        if (req.appetite_consumed_g is not None or req.appetite_passed is not None) and age_months < 6.0:
            raise HTTPException(
                status_code=422,
                detail="RUTF appetite test is contraindicated for infants under 6 months",
            )
        if req.appetite_consumed_g is not None:
            weight_for_test = req.arrival_weight_kg or case.admission_weight_kg or 5.0
            _, appetite_passed = evaluate_appetite_test(
                weight_kg=weight_for_test,
                age_months=age_months,
                consumed_g=req.appetite_consumed_g,
            )

        if req.arrival_weight_kg is not None:
            case.admission_weight_kg = req.arrival_weight_kg
        if req.oedema_grade is not None:
            case.triage_oedema_grade = req.oedema_grade
        if req.complications:
            case.triage_complications_json = list(req.complications)
        if appetite_passed is not None:
            case.triage_appetite_passed = appetite_passed
        if req.cmam_regimen is not None:
            case.cmam_regimen_json = dict(req.cmam_regimen)
        if req.cmam_next_followup_at is not None:
            case.cmam_next_followup_at = req.cmam_next_followup_at
        if req.nrc_facility_id is not None:
            case.nrc_facility_id = req.nrc_facility_id
        if req.nrc_admission_date is not None:
            case.nrc_admission_date = req.nrc_admission_date
        elif target_status == CaseStatus.IN_NRC_CARE and case.nrc_admission_date is None:
            case.nrc_admission_date = now.date()

        case.status = target_status.value
        case.is_express_lane = False
        case.is_overflow_queue = False
        if target_status == CaseStatus.IN_FOLLOWUP:
            aww_id = await _resolve_role_owner(
                db,
                Role.AWW,
                awc_id=case.awc_id,
                village_lgd_code=case.village_lgd_code,
                sector_id=case.sector_id,
                block_id=case.block_id,
                phc_id=case.phc_id or "PHC-GDC-01",
            )
            case.owner_role = Role.AWW.value
            case.owner_user_id = aww_id
            case.sla_due_at = req.cmam_next_followup_at or (now + timedelta(days=7))
        else:
            case.owner_role = Role.PHC_MO.value
            case.owner_user_id = principal.user_id
            case.sla_due_at = now + timedelta(days=14)

        db.add(
            CaseEvent(
                event_id=f"ce-{uuid4().hex[:12]}",
                case_id=case.case_id,
                from_status=from_status.value,
                to_status=target_status.value,
                actor_id=principal.user_id,
                notes=req.notes or f"Triaged to {req.disposition}",
                metadata_json={
                    "disposition": req.disposition,
                    "age_months": age_months,
                    "arrival_weight_kg": case.admission_weight_kg,
                    "appetite_passed": case.triage_appetite_passed,
                    "nrc_facility_id": case.nrc_facility_id,
                    "cmam_regimen": case.cmam_regimen_json,
                },
                transition_key=req.transition_key,
            )
        )
        await log_audit_event(
            db,
            actor_id=principal.user_id,
            action="CASE_TRIAGED",
            target_id=case.case_id,
            payload={
                "disposition": req.disposition,
                "to_status": target_status.value,
                "age_months": age_months,
            },
        )
        await db.commit()
        return await project_case_detail(db, principal, case)

    async def cmam_exit(
        self,
        db: AsyncSession,
        principal: Principal,
        case_id: str,
        req: CaseCmamExitRequest,
    ) -> CaseDetailProjection:
        case = await fetch_scoped_case(db, principal, case_id)
        target_status = (
            CaseStatus.CLOSED_RECOVERED
            if req.outcome == "CURED"
            else CaseStatus.IN_NRC_CARE
        )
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

        from_status = CaseStatus(case.status)
        if from_status != target_status:
            validate_transition(from_status, target_status)

        now = clock.get_now()
        regimen = dict(case.cmam_regimen_json or {})
        regimen["exit_outcome"] = req.outcome
        regimen["final_weight_kg"] = req.final_weight_kg
        if req.final_muac_cm is not None:
            regimen["final_muac_cm"] = req.final_muac_cm
        regimen["exited_at"] = now.isoformat()
        case.cmam_regimen_json = regimen

        if req.outcome == "ESCALATE_NRC":
            case.status = CaseStatus.IN_NRC_CARE.value
            case.owner_role = Role.PHC_MO.value
            case.owner_user_id = principal.user_id
            case.nrc_facility_id = req.nrc_facility_id or case.nrc_facility_id
            case.nrc_admission_date = case.nrc_admission_date or now.date()
            case.sla_due_at = now + timedelta(days=14)
        else:
            meas_id = f"MEAS-CMAM-{uuid4().hex[:10].upper()}"
            db.add(
                MeasurementReadOnly(
                    measurement_id=meas_id,
                    pseudonym_id=case.pseudonym_id,
                    awc_id=case.awc_id,
                    measurement_date=now.date(),
                    ingested_at=now,
                    weight_kg=req.final_weight_kg,
                    muac_cm=req.final_muac_cm,
                    oedema_grade="NONE",
                    quality_status=QualityStatus.VALID.value,
                    source="CMAM_EXIT",
                    recorded_by_user_id=principal.user_id,
                    recorded_by_role=principal.role.value,
                )
            )
            await db.flush()
            case.status = CaseStatus.CLOSED_RECOVERED.value
            case.closure_outcome = ClosureOutcome.PHC_OUTPATIENT_TREATED.value
            case.closure_proof_json = {
                "measurement_id": meas_id,
                "final_weight_kg": req.final_weight_kg,
                "final_muac_cm": req.final_muac_cm,
                "notes": req.notes,
            }
            case.closed_at = now
            case.is_express_lane = False
            case.is_overflow_queue = False

        db.add(
            CaseEvent(
                event_id=f"ce-{uuid4().hex[:12]}",
                case_id=case.case_id,
                from_status=from_status.value,
                to_status=target_status.value,
                actor_id=principal.user_id,
                notes=req.notes or f"CMAM exit: {req.outcome}",
                metadata_json=regimen,
                transition_key=req.transition_key,
            )
        )
        await log_audit_event(
            db,
            actor_id=principal.user_id,
            action="CASE_CMAM_EXIT",
            target_id=case.case_id,
            payload={
                "outcome": req.outcome,
                "final_weight_kg": req.final_weight_kg,
                "final_muac_cm": req.final_muac_cm,
            },
        )
        await db.commit()
        return await project_case_detail(db, principal, case)

    async def record_escort(
        self,
        db: AsyncSession,
        principal: Principal,
        case_id: str,
        req: CaseEscortRequest,
    ) -> CaseDetailProjection:
        case = await fetch_scoped_case(db, principal, case_id)
        now = clock.get_now()
        case.escort_status = req.escort_status
        case.escort_barrier_reason = (
            req.escort_barrier_reason if req.escort_status == "DELAYED" else None
        )
        case.escort_notes = req.escort_notes
        case.escort_updated_at = now

        db.add(
            CaseEvent(
                event_id=f"ce-{uuid4().hex[:12]}",
                case_id=case.case_id,
                from_status=case.status,
                to_status=case.status,
                actor_id=principal.user_id,
                notes=req.escort_notes or f"Escort status updated to {req.escort_status}",
                metadata_json={
                    "escort_status": req.escort_status,
                    "escort_barrier_reason": case.escort_barrier_reason,
                },
            )
        )
        await log_audit_event(
            db,
            actor_id=principal.user_id,
            action="CASE_ESCORT_UPDATED",
            target_id=case.case_id,
            payload={
                "escort_status": req.escort_status,
                "escort_barrier_reason": case.escort_barrier_reason,
            },
        )
        await db.commit()
        return await project_case_detail(db, principal, case)
