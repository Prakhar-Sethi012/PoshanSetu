from datetime import timedelta
import hmac
from uuid import uuid4
from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.cases.fsm import (
    CLOSURE_OUTCOME_TO_STATUS,
    TERMINAL_STATUSES,
    validate_ownership_invariants,
    validate_transition,
)
from app.cases.intake import _resolve_role_owner
from app.cases.models import (
    BlockTriageState,
    CaseEvent,
    CaseRecord,
    MeasurementReadOnly,
    PostDischargeTask,
    ShadowAlertLog,
)
from app.cases.schemas import (
    BatchTriageToggleRequest,
    BlockTriageStateResponse,
    CaseAcknowledgeRequest,
    CaseCloseRequest,
    CaseDischargeRequest,
    CaseListResponse,
    CaseNamedListItem,
    CaseNamedResponse,
    CasePhcConsentedListItem,
    CasePhcConsentedResponse,
    CasePseudonymisedListItem,
    CasePseudonymisedResponse,
    CaseReferralQrResponse,
    CaseTransitionRequest,
    CaseVerifyArrivalRequest,
    CaseVerifyArrivalResponse,
    PhcInboxItem,
    PhcInboxResponse,
    PostDischargeFollowupRequest,
    PostDischargeFollowupResponse,
    PostDischargeMeasurementItem,
    PostDischargeTaskItem,
    PostDischargeTimelineResponse,
    ShadowModeToggleRequest,
)
from app.cases.triage_controls import (
    apply_express_lane_routing,
    get_mo_daily_cap_limit,
    get_mo_urgent_cap_count,
)
from app.handovers.qr import sign_referral_slip_qr, verify_qr_payload
from app.identity.crypto import decrypt_pii
from app.identity.models import BeneficiaryPii, ConsentGrant
from app.shared import clock
from app.shared.audit_stub import log_audit_event
from app.shared.auth_stub import Principal, apply_rls_context, set_system_rls_context
from app.shared.enums import (
    CareLevel,
    CaseStatus,
    ClinicalFlag,
    ClosureOutcome,
    POST_DISCHARGE_VISIT_DAYS,
    QrPayloadType,
    QualityStatus,
    Role,
)

_OEDEMA_POSITIVE = {"+", "++", "+++"}
_DEFAULT_SLA_HOURS: dict[CaseStatus, int] = {
    CaseStatus.PENDING_REMEASURE: 7 * 24,
    CaseStatus.FLAGGED: 48,
    CaseStatus.CONFIRMED_CASE: 24,
    CaseStatus.REFERRED: 24,
    CaseStatus.ARRIVED_VERIFIED: 24,
    CaseStatus.IN_NRC_CARE: 14 * 24,
    CaseStatus.IN_FOLLOWUP: 7 * 24,
    CaseStatus.POST_DISCHARGE_FOLLOWUP: 15 * 24,
}


def _has_text(val: str | None) -> bool:
    return bool(val and val.strip())


async def _get_active_phc_consent(
    db: AsyncSession, pseudonym_id: str
) -> tuple[BeneficiaryPii, ConsentGrant] | None:
    return (
        await db.execute(
            select(BeneficiaryPii, ConsentGrant)
            .join(
                ConsentGrant,
                ConsentGrant.pseudonym_id == BeneficiaryPii.pseudonym_id,
            )
            .where(
                BeneficiaryPii.pseudonym_id == pseudonym_id,
                ConsentGrant.status == "ACTIVE",
                ConsentGrant.phc_referral_sharing.is_(True),
            )
            .order_by(ConsentGrant.granted_at.desc())
            .limit(1)
        )
    ).first()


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


