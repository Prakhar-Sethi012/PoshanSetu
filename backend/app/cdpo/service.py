from datetime import date, datetime, time, timedelta, timezone
from typing import Any
from uuid import uuid4

from fastapi import HTTPException
from sqlalchemy import func, or_, select, text
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import IntegrityError

from app.asha.models import AshaVisit
from app.auth.models import User
from app.auth.service import hash_mpin
from app.aww.models import HomeVisit
from app.beneficiary.models import GrievanceTicket
from app.cases.models import CaseEvent, CaseRecord, MeasurementReadOnly
from app.cases.queries import _case_scope_filters, sam_nrc_open_case_filters
from app.cdpo.models import AwcDirectory, CdpoWatchAction, IncentiveApproval
from app.cdpo.schemas import (
    AwcCreate,
    AwcUpdate,
    IncentiveDecision,
    MpinReset,
    StaffCreate,
    StaffUpdate,
    WatchActionCreate,
)
from app.handovers.models import HandoverAnticollusionAlert, HandoverEvent
from app.identity.models import Beneficiary
from app.oversight.models import SupervisionVisit, WorkerTask
from app.oversight.service import OPEN_GRIEVANCE_STATUSES, awcs_in_principal_scope
from app.shared.audit_stub import log_audit_event
from app.shared.auth_stub import Principal
from app.shared.clock import get_now
from app.shared.enums import Role

_STAFF_ROLES = ("AWW", "ASHA", "SUPERVISOR")
_INCENTIVE_ROLES = ("AWW", "ASHA")
_COMPLETED_HANDOVER_STATUSES = {
    "VERIFIED_COMPLETED",
    "VERIFIED_BY_ASHA_COSIGN",
    "FALLBACK_COMPLETED",
}


def _scope(principal: Principal) -> tuple[str, str]:
    if principal.role == Role.CDPO and principal.block_id:
        return "block_id", principal.block_id
    if principal.role == Role.DPO and principal.district_id:
        return "district_id", principal.district_id
    raise HTTPException(status_code=403, detail="A block or district scope is required")


def _scope_ctes(principal: Principal) -> tuple[str, dict[str, str]]:
    column, value = _scope(principal)
    where = f"{column} = :scope_id"
    return (
        f"""
        scope_awcs AS (
            SELECT awc_id FROM clinical_core.awc_directory WHERE {where}
            UNION
            SELECT awc_id FROM clinical_core.beneficiaries
            WHERE {where} AND awc_id IS NOT NULL
            UNION
            SELECT awc_id FROM clinical_core.users
            WHERE {where} AND awc_id IS NOT NULL
        ),
        scope_blocks AS (
            SELECT block_id FROM clinical_core.awc_directory WHERE {where}
            UNION
            SELECT block_id FROM clinical_core.beneficiaries
            WHERE {where} AND block_id IS NOT NULL
            UNION
            SELECT block_id FROM clinical_core.users
            WHERE {where} AND block_id IS NOT NULL
        )
        """,
        {"scope_id": value},
    )


def _month_range(month: str) -> tuple[date, date]:
    try:
        first = datetime.strptime(month, "%Y-%m").date().replace(day=1)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail="month must use YYYY-MM format") from exc
    if first.strftime("%Y-%m") != month:
        raise HTTPException(status_code=422, detail="month must use YYYY-MM format")
    next_month = date(first.year + (first.month == 12), first.month % 12 + 1, 1)
    return first, next_month


def current_month() -> str:
    return get_now().strftime("%Y-%m")


def _awc_directory_scope_filters(principal: Principal) -> list[Any]:
    _scope(principal)
    if principal.role == Role.CDPO:
        return [AwcDirectory.block_id == principal.block_id]
    return [AwcDirectory.district_id == principal.district_id]


def _staff_scope_filters(
    principal: Principal,
    *,
    role: str | None = None,
    awc_id: str | None = None,
    active_only: bool = True,
) -> list[Any]:
    _scope(principal)
    filters: list[Any] = [User.role.in_(_STAFF_ROLES)]
    if principal.role == Role.CDPO:
        filters.append(User.block_id == principal.block_id)
    else:
        filters.append(User.district_id == principal.district_id)
    if role:
        if role not in _STAFF_ROLES:
            raise HTTPException(status_code=422, detail="Unsupported staff role")
        filters.append(User.role == role)
    if awc_id:
        filters.append(User.awc_id == awc_id)
    if active_only:
        filters.append(User.is_active.is_(True))
    return filters


def _incentive_filters(
    principal: Principal,
    month: str,
    status: str | None = None,
) -> list[Any]:
    _scope(principal)
    if principal.role == Role.CDPO:
        filters: list[Any] = [IncentiveApproval.block_id == principal.block_id]
    else:
        filters = [
            IncentiveApproval.awc_id.in_(
                select(AwcDirectory.awc_id).where(
                    AwcDirectory.district_id == principal.district_id
                )
            )
        ]
    filters.append(IncentiveApproval.cycle_month == month)
    if status:
        filters.append(IncentiveApproval.status == status)
    return filters


