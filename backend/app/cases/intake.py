import csv
from datetime import timedelta
from functools import lru_cache
from pathlib import Path
from uuid import uuid4
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.models import User
from app.cases.fsm import TERMINAL_STATUSES
from app.cases.models import CaseEvent, CaseRecord, MeasurementReadOnly
from app.cases.triage_controls import apply_express_lane_routing
from app.handovers.qr import sign_referral_slip_qr
from app.identity.models import Beneficiary
from app.notifications.digest import is_life_threatening_emergency
from app.notifications.dispatcher import LiveNotificationDispatcher
from app.shared.audit_stub import log_audit_event
from app.shared.auth_stub import set_system_rls_context
from app.shared.clinical_dto import CaseIntakeResultDTO, EvaluatedMeasurementDTO
from app.shared.enums import (
    CareLevel,
    CaseStatus,
    ClinicalFlag,
    ClosureOutcome,
    HBNC_VISIT_DAYS,
    QualityStatus,
    Role,
)
from app.shared.notify_stub import NotificationDispatcherProtocol

_OEDEMA_POSITIVE = {"+", "++", "+++"}
_EARLY_WARNING_FLAGS = {
    ClinicalFlag.FALTERING_WEIGHT_2M,
    ClinicalFlag.ACUTE_WHZ_DROP,
    ClinicalFlag.STAGNANT_MAM,
}
_NEWBORN_WATCHLIST_FLAGS = {
    ClinicalFlag.DAY1_LBW_WATCHLIST,
    ClinicalFlag.DAY1_PRETERM,
    ClinicalFlag.DAY1_FACILITY_CARE_LBW,
    ClinicalFlag.DAY1_VLBW_URGENT,
}
_ROUTINE_FLAGS = {
    ClinicalFlag.MAM,
    ClinicalFlag.SUW,
    ClinicalFlag.MUW,
    ClinicalFlag.STUNTED,
    ClinicalFlag.PW_ANAEMIA,
    ClinicalFlag.PW_HYPERTENSION,
    ClinicalFlag.PW_POOR_GWG,
}