class CaseService:
    async def _fetch_scoped_case(
        self, db: AsyncSession, principal: Principal, case_id: str
    ) -> CaseRecord:
        await apply_rls_context(db, principal)
        case = await db.scalar(select(CaseRecord).where(CaseRecord.case_id == case_id))
        if case is None:
            raise HTTPException(status_code=404, detail="Case not found")
        return case

    async def _format_case_response(
        self,
        db: AsyncSession,
        principal: Principal,
        case: CaseRecord,
        *,
        idempotent_replay: bool = False,
    ) -> CaseNamedResponse | CasePseudonymisedResponse | CasePhcConsentedResponse:
        if principal.role == Role.CDPO:
            return CasePseudonymisedResponse(
                case_id=case.case_id,
                pseudonym_id=case.pseudonym_id,
                awc_id=case.awc_id,
                village_lgd_code=case.village_lgd_code,
                sector_id=case.sector_id,
                block_id=case.block_id,
                phc_id=case.phc_id,
                status=case.status,
                tier1_primary_flag=case.tier1_primary_flag,
                care_level=case.care_level,
                is_express_lane=case.is_express_lane,
                is_overflow_queue=case.is_overflow_queue,
                owner_user_id=case.owner_user_id,
                owner_role=case.owner_role,
                sla_due_at=case.sla_due_at,
                escalation_level=case.escalation_level,
                acknowledged_at=case.acknowledged_at,
                closure_outcome=case.closure_outcome,
                closed_at=case.closed_at,
                idempotent_replay=idempotent_replay,
            )

        if principal.role == Role.PHC_MO:
            consented_row = await _get_active_phc_consent(db, case.pseudonym_id)
            if consented_row is None:
                return CasePhcConsentedResponse(
                    case_id=case.case_id,
                    pseudonym_id=case.pseudonym_id,
                    awc_id=case.awc_id,
                    phc_id=case.phc_id,
                    consent_active=False,
                    status="REDACTED",
                    tier1_primary_flag="REDACTED",
                    care_level="REDACTED",
                    is_express_lane=case.is_express_lane,
                    is_overflow_queue=case.is_overflow_queue,
                    sla_due_at=case.sla_due_at,
                    escalation_level=case.escalation_level,
                    acknowledged_at=case.acknowledged_at,
                    child_name=None,
                    mother_name=None,
                    admission_weight_kg=None,
                    discharge_weight_kg=None,
                    target_weight_kg=None,
                    closure_outcome=None,
                    closed_at=None,
                    idempotent_replay=idempotent_replay,
                )
            pii_row, _grant = consented_row
            return CasePhcConsentedResponse(
                case_id=case.case_id,
                pseudonym_id=case.pseudonym_id,
                awc_id=case.awc_id,
                phc_id=case.phc_id,
                consent_active=True,
                status=case.status,
                tier1_primary_flag=case.tier1_primary_flag,
                care_level=case.care_level,
                is_express_lane=case.is_express_lane,
                is_overflow_queue=case.is_overflow_queue,
                sla_due_at=case.sla_due_at,
                escalation_level=case.escalation_level,
                acknowledged_at=case.acknowledged_at,
                child_name=decrypt_pii(pii_row.child_name_enc),
                mother_name=decrypt_pii(pii_row.mother_name_enc),
                admission_weight_kg=case.admission_weight_kg,
                discharge_weight_kg=case.discharge_weight_kg,
                target_weight_kg=case.target_weight_kg,
                closure_outcome=case.closure_outcome,
                closed_at=case.closed_at,
                idempotent_replay=idempotent_replay,
            )

        pii_row = await db.scalar(
            select(BeneficiaryPii).where(BeneficiaryPii.pseudonym_id == case.pseudonym_id)
        )
        return CaseNamedResponse(
            case_id=case.case_id,
            pseudonym_id=case.pseudonym_id,
            awc_id=case.awc_id,
            village_lgd_code=case.village_lgd_code,
            sector_id=case.sector_id,
            block_id=case.block_id,
            phc_id=case.phc_id,
            status=case.status,
            tier1_primary_flag=case.tier1_primary_flag,
            care_level=case.care_level,
            is_express_lane=case.is_express_lane,
            is_overflow_queue=case.is_overflow_queue,
            owner_user_id=case.owner_user_id,
            owner_role=case.owner_role,
            sla_due_at=case.sla_due_at,
            escalation_level=case.escalation_level,
            acknowledged_at=case.acknowledged_at,
            child_name=decrypt_pii(pii_row.child_name_enc) if pii_row else None,
            mother_name=decrypt_pii(pii_row.mother_name_enc) if pii_row else None,
            admission_weight_kg=case.admission_weight_kg,
            discharge_weight_kg=case.discharge_weight_kg,
            target_weight_kg=case.target_weight_kg,
            closure_outcome=case.closure_outcome,
            closed_at=case.closed_at,
            idempotent_replay=idempotent_replay,
        )

    async def get_case(self, db: AsyncSession, principal: Principal, case_id: str):
        case = await self._fetch_scoped_case(db, principal, case_id)
        await log_audit_event(
            db,
            actor_id=principal.user_id,
            action="CASE_READ",
            target_id=case_id,
            payload={"role": principal.role.value},
        )
        await db.commit()
        return await self._format_case_response(db, principal, case)

    async def list_cases(
        self,
        db: AsyncSession,
        principal: Principal,
        *,
        status: CaseStatus | None = None,
        is_express_lane: bool | None = None,
        awc_id: str | None = None,
        pseudonym_id: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> CaseListResponse:
        await apply_rls_context(db, principal)
        filters = []
        if status is not None:
            filters.append(CaseRecord.status == status.value)
        if is_express_lane is not None:
            filters.append(CaseRecord.is_express_lane.is_(is_express_lane))
        if awc_id:
            filters.append(CaseRecord.awc_id == awc_id.strip())
        if pseudonym_id:
            filters.append(CaseRecord.pseudonym_id == pseudonym_id.strip())

        total = int(
            (await db.scalar(select(func.count(CaseRecord.case_id)).where(*filters)))
            or 0
        )
        rows = (
            await db.scalars(
                select(CaseRecord)
                .where(*filters)
                .order_by(
                    CaseRecord.is_express_lane.desc(),
                    CaseRecord.sla_due_at.asc(),
                    CaseRecord.created_at.desc(),
                )
                .limit(limit)
                .offset(offset)
            )
        ).all()

        pids = list({r.pseudonym_id for r in rows})
        pii_map: dict[str, BeneficiaryPii] = {}
        active_consent_pids: set[str] = set()

        if pids and principal.role == Role.PHC_MO:
            consented_rows = (
                await db.execute(
                    select(BeneficiaryPii, ConsentGrant.pseudonym_id)
                    .join(
                        ConsentGrant,
                        ConsentGrant.pseudonym_id == BeneficiaryPii.pseudonym_id,
                    )
                    .where(
                        BeneficiaryPii.pseudonym_id.in_(pids),
                        ConsentGrant.status == "ACTIVE",
                        ConsentGrant.phc_referral_sharing.is_(True),
                    )
                )
            ).all()
            for pii_row, pid in consented_rows:
                active_consent_pids.add(pid)
                pii_map[pid] = pii_row
        elif pids and principal.role in {Role.AWW, Role.ASHA, Role.SUPERVISOR}:
            pii_rows = (
                await db.scalars(
                    select(BeneficiaryPii).where(BeneficiaryPii.pseudonym_id.in_(pids))
                )
            ).all()
            pii_map = {row.pseudonym_id: row for row in pii_rows}

        items: list[
            CaseNamedListItem | CasePseudonymisedListItem | CasePhcConsentedListItem
        ] = []
        for case in rows:
            if principal.role == Role.CDPO:
                items.append(
                    CasePseudonymisedListItem(
                        case_id=case.case_id,
                        pseudonym_id=case.pseudonym_id,
                        awc_id=case.awc_id,
                        village_lgd_code=case.village_lgd_code,
                        sector_id=case.sector_id,
                        block_id=case.block_id,
                        phc_id=case.phc_id,
                        status=case.status,
                        tier1_primary_flag=case.tier1_primary_flag,
                        care_level=case.care_level,
                        is_express_lane=case.is_express_lane,
                        is_overflow_queue=case.is_overflow_queue,
                        owner_user_id=case.owner_user_id,
                        owner_role=case.owner_role,
                        sla_due_at=case.sla_due_at,
                        escalation_level=case.escalation_level,
                        acknowledged_at=case.acknowledged_at,
                        created_at=case.created_at,
                    )
                )
            elif principal.role == Role.PHC_MO:
                consented = case.pseudonym_id in active_consent_pids
                pii_row = pii_map.get(case.pseudonym_id) if consented else None
                items.append(
                    CasePhcConsentedListItem(
                        case_id=case.case_id,
                        pseudonym_id=case.pseudonym_id,
                        awc_id=case.awc_id,
                        phc_id=case.phc_id,
                        consent_active=consented,
                        status=case.status if consented else "REDACTED",
                        tier1_primary_flag=case.tier1_primary_flag if consented else "REDACTED",
                        care_level=case.care_level if consented else "REDACTED",
                        is_express_lane=case.is_express_lane,
                        is_overflow_queue=case.is_overflow_queue,
                        owner_role=case.owner_role,
                        sla_due_at=case.sla_due_at,
                        escalation_level=case.escalation_level,
                        acknowledged_at=case.acknowledged_at,
                        created_at=case.created_at,
                        child_name=decrypt_pii(pii_row.child_name_enc) if pii_row else None,
                        mother_name=decrypt_pii(pii_row.mother_name_enc) if pii_row else None,
                    )
                )
            else:
                pii_row = pii_map.get(case.pseudonym_id)
                items.append(
                    CaseNamedListItem(
                        case_id=case.case_id,
                        pseudonym_id=case.pseudonym_id,
                        awc_id=case.awc_id,
                        village_lgd_code=case.village_lgd_code,
                        sector_id=case.sector_id,
                        block_id=case.block_id,
                        phc_id=case.phc_id,
                        status=case.status,
                        tier1_primary_flag=case.tier1_primary_flag,
                        care_level=case.care_level,
                        is_express_lane=case.is_express_lane,
                        is_overflow_queue=case.is_overflow_queue,
                        owner_user_id=case.owner_user_id,
                        owner_role=case.owner_role,
                        sla_due_at=case.sla_due_at,
                        escalation_level=case.escalation_level,
                        acknowledged_at=case.acknowledged_at,
                        created_at=case.created_at,
                        child_name=decrypt_pii(pii_row.child_name_enc) if pii_row else None,
                        mother_name=decrypt_pii(pii_row.mother_name_enc) if pii_row else None,
                    )
                )

        return CaseListResponse(items=items, total=total, limit=limit, offset=offset)

    async def transition_case(
        self,
        db: AsyncSession,
        principal: Principal,
        case_id: str,
        req: CaseTransitionRequest,
        *,
        auto_commit: bool = True,
    ):
        case = await self._fetch_scoped_case(db, principal, case_id)

        if req.transition_key:
            existing_event = await db.scalar(
                select(CaseEvent).where(
                    CaseEvent.case_id == case_id,
                    CaseEvent.to_status == req.to_status.value,
                    CaseEvent.transition_key == req.transition_key,
                )
            )
            if existing_event is not None:
                return await self._format_case_response(
                    db, principal, case, idempotent_replay=True
                )

        if req.to_status in TERMINAL_STATUSES:
            raise HTTPException(
                status_code=422,
                detail="Terminal closure requires POST /cases/{case_id}/close with ClosureOutcome and ClosureProofPayload",
            )

        current_status = CaseStatus(case.status)
        validate_transition(current_status, req.to_status)

        now = clock.get_now()
        next_owner_role = (req.owner_role.value if req.owner_role else case.owner_role)
        next_owner_id = req.owner_user_id or case.owner_user_id
        next_sla = req.sla_due_at or (
            now + timedelta(hours=_DEFAULT_SLA_HOURS.get(req.to_status, 48))
        )
        validate_ownership_invariants(
            next_owner_id, next_owner_role, next_sla, case.escalation_level
        )

        case.status = req.to_status.value
        case.owner_role = next_owner_role
        case.owner_user_id = next_owner_id
        case.sla_due_at = next_sla
        if req.to_status == CaseStatus.REFERRED:
            _, case.referral_qr_sig8 = sign_referral_slip_qr(case.case_id, case.pseudonym_id)
        if req.to_status == CaseStatus.IN_NRC_CARE:
            if req.admission_weight_kg is not None:
                case.admission_weight_kg = req.admission_weight_kg
            case.closed_at = None

        db.add(
            CaseEvent(
                event_id=f"ce-{uuid4().hex[:12]}",
                case_id=case.case_id,
                from_status=current_status.value,
                to_status=req.to_status.value,
                actor_id=principal.user_id,
                notes=req.notes,
                transition_key=req.transition_key,
            )
        )
        await log_audit_event(
            db,
            actor_id=principal.user_id,
            action="CASE_TRANSITION",
            target_id=case.case_id,
            payload={
                "from_status": current_status.value,
                "to_status": req.to_status.value,
                "transition_key": req.transition_key,
            },
        )
        if auto_commit:
            await db.commit()
        else:
            await db.flush()
        return await self._format_case_response(db, principal, case)

    async def acknowledge_case(
        self,
        db: AsyncSession,
        principal: Principal,
        case_id: str,
        req: CaseAcknowledgeRequest,
    ):
        case = await self._fetch_scoped_case(db, principal, case_id)
        if req.transition_key:
            existing_event = await db.scalar(
                select(CaseEvent).where(
                    CaseEvent.case_id == case_id,
                    CaseEvent.to_status == case.status,
                    CaseEvent.transition_key == req.transition_key,
                )
            )
            if existing_event is not None:
                return await self._format_case_response(
                    db, principal, case, idempotent_replay=True
                )

        now = clock.get_now()
        if case.acknowledged_at is None:
            case.acknowledged_at = now
        db.add(
            CaseEvent(
                event_id=f"ce-{uuid4().hex[:12]}",
                case_id=case.case_id,
                from_status=case.status,
                to_status=case.status,
                actor_id=principal.user_id,
                notes=req.notes or "Case acknowledged",
                transition_key=req.transition_key,
            )
        )
        await log_audit_event(
            db,
            actor_id=principal.user_id,
            action="CASE_ACKNOWLEDGED",
            target_id=case.case_id,
            payload={"acknowledged_at": case.acknowledged_at.isoformat()},
        )
        await db.commit()
        return await self._format_case_response(db, principal, case)

    async def discharge_case(
        self,
        db: AsyncSession,
        principal: Principal,
        case_id: str,
        req: CaseDischargeRequest,
    ):
        case = await self._fetch_scoped_case(db, principal, case_id)
        if req.transition_key:
            existing_event = await db.scalar(
                select(CaseEvent).where(
                    CaseEvent.case_id == case_id,
                    CaseEvent.to_status == CaseStatus.POST_DISCHARGE_FOLLOWUP.value,
                    CaseEvent.transition_key == req.transition_key,
                )
            )
            if existing_event is not None:
                return await self._format_case_response(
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
        return await self._format_case_response(db, principal, case)

    async def get_post_discharge_timeline(
        self, db: AsyncSession, principal: Principal, case_id: str
    ) -> PostDischargeTimelineResponse:
        case = await self._fetch_scoped_case(db, principal, case_id)

        redacted = False
        if principal.role == Role.PHC_MO:
            consented = await _get_active_phc_consent(db, case.pseudonym_id)
            if consented is None:
                redacted = True

        tasks = (
            await db.scalars(
                select(PostDischargeTask)
                .where(PostDischargeTask.case_id == case.case_id)
                .order_by(PostDischargeTask.day_offset.asc())
            )
        ).all()
        measurements = (
            await db.scalars(
                select(MeasurementReadOnly)
                .where(MeasurementReadOnly.pseudonym_id == case.pseudonym_id)
                .order_by(MeasurementReadOnly.measurement_date.asc())
            )
        ).all()

        return PostDischargeTimelineResponse(
            case_id=case.case_id,
            pseudonym_id=case.pseudonym_id,
            status="REDACTED" if redacted else case.status,
            admission_weight_kg=None if redacted else case.admission_weight_kg,
            discharge_weight_kg=None if redacted else case.discharge_weight_kg,
            target_weight_kg=None if redacted else case.target_weight_kg,
            tasks=[
                PostDischargeTaskItem(
                    task_id=t.task_id,
                    case_id=t.case_id,
                    pseudonym_id=t.pseudonym_id,
                    awc_id=t.awc_id,
                    day_offset=t.day_offset,
                    due_at=t.due_at,
                    status=t.status,
                    completed_measurement_id=t.completed_measurement_id,
                    escalated_at=t.escalated_at,
                )
                for t in tasks
            ],
            measurements=[]
            if redacted
            else [
                PostDischargeMeasurementItem(
                    measurement_id=m.measurement_id,
                    measurement_date=m.measurement_date,
                    weight_kg=m.weight_kg,
                    whz=m.whz,
                    oedema_grade=m.oedema_grade,
                    quality_status=m.quality_status,
                    source=m.source,
                )
                for m in measurements
            ],
        )

    async def record_post_discharge_followup(
        self,
        db: AsyncSession,
        principal: Principal,
        case_id: str,
        req: PostDischargeFollowupRequest,
    ) -> PostDischargeFollowupResponse:
        case = await self._fetch_scoped_case(db, principal, case_id)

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
            or req.oedema_grade.upper() in _OEDEMA_POSITIVE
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

    async def _validate_closure_proof(
        self,
        db: AsyncSession,
        case: CaseRecord,
        req: CaseCloseRequest,
    ) -> None:
        proof = req.closure_proof
        outcome = req.closure_outcome

        async def _validate_measurement(*, require_recovery_thresholds: bool) -> None:
            if not _has_text(proof.measurement_id):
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

        def _validate_structured_proof(*, require_counselling: bool = False, allow_location_note: bool = False) -> None:
            has_place = _has_text(proof.facility_id) or (
                allow_location_note and _has_text(proof.location_note)
            )
            if not has_place or proof.outcome_date is None or not _has_text(proof.verifier_id):
                raise HTTPException(
                    status_code=422,
                    detail=f"{outcome.value} requires facility_id/location_note, outcome_date, and verifier_id",
                )
            if require_counselling and not _has_text(proof.counselling_notes):
                raise HTTPException(
                    status_code=422,
                    detail="FAMILY_REFUSED_COUNSELLED requires counselling_notes",
                )

        if outcome == ClosureOutcome.RECOVERED_AT_AWC:
            await _validate_measurement(require_recovery_thresholds=True)
        elif outcome == ClosureOutcome.FALSE_POSITIVE_REMEASURED:
            await _validate_measurement(require_recovery_thresholds=False)
        elif outcome == ClosureOutcome.NRC_DISCHARGED_RECOVERED:
            if _has_text(proof.measurement_id):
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
    ):
        case = await self._fetch_scoped_case(db, principal, case_id)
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
                return await self._format_case_response(
                    db, principal, case, idempotent_replay=True
                )

        current_status = CaseStatus(case.status)
        validate_transition(current_status, target_status)
        await self._validate_closure_proof(db, case, req)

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
        return await self._format_case_response(db, principal, case)

    async def get_phc_inbox(
        self, db: AsyncSession, principal: Principal
    ) -> PhcInboxResponse:
        await apply_rls_context(db, principal)
        now = clock.get_now()
        terminal_vals = [s.value for s in TERMINAL_STATUSES]

        cases = (
            await db.scalars(
                select(CaseRecord)
                .where(CaseRecord.status.notin_(terminal_vals))
                .order_by(CaseRecord.is_express_lane.desc(), CaseRecord.sla_due_at.asc())
            )
        ).all()

        express_lane: list[PhcInboxItem] = []
        same_day_overflow: list[PhcInboxItem] = []
        routine_referrals: list[PhcInboxItem] = []

        for case in cases:
            consent_active: bool | None = None
            child_name: str | None = None
            mother_name: str | None = None
            status_val = case.status
            flag_val = case.tier1_primary_flag
            care_val = case.care_level

            if principal.role == Role.PHC_MO:
                consented = await _get_active_phc_consent(db, case.pseudonym_id)
                if consented is None:
                    consent_active = False
                    status_val = "REDACTED"
                    flag_val = "REDACTED"
                    care_val = "REDACTED"
                else:
                    pii_row, _grant = consented
                    consent_active = True
                    child_name = decrypt_pii(pii_row.child_name_enc)
                    mother_name = decrypt_pii(pii_row.mother_name_enc)
            elif principal.role == Role.SUPERVISOR:
                pii_row = await db.scalar(
                    select(BeneficiaryPii).where(
                        BeneficiaryPii.pseudonym_id == case.pseudonym_id
                    )
                )
                if pii_row is not None:
                    child_name = decrypt_pii(pii_row.child_name_enc)
                    mother_name = decrypt_pii(pii_row.mother_name_enc)

            item = PhcInboxItem(
                case_id=case.case_id,
                pseudonym_id=case.pseudonym_id,
                awc_id=case.awc_id,
                phc_id=case.phc_id,
                status=status_val,
                tier1_primary_flag=flag_val,
                care_level=care_val,
                is_express_lane=case.is_express_lane,
                is_overflow_queue=case.is_overflow_queue,
                sla_due_at=case.sla_due_at,
                escalation_level=case.escalation_level,
                acknowledged_at=case.acknowledged_at,
                consent_active=consent_active,
                child_name=child_name,
                mother_name=mother_name,
            )
            if case.is_express_lane and not case.is_overflow_queue:
                express_lane.append(item)
            elif case.is_express_lane and case.is_overflow_queue:
                same_day_overflow.append(item)
            elif case.status in {
                CaseStatus.REFERRED.value,
                CaseStatus.CONFIRMED_CASE.value,
                CaseStatus.FLAGGED.value,
            }:
                routine_referrals.append(item)

        mo_id = await _resolve_role_owner(
            db,
            Role.PHC_MO,
            awc_id=cases[0].awc_id if cases else "AWC-GDC-001",
            village_lgd_code=cases[0].village_lgd_code if cases else "538401",
            sector_id=cases[0].sector_id if cases else "GDC-SEC-01",
            block_id=principal.block_id or (cases[0].block_id if cases else "GDC-BLK-01"),
            phc_id=principal.phc_id or (cases[0].phc_id if cases else None) or "PHC-GDC-01",
        )
        shadow_stmt = select(func.count(ShadowAlertLog.shadow_id))
        if principal.role == Role.CDPO and principal.block_id:
            shadow_stmt = shadow_stmt.where(ShadowAlertLog.block_id == principal.block_id)
        elif principal.role == Role.PHC_MO:
            shadow_stmt = shadow_stmt.where(ShadowAlertLog.target_mo_id == mo_id)
        shadow_alerts_count = int((await db.scalar(shadow_stmt)) or 0)

        block_ids = {c.block_id for c in cases}
        if principal.block_id:
            block_ids.add(principal.block_id)
        batch_triage_active = False
        if block_ids:
            active_batch = await db.scalar(
                select(BlockTriageState).where(
                    BlockTriageState.block_id.in_(list(block_ids)),
                    BlockTriageState.batch_triage_active.is_(True),
                )
            )
            if active_batch is not None and (
                active_batch.batch_triage_expires_at is None
                or active_batch.batch_triage_expires_at > now
            ):
                batch_triage_active = True

        return PhcInboxResponse(
            express_lane=express_lane,
            same_day_overflow=same_day_overflow,
            routine_referrals=routine_referrals,
            shadow_alerts_count=shadow_alerts_count,
            daily_cap_used=get_mo_urgent_cap_count(mo_id, now),
            daily_cap_limit=get_mo_daily_cap_limit(),
            batch_triage_active=batch_triage_active,
        )

    async def toggle_shadow_mode(
        self,
        db: AsyncSession,
        principal: Principal,
        req: ShadowModeToggleRequest,
    ) -> BlockTriageStateResponse:
        target_block = req.block_id or principal.block_id
        if not target_block:
            raise HTTPException(status_code=422, detail="block_id is required")
        if principal.block_id and principal.block_id != target_block:
            raise HTTPException(status_code=403, detail="Cannot toggle shadow mode outside assigned block")

        now = clock.get_now()
        shadow_until = now + timedelta(days=req.duration_days) if req.enabled else None
        state = await db.scalar(
            select(BlockTriageState).where(BlockTriageState.block_id == target_block)
        )
        if state is None:
            state = BlockTriageState(
                block_id=target_block,
                shadow_mode_until=shadow_until,
                batch_triage_active=False,
                toggled_by=principal.user_id,
                updated_at=now,
            )
            db.add(state)
        else:
            state.shadow_mode_until = shadow_until
            state.toggled_by = principal.user_id
            state.updated_at = now

        await log_audit_event(
            db,
            actor_id=principal.user_id,
            action="CDPO_SHADOW_MODE_TOGGLED",
            target_id=target_block,
            payload={
                "enabled": req.enabled,
                "shadow_mode_until": shadow_until.isoformat() if shadow_until else None,
            },
        )
        await db.commit()
        return BlockTriageStateResponse(
            block_id=state.block_id,
            shadow_mode_until=state.shadow_mode_until,
            batch_triage_active=state.batch_triage_active,
            batch_triage_expires_at=state.batch_triage_expires_at,
            toggled_by=state.toggled_by,
            updated_at=state.updated_at,
        )

    async def toggle_batch_triage(
        self,
        db: AsyncSession,
        principal: Principal,
        req: BatchTriageToggleRequest,
    ) -> BlockTriageStateResponse:
        target_block = req.block_id or principal.block_id
        if not target_block and principal.role == Role.SUPERVISOR:
            target_block = "GDC-BLK-01"
        if not target_block:
            raise HTTPException(status_code=422, detail="block_id is required")
        if principal.role == Role.CDPO and principal.block_id and principal.block_id != target_block:
            raise HTTPException(status_code=403, detail="Cannot toggle batch triage outside assigned block")

        now = clock.get_now()
        expires_at = now + timedelta(hours=req.duration_hours) if req.active else None
        state = await db.scalar(
            select(BlockTriageState).where(BlockTriageState.block_id == target_block)
        )
        if state is None:
            state = BlockTriageState(
                block_id=target_block,
                batch_triage_active=req.active,
                batch_triage_expires_at=expires_at,
                toggled_by=principal.user_id,
                updated_at=now,
            )
            db.add(state)
        else:
            state.batch_triage_active = req.active
            state.batch_triage_expires_at = expires_at
            state.toggled_by = principal.user_id
            state.updated_at = now

        await log_audit_event(
            db,
            actor_id=principal.user_id,
            action="CDPO_BATCH_TRIAGE_TOGGLED",
            target_id=target_block,
            payload={
                "active": req.active,
                "batch_triage_expires_at": expires_at.isoformat() if expires_at else None,
            },
        )
        await db.commit()
        return BlockTriageStateResponse(
            block_id=state.block_id,
            shadow_mode_until=state.shadow_mode_until,
            batch_triage_active=state.batch_triage_active,
            batch_triage_expires_at=state.batch_triage_expires_at,
            toggled_by=state.toggled_by,
            updated_at=state.updated_at,
        )

    async def get_referral_qr(
        self,
        db: AsyncSession,
        principal: Principal,
        case_id: str,
    ) -> CaseReferralQrResponse:
        case = await self._fetch_scoped_case(db, principal, case_id)
        qr_payload, expected_sig8 = sign_referral_slip_qr(case.case_id, case.pseudonym_id)
        if case.referral_qr_sig8 is None and case.status == CaseStatus.REFERRED.value:
            case.referral_qr_sig8 = expected_sig8
            await db.commit()
        sig8 = case.referral_qr_sig8 or expected_sig8
        return CaseReferralQrResponse(
            case_id=case.case_id,
            pseudonym_id=case.pseudonym_id,
            status=case.status,
            qr_sig8=sig8,
            qr_payload=f"PS:{QrPayloadType.REFERRAL_SLIP.value}:{case.case_id}:{case.pseudonym_id}:{sig8}",
        )

    async def verify_arrival(
        self,
        db: AsyncSession,
        principal: Principal,
        case_id: str,
        req: CaseVerifyArrivalRequest,
    ) -> CaseVerifyArrivalResponse:
        case = await self._fetch_scoped_case(db, principal, case_id)
        now = clock.get_now()

        if req.transition_key:
            existing_event = await db.scalar(
                select(CaseEvent).where(
                    CaseEvent.case_id == case_id,
                    CaseEvent.to_status == CaseStatus.ARRIVED_VERIFIED.value,
                    CaseEvent.transition_key == req.transition_key,
                )
            )
            if existing_event is not None:
                latency = float((existing_event.metadata_json or {}).get("arrival_latency_hours", 0.0))
                return CaseVerifyArrivalResponse(
                    case_id=case.case_id,
                    pseudonym_id=case.pseudonym_id,
                    status=case.status,
                    referral_qr_sig8=case.referral_qr_sig8 or "",
                    arrival_verified_at=case.arrival_verified_at or now,
                    arrival_latency_hours=latency,
                    idempotent_replay=True,
                )

        current_status = CaseStatus(case.status)
        validate_transition(current_status, CaseStatus.ARRIVED_VERIFIED)

        _, expected_sig8 = sign_referral_slip_qr(case.case_id, case.pseudonym_id)
        stored_sig8 = (case.referral_qr_sig8 or expected_sig8).upper()

        if req.qr_payload:
            verified = await verify_qr_payload(
                req.qr_payload,
                expected_type=QrPayloadType.REFERRAL_SLIP,
                db=db,
                actor_id=principal.user_id,
                now=now,
            )
            if (
                verified.case_id != case.case_id
                or verified.pseudonym_id != case.pseudonym_id
                or not hmac.compare_digest(verified.sig8.upper(), stored_sig8)
            ):
                await log_audit_event(
                    db,
                    actor_id=principal.user_id,
                    action="QR_VERIFY_FAILED",
                    target_id=case.case_id,
                    payload={"reason": "Referral QR slip does not match case or stored sig8"},
                )
                await db.commit()
                raise HTTPException(
                    status_code=400,
                    detail="Referral QR slip does not match this case",
                )
        else:
            candidate_sig8 = (req.sig8 or "").strip().upper()
            if len(candidate_sig8) != 8 or not hmac.compare_digest(candidate_sig8, stored_sig8):
                await log_audit_event(
                    db,
                    actor_id=principal.user_id,
                    action="QR_VERIFY_FAILED",
                    target_id=case.case_id,
                    payload={"reason": "Referral QR sig8 verification failed"},
                )
                await db.commit()
                raise HTTPException(
                    status_code=400,
                    detail="Referral QR signature verification failed",
                )

        referred_event = await db.scalar(
            select(CaseEvent)
            .where(
                CaseEvent.case_id == case.case_id,
                CaseEvent.to_status == CaseStatus.REFERRED.value,
            )
            .order_by(CaseEvent.created_at.desc())
            .limit(1)
        )
        referred_at = referred_event.created_at if referred_event is not None else case.created_at
        latency_hours = round(max(0.0, (now - referred_at).total_seconds() / 3600.0), 2)

        case.status = CaseStatus.ARRIVED_VERIFIED.value
        case.referral_qr_sig8 = stored_sig8
        case.arrival_verified_at = now
        case.owner_user_id = principal.user_id
        case.owner_role = principal.role.value
        case.sla_due_at = now + timedelta(hours=_DEFAULT_SLA_HOURS[CaseStatus.ARRIVED_VERIFIED])

        db.add(
            CaseEvent(
                event_id=f"ce-{uuid4().hex[:12]}",
                case_id=case.case_id,
                from_status=current_status.value,
                to_status=CaseStatus.ARRIVED_VERIFIED.value,
                actor_id=principal.user_id,
                notes=req.notes or "PHC arrival verified via referral QR",
                metadata_json={
                    "arrival_latency_hours": latency_hours,
                    "referral_qr_sig8": stored_sig8,
                },
                transition_key=req.transition_key,
            )
        )
        await log_audit_event(
            db,
            actor_id=principal.user_id,
            action="PHC_ARRIVAL_VERIFIED",
            target_id=case.case_id,
            payload={
                "pseudonym_id": case.pseudonym_id,
                "arrival_latency_hours": latency_hours,
                "referral_qr_sig8": stored_sig8,
            },
        )
        await db.commit()
        return CaseVerifyArrivalResponse(
            case_id=case.case_id,
            pseudonym_id=case.pseudonym_id,
            status=case.status,
            referral_qr_sig8=stored_sig8,
            arrival_verified_at=now,
            arrival_latency_hours=latency_hours,
            idempotent_replay=False,
        )