def _watch_action_filters(
    principal: Principal,
    *,
    awc_id: str | None = None,
    action_type: str | None = None,
    days: int | None = None,
) -> list[Any]:
    _scope(principal)
    filters: list[Any] = []
    if principal.role == Role.CDPO:
        filters.append(CdpoWatchAction.block_id == principal.block_id)
    else:
        filters.append(
            CdpoWatchAction.block_id.in_(
                select(AwcDirectory.block_id).where(
                    AwcDirectory.district_id == principal.district_id
                )
            )
        )
    if awc_id:
        filters.append(CdpoWatchAction.awc_id == awc_id)
    if action_type:
        filters.append(CdpoWatchAction.action_type == action_type)
    if days is not None:
        cutoff = get_now() - timedelta(days=days)
        filters.append(CdpoWatchAction.created_at >= cutoff)
    return filters


async def block_summary(
    db: AsyncSession, principal: Principal, month: str
) -> dict[str, Any]:
    _scope(principal)
    _month_range(month)

    awc_filters = _awc_directory_scope_filters(principal)
    total_awcs = int(
        (await db.scalar(select(func.count(AwcDirectory.awc_id)).where(*awc_filters))) or 0
    )
    active_awcs = int(
        (
            await db.scalar(
                select(func.count(AwcDirectory.awc_id)).where(
                    *awc_filters, AwcDirectory.is_active.is_(True)
                )
            )
        )
        or 0
    )

    staff_rows = (
        await db.execute(
            select(User.role, func.count(User.user_id))
            .where(*_staff_scope_filters(principal, active_only=True))
            .group_by(User.role)
        )
    ).all()
    staff_by_role = {str(r): int(c) for r, c in staff_rows}

    if principal.role == Role.CDPO:
        case_scope = _case_scope_filters(principal)
    else:
        case_scope = [
            CaseRecord.block_id.in_(
                select(AwcDirectory.block_id).where(
                    AwcDirectory.district_id == principal.district_id
                )
            )
        ]
    open_sam_nrc_cases = int(
        (
            await db.scalar(
                select(func.count(CaseRecord.case_id)).where(
                    *case_scope, *sam_nrc_open_case_filters()
                )
            )
        )
        or 0
    )

    scoped_awcs = await awcs_in_principal_scope(db, principal)
    if scoped_awcs is not None and not scoped_awcs:
        open_fraud_alerts = 0
        open_grievances = 0
    else:
        fraud_filters: list[Any] = [HandoverAnticollusionAlert.status == "OPEN"]
        grv_filters: list[Any] = [GrievanceTicket.status.in_(OPEN_GRIEVANCE_STATUSES)]
        if scoped_awcs is not None:
            awc_list = sorted(scoped_awcs)
            fraud_filters.append(HandoverAnticollusionAlert.awc_id.in_(awc_list))
            grv_filters.append(GrievanceTicket.awc_id.in_(awc_list))
        open_fraud_alerts = int(
            (
                await db.scalar(
                    select(func.count(HandoverAnticollusionAlert.alert_id)).where(
                        *fraud_filters
                    )
                )
            )
            or 0
        )
        open_grievances = int(
            (
                await db.scalar(
                    select(func.count(GrievanceTicket.ticket_id)).where(*grv_filters)
                )
            )
            or 0
        )

    pending_pli_incentives = int(
        (
            await db.scalar(
                select(func.count(IncentiveApproval.approval_id)).where(
                    *_incentive_filters(principal, month, status="PENDING")
                )
            )
        )
        or 0
    )
    recent_watch_actions = int(
        (
            await db.scalar(
                select(func.count(CdpoWatchAction.action_id)).where(
                    *_watch_action_filters(principal, days=30)
                )
            )
        )
        or 0
    )

    return {
        "total_awcs": total_awcs,
        "active_awcs": active_awcs,
        "active_aww": staff_by_role.get("AWW", 0),
        "active_asha": staff_by_role.get("ASHA", 0),
        "active_supervisors": staff_by_role.get("SUPERVISOR", 0),
        "open_sam_nrc_cases": open_sam_nrc_cases,
        "open_fraud_alerts": open_fraud_alerts,
        "open_grievances": open_grievances,
        "pending_pli_incentives": pending_pli_incentives,
        "recent_watch_actions": recent_watch_actions,
    }