@lru_cache(maxsize=1)
def _load_awc_hierarchy_map() -> dict[str, tuple[str, str, str]]:
    csv_path = Path(__file__).resolve().parents[2] / "data" / "reference" / "gadchiroli_lgd_hierarchy.csv"
    mapping: dict[str, tuple[str, str, str]] = {}
    if not csv_path.exists():
        return mapping
    with csv_path.open("r", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            mapping[row["awc_id"]] = (row["sector_id"], row["block_id"], row["phc_id"])
    return mapping


async def _resolve_org_scope(
    db: AsyncSession, awc_id: str
) -> tuple[str, str, str]:
    hierarchy = _load_awc_hierarchy_map()
    ben = await db.scalar(
        select(Beneficiary).where(Beneficiary.awc_id == awc_id).limit(1)
    )
    if awc_id in hierarchy:
        sector_id, block_id, phc_id = hierarchy[awc_id]
        if ben is not None:
            return ben.sector_id, ben.block_id, phc_id
        return sector_id, block_id, phc_id
    if ben is not None:
        return ben.sector_id, ben.block_id, "PHC-GDC-01"
    return "GDC-SEC-01", "GDC-BLK-01", "PHC-GDC-01"


async def _resolve_role_owner(
    db: AsyncSession,
    role: Role,
    *,
    awc_id: str,
    village_lgd_code: str,
    sector_id: str,
    block_id: str,
    phc_id: str,
) -> str:
    stmt = select(User.user_id).where(User.role == role.value, User.is_active.is_(True))
    if role == Role.AWW:
        stmt = stmt.where(User.awc_id == awc_id)
    elif role == Role.ASHA:
        stmt = stmt.where(User.village_lgd_code == village_lgd_code)
    elif role == Role.SUPERVISOR:
        stmt = stmt.where(User.sector_id == sector_id)
    elif role == Role.CDPO:
        stmt = stmt.where(User.block_id == block_id)
    elif role == Role.PHC_MO:
        stmt = stmt.where(User.phc_id == phc_id)
    found = await db.scalar(stmt.limit(1))
    if found:
        return found
    fallback_scope = {
        Role.AWW: awc_id,
        Role.ASHA: village_lgd_code,
        Role.SUPERVISOR: sector_id,
        Role.CDPO: block_id,
        Role.PHC_MO: phc_id,
    }.get(role, block_id)
    return f"role-{role.value.lower()}-{fallback_scope.lower()}"


def _is_express_lane_eligible(dto: EvaluatedMeasurementDTO) -> bool:
    flags = set(dto.tier1_flags)
    if (dto.oedema_grade or "").upper() in _OEDEMA_POSITIVE:
        return True
    if ClinicalFlag.SAM_COMPLICATED in flags:
        return True
    if ClinicalFlag.SAM_UNCOMPLICATED in flags and (
        bool(dto.danger_signs) or dto.appetite_test_passed is False
    ):
        return True
    if ClinicalFlag.PW_SEVERE_ANAEMIA in flags or ClinicalFlag.PW_SEVERE_HYPERTENSION in flags:
        return True
    if ClinicalFlag.POST_DISCHARGE_RELAPSE in flags:
        return True
    if dto.requires_express_lane and bool(
        {ClinicalFlag.DAY1_VLBW_URGENT, ClinicalFlag.DAY1_FACILITY_CARE_LBW}.intersection(flags)
    ):
        return True
    return False


class CaseIntakeService:
    """Real CaseIntakeProtocol implementation driving Case creation, Express Lane, and Relapse checks."""

    def __init__(self, notifier: NotificationDispatcherProtocol | None = None) -> None:
        self._notifier = notifier or LiveNotificationDispatcher()

    async def process_evaluation(
        self,
        db: AsyncSession | None,
        dto: EvaluatedMeasurementDTO,
        *,
        auto_commit: bool = True,
    ) -> CaseIntakeResultDTO:
        if db is None:
            if dto.quality_status != QualityStatus.VALID:
                return CaseIntakeResultDTO(
                    case_id="stub-case-remeasure",
                    resulting_status=CaseStatus.PENDING_REMEASURE,
                )
            return CaseIntakeResultDTO(
                case_id="stub-case-clinical",
                resulting_status=CaseStatus.FLAGGED,
                routed_to_express_lane=_is_express_lane_eligible(dto),
            )

        await set_system_rls_context(db)
        ben = await db.scalar(
            select(Beneficiary).where(Beneficiary.pseudonym_id == dto.pseudonym_id)
        )
        sector_id, block_id, phc_id = await _resolve_org_scope(db, dto.awc_id)
        if ben is not None:
            sector_id = ben.sector_id
            block_id = ben.block_id

        supervisor_id = await _resolve_role_owner(
            db,
            Role.SUPERVISOR,
            awc_id=dto.awc_id,
            village_lgd_code=dto.village_lgd_code,
            sector_id=sector_id,
            block_id=block_id,
            phc_id=phc_id,
        )
        mo_id = await _resolve_role_owner(
            db,
            Role.PHC_MO,
            awc_id=dto.awc_id,
            village_lgd_code=dto.village_lgd_code,
            sector_id=sector_id,
            block_id=block_id,
            phc_id=phc_id,
        )
        aww_id = await _resolve_role_owner(
            db,
            Role.AWW,
            awc_id=dto.awc_id,
            village_lgd_code=dto.village_lgd_code,
            sector_id=sector_id,
            block_id=block_id,
            phc_id=phc_id,
        )
        asha_id = await _resolve_role_owner(
            db,
            Role.ASHA,
            awc_id=dto.awc_id,
            village_lgd_code=dto.village_lgd_code,
            sector_id=sector_id,
            block_id=block_id,
            phc_id=phc_id,
        )

        # 1. Post-Discharge Relapse Check First
        active_post_discharge = await db.scalar(
            select(CaseRecord)
            .where(
                CaseRecord.pseudonym_id == dto.pseudonym_id,
                CaseRecord.status == CaseStatus.POST_DISCHARGE_FOLLOWUP.value,
            )
            .order_by(CaseRecord.created_at.desc())
            .limit(1)
        )
        if active_post_discharge is not None:
            weight_dropped = False
            if dto.measurement_id and active_post_discharge.discharge_weight_kg is not None:
                meas = await db.scalar(
                    select(MeasurementReadOnly).where(
                        MeasurementReadOnly.measurement_id == dto.measurement_id
                    )
                )
                if meas is not None and meas.weight_kg < active_post_discharge.discharge_weight_kg:
                    weight_dropped = True

            is_relapse = (
                ClinicalFlag.POST_DISCHARGE_RELAPSE in dto.tier1_flags
                or (dto.oedema_grade or "").upper() in _OEDEMA_POSITIVE
                or bool(dto.danger_signs)
                or weight_dropped
            )
            if is_relapse:
                from_status = active_post_discharge.status
                active_post_discharge.status = CaseStatus.REFERRED.value
                active_post_discharge.tier1_primary_flag = ClinicalFlag.POST_DISCHARGE_RELAPSE.value
                active_post_discharge.care_level = CareLevel.EXPRESS_LANE_NRC.value
                active_post_discharge.phc_id = active_post_discharge.phc_id or phc_id
                _, active_post_discharge.referral_qr_sig8 = sign_referral_slip_qr(
                    active_post_discharge.case_id,
                    active_post_discharge.pseudonym_id,
                )

                await apply_express_lane_routing(
                    db,
                    active_post_discharge,
                    trigger_reason="POST_DISCHARGE_RELAPSE",
                    now=dto.ingested_at,
                    supervisor_id=supervisor_id,
                    mo_id=mo_id,
                    notifier=self._notifier,
                    life_threatening=is_life_threatening_emergency(
                        clinical_flag=ClinicalFlag.POST_DISCHARGE_RELAPSE.value,
                        danger_signs=dto.danger_signs,
                        oedema_grade=dto.oedema_grade,
                        appetite_test_passed=dto.appetite_test_passed,
                    ),
                )
                db.add(
                    CaseEvent(
                        event_id=f"ce-{uuid4().hex[:12]}",
                        case_id=active_post_discharge.case_id,
                        from_status=from_status,
                        to_status=CaseStatus.REFERRED.value,
                        actor_id="system-intake",
                        notes="Post-discharge relapse detected; routed to Express Lane",
                        metadata_json={"source_record_id": dto.source_record_id},
                        transition_key=f"relapse-{dto.source_record_id}",
                    )
                )
                await log_audit_event(
                    db,
                    actor_id="system-intake",
                    action="POST_DISCHARGE_RELAPSE_EXPRESS",
                    target_id=active_post_discharge.case_id,
                    payload={"pseudonym_id": dto.pseudonym_id},
                )
                if auto_commit:
                    await db.commit()
                else:
                    await db.flush()
                return CaseIntakeResultDTO(
                    case_id=active_post_discharge.case_id,
                    resulting_status=CaseStatus.REFERRED,
                    routed_to_express_lane=True,
                )

        # 2. Quality Guardian routing (non-VALID)
        if dto.quality_status != QualityStatus.VALID:
            existing_remeasure = await db.scalar(
                select(CaseRecord)
                .where(
                    CaseRecord.pseudonym_id == dto.pseudonym_id,
                    CaseRecord.status == CaseStatus.PENDING_REMEASURE.value,
                )
                .limit(1)
            )
            sla_due = dto.ingested_at + timedelta(days=7)
            if existing_remeasure is not None:
                existing_remeasure.sla_due_at = sla_due
                existing_remeasure.owner_user_id = aww_id
                existing_remeasure.owner_role = Role.AWW.value
                case = existing_remeasure
            else:
                case = CaseRecord(
                    case_id=f"CASE-{uuid4().hex[:10].upper()}",
                    pseudonym_id=dto.pseudonym_id,
                    awc_id=dto.awc_id,
                    village_lgd_code=dto.village_lgd_code,
                    sector_id=sector_id,
                    block_id=block_id,
                    phc_id=phc_id,
                    status=CaseStatus.PENDING_REMEASURE.value,
                    tier1_primary_flag=(
                        dto.tier1_flags[0].value if dto.tier1_flags else ClinicalFlag.NORMAL.value
                    ),
                    care_level=dto.care_level.value,
                    is_express_lane=False,
                    is_overflow_queue=False,
                    owner_user_id=aww_id,
                    owner_role=Role.AWW.value,
                    sla_due_at=sla_due,
                    escalation_level=0,
                    created_at=dto.ingested_at,
                )
                db.add(case)
                await db.flush()

            db.add(
                CaseEvent(
                    event_id=f"ce-{uuid4().hex[:12]}",
                    case_id=case.case_id,
                    from_status=None,
                    to_status=CaseStatus.PENDING_REMEASURE.value,
                    actor_id="system-intake",
                    notes=f"Quality status {dto.quality_status.value}",
                    metadata_json={
                        "validation_error_codes": dto.validation_error_codes,
                        "biv_root_cause": dto.biv_root_cause.value if dto.biv_root_cause else None,
                    },
                    transition_key=f"intake-{dto.source_record_id}",
                )
            )
            if auto_commit:
                await db.commit()
            else:
                await db.flush()
            return CaseIntakeResultDTO(
                case_id=case.case_id,
                resulting_status=CaseStatus.PENDING_REMEASURE,
                routed_to_express_lane=False,
            )

        # 3. Resolve any open PENDING_REMEASURE gate once a VALID measurement arrives
        pending_remeasure_cases = (
            await db.scalars(
                select(CaseRecord).where(
                    CaseRecord.pseudonym_id == dto.pseudonym_id,
                    CaseRecord.status == CaseStatus.PENDING_REMEASURE.value,
                )
            )
        ).all()

        # 3a. NORMAL / No clinical flags
        flags = set(dto.tier1_flags)
        non_normal_flags = flags - {ClinicalFlag.NORMAL}
        if not non_normal_flags and (dto.oedema_grade or "").upper() not in _OEDEMA_POSITIVE:
            for rem_case in pending_remeasure_cases:
                rem_case.status = CaseStatus.CLOSED_FALSE_POSITIVE.value
                rem_case.closure_outcome = ClosureOutcome.FALSE_POSITIVE_REMEASURED.value
                rem_case.closed_at = dto.ingested_at
                rem_case.is_express_lane = False
                rem_case.is_overflow_queue = False
                db.add(
                    CaseEvent(
                        event_id=f"ce-{uuid4().hex[:12]}",
                        case_id=rem_case.case_id,
                        from_status=CaseStatus.PENDING_REMEASURE.value,
                        to_status=CaseStatus.CLOSED_FALSE_POSITIVE.value,
                        actor_id="system-intake",
                        notes="Valid remeasurement confirmed NORMAL; cleared from remeasure queue",
                        metadata_json={"source_record_id": dto.source_record_id},
                        transition_key=f"remeasure-clear-{dto.source_record_id}-{rem_case.case_id}",
                    )
                )
                await log_audit_event(
                    db,
                    actor_id="system-intake",
                    action="REMEASURE_CLEARED_NORMAL",
                    target_id=rem_case.case_id,
                    payload={"pseudonym_id": dto.pseudonym_id},
                )
            if pending_remeasure_cases:
                if auto_commit:
                    await db.commit()
                else:
                    await db.flush()
            return CaseIntakeResultDTO(
                case_id=pending_remeasure_cases[0].case_id if pending_remeasure_cases else None,
                resulting_status=(
                    CaseStatus.CLOSED_FALSE_POSITIVE if pending_remeasure_cases else None
                ),
                routed_to_express_lane=False,
            )

        for rem_case in pending_remeasure_cases:
            rem_case.status = CaseStatus.CLOSED_FALSE_POSITIVE.value
            rem_case.closure_outcome = ClosureOutcome.FALSE_POSITIVE_REMEASURED.value
            rem_case.closed_at = dto.ingested_at
            rem_case.is_express_lane = False
            rem_case.is_overflow_queue = False
            db.add(
                CaseEvent(
                    event_id=f"ce-{uuid4().hex[:12]}",
                    case_id=rem_case.case_id,
                    from_status=CaseStatus.PENDING_REMEASURE.value,
                    to_status=CaseStatus.CLOSED_FALSE_POSITIVE.value,
                    actor_id="system-intake",
                    notes="Superseded by valid clinical remeasurement",
                    metadata_json={"source_record_id": dto.source_record_id},
                    transition_key=f"remeasure-superseded-{dto.source_record_id}-{rem_case.case_id}",
                )
            )

        if not non_normal_flags and (dto.oedema_grade or "").upper() not in _OEDEMA_POSITIVE:
            return CaseIntakeResultDTO(
                case_id=None,
                resulting_status=None,
                routed_to_express_lane=False,
            )

        primary_flag = (
            next((f for f in dto.tier1_flags if f != ClinicalFlag.NORMAL), ClinicalFlag.SAM_COMPLICATED)
        )

        # 4. Express Lane Trigger Gate
        if _is_express_lane_eligible(dto):
            care_level = (
                dto.care_level.value
                if dto.care_level in {CareLevel.EXPRESS_LANE_NRC, CareLevel.SNCU_FACILITY_REFERRAL, CareLevel.PW_EXPRESS_PHC}
                else CareLevel.EXPRESS_LANE_NRC.value
            )
            case_id = f"CASE-{uuid4().hex[:10].upper()}"
            _, ref_sig8 = sign_referral_slip_qr(case_id, dto.pseudonym_id)
            case = CaseRecord(
                case_id=case_id,
                pseudonym_id=dto.pseudonym_id,
                awc_id=dto.awc_id,
                village_lgd_code=dto.village_lgd_code,
                sector_id=sector_id,
                block_id=block_id,
                phc_id=phc_id,
                status=CaseStatus.REFERRED.value,
                tier1_primary_flag=primary_flag.value,
                care_level=care_level,
                is_express_lane=True,
                is_overflow_queue=False,
                owner_user_id=mo_id,
                owner_role=Role.PHC_MO.value,
                sla_due_at=dto.ingested_at + timedelta(hours=2),
                escalation_level=0,
                referral_qr_sig8=ref_sig8,
                created_at=dto.ingested_at,
            )
            db.add(case)
            await db.flush()

            route_outcome = await apply_express_lane_routing(
                db,
                case,
                trigger_reason=f"EXPRESS:{primary_flag.value}",
                now=dto.ingested_at,
                supervisor_id=supervisor_id,
                mo_id=mo_id,
                notifier=self._notifier,
                life_threatening=is_life_threatening_emergency(
                    clinical_flag=primary_flag.value,
                    danger_signs=dto.danger_signs,
                    oedema_grade=dto.oedema_grade,
                    appetite_test_passed=dto.appetite_test_passed,
                ),
            )
            db.add(
                CaseEvent(
                    event_id=f"ce-{uuid4().hex[:12]}",
                    case_id=case.case_id,
                    from_status=None,
                    to_status=CaseStatus.REFERRED.value,
                    actor_id="system-intake",
                    notes=f"Express Lane triggered ({route_outcome})",
                    metadata_json={
                        "route_outcome": route_outcome,
                        "danger_signs": dto.danger_signs,
                        "oedema_grade": dto.oedema_grade,
                        "appetite_test_passed": dto.appetite_test_passed,
                        "source_record_id": dto.source_record_id,
                    },
                    transition_key=f"intake-{dto.source_record_id}",
                )
            )
            if auto_commit:
                await db.commit()
            else:
                await db.flush()
            return CaseIntakeResultDTO(
                case_id=case.case_id,
                resulting_status=CaseStatus.REFERRED,
                routed_to_express_lane=True,
            )

        # 5. Measurement-only SAM_UNCOMPLICATED -> Supervisor same-day 12h confirmation SLA (NEVER Express Lane)
        if ClinicalFlag.SAM_UNCOMPLICATED in non_normal_flags:
            owner_role = Role.SUPERVISOR
            owner_id = supervisor_id
            care_level = CareLevel.SAM_UNCOMPLICATED_AWC_PHC.value
            sla_due = dto.ingested_at + timedelta(hours=12)
            event_meta: dict = {"source_record_id": dto.source_record_id}
        # 6. Early-Warning Tier 1 -> ASHA 48h SLA + 7-day AWW re-weigh target
        elif non_normal_flags.intersection(_EARLY_WARNING_FLAGS):
            owner_role = Role.ASHA
            owner_id = asha_id
            care_level = CareLevel.AT_RISK_EARLY_WARNING.value
            sla_due = dto.ingested_at + timedelta(hours=48)
            event_meta = {
                "source_record_id": dto.source_record_id,
                "aww_reweigh_target_at": (dto.ingested_at + timedelta(days=7)).isoformat(),
            }
        # 7. Newborn Day-1 Watchlist -> ASHA 48h SLA + accelerated HBNC schedule
        elif non_normal_flags.intersection(_NEWBORN_WATCHLIST_FLAGS):
            owner_role = Role.ASHA
            owner_id = asha_id
            care_level = (
                dto.care_level.value
                if dto.care_level in {CareLevel.HBNC_LBW_WATCHLIST, CareLevel.SNCU_FACILITY_REFERRAL}
                else CareLevel.HBNC_LBW_WATCHLIST.value
            )
            sla_due = dto.ingested_at + timedelta(hours=48)
            event_meta = {
                "source_record_id": dto.source_record_id,
                "hbnc_visit_days": list(HBNC_VISIT_DAYS),
                "hbnc_schedule_dates": [
                    (dto.measurement_date + timedelta(days=d)).isoformat()
                    for d in HBNC_VISIT_DAYS
                ],
            }
        # 8. Routine Clinical Flags -> AWW 7-day SLA
        else:
            owner_role = Role.AWW
            owner_id = aww_id
            care_level = (
                dto.care_level.value
                if non_normal_flags.intersection(_ROUTINE_FLAGS)
                else CareLevel.ROUTINE_AWC.value
            )
            sla_due = dto.ingested_at + timedelta(days=7)
            event_meta = {"source_record_id": dto.source_record_id}

        case = CaseRecord(
            case_id=f"CASE-{uuid4().hex[:10].upper()}",
            pseudonym_id=dto.pseudonym_id,
            awc_id=dto.awc_id,
            village_lgd_code=dto.village_lgd_code,
            sector_id=sector_id,
            block_id=block_id,
            phc_id=phc_id,
            status=CaseStatus.FLAGGED.value,
            tier1_primary_flag=primary_flag.value,
            care_level=care_level,
            is_express_lane=False,
            is_overflow_queue=False,
            owner_user_id=owner_id,
            owner_role=owner_role.value,
            sla_due_at=sla_due,
            escalation_level=0,
            created_at=dto.ingested_at,
        )
        db.add(case)
        await db.flush()
        db.add(
            CaseEvent(
                event_id=f"ce-{uuid4().hex[:12]}",
                case_id=case.case_id,
                from_status=None,
                to_status=CaseStatus.FLAGGED.value,
                actor_id="system-intake",
                notes=f"Routed {primary_flag.value} to {owner_role.value}",
                metadata_json=event_meta,
                transition_key=f"intake-{dto.source_record_id}",
            )
        )
        await log_audit_event(
            db,
            actor_id="system-intake",
            action="CASE_INTAKE_FLAGGED",
            target_id=case.case_id,
            payload={
                "flag": primary_flag.value,
                "owner_role": owner_role.value,
                "care_level": care_level,
            },
        )
        if auto_commit:
            await db.commit()
        else:
            await db.flush()
        return CaseIntakeResultDTO(
            case_id=case.case_id,
            resulting_status=CaseStatus.FLAGGED,
            routed_to_express_lane=False,
        )
