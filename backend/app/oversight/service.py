from datetime import datetime
from typing import Any
from uuid import uuid4

from fastapi import HTTPException
from sqlalchemy import and_, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.models import User
from app.beneficiary.models import GrievanceTicket
from app.beneficiary.schemas import GrievanceTicketResponse
from app.cases.intake import _load_awc_hierarchy_map
from app.cases.models import CaseEvent, CaseRecord
from app.cdpo.models import AwcDirectory
from app.handovers.models import HandoverAnticollusionAlert
from app.identity.models import Beneficiary
from app.oversight.models import SupervisionVisit, WorkerTask
from app.oversight.schemas import (
    CentreWorkerItem,
    FraudAlertItem,
    FraudAlertResolveRequest,
    OversightGrievanceUpdateRequest,
    SupervisionVisitCreateRequest,
    SupervisionVisitResponse,
    WorkerTaskCreateRequest,
    WorkerTaskResponse,
)
from app.shared.audit_stub import log_audit_event
from app.shared.auth_stub import Principal, apply_rls_context, set_system_rls_context
from app.shared.clock import get_now
from app.shared.enums import Role

OPEN_GRIEVANCE_STATUSES: tuple[str, ...] = ("OPEN", "IN_PROGRESS")


async def awcs_in_principal_scope(
    db: AsyncSession, principal: Principal
) -> set[str] | None:
    """Return set of AWC IDs in principal's geography across hierarchy CSV + DB tables, or None for global SYSTEM."""
    if principal.role == Role.AWW:
        return {principal.awc_id} if principal.awc_id else set()

    hierarchy = _load_awc_hierarchy_map()
    scoped: set[str] = set()

    if principal.role == Role.ASHA:
        if not principal.village_lgd_code:
            return {principal.awc_id} if principal.awc_id else set()
        # Hierarchy CSV lookup isn't keyed by village_lgd_code; query DB tables cleanly
        await set_system_rls_context(db)
        rows = (
            await db.scalars(
                select(AwcDirectory.awc_id).where(
                    AwcDirectory.village_lgd_code == principal.village_lgd_code
                )
            )
        ).all()
        scoped.update(rows)
        ben_rows = (
            await db.scalars(
                select(Beneficiary.awc_id).where(
                    Beneficiary.village_lgd_code == principal.village_lgd_code
                )
            )
        ).all()
        scoped.update(r for r in ben_rows if r)
        await apply_rls_context(db, principal)
        return scoped

    if principal.role == Role.SUPERVISOR:
        if not principal.sector_id:
            return set()
        scoped.update(awc for awc, (sec, _, _) in hierarchy.items() if sec == principal.sector_id)
        col_awc = AwcDirectory.sector_id == principal.sector_id
        col_ben = Beneficiary.sector_id == principal.sector_id
        col_usr = User.sector_id == principal.sector_id
    elif principal.role == Role.CDPO:
        if not principal.block_id:
            return set()
        scoped.update(awc for awc, (_, blk, _) in hierarchy.items() if blk == principal.block_id)
        col_awc = AwcDirectory.block_id == principal.block_id
        col_ben = Beneficiary.block_id == principal.block_id
        col_usr = User.block_id == principal.block_id
    elif principal.role == Role.PHC_MO:
        if not principal.phc_id:
            return set()
        scoped.update(awc for awc, (_, _, phc) in hierarchy.items() if phc == principal.phc_id)
        col_awc = AwcDirectory.phc_id == principal.phc_id
        col_ben = None
        col_usr = User.phc_id == principal.phc_id
    elif principal.role == Role.DPO:
        if not principal.district_id:
            return None
        # Gadchiroli CSV hierarchy belongs to district GDC
        if principal.district_id == "GDC":
            scoped.update(hierarchy.keys())
        col_awc = AwcDirectory.district_id == principal.district_id
        col_ben = Beneficiary.district_id == principal.district_id
        col_usr = User.district_id == principal.district_id
    else:
        return set()

    await set_system_rls_context(db)
    scoped.update(r for r in (await db.scalars(select(AwcDirectory.awc_id).where(col_awc))).all() if r)
    if col_ben is not None:
        scoped.update(r for r in (await db.scalars(select(Beneficiary.awc_id).where(col_ben))).all() if r)
    scoped.update(r for r in (await db.scalars(select(User.awc_id).where(col_usr))).all() if r)
    await apply_rls_context(db, principal)
    return scoped


def _assert_awc_in_scope(awc_id: str, scoped_awcs: set[str] | None) -> None:
    if scoped_awcs is not None and awc_id not in scoped_awcs:
        raise HTTPException(status_code=403, detail="AWC outside your assigned geographic scope")


