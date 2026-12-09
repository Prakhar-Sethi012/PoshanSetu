import asyncio
from datetime import datetime, timedelta, timezone
from uuid import uuid4
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.cases.fsm import TERMINAL_STATUSES
from app.cases.intake import _resolve_role_owner
from app.cases.models import CaseEvent, CaseRecord, PostDischargeTask
from app.cases.service import spawn_post_discharge_tasks_for_case
from app.clinical.models import MaternalAncVisit
from app.core.celery_app import celery_app
from app.identity.models import Beneficiary, BirthRecord, MaternalProfile
from app.notifications.dispatcher import LiveNotificationDispatcher
from app.shared import clock
from app.shared.audit_stub import log_audit_event
from app.shared.auth_stub import set_system_rls_context
from app.shared.db import AsyncSessionLocal, engine
from app.shared.enums import CareLevel, CaseStatus, ClinicalFlag, Role, UrgencyTier
from app.shared.notification_dto import NotificationRequestDTO, SafeTemplateVars
from app.shared.notify_stub import NotificationDispatcherProtocol


async def run_sla_watchdog(
    db: AsyncSession, notifier: NotificationDispatcherProtocol | None = None
) -> dict:
    """Scan breached Express Lane acks, standard case SLAs, and post-discharge overdue tasks."""
    await set_system_rls_context(db)
    now = clock.get_now()
    dispatcher = notifier or LiveNotificationDispatcher()
    terminal_vals = [s.value for s in TERMINAL_STATUSES]

    escalated_cases: list[dict[str, object]] = []
    overdue_tasks: list[dict[str, object]] = []

    # 1. Express Lane 2-Hour Ack Watchdog -> direct escalation to Level 2 (CDPO)
    express_breaches = (
        await db.scalars(
            select(CaseRecord).where(
                CaseRecord.status.notin_(terminal_vals),
                CaseRecord.is_express_lane.is_(True),
                CaseRecord.is_overflow_queue.is_(False),
                CaseRecord.acknowledged_at.is_(None),
                CaseRecord.sla_due_at < now,
                CaseRecord.escalation_level < 2,
            )
        )
    ).all()

    handled_case_ids: set[str] = set()
    for case in express_breaches:
        t_key = f"express-ack-esc-L2-{case.case_id}"
        already = await db.scalar(
            select(CaseEvent.event_id).where(
                CaseEvent.case_id == case.case_id,
                CaseEvent.to_status == case.status,
                CaseEvent.transition_key == t_key,
            )
        )
        if already is not None:
            handled_case_ids.add(case.case_id)
            continue

        cdpo_id = await _resolve_role_owner(
            db,
            Role.CDPO,
            awc_id=case.awc_id,
            village_lgd_code=case.village_lgd_code,
            sector_id=case.sector_id,
            block_id=case.block_id,
            phc_id=case.phc_id or "PHC-GDC-01",
        )
        case.escalation_level = 2
        case.owner_role = Role.CDPO.value
        case.owner_user_id = cdpo_id
        case.sla_due_at = now + timedelta(hours=24)

        db.add(
            CaseEvent(
                event_id=f"ce-{uuid4().hex[:12]}",
                case_id=case.case_id,
                from_status=case.status,
                to_status=case.status,
                actor_id="system-sla-watchdog",
                notes="Express Lane 2h acknowledgment SLA breached; escalated to CDPO L2",
                transition_key=t_key,
            )
        )
        await log_audit_event(
            db,
            actor_id="system-sla-watchdog",
            action="EXPRESS_ACK_ESCALATED_CDPO",
            target_id=case.case_id,
            payload={"escalation_level": 2, "cdpo_id": cdpo_id},
        )
        await dispatcher.dispatch(
            db,
            NotificationRequestDTO(
                recipient_user_id=cdpo_id,
                beneficiary_pseudonym_id=case.pseudonym_id,
                channel_preference="SMS",
                template_key="EXPRESS_ACK_SLA_BREACH_L2",
                locale="mr",
                urgency=UrgencyTier.EXPRESS,
                template_vars=SafeTemplateVars(
                    pseudonym_id=case.pseudonym_id,
                    urgency_tier="EXPRESS",
                    sla_deadline=case.sla_due_at.isoformat(),
                    deep_link=f"/cases/{case.case_id}",
                ),
            ),
        )
        handled_case_ids.add(case.case_id)
        escalated_cases.append(
            {
                "case_id": case.case_id,
                "pseudonym_id": case.pseudonym_id,
                "escalation_level": 2,
                "owner_role": Role.CDPO.value,
                "reason": "EXPRESS_ACK_BREACH",
            }
        )

    # 2. Standard Case SLA Watchdog
    std_breaches = (
        await db.scalars(
            select(CaseRecord).where(
                CaseRecord.status.notin_(terminal_vals),
                CaseRecord.sla_due_at < now,
                CaseRecord.escalation_level < 2,
            )
        )
    ).all()

    for case in std_breaches:
        if case.case_id in handled_case_ids:
            continue
        if case.owner_role == Role.ASHA.value and case.escort_status == "ACCOMPANIED":
            continue
        if case.owner_role in {Role.AWW.value, Role.ASHA.value} and case.escalation_level == 0:
            next_level = 1
            next_role = Role.SUPERVISOR
            next_sla = now + timedelta(hours=48)
        else:
            next_level = 2
            next_role = Role.CDPO
            next_sla = now + timedelta(hours=24)

        t_key = f"sla-esc-L{next_level}-{case.case_id}"
        already = await db.scalar(
            select(CaseEvent.event_id).where(
                CaseEvent.case_id == case.case_id,
                CaseEvent.to_status == case.status,
                CaseEvent.transition_key == t_key,
            )
        )
        if already is not None:
            continue

        next_owner_id = await _resolve_role_owner(
            db,
            next_role,
            awc_id=case.awc_id,
            village_lgd_code=case.village_lgd_code,
            sector_id=case.sector_id,
            block_id=case.block_id,
            phc_id=case.phc_id or "PHC-GDC-01",
        )
        case.escalation_level = next_level
        case.owner_role = next_role.value
        case.owner_user_id = next_owner_id
        case.sla_due_at = next_sla

        db.add(
            CaseEvent(
                event_id=f"ce-{uuid4().hex[:12]}",
                case_id=case.case_id,
                from_status=case.status,
                to_status=case.status,
                actor_id="system-sla-watchdog",
                notes=f"Standard SLA breached; escalated to {next_role.value} L{next_level}",
                transition_key=t_key,
            )
        )
        await log_audit_event(
            db,
            actor_id="system-sla-watchdog",
            action="CASE_SLA_ESCALATED",
            target_id=case.case_id,
            payload={"escalation_level": next_level, "owner_role": next_role.value},
        )
        await dispatcher.dispatch(
            db,
            NotificationRequestDTO(
                recipient_user_id=next_owner_id,
                beneficiary_pseudonym_id=case.pseudonym_id,
                channel_preference="PUSH",
                template_key=f"CASE_SLA_ESCALATION_L{next_level}",
                locale="mr",
                urgency=UrgencyTier.ROUTINE,
                template_vars=SafeTemplateVars(
                    pseudonym_id=case.pseudonym_id,
                    urgency_tier="ROUTINE",
                    sla_deadline=case.sla_due_at.isoformat(),
                    deep_link=f"/cases/{case.case_id}",
                ),
            ),
        )
        escalated_cases.append(
            {
                "case_id": case.case_id,
                "pseudonym_id": case.pseudonym_id,
                "escalation_level": next_level,
                "owner_role": next_role.value,
                "reason": "STANDARD_SLA_BREACH",
            }
        )

    # 3. Post-Discharge Overdue Watchdog (due_at + 48h < now)
    cutoff = now - timedelta(hours=48)
    overdue_pdt_rows = (
        await db.scalars(
            select(PostDischargeTask).where(
                PostDischargeTask.status == "SCHEDULED",
                PostDischargeTask.due_at < cutoff,
            )
        )
    ).all()

    for task in overdue_pdt_rows:
        case = await db.scalar(
            select(CaseRecord).where(CaseRecord.case_id == task.case_id)
        )
        task.status = "OVERDUE"
        task.escalated_at = now
        supervisor_id = (
            await _resolve_role_owner(
                db,
                Role.SUPERVISOR,
                awc_id=case.awc_id,
                village_lgd_code=case.village_lgd_code,
                sector_id=case.sector_id,
                block_id=case.block_id,
                phc_id=case.phc_id or "PHC-GDC-01",
            )
            if case is not None
            else f"role-supervisor-{task.awc_id.lower()}"
        )
        await log_audit_event(
            db,
            actor_id="system-sla-watchdog",
            action="POST_DISCHARGE_TASK_OVERDUE",
            target_id=task.task_id,
            payload={"case_id": task.case_id, "day_offset": task.day_offset},
        )
        await dispatcher.dispatch(
            db,
            NotificationRequestDTO(
                recipient_user_id=supervisor_id,
                beneficiary_pseudonym_id=task.pseudonym_id,
                channel_preference="SMS",
                template_key="POST_DISCHARGE_VISIT_OVERDUE",
                locale="mr",
                urgency=UrgencyTier.ROUTINE,
                template_vars=SafeTemplateVars(
                    pseudonym_id=task.pseudonym_id,
                    urgency_tier="ROUTINE",
                    sla_deadline=task.due_at.isoformat(),
                    deep_link=f"/cases/{task.case_id}/post-discharge-timeline",
                ),
            ),
        )
        overdue_tasks.append(
            {
                "task_id": task.task_id,
                "case_id": task.case_id,
                "day_offset": task.day_offset,
                "supervisor_id": supervisor_id,
            }
        )

    missed_anc_alerts = await run_missed_anc_watchdog(db, notifier=dispatcher)

    await db.commit()
    return {
        "checked_at_utc": now.isoformat(),
        "escalated_cases": escalated_cases,
        "overdue_post_discharge_tasks": overdue_tasks,
        "missed_anc_alerts": missed_anc_alerts,
    }