async def watch_list(db: AsyncSession, principal: Principal) -> list[dict[str, Any]]:
    ctes, params = _scope_ctes(principal)
    tags = (
        await db.execute(
            text(
                f"""
                WITH {ctes},
                flagged AS (
                    SELECT h.awc_id, 'OPEN_FRAUD_ALERT' AS risk_tag
                    FROM clinical_core.handover_anticollusion_alerts h
                    WHERE h.status = 'OPEN'
                      AND h.awc_id IN (SELECT awc_id FROM scope_awcs)
                    UNION ALL
                    SELECT c.awc_id, 'OVERDUE_ESCALATED_CASE'
                    FROM clinical_core.cases c
                    WHERE c.awc_id IN (SELECT awc_id FROM scope_awcs)
                      AND c.status NOT LIKE 'CLOSED_%'
                      AND (c.sla_due_at < now() OR c.escalation_level > 0)
                    UNION ALL
                    SELECT g.awc_id, 'OPEN_GRIEVANCE'
                    FROM clinical_core.grievance_tickets g
                    WHERE g.status IN ('OPEN', 'IN_PROGRESS')
                      AND g.awc_id IN (SELECT awc_id FROM scope_awcs)
                    UNION ALL
                    SELECT awc_id, 'LOW_SUPERVISION_SCORE'
                    FROM (
                        SELECT v.awc_id, v.score_pct,
                            row_number() OVER (PARTITION BY v.awc_id ORDER BY v.visited_at DESC) AS position
                        FROM clinical_core.supervision_visits v
                        WHERE v.awc_id IN (SELECT awc_id FROM scope_awcs)
                          AND v.visited_at >= now() - interval '90 days'
                    ) latest_visits
                    WHERE position = 1 AND score_pct < 70
                    UNION ALL
                    SELECT a.awc_id, 'AUTO_ROUTING_PAUSED'
                    FROM clinical_core.cdpo_watch_actions a
                    WHERE a.action_type = 'PAUSE_AUTO_ROUTING'
                      AND a.awc_id IN (SELECT awc_id FROM scope_awcs)
                      AND NULLIF(a.metadata_json->>'paused_until', '')::timestamptz > now()
                    UNION ALL
                    SELECT s.awc_id, 'AUTO_ROUTING_PAUSED'
                    FROM clinical_core.cdpo_watch_actions a
                    CROSS JOIN scope_awcs s
                    WHERE a.action_type = 'PAUSE_AUTO_ROUTING'
                      AND a.awc_id IS NULL
                      AND a.block_id IN (SELECT block_id FROM scope_blocks)
                      AND NULLIF(a.metadata_json->>'paused_until', '')::timestamptz > now()
                )
                SELECT f.awc_id, array_agg(DISTINCT f.risk_tag ORDER BY f.risk_tag) AS risk_tags,
                       COALESCE(d.awc_name, f.awc_id) AS awc_name
                FROM flagged f
                LEFT JOIN clinical_core.awc_directory d ON d.awc_id = f.awc_id
                GROUP BY f.awc_id, d.awc_name
                ORDER BY f.awc_id
                """
            ),
            params,
        )
    ).mappings().all()
    if not tags:
        return []

    actions = (
        await db.execute(
            text(
                f"""
                WITH {ctes},
                flagged_awcs AS (
                    SELECT DISTINCT awc_id
                    FROM clinical_core.cdpo_watch_actions
                    WHERE awc_id IN (SELECT awc_id FROM scope_awcs)
                    UNION
                    SELECT DISTINCT awc_id
                    FROM clinical_core.handover_anticollusion_alerts
                    WHERE status = 'OPEN' AND awc_id IN (SELECT awc_id FROM scope_awcs)
                ),
                ranked_actions AS (
                    SELECT a.action_id, a.awc_id, a.action_type, a.reason,
                           a.case_id, a.handover_id, a.target_user_id, a.metadata_json,
                           a.actor_user_id, a.created_at,
                           row_number() OVER (PARTITION BY a.awc_id ORDER BY a.created_at DESC) AS position
                    FROM clinical_core.cdpo_watch_actions a
                    JOIN flagged_awcs f ON f.awc_id = a.awc_id
                )
                SELECT * FROM ranked_actions WHERE position <= 5
                ORDER BY awc_id, created_at DESC
                """
            ),
            params,
        )
    ).mappings().all()
    recent_by_awc: dict[str, list[dict[str, Any]]] = {}
    for action in actions:
        recent_by_awc.setdefault(action["awc_id"], []).append(
            {
                key: action[key]
                for key in (
                    "action_id",
                    "awc_id",
                    "action_type",
                    "reason",
                    "case_id",
                    "handover_id",
                    "target_user_id",
                    "metadata_json",
                    "actor_user_id",
                    "created_at",
                )
            }
        )
    return [
        {
            "awc_id": row["awc_id"],
            "awc_name": row["awc_name"],
            "risk_tags": list(row["risk_tags"]),
            "recent_watch_actions": recent_by_awc.get(row["awc_id"], []),
        }
        for row in tags
    ]


async def list_watch_actions(
    db: AsyncSession,
    principal: Principal,
    awc_id: str | None,
    action_type: str | None,
    days: int | None = None,
) -> list[CdpoWatchAction]:
    filters = _watch_action_filters(
        principal, awc_id=awc_id, action_type=action_type, days=days
    )
    return list(
        (
            await db.execute(
                select(CdpoWatchAction)
                .where(*filters)
                .order_by(CdpoWatchAction.created_at.desc())
                .limit(500)
            )
        )
        .scalars()
        .all()
    )