def _to_visit_response(row: SupervisionVisit) -> SupervisionVisitResponse:
    return SupervisionVisitResponse(
        visit_id=row.visit_id,
        awc_id=row.awc_id,
        sector_id=row.sector_id,
        block_id=row.block_id,
        inspector_user_id=row.inspector_user_id,
        inspector_role=row.inspector_role,
        visited_at=row.visited_at,
        checklist_json=dict(row.checklist_json or {}),
        score_pct=row.score_pct,
        audit_remeasures_json=row.audit_remeasures_json,
        photo_media_id=row.photo_media_id,
        gps_lat=row.gps_lat,
        gps_lon=row.gps_lon,
        notes=row.notes,
        created_at=row.created_at,
    )


def _to_task_response(row: WorkerTask) -> WorkerTaskResponse:
    return WorkerTaskResponse(
        task_id=row.task_id,
        awc_id=row.awc_id,
        from_user_id=row.from_user_id,
        from_role=row.from_role,
        to_user_id=row.to_user_id,
        to_role=row.to_role,
        case_id=row.case_id,
        note_text=row.note_text,
        due_date=row.due_date,
        done=row.done,
        done_by=row.done_by,
        done_at=row.done_at,
        created_at=row.created_at,
    )


def _to_fraud_alert_item(row: HandoverAnticollusionAlert) -> FraudAlertItem:
    return FraudAlertItem(
        alert_id=row.alert_id,
        handover_id=row.handover_id,
        aww_user_id=row.aww_user_id,
        pseudonym_id=row.pseudonym_id,
        awc_id=row.awc_id,
        indicator_code=row.indicator_code,
        severity=row.severity,
        details_json=row.details_json,
        status=row.status,
        resolved_by=row.resolved_by,
        resolution_how=row.resolution_how,
        resolution_note=row.resolution_note,
        photo_object_id=row.photo_object_id,
        created_at=row.created_at,
        resolved_at=row.resolved_at,
    )


def _to_grievance_response(row: GrievanceTicket) -> GrievanceTicketResponse:
    return GrievanceTicketResponse(
        ticket_id=row.ticket_id,
        account_id=row.account_id,
        pseudonym_id=row.pseudonym_id,
        awc_id=row.awc_id,
        sector_id=row.sector_id,
        category=row.category,
        description=row.description,
        photo_media_id=row.photo_media_id,
        sms_updates=row.sms_updates,
        status=row.status,
        assigned_to_user_id=row.assigned_to_user_id,
        resolution_notes=row.resolution_notes,
        timeline_json=list(row.timeline_json or []),
        created_at=row.created_at,
        resolved_at=row.resolved_at,
    )