async def run_missed_anc_watchdog(
    db: AsyncSession, notifier: NotificationDispatcherProtocol | None = None
) -> list[dict[str, object]]:
    """Detect pregnant women with >15d (high-risk) or >30d (normal) silence since last ANC."""
    await set_system_rls_context(db)
    now = clock.get_now()
    dispatcher = notifier or LiveNotificationDispatcher()
    terminal_vals = [s.value for s in TERMINAL_STATUSES]

    # Active pregnant women without delivery in birth_records and not exited/migrated out
    delivered_subq = select(BirthRecord.mother_pseudonym_id).where(
        BirthRecord.mother_pseudonym_id.isnot(None)
    )
    rows = (
        await db.execute(
            select(MaternalProfile, Beneficiary)
            .join(
                Beneficiary,
                Beneficiary.pseudonym_id == MaternalProfile.mother_pseudonym_id,
            )
            .where(
                MaternalProfile.mother_pseudonym_id.notin_(delivered_subq),
                MaternalProfile.delivery_date.is_(None),
                MaternalProfile.miscarriage_date.is_(None),
                MaternalProfile.status.notin_(
                    ("DELIVERED", "MISCARRIAGE", "STILLBIRTH", "MATERNAL_DEATH")
                ),
                Beneficiary.status.notin_(("MIGRATED_OUT", "DECEASED")),
            )
        )
    ).all()

    created_alerts: list[dict[str, object]] = []
    for profile, beneficiary in rows:
        pid = profile.mother_pseudonym_id

        # Idempotency: skip if an open PW_MISSED_ANC case already exists
        existing_case = await db.scalar(
            select(CaseRecord.case_id).where(
                CaseRecord.pseudonym_id == pid,
                CaseRecord.tier1_primary_flag == ClinicalFlag.PW_MISSED_ANC.value,
                CaseRecord.status.notin_(terminal_vals),
            )
        )
        if existing_case is not None:
            continue

        latest_visit_ts = await db.scalar(
            select(func.max(MaternalAncVisit.created_at)).where(
                MaternalAncVisit.mother_pseudonym_id == pid
            )
        )
        last_anc_ts = latest_visit_ts or profile.updated_at
        if last_anc_ts.tzinfo is None:
            last_anc_ts = last_anc_ts.replace(tzinfo=timezone.utc)
        days_since_anc = max(0, (now - last_anc_ts).days)

        # High-risk check: Hb < 11.0, poor GWG, or existing PW_ANAEMIA / PW_SEVERE_ANAEMIA / PW_POOR_GWG case
        has_high_risk_case = await db.scalar(
            select(CaseRecord.case_id).where(
                CaseRecord.pseudonym_id == pid,
                CaseRecord.tier1_primary_flag.in_(
                    (
                        ClinicalFlag.PW_ANAEMIA.value,
                        ClinicalFlag.PW_SEVERE_ANAEMIA.value,
                        ClinicalFlag.PW_POOR_GWG.value,
                    )
                ),
            )
        )
        poor_gwg = (
            profile.anc_weight_kg is not None
            and profile.prior_anc_weight_kg is not None
            and (profile.anc_weight_kg - profile.prior_anc_weight_kg) < 1.0
        )
        is_high_risk = (
            (profile.hb_g_dl is not None and profile.hb_g_dl < 11.0)
            or has_high_risk_case is not None
            or poor_gwg
        )
        threshold_days = 15 if is_high_risk else 30
        if days_since_anc <= threshold_days:
            continue

        asha_id = await _resolve_role_owner(
            db,
            Role.ASHA,
            awc_id=beneficiary.awc_id,
            village_lgd_code=beneficiary.village_lgd_code,
            sector_id=beneficiary.sector_id,
            block_id=beneficiary.block_id,
            phc_id="PHC-GDC-01",
        )
        sla_deadline = now + timedelta(hours=48)
        case_id = f"CASE-ANC-{uuid4().hex[:10].upper()}"
        msg = f"Pending ANC Follow-up for Beneficiary {pid}. Action due within 48h."

        db.add(
            CaseRecord(
                case_id=case_id,
                pseudonym_id=pid,
                awc_id=beneficiary.awc_id,
                village_lgd_code=beneficiary.village_lgd_code,
                sector_id=beneficiary.sector_id,
                block_id=beneficiary.block_id,
                phc_id="PHC-GDC-01",
                status=CaseStatus.FLAGGED.value,
                tier1_primary_flag=ClinicalFlag.PW_MISSED_ANC.value,
                care_level=CareLevel.PW_ROUTINE_JOINT.value,
                is_express_lane=False,
                is_overflow_queue=False,
                owner_user_id=asha_id,
                owner_role=Role.ASHA.value,
                sla_due_at=sla_deadline,
                escalation_level=0,
            )
        )
        db.add(
            CaseEvent(
                event_id=f"ce-{uuid4().hex[:12]}",
                case_id=case_id,
                from_status=None,
                to_status=CaseStatus.FLAGGED.value,
                actor_id="system-sla-watchdog",
                notes=msg,
                metadata_json={
                    "days_since_anc": days_since_anc,
                    "threshold_days": threshold_days,
                    "is_high_risk": is_high_risk,
                },
                transition_key=f"pw-missed-anc-{pid}-{now.date().isoformat()}",
            )
        )
        await log_audit_event(
            db,
            actor_id="system-sla-watchdog",
            action="PW_MISSED_ANC_ALERT_CREATED",
            target_id=case_id,
            payload={
                "mother_pseudonym_id": pid,
                "days_since_anc": days_since_anc,
                "threshold_days": threshold_days,
                "asha_id": asha_id,
            },
        )
        await dispatcher.dispatch(
            db,
            NotificationRequestDTO(
                recipient_user_id=asha_id,
                beneficiary_pseudonym_id=pid,
                channel_preference="SMS",
                template_key="PW_MISSED_ANC_ALERT",
                locale="mr",
                urgency=UrgencyTier.ROUTINE,
                template_vars=SafeTemplateVars(
                    pseudonym_id=pid,
                    urgency_tier="ROUTINE",
                    sla_deadline=sla_deadline.isoformat(),
                    deep_link=f"/cases/{case_id}",
                ),
            ),
        )
        created_alerts.append(
            {
                "case_id": case_id,
                "mother_pseudonym_id": pid,
                "days_since_anc": days_since_anc,
                "threshold_days": threshold_days,
                "asha_id": asha_id,
            }
        )

    return created_alerts