async def create_watch_action(
    db: AsyncSession, principal: Principal, request: WatchActionCreate
) -> CdpoWatchAction:
    if principal.role != Role.CDPO or not principal.block_id:
        raise HTTPException(status_code=403, detail="CDPO block scope is required")
    now = get_now()
    metadata: dict[str, Any] = {}
    if request.awc_id:
        awc = await db.scalar(
            select(AwcDirectory).where(
                AwcDirectory.awc_id == request.awc_id,
                AwcDirectory.block_id == principal.block_id,
            )
        )
        if awc is None:
            raise HTTPException(status_code=404, detail="AWC_NOT_FOUND_IN_BLOCK")

    if request.action_type == "ASSIGN_RELIEF_WORKER":
        if not request.awc_id or not request.target_user_id:
            raise HTTPException(
                status_code=422,
                detail="awc_id and target_user_id are required for relief assignment",
            )
        worker = await db.scalar(
            select(User).where(
                User.user_id == request.target_user_id,
                User.block_id == principal.block_id,
                User.role.in_(("AWW", "ASHA")),
                User.is_active.is_(True),
            )
        )
        if worker is None:
            raise HTTPException(status_code=404, detail="ACTIVE_RELIEF_WORKER_NOT_FOUND")
        db.add(
            WorkerTask(
                task_id=uuid4().hex,
                awc_id=request.awc_id,
                from_user_id=principal.user_id,
                from_role=Role.CDPO.value,
                to_user_id=worker.user_id,
                to_role=worker.role,
                case_id=request.case_id,
                note_text=f"CDPO relief assignment: {request.reason}",
                due_date=now.date() + timedelta(days=7),
            )
        )

    if request.action_type == "APPROVE_RATION_OVERRIDE" and request.handover_id:
        handover = await db.scalar(
            select(HandoverEvent)
            .join(AwcDirectory, AwcDirectory.awc_id == HandoverEvent.awc_id)
            .where(
                HandoverEvent.handover_id == request.handover_id,
                AwcDirectory.block_id == principal.block_id,
            )
            .with_for_update()
        )
        if handover is None:
            raise HTTPException(status_code=404, detail="HANDOVER_NOT_FOUND_IN_BLOCK")
        if handover.status in _COMPLETED_HANDOVER_STATUSES:
            raise HTTPException(status_code=409, detail="HANDOVER_ALREADY_COMPLETED")
        metadata["override_approval"] = {
            "approved_by": principal.user_id,
            "approved_at": now.isoformat(),
            "reason": request.reason,
        }

    if request.action_type == "ROUTE_TO_NRC_MO" and request.case_id:
        case = await db.scalar(
            select(CaseRecord)
            .where(
                CaseRecord.case_id == request.case_id,
                CaseRecord.block_id == principal.block_id,
            )
            .with_for_update()
        )
        if case is None:
            raise HTTPException(status_code=404, detail="CASE_NOT_FOUND_IN_BLOCK")
        db.add(
            CaseEvent(
                event_id=uuid4().hex,
                case_id=case.case_id,
                from_status=case.status,
                to_status=case.status,
                actor_id=principal.user_id,
                notes=f"CDPO routing note to NRC medical officer: {request.reason}",
                metadata_json={"routing": "ROUTE_TO_NRC_MO"},
            )
        )

    if request.action_type == "PAUSE_AUTO_ROUTING":
        paused_until = request.paused_until or (now + timedelta(days=7))
        if paused_until <= now:
            raise HTTPException(status_code=422, detail="paused_until must be in the future")
        metadata["paused_until"] = paused_until.isoformat()

    action = CdpoWatchAction(
        action_id=uuid4().hex,
        block_id=principal.block_id,
        awc_id=request.awc_id,
        case_id=request.case_id,
        handover_id=request.handover_id,
        target_user_id=request.target_user_id,
        action_type=request.action_type,
        reason=request.reason,
        metadata_json=metadata,
        actor_user_id=principal.user_id,
    )
    db.add(action)
    await db.flush()
    await log_audit_event(
        db,
        principal.user_id,
        "CDPO_WATCH_ACTION_CREATED",
        action.action_id,
        {
            "action_type": action.action_type,
            "block_id": action.block_id,
            "awc_id": action.awc_id,
            "case_id": action.case_id,
            "handover_id": action.handover_id,
        },
    )
    await db.commit()
    await db.refresh(action)
    return action


