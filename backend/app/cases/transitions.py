from __future__ import annotations

from datetime import timedelta
import hmac
from uuid import uuid4

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.cases.fsm import (
    TERMINAL_STATUSES,
    validate_ownership_invariants,
    validate_transition,
)
from app.cases.models import BlockTriageState, CaseEvent
from app.cases.projection import DEFAULT_SLA_HOURS, fetch_scoped_case, project_case_detail
from app.cases.schemas import (
    BatchTriageToggleRequest,
    BlockTriageStateResponse,
    CaseAcknowledgeRequest,
    CaseDetailProjection,
    CaseEscalationAckRequest,
    CaseEscalationAckResponse,
    CaseTransitionRequest,
    CaseVerifyArrivalRequest,
    CaseVerifyArrivalResponse,
    CaseWatchActionRequest,
    CaseWatchActionResponse,
    ShadowModeToggleRequest,
)
from app.handovers.qr import sign_referral_slip_qr, verify_qr_payload
from app.shared import clock
from app.shared.audit_stub import log_audit_event
from app.shared.auth_stub import Principal
from app.shared.enums import CaseStatus, QrPayloadType, Role


class CaseTransitionService:
    async def transition_case(
        self,
        db: AsyncSession,
        principal: Principal,
        case_id: str,
        req: CaseTransitionRequest,
        *,
        auto_commit: bool = True,
    ) -> CaseDetailProjection:
        case = await fetch_scoped_case(db, principal, case_id)

        if req.transition_key:
            existing_event = await db.scalar(
                select(CaseEvent).where(
                    CaseEvent.case_id == case_id,
                    CaseEvent.to_status == req.to_status.value,
                    CaseEvent.transition_key == req.transition_key,
                )
            )
            if existing_event is not None:
                return await project_case_detail(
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
        next_owner_role = req.owner_role.value if req.owner_role else case.owner_role
        next_owner_id = req.owner_user_id or case.owner_user_id
        next_sla = req.sla_due_at or (
            now + timedelta(hours=DEFAULT_SLA_HOURS.get(req.to_status, 48))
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
        return await project_case_detail(db, principal, case)

    async def acknowledge_case(
        self,
        db: AsyncSession,
        principal: Principal,
        case_id: str,
        req: CaseAcknowledgeRequest,
    ) -> CaseDetailProjection:
        if principal.role not in {Role.PHC_MO, Role.SUPERVISOR}:
            raise HTTPException(
                status_code=403,
                detail="Only PHC_MO or emergency backup SUPERVISOR may acknowledge clinical SLA",
            )
        case = await fetch_scoped_case(db, principal, case_id)
        if req.transition_key:
            existing_event = await db.scalar(
                select(CaseEvent).where(
                    CaseEvent.case_id == case_id,
                    CaseEvent.to_status == case.status,
                    CaseEvent.transition_key == req.transition_key,
                )
            )
            if existing_event is not None:
                return await project_case_detail(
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
        return await project_case_detail(db, principal, case)

    async def acknowledge_escalation(
        self,
        db: AsyncSession,
        principal: Principal,
        case_id: str,
        req: CaseEscalationAckRequest,
    ) -> CaseEscalationAckResponse:
        if principal.role != Role.CDPO:
            raise HTTPException(
                status_code=403,
                detail="Only CDPO may acknowledge escalated cases",
            )
        case = await fetch_scoped_case(db, principal, case_id)
        if case.escalation_level < 2 and case.owner_role != Role.CDPO.value:
            raise HTTPException(
                status_code=409,
                detail="Case is not escalated to CDPO (requires escalation_level >= 2 or owner_role == CDPO)",
            )

        if req.transition_key:
            existing_events = (
                await db.scalars(
                    select(CaseEvent).where(
                        CaseEvent.case_id == case_id,
                        CaseEvent.transition_key == req.transition_key,
                    )
                )
            ).all()
            existing_ack = next(
                (
                    ev
                    for ev in existing_events
                    if (ev.metadata_json or {}).get("event_type") == "CDPO_ESCALATION_ACK"
                ),
                None,
            )
            if existing_ack is not None:
                return CaseEscalationAckResponse(
                    case_id=case.case_id,
                    pseudonym_id=case.pseudonym_id,
                    status=case.status,
                    escalation_level=case.escalation_level,
                    owner_role=case.owner_role,
                    acknowledged_at=case.acknowledged_at,
                    escalation_acknowledged_at=existing_ack.created_at,
                    escalation_acknowledged_by=existing_ack.actor_id,
                    idempotent_replay=True,
                )

        now = clock.get_now()
        # CDPO escalation acknowledgment is administrative oversight: NEVER mutate case.acknowledged_at.
        db.add(
            CaseEvent(
                event_id=f"ce-{uuid4().hex[:12]}",
                case_id=case.case_id,
                from_status=case.status,
                to_status=case.status,
                actor_id=principal.user_id,
                notes=req.notes or "CDPO escalation acknowledged",
                metadata_json={
                    "event_type": "CDPO_ESCALATION_ACK",
                    "escalation_level": case.escalation_level,
                    "owner_role": case.owner_role,
                },
                transition_key=req.transition_key,
            )
        )
        await log_audit_event(
            db,
            actor_id=principal.user_id,
            action="CDPO_ESCALATION_ACK",
            target_id=case.case_id,
            payload={
                "escalation_level": case.escalation_level,
                "owner_role": case.owner_role,
                "acknowledged_at_preserved": (
                    case.acknowledged_at.isoformat() if case.acknowledged_at else None
                ),
                "notes": req.notes,
            },
        )
        await db.commit()
        return CaseEscalationAckResponse(
            case_id=case.case_id,
            pseudonym_id=case.pseudonym_id,
            status=case.status,
            escalation_level=case.escalation_level,
            owner_role=case.owner_role,
            acknowledged_at=case.acknowledged_at,
            escalation_acknowledged_at=now,
            escalation_acknowledged_by=principal.user_id,
        )

    async def log_watch_action(
        self,
        db: AsyncSession,
        principal: Principal,
        case_id: str,
        req: CaseWatchActionRequest,
    ) -> CaseWatchActionResponse:
        if principal.role not in {Role.CDPO, Role.SUPERVISOR}:
            raise HTTPException(
                status_code=403,
                detail="Only CDPO or SUPERVISOR may log case watch actions",
            )
        case = await fetch_scoped_case(db, principal, case_id)

        if req.transition_key:
            existing_events = (
                await db.scalars(
                    select(CaseEvent).where(
                        CaseEvent.case_id == case_id,
                        CaseEvent.transition_key == req.transition_key,
                    )
                )
            ).all()
            existing_watch = next(
                (
                    ev
                    for ev in existing_events
                    if (ev.metadata_json or {}).get("event_type") == "CASE_WATCH_ACTION"
                ),
                None,
            )
            if existing_watch is not None:
                return CaseWatchActionResponse(
                    event_id=existing_watch.event_id,
                    case_id=case.case_id,
                    action_type=req.action_type,
                    notes=existing_watch.notes or req.notes,
                    actor_id=existing_watch.actor_id,
                    actor_role=(existing_watch.metadata_json or {}).get(
                        "actor_role", principal.role.value
                    ),
                    sla_due_at=case.sla_due_at,
                    acknowledged_at=case.acknowledged_at,
                    logged_at=existing_watch.created_at,
                    idempotent_replay=True,
                )

        now = clock.get_now()
        event_id = f"ce-{uuid4().hex[:12]}"
        # Watch actions must not mutate clinical SLA timestamps.
        db.add(
            CaseEvent(
                event_id=event_id,
                case_id=case.case_id,
                from_status=case.status,
                to_status=case.status,
                actor_id=principal.user_id,
                notes=req.notes,
                metadata_json={
                    "event_type": "CASE_WATCH_ACTION",
                    "action_type": req.action_type,
                    "actor_role": principal.role.value,
                },
                transition_key=req.transition_key,
            )
        )
        await log_audit_event(
            db,
            actor_id=principal.user_id,
            action=f"CASE_WATCH_{req.action_type}",
            target_id=case.case_id,
            payload={
                "action_type": req.action_type,
                "actor_role": principal.role.value,
                "notes": req.notes,
            },
        )
        await db.commit()
        return CaseWatchActionResponse(
            event_id=event_id,
            case_id=case.case_id,
            action_type=req.action_type,
            notes=req.notes,
            actor_id=principal.user_id,
            actor_role=principal.role.value,
            sla_due_at=case.sla_due_at,
            acknowledged_at=case.acknowledged_at,
            logged_at=now,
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
                "reason": req.reason,
            },
        )
        await db.commit()
        return BlockTriageStateResponse(
            block_id=state.block_id,
            shadow_mode_until=state.shadow_mode_until,
            batch_triage_active=state.batch_triage_active,
            batch_triage_expires_at=state.batch_triage_expires_at,
            toggled_by=state.toggled_by,
            reason=req.reason,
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
                "reason": req.reason,
            },
        )
        await db.commit()
        return BlockTriageStateResponse(
            block_id=state.block_id,
            shadow_mode_until=state.shadow_mode_until,
            batch_triage_active=state.batch_triage_active,
            batch_triage_expires_at=state.batch_triage_expires_at,
            toggled_by=state.toggled_by,
            reason=req.reason,
            updated_at=state.updated_at,
        )

    async def verify_arrival(
        self,
        db: AsyncSession,
        principal: Principal,
        case_id: str,
        req: CaseVerifyArrivalRequest,
    ) -> CaseVerifyArrivalResponse:
        case = await fetch_scoped_case(db, principal, case_id)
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
        case.sla_due_at = now + timedelta(hours=DEFAULT_SLA_HOURS[CaseStatus.ARRIVED_VERIFIED])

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