async def run_build_nightly_worklists(db: AsyncSession) -> dict:
    """Compile prioritized open worklists per AWW, ASHA, and Supervisor."""
    await set_system_rls_context(db)
    now = clock.get_now()
    terminal_vals = [s.value for s in TERMINAL_STATUSES]

    open_cases = (
        await db.scalars(
            select(CaseRecord)
            .where(CaseRecord.status.notin_(terminal_vals))
            .order_by(CaseRecord.is_express_lane.desc(), CaseRecord.sla_due_at.asc())
        )
    ).all()

    aww_queues: dict[str, list[str]] = {}
    asha_queues: dict[str, list[str]] = {}
    supervisor_queues: dict[str, list[str]] = {}
    for case in open_cases:
        aww_queues.setdefault(case.awc_id, []).append(case.case_id)
        asha_queues.setdefault(case.village_lgd_code, []).append(case.case_id)
        supervisor_queues.setdefault(case.sector_id, []).append(case.case_id)

    return {
        "generated_at_utc": now.isoformat(),
        "total_open_cases": len(open_cases),
        "aww_worklists": {k: len(v) for k, v in aww_queues.items()},
        "asha_worklists": {k: len(v) for k, v in asha_queues.items()},
        "supervisor_worklists": {k: len(v) for k, v in supervisor_queues.items()},
    }


async def run_spawn_post_discharge_tasks(db: AsyncSession, case_id: str) -> list[str]:
    await set_system_rls_context(db)
    case = await db.scalar(select(CaseRecord).where(CaseRecord.case_id == case_id))
    if case is None:
        return []
    tasks = await spawn_post_discharge_tasks_for_case(db, case, now=clock.get_now())
    await db.commit()
    return [t.task_id for t in tasks]


async def _run_with_db(coro_fn, *args) -> dict | list[str]:
    try:
        async with AsyncSessionLocal() as db:
            return await coro_fn(db, *args)
    finally:
        await engine.dispose()


@celery_app.task(name="app.cases.tasks.sla_watchdog")
def sla_watchdog() -> dict:
    return asyncio.run(_run_with_db(run_sla_watchdog))


@celery_app.task(name="app.cases.tasks.build_nightly_worklists")
def build_nightly_worklists() -> dict:
    return asyncio.run(_run_with_db(run_build_nightly_worklists))


@celery_app.task(name="app.cases.tasks.spawn_post_discharge_tasks")
def spawn_post_discharge_tasks(case_id: str) -> list[str]:
    return asyncio.run(_run_with_db(run_spawn_post_discharge_tasks, case_id))