async def compute_incentives(
    db: AsyncSession, principal: Principal, month: str
) -> dict[str, Any]:
    if principal.role != Role.CDPO or not principal.block_id:
        raise HTTPException(status_code=403, detail="CDPO block scope is required")
    start_date, next_month = _month_range(month)
    workers = (
        await db.execute(
            select(User.user_id, User.role, User.awc_id)
            .where(
                User.block_id == principal.block_id,
                User.role.in_(_INCENTIVE_ROLES),
                User.is_active.is_(True),
                User.awc_id.is_not(None),
            )
            .order_by(User.user_id)
        )
    ).all()
    awc_ids = list({row.awc_id for row in workers if row.awc_id})
    active_counts: dict[str, int] = {}
    measured_counts: dict[str, int] = {}
    visited_counts: dict[tuple[str, str], int] = {}
    asha_counts: dict[str, tuple[int, int]] = {}
    if awc_ids:
        active_counts = dict(
            (
                await db.execute(
                    select(Beneficiary.awc_id, func.count(Beneficiary.pseudonym_id))
                    .where(
                        Beneficiary.awc_id.in_(awc_ids),
                        Beneficiary.beneficiary_type == "CHILD",
                        Beneficiary.status == "ACTIVE",
                        Beneficiary.deleted_at.is_(None),
                    )
                    .group_by(Beneficiary.awc_id)
                )
            ).all()
        )
        measured_counts = dict(
            (
                await db.execute(
                    select(MeasurementReadOnly.awc_id, func.count(func.distinct(MeasurementReadOnly.pseudonym_id)))
                    .join(
                        Beneficiary,
                        Beneficiary.pseudonym_id == MeasurementReadOnly.pseudonym_id,
                    )
                    .where(
                        MeasurementReadOnly.awc_id.in_(awc_ids),
                        MeasurementReadOnly.measurement_date >= start_date,
                        MeasurementReadOnly.measurement_date < next_month,
                        MeasurementReadOnly.quality_status == "VALID",
                        Beneficiary.beneficiary_type == "CHILD",
                        Beneficiary.status == "ACTIVE",
                        Beneficiary.deleted_at.is_(None),
                    )
                    .group_by(MeasurementReadOnly.awc_id)
                )
            ).all()
        )
        home_rows = (
            await db.execute(
                select(
                    HomeVisit.actor_user_id,
                    HomeVisit.awc_id,
                    func.count(func.distinct(HomeVisit.pseudonym_id)),
                )
                .join(Beneficiary, Beneficiary.pseudonym_id == HomeVisit.pseudonym_id)
                .where(
                    HomeVisit.awc_id.in_(awc_ids),
                    HomeVisit.visited_at >= datetime.combine(start_date, time.min, tzinfo=timezone.utc),
                    HomeVisit.visited_at < datetime.combine(next_month, time.min, tzinfo=timezone.utc),
                    Beneficiary.beneficiary_type == "CHILD",
                    Beneficiary.status == "ACTIVE",
                    Beneficiary.deleted_at.is_(None),
                )
                .group_by(HomeVisit.actor_user_id, HomeVisit.awc_id)
            )
        ).all()
        visited_counts = {(row[0], row[1]): int(row[2]) for row in home_rows}
        asha_rows = (
            await db.execute(
                select(
                    AshaVisit.asha_user_id,
                    func.count(AshaVisit.asha_visit_id),
                    func.count(AshaVisit.asha_visit_id).filter(
                        or_(
                            AshaVisit.completed_at.is_not(None),
                            AshaVisit.status == "COMPLETED",
                        )
                    ),
                )
                .where(
                    AshaVisit.awc_id.in_(awc_ids),
                    AshaVisit.due_date >= start_date,
                    AshaVisit.due_date < next_month,
                    AshaVisit.asha_user_id.is_not(None),
                )
                .group_by(AshaVisit.asha_user_id)
            )
        ).all()
        asha_counts = {
            row[0]: (int(row[1]), int(row[2])) for row in asha_rows if row[0]
        }

    statement_rows: list[dict[str, Any]] = []
    for worker in workers:
        awc_id = worker.awc_id
        active_children = active_counts.get(awc_id, 0)
        measured_children = measured_counts.get(awc_id, 0)
        growth_pct = (
            min(100.0, round(measured_children * 100.0 / active_children, 2))
            if active_children
            else 0.0
        )
        if worker.role == "AWW":
            visited_children = visited_counts.get((worker.user_id, awc_id), 0)
            home_visit_pct = (
                min(100.0, round(visited_children * 100.0 / active_children, 2))
                if active_children
                else 0.0
            )
            amount = 500
        else:
            due_count, completed_count = asha_counts.get(worker.user_id, (0, 0))
            home_visit_pct = (
                min(100.0, round(completed_count * 100.0 / due_count, 2))
                if due_count
                else 0.0
            )
            amount = 250
        eligible = growth_pct >= 80.0 and home_visit_pct >= 60.0
        statement_rows.append(
            {
                "approval_id": uuid4().hex,
                "cycle_month": month,
                "block_id": principal.block_id,
                "awc_id": awc_id,
                "worker_user_id": worker.user_id,
                "worker_role": worker.role,
                "growth_coverage_pct": growth_pct,
                "home_visit_pct": home_visit_pct,
                "eligible": eligible,
                "amount_inr": amount,
                "status": "PENDING",
            }
        )

    for values in statement_rows:
        stmt = pg_insert(IncentiveApproval).values(**values)
        await db.execute(
            stmt.on_conflict_do_update(
                constraint="uq_incentive_approvals_cycle_month_worker_user_id",
                set_={
                    "block_id": stmt.excluded.block_id,
                    "awc_id": stmt.excluded.awc_id,
                    "worker_role": stmt.excluded.worker_role,
                    "growth_coverage_pct": stmt.excluded.growth_coverage_pct,
                    "home_visit_pct": stmt.excluded.home_visit_pct,
                    "eligible": stmt.excluded.eligible,
                    "amount_inr": stmt.excluded.amount_inr,
                },
                where=IncentiveApproval.status == "PENDING",
            )
        )

    await log_audit_event(
        db,
        principal.user_id,
        "CDPO_PLI_COMPUTED",
        month,
        {"cycle_month": month, "worker_count": len(statement_rows)},
    )
    await db.commit()
    return {"cycle_month": month, "computed_workers": len(statement_rows)}


async def list_incentives(
    db: AsyncSession,
    principal: Principal,
    month: str,
    status: str | None,
) -> list[dict[str, Any]]:
    filters = _incentive_filters(principal, month, status)
    rows = (
        await db.execute(
            select(
                IncentiveApproval,
                User.full_name,
                User.role.label("directory_role"),
                User.awc_id.label("directory_awc_id"),
            )
            .join(User, User.user_id == IncentiveApproval.worker_user_id)
            .where(*filters)
            .order_by(IncentiveApproval.awc_id, User.full_name, User.user_id)
        )
    ).all()
    return [
        {
            "approval_id": approval.approval_id,
            "cycle_month": approval.cycle_month,
            "block_id": approval.block_id,
            "awc_id": approval.awc_id,
            "worker_user_id": approval.worker_user_id,
            "worker_name": full_name,
            "worker_role": approval.worker_role,
            "growth_coverage_pct": approval.growth_coverage_pct,
            "home_visit_pct": approval.home_visit_pct,
            "eligible": approval.eligible,
            "amount_inr": approval.amount_inr,
            "status": approval.status,
            "approved_by": approval.approved_by,
            "approved_at": approval.approved_at,
            "notes": approval.notes,
        }
        for approval, full_name, _directory_role, _directory_awc_id in rows
    ]