class OversightService:
    async def list_centre_visits(
        self,
        db: AsyncSession,
        principal: Principal,
        awc_id: str | None = None,
        month: str | None = None,
    ) -> list[SupervisionVisitResponse]:
        scoped_awcs = await awcs_in_principal_scope(db, principal)
        await apply_rls_context(db, principal)
        stmt = select(SupervisionVisit)
        if principal.role == Role.SUPERVISOR and principal.sector_id:
            stmt = stmt.where(SupervisionVisit.sector_id == principal.sector_id)
        elif principal.role == Role.CDPO and principal.block_id:
            stmt = stmt.where(SupervisionVisit.block_id == principal.block_id)
        elif scoped_awcs is not None:
            if not scoped_awcs:
                return []
            stmt = stmt.where(SupervisionVisit.awc_id.in_(scoped_awcs))
        if awc_id:
            _assert_awc_in_scope(awc_id, scoped_awcs)
            stmt = stmt.where(SupervisionVisit.awc_id == awc_id)
        rows = (await db.scalars(stmt.order_by(SupervisionVisit.visited_at.desc()))).all()
        if month:
            rows = [r for r in rows if r.visited_at.strftime("%Y-%m") == month]
        return [_to_visit_response(r) for r in rows]

    async def create_centre_visit(
        self,
        db: AsyncSession,
        principal: Principal,
        req: SupervisionVisitCreateRequest,
    ) -> SupervisionVisitResponse:
        scoped_awcs = await awcs_in_principal_scope(db, principal)
        _assert_awc_in_scope(req.awc_id, scoped_awcs)
        await apply_rls_context(db, principal)
        now = get_now()
        hierarchy = _load_awc_hierarchy_map()
        sec, blk, _ = hierarchy.get(
            req.awc_id, (principal.sector_id, principal.block_id, None)
        )
        if req.score_pct is not None:
            score_pct = req.score_pct
        elif req.checklist_json:
            trues = sum(1 for v in req.checklist_json.values() if v)
            score_pct = round(100 * trues / len(req.checklist_json))
        else:
            score_pct = 0

        visit = SupervisionVisit(
            visit_id=f"SUPV-{uuid4().hex[:12].upper()}",
            awc_id=req.awc_id,
            sector_id=sec or principal.sector_id,
            block_id=blk or principal.block_id,
            inspector_user_id=principal.user_id,
            inspector_role=principal.role.value,
            visited_at=req.visited_at or now,
            checklist_json=dict(req.checklist_json),
            score_pct=score_pct,
            audit_remeasures_json=[
                item.model_dump() for item in req.audit_remeasures_json
            ]
            if req.audit_remeasures_json
            else None,
            photo_media_id=req.photo_media_id,
            gps_lat=req.gps_lat,
            gps_lon=req.gps_lon,
            notes=req.notes,
        )
        db.add(visit)
        await log_audit_event(
            db,
            actor_id=principal.user_id,
            action="SUPERVISION_VISIT_RECORDED",
            target_id=visit.visit_id,
            payload={"awc_id": req.awc_id, "score_pct": score_pct},
        )
        await db.commit()
        await db.refresh(visit)
        return _to_visit_response(visit)

    async def list_centre_workers(
        self,
        db: AsyncSession,
        principal: Principal,
        awc_id: str | None = None,
    ) -> list[CentreWorkerItem]:
        scoped_awcs = await awcs_in_principal_scope(db, principal)
        if awc_id:
            _assert_awc_in_scope(awc_id, scoped_awcs)
        await set_system_rls_context(db)
        base_stmt = select(User).where(
            User.role.in_(["AWW", "ASHA"]),
            User.is_active.is_(True),
        )
        rows: list[User] = []
        if awc_id:
            rows = list(
                (
                    await db.scalars(
                        base_stmt.where(User.awc_id == awc_id).order_by(
                            User.role.asc(), User.user_id.asc()
                        )
                    )
                ).all()
            )
            if not rows:
                target_sector = await db.scalar(
                    select(AwcDirectory.sector_id).where(AwcDirectory.awc_id == awc_id)
                )
                sector_scope = target_sector or principal.sector_id
                if sector_scope:
                    rows = list(
                        (
                            await db.scalars(
                                base_stmt.where(User.sector_id == sector_scope).order_by(
                                    User.role.asc(), User.user_id.asc()
                                )
                            )
                        ).all()
                    )
        else:
            stmt = base_stmt
            if principal.role == Role.SUPERVISOR and principal.sector_id:
                stmt = stmt.where(User.sector_id == principal.sector_id)
            elif principal.role == Role.CDPO and principal.block_id:
                stmt = stmt.where(User.block_id == principal.block_id)
            elif principal.role == Role.DPO and principal.district_id:
                stmt = stmt.where(User.district_id == principal.district_id)
            elif scoped_awcs is not None:
                if not scoped_awcs:
                    return []
                stmt = stmt.where(User.awc_id.in_(scoped_awcs))
            rows = list(
                (await db.scalars(stmt.order_by(User.role.asc(), User.user_id.asc()))).all()
            )
        return [
            CentreWorkerItem(
                user_id=u.user_id,
                full_name=u.full_name,
                role=u.role,
                awc_id=u.awc_id,
                village_lgd_code=u.village_lgd_code,
            )
            for u in rows
        ]

    async def list_worker_tasks(
        self,
        db: AsyncSession,
        principal: Principal,
        awc_id: str | None = None,
        done: bool | None = None,
    ) -> list[WorkerTaskResponse]:
        await apply_rls_context(db, principal)
        stmt = select(WorkerTask)
        if principal.role in {Role.AWW, Role.ASHA}:
            if principal.awc_id:
                stmt = stmt.where(
                    or_(
                        WorkerTask.to_user_id == principal.user_id,
                        and_(
                            WorkerTask.awc_id == principal.awc_id,
                            WorkerTask.to_role == principal.role.value,
                        ),
                    )
                )
            else:
                stmt = stmt.where(
                    or_(
                        WorkerTask.to_user_id == principal.user_id,
                        WorkerTask.to_role == principal.role.value,
                    )
                )
        else:
            scoped_awcs = await awcs_in_principal_scope(db, principal)
            if awc_id:
                _assert_awc_in_scope(awc_id, scoped_awcs)
                stmt = stmt.where(WorkerTask.awc_id == awc_id)
            elif scoped_awcs is not None:
                if not scoped_awcs:
                    return []
                stmt = stmt.where(WorkerTask.awc_id.in_(scoped_awcs))
        if done is not None:
            stmt = stmt.where(WorkerTask.done.is_(done))
        rows = (await db.scalars(stmt.order_by(WorkerTask.created_at.desc()))).all()
        return [_to_task_response(r) for r in rows]

    async def create_worker_task(
        self,
        db: AsyncSession,
        principal: Principal,
        req: WorkerTaskCreateRequest,
    ) -> WorkerTaskResponse:
        scoped_awcs = await awcs_in_principal_scope(db, principal)
        _assert_awc_in_scope(req.awc_id, scoped_awcs)
        await apply_rls_context(db, principal)
        task = WorkerTask(
            task_id=f"TSK-{uuid4().hex[:12].upper()}",
            awc_id=req.awc_id,
            from_user_id=principal.user_id,
            from_role=principal.role.value,
            to_user_id=req.to_user_id,
            to_role=req.to_role,
            case_id=req.case_id,
            note_text=req.note_text.strip(),
            due_date=req.due_date,
            done=False,
        )
        db.add(task)

        if req.case_id and req.to_user_id:
            case_row = await db.scalar(
                select(CaseRecord).where(CaseRecord.case_id == req.case_id)
            )
            if case_row is not None:
                case_row.owner_user_id = req.to_user_id
                case_row.owner_role = req.to_role
                db.add(
                    CaseEvent(
                        event_id=f"CE-{uuid4().hex[:12].upper()}",
                        case_id=case_row.case_id,
                        from_status=case_row.status,
                        to_status=case_row.status,
                        actor_id=principal.user_id,
                        notes=f"Task assigned to {req.to_user_id}: {req.note_text.strip()}",
                    )
                )

        await log_audit_event(
            db,
            actor_id=principal.user_id,
            action="WORKER_TASK_CREATED",
            target_id=task.task_id,
            payload={
                "awc_id": req.awc_id,
                "to_role": req.to_role,
                "to_user_id": req.to_user_id,
                "case_id": req.case_id,
            },
        )
        await db.commit()
        await db.refresh(task)
        return _to_task_response(task)

    async def mark_task_done(
        self,
        db: AsyncSession,
        principal: Principal,
        task_id: str,
    ) -> WorkerTaskResponse:
        scoped_awcs = await awcs_in_principal_scope(db, principal)
        await apply_rls_context(db, principal)
        task = await db.scalar(select(WorkerTask).where(WorkerTask.task_id == task_id))
        if task is None:
            raise HTTPException(status_code=404, detail="Worker task not found")
        if principal.role not in {Role.AWW, Role.ASHA} and scoped_awcs is not None and task.awc_id not in scoped_awcs:
            raise HTTPException(status_code=404, detail="Worker task not found")
        task.done = True
        task.done_by = principal.user_id
        task.done_at = get_now()
        await log_audit_event(
            db,
            actor_id=principal.user_id,
            action="WORKER_TASK_DONE",
            target_id=task_id,
            payload={"awc_id": task.awc_id},
        )
        await db.commit()
        await db.refresh(task)
        return _to_task_response(task)

    async def list_fraud_alerts(
        self,
        db: AsyncSession,
        principal: Principal,
        status: str | None = None,
        awc_id: str | None = None,
    ) -> list[FraudAlertItem]:
        scoped_awcs = await awcs_in_principal_scope(db, principal)
        await apply_rls_context(db, principal)
        stmt = select(HandoverAnticollusionAlert)
        if awc_id:
            _assert_awc_in_scope(awc_id, scoped_awcs)
            stmt = stmt.where(HandoverAnticollusionAlert.awc_id == awc_id)
        elif scoped_awcs is not None:
            if not scoped_awcs:
                return []
            stmt = stmt.where(HandoverAnticollusionAlert.awc_id.in_(scoped_awcs))
        if status:
            stmt = stmt.where(HandoverAnticollusionAlert.status == status.upper())
        rows = (
            await db.scalars(
                stmt.order_by(HandoverAnticollusionAlert.created_at.desc())
            )
        ).all()
        return [_to_fraud_alert_item(r) for r in rows]

    async def resolve_fraud_alert(
        self,
        db: AsyncSession,
        principal: Principal,
        alert_id: str,
        req: FraudAlertResolveRequest,
    ) -> FraudAlertItem:
        scoped_awcs = await awcs_in_principal_scope(db, principal)
        await apply_rls_context(db, principal)
        alert = await db.scalar(
            select(HandoverAnticollusionAlert).where(
                HandoverAnticollusionAlert.alert_id == alert_id
            )
        )
        if alert is None or (scoped_awcs is not None and alert.awc_id not in scoped_awcs):
            raise HTTPException(status_code=404, detail="Fraud alert not found")

        now = get_now()
        alert.resolution_how = req.resolution_how
        alert.resolution_note = req.resolution_note.strip()
        if req.photo_object_id:
            alert.photo_object_id = req.photo_object_id

        if req.resolution_how == "VERIFIED_IN_PERSON":
            alert.status = "RESOLVED"
            alert.resolved_by = principal.user_id
            alert.resolved_at = now
        else:
            alert.status = "ASSIGNED"
            db.add(
                WorkerTask(
                    task_id=f"TSK-{uuid4().hex[:12].upper()}",
                    awc_id=alert.awc_id,
                    from_user_id=principal.user_id,
                    from_role=principal.role.value,
                    to_user_id=req.to_user_id,
                    to_role=req.to_role,
                    note_text=f"Fraud alert {alert.alert_id} ({alert.indicator_code}): {req.resolution_note.strip()}",
                    due_date=req.due_date,
                    done=False,
                )
            )

        await log_audit_event(
            db,
            actor_id=principal.user_id,
            action="FRAUD_ALERT_TRIAGED",
            target_id=alert_id,
            payload={
                "resolution_how": req.resolution_how,
                "status": alert.status,
                "awc_id": alert.awc_id,
            },
        )
        await db.commit()
        await db.refresh(alert)
        return _to_fraud_alert_item(alert)

    async def list_grievances(
        self,
        db: AsyncSession,
        principal: Principal,
        status: str | None = None,
        awc_id: str | None = None,
        open_only: bool = False,
    ) -> list[GrievanceTicketResponse]:
        scoped_awcs = await awcs_in_principal_scope(db, principal)
        await apply_rls_context(db, principal)
        stmt = select(GrievanceTicket)
        if awc_id:
            _assert_awc_in_scope(awc_id, scoped_awcs)
            stmt = stmt.where(GrievanceTicket.awc_id == awc_id)
        elif principal.role == Role.SUPERVISOR and principal.sector_id:
            stmt = stmt.where(
                or_(
                    GrievanceTicket.sector_id == principal.sector_id,
                    GrievanceTicket.awc_id.in_(scoped_awcs or set()),
                )
            )
        elif scoped_awcs is not None:
            if not scoped_awcs:
                return []
            stmt = stmt.where(GrievanceTicket.awc_id.in_(scoped_awcs))
        if open_only:
            stmt = stmt.where(GrievanceTicket.status.in_(OPEN_GRIEVANCE_STATUSES))
        elif status:
            statuses = [s.strip().upper() for s in status.split(",") if s.strip()]
            if len(statuses) == 1:
                stmt = stmt.where(GrievanceTicket.status == statuses[0])
            elif statuses:
                stmt = stmt.where(GrievanceTicket.status.in_(statuses))
        rows = (
            await db.scalars(stmt.order_by(GrievanceTicket.created_at.desc()))
        ).all()
        return [_to_grievance_response(r) for r in rows]

    async def update_grievance(
        self,
        db: AsyncSession,
        principal: Principal,
        ticket_id: str,
        req: OversightGrievanceUpdateRequest,
    ) -> GrievanceTicketResponse:
        scoped_awcs = await awcs_in_principal_scope(db, principal)
        await apply_rls_context(db, principal)
        ticket = await db.scalar(
            select(GrievanceTicket).where(GrievanceTicket.ticket_id == ticket_id)
        )
        if ticket is None or (scoped_awcs is not None and ticket.awc_id not in scoped_awcs):
            raise HTTPException(status_code=404, detail="Grievance ticket not found")

        now = get_now()
        if req.status is not None:
            ticket.status = req.status
            if req.status == "RESOLVED":
                ticket.resolved_at = now
        if req.assigned_to_user_id is not None:
            ticket.assigned_to_user_id = req.assigned_to_user_id
        if req.resolution_notes is not None:
            ticket.resolution_notes = req.resolution_notes

        timeline = list(ticket.timeline_json or [])
        timeline.append(
            {
                "event": f"STATUS_{ticket.status}",
                "status": ticket.status,
                "note": req.resolution_notes,
                "by": principal.user_id,
                "role": principal.role.value,
                "at": now.isoformat(),
            }
        )
        ticket.timeline_json = timeline

        await log_audit_event(
            db,
            actor_id=principal.user_id,
            action="GRIEVANCE_TICKET_UPDATED",
            target_id=ticket_id,
            payload={
                "status": ticket.status,
                "assigned_to_user_id": ticket.assigned_to_user_id,
            },
        )
        await db.commit()
        await db.refresh(ticket)
        return _to_grievance_response(ticket)