async def decide_incentive(
    db: AsyncSession,
    principal: Principal,
    approval_id: str,
    request: IncentiveDecision,
) -> IncentiveApproval:
    if principal.role != Role.CDPO or not principal.block_id:
        raise HTTPException(status_code=403, detail="CDPO block scope is required")
    if request.status == "HELD" and not (request.notes and request.notes.strip()):
        raise HTTPException(status_code=422, detail="notes are required when status is HELD")
    approval = await db.scalar(
        select(IncentiveApproval)
        .where(
            IncentiveApproval.approval_id == approval_id,
            IncentiveApproval.block_id == principal.block_id,
        )
        .with_for_update()
    )
    if approval is None:
        raise HTTPException(status_code=404, detail="INCENTIVE_APPROVAL_NOT_FOUND")
    approval.status = request.status
    approval.approved_by = principal.user_id
    approval.approved_at = get_now()
    approval.notes = request.notes
    await log_audit_event(
        db,
        principal.user_id,
        "CDPO_PLI_DECISION",
        approval.approval_id,
        {"status": request.status, "cycle_month": approval.cycle_month},
    )
    await db.commit()
    await db.refresh(approval)
    return approval


async def list_awcs(db: AsyncSession, principal: Principal) -> list[dict[str, Any]]:
    filters = _awc_directory_scope_filters(principal)
    stmt = (
        select(
            AwcDirectory,
            func.count(User.user_id)
            .filter(User.is_active.is_(True), User.role.in_(_STAFF_ROLES))
            .label("active_staff_count"),
        )
        .outerjoin(User, User.awc_id == AwcDirectory.awc_id)
        .where(*filters)
        .group_by(AwcDirectory.awc_id)
        .order_by(AwcDirectory.awc_id)
    )
    rows = (await db.execute(stmt)).all()
    return [
        {
            "awc_id": awc.awc_id,
            "awc_name": awc.awc_name,
            "village_lgd_code": awc.village_lgd_code,
            "sector_id": awc.sector_id,
            "block_id": awc.block_id,
            "phc_id": awc.phc_id,
            "district_id": awc.district_id,
            "is_active": awc.is_active,
            "active_staff_count": int(staff_count),
        }
        for awc, staff_count in rows
    ]


async def create_awc(
    db: AsyncSession, principal: Principal, request: AwcCreate
) -> AwcDirectory:
    if principal.role != Role.CDPO or not principal.block_id or not principal.district_id:
        raise HTTPException(status_code=403, detail="CDPO block and district scope are required")
    if await db.get(AwcDirectory, request.awc_id):
        raise HTTPException(status_code=409, detail="AWC_ALREADY_EXISTS")
    awc = AwcDirectory(
        awc_id=request.awc_id,
        awc_name=request.awc_name,
        village_lgd_code=request.village_lgd_code,
        sector_id=request.sector_id,
        block_id=principal.block_id,
        phc_id=request.phc_id,
        district_id=principal.district_id,
        created_by=principal.user_id,
    )
    db.add(awc)
    await log_audit_event(
        db,
        principal.user_id,
        "CDPO_AWC_CREATED",
        awc.awc_id,
        {"block_id": awc.block_id, "district_id": awc.district_id},
    )
    try:
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()
        raise HTTPException(status_code=409, detail="AWC_ALREADY_EXISTS") from exc
    await db.refresh(awc)
    return awc


async def update_awc(
    db: AsyncSession,
    principal: Principal,
    awc_id: str,
    request: AwcUpdate,
) -> AwcDirectory:
    if principal.role != Role.CDPO or not principal.block_id:
        raise HTTPException(status_code=403, detail="CDPO block scope is required")
    changes = request.model_dump(exclude_unset=True)
    if not changes:
        raise HTTPException(status_code=422, detail="At least one AWC field must be provided")
    awc = await db.scalar(
        select(AwcDirectory)
        .where(
            AwcDirectory.awc_id == awc_id,
            AwcDirectory.block_id == principal.block_id,
        )
        .with_for_update()
    )
    if awc is None:
        raise HTTPException(status_code=404, detail="AWC_NOT_FOUND_IN_BLOCK")
    for field, value in changes.items():
        setattr(awc, field, value)
    awc.updated_at = get_now()
    await log_audit_event(
        db,
        principal.user_id,
        "CDPO_AWC_UPDATED",
        awc.awc_id,
        {"changed_fields": sorted(changes)},
    )
    await db.commit()
    await db.refresh(awc)
    return awc


async def list_staff(
    db: AsyncSession,
    principal: Principal,
    role: str | None,
    awc_id: str | None,
    active_only: bool,
) -> list[dict[str, Any]]:
    filters = _staff_scope_filters(
        principal, role=role, awc_id=awc_id, active_only=active_only
    )
    rows = (
        await db.execute(
            select(
                User.user_id,
                User.full_name,
                User.mobile_phone,
                User.role,
                User.awc_id,
                User.village_lgd_code,
                User.sector_id,
                User.block_id,
                User.district_id,
                User.is_active,
            )
            .where(*filters)
            .order_by(User.role, User.full_name, User.user_id)
            .limit(1000)
        )
    ).all()
    return [
        {
            "user_id": row.user_id,
            "full_name": row.full_name,
            "mobile": row.mobile_phone,
            "role": row.role,
            "awc_id": row.awc_id,
            "village_lgd_code": row.village_lgd_code,
            "sector_id": row.sector_id,
            "block_id": row.block_id,
            "district_id": row.district_id,
            "is_active": row.is_active,
        }
        for row in rows
    ]


async def create_staff(
    db: AsyncSession, principal: Principal, request: StaffCreate
) -> User:
    if principal.role != Role.CDPO or not principal.block_id:
        raise HTTPException(status_code=403, detail="CDPO block scope is required")
    if request.role not in _STAFF_ROLES:
        raise HTTPException(status_code=403, detail="FORBIDDEN_ROLE_MANAGEMENT")
    if request.awc_id:
        awc = await db.scalar(
            select(AwcDirectory.awc_id).where(
                AwcDirectory.awc_id == request.awc_id,
                AwcDirectory.block_id == principal.block_id,
            )
        )
        if awc is None:
            raise HTTPException(status_code=404, detail="AWC_NOT_FOUND_IN_BLOCK")
    duplicate = await db.scalar(
        select(User.user_id).where(
            or_(
                User.user_id == request.user_id,
                User.phone_or_login == request.mobile,
                User.mobile_phone == request.mobile,
            )
        )
    )
    if duplicate is not None:
        raise HTTPException(status_code=409, detail="USER_OR_MOBILE_ALREADY_EXISTS")
    mpin_hash, mpin_salt = hash_mpin(request.initial_mpin)
    user = User(
        user_id=request.user_id,
        phone_or_login=request.mobile,
        mpin_hash=mpin_hash,
        mpin_salt=mpin_salt,
        role=request.role,
        awc_id=request.awc_id,
        village_lgd_code=request.village_lgd_code,
        sector_id=request.sector_id,
        block_id=principal.block_id,
        phc_id=request.phc_id,
        district_id=principal.district_id,
        full_name=request.full_name,
        mobile_phone=request.mobile,
        is_active=True,
        pin_reset_required=False,
    )
    db.add(user)
    await log_audit_event(
        db,
        principal.user_id,
        "CDPO_STAFF_CREATED",
        user.user_id,
        {"role": user.role, "block_id": user.block_id, "awc_id": user.awc_id},
    )
    try:
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()
        raise HTTPException(status_code=409, detail="USER_OR_MOBILE_ALREADY_EXISTS") from exc
    await db.refresh(user)
    return user


async def update_staff(
    db: AsyncSession,
    principal: Principal,
    user_id: str,
    request: StaffUpdate,
) -> User:
    if principal.role != Role.CDPO or not principal.block_id:
        raise HTTPException(status_code=403, detail="CDPO block scope is required")
    changes = request.model_dump(exclude_unset=True)
    if not changes:
        raise HTTPException(status_code=422, detail="At least one staff field must be provided")
    user = await db.scalar(
        select(User)
        .where(
            User.user_id == user_id,
            User.block_id == principal.block_id,
            User.role.in_(_STAFF_ROLES),
        )
        .with_for_update()
    )
    if user is None:
        raise HTTPException(status_code=404, detail="STAFF_NOT_FOUND_IN_BLOCK")
    if changes.get("awc_id"):
        awc = await db.scalar(
            select(AwcDirectory.awc_id).where(
                AwcDirectory.awc_id == changes["awc_id"],
                AwcDirectory.block_id == principal.block_id,
            )
        )
        if awc is None:
            raise HTTPException(status_code=404, detail="AWC_NOT_FOUND_IN_BLOCK")
    if "mobile" in changes and changes["mobile"]:
        duplicate = await db.scalar(
            select(User.user_id).where(
                User.user_id != user_id,
                or_(
                    User.phone_or_login == changes["mobile"],
                    User.mobile_phone == changes["mobile"],
                ),
            )
        )
        if duplicate is not None:
            raise HTTPException(status_code=409, detail="MOBILE_ALREADY_EXISTS")
    for field, value in changes.items():
        if field == "mobile":
            user.mobile_phone = value
            user.phone_or_login = value
        else:
            setattr(user, field, value)
    user.updated_at = get_now()
    await log_audit_event(
        db,
        principal.user_id,
        "CDPO_STAFF_UPDATED",
        user.user_id,
        {"changed_fields": sorted(changes)},
    )
    await db.commit()
    await db.refresh(user)
    return user


async def reset_staff_mpin(
    db: AsyncSession,
    principal: Principal,
    user_id: str,
    request: MpinReset,
) -> dict[str, str]:
    if principal.role != Role.CDPO or not principal.block_id:
        raise HTTPException(status_code=403, detail="CDPO block scope is required")
    user = await db.scalar(
        select(User)
        .where(
            User.user_id == user_id,
            User.block_id == principal.block_id,
            User.role.in_(_STAFF_ROLES),
        )
        .with_for_update()
    )
    if user is None:
        raise HTTPException(status_code=404, detail="STAFF_NOT_FOUND_IN_BLOCK")
    mpin_hash, mpin_salt = hash_mpin(request.new_mpin)
    user.mpin_hash = mpin_hash
    user.mpin_salt = mpin_salt
    user.pin_reset_required = False
    user.updated_at = get_now()
    await log_audit_event(
        db,
        principal.user_id,
        "CDPO_STAFF_MPIN_RESET",
        user.user_id,
        {"user_id": user.user_id},
    )
    await db.commit()
    return {"user_id": user.user_id, "status": "RESET"}


async def visit_logs(
    db: AsyncSession,
    principal: Principal,
    month: str | None,
    awc_id: str | None,
) -> list[dict[str, Any]]:
    _scope(principal)
    stmt = (
        select(
            SupervisionVisit.visit_id,
            SupervisionVisit.awc_id,
            SupervisionVisit.inspector_user_id,
            SupervisionVisit.inspector_role,
            SupervisionVisit.visited_at,
            SupervisionVisit.score_pct,
            User.full_name.label("inspector_name"),
        )
        .join(AwcDirectory, AwcDirectory.awc_id == SupervisionVisit.awc_id)
        .outerjoin(User, User.user_id == SupervisionVisit.inspector_user_id)
    )
    if principal.role == Role.CDPO:
        stmt = stmt.where(AwcDirectory.block_id == principal.block_id)
    else:
        stmt = stmt.where(AwcDirectory.district_id == principal.district_id)
    if awc_id:
        stmt = stmt.where(SupervisionVisit.awc_id == awc_id)
    if month:
        start, end = _month_range(month)
        stmt = stmt.where(
            SupervisionVisit.visited_at
            >= datetime.combine(start, time.min, tzinfo=timezone.utc),
            SupervisionVisit.visited_at
            < datetime.combine(end, time.min, tzinfo=timezone.utc),
        )
    rows = (
        await db.execute(
            stmt.order_by(SupervisionVisit.visited_at.desc()).limit(500)
        )
    ).all()
    return [
        {
            "visit_id": row.visit_id,
            "awc_id": row.awc_id,
            "inspector_user_id": row.inspector_user_id,
            "inspector_name": row.inspector_name,
            "inspector_role": row.inspector_role,
            "visited_at": row.visited_at,
            "score_pct": row.score_pct,
        }
        for row in rows
    ]


async def sync_logs(
    db: AsyncSession, principal: Principal, awc_id: str | None, limit: int
) -> dict[str, Any]:
    ctes, params = _scope_ctes(principal)
    params["event_limit"] = limit
    params["batch_limit"] = min(limit, 50)
    awc_filter = ""
    if awc_id:
        awc_filter = "AND event_json->>'awc_id' = :awc_id"
        params["awc_id"] = awc_id
    event_scope = f"""
        WITH {ctes},
        scoped_events AS (
            SELECT to_jsonb(e) AS event_json
            FROM clinical_core.sync_processed_events e
        )
    """
    count_sql = text(
        event_scope
        + f"""
        SELECT count(*) AS total_events,
               count(*) FILTER (
                   WHERE lower(coalesce(event_json->>'status', event_json->>'result', ''))
                         LIKE '%conflict%'
                      OR lower(coalesce(event_json->>'error_code', '')) LIKE '%conflict%'
               ) AS conflict_count,
               count(*) FILTER (
                   WHERE lower(coalesce(event_json->>'status', event_json->>'result', ''))
                         LIKE '%retry%'
                      OR lower(coalesce(event_json->>'retryable', '')) = 'true'
               ) AS retryable_count
        FROM scoped_events
        WHERE (
            coalesce(event_json->>'user_id', event_json->>'actor_user_id')
                IN (SELECT user_id FROM clinical_core.users
                    WHERE {_scope(principal)[0]} = :scope_id)
            OR event_json->>'awc_id' IN (SELECT awc_id FROM scope_awcs)
            OR event_json->>'block_id' IN (SELECT block_id FROM scope_blocks)
        )
        {awc_filter}
        """
    )
    counts = dict((await db.execute(count_sql, params)).mappings().one())
    event_rows = (
        await db.execute(
            text(
                event_scope
                + f"""
                SELECT event_json
                FROM scoped_events
                WHERE (
                    coalesce(event_json->>'user_id', event_json->>'actor_user_id')
                        IN (SELECT user_id FROM clinical_core.users
                            WHERE {_scope(principal)[0]} = :scope_id)
                    OR event_json->>'awc_id' IN (SELECT awc_id FROM scope_awcs)
                    OR event_json->>'block_id' IN (SELECT block_id FROM scope_blocks)
                )
                {awc_filter}
                ORDER BY coalesce(event_json->>'created_at', event_json->>'received_at') DESC NULLS LAST
                LIMIT :event_limit
                """
            ),
            params,
        )
    ).mappings().all()
    safe_event_keys = (
        "event_id",
        "client_event_id",
        "user_id",
        "actor_user_id",
        "awc_id",
        "event_type",
        "status",
        "result",
        "error_code",
        "retryable",
        "created_at",
        "received_at",
    )
    events = [
        {key: event[key] for key in safe_event_keys if event.get(key) is not None}
        for row in event_rows
        for event in (row["event_json"],)
    ]

    batch_rows = (
        await db.execute(
            text(
                f"""
                WITH {ctes}
                SELECT b.batch_id, b.source_type, b.total_rows, b.new_rows,
                       b.skipped_duplicates, b.routed_quality_guardian,
                       b.routed_splink, b.created_at, b.awc_id, b.block_id
                FROM clinical_core.ingestion_batches b
                WHERE (b.awc_id IN (SELECT awc_id FROM scope_awcs)
                       OR b.block_id IN (SELECT block_id FROM scope_blocks))
                  {("AND b.awc_id = :awc_id" if awc_id else "")}
                ORDER BY b.created_at DESC
                LIMIT :batch_limit
                """
            ),
            params,
        )
    ).mappings().all()
    return {
        **counts,
        "recent_batches": [dict(row) for row in batch_rows],
        "recent_events": events,
    }
