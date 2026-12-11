from __future__ import annotations

from datetime import datetime
from typing import Any

from fastapi import HTTPException
from sqlalchemy import and_, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.cases.fsm import TERMINAL_STATUSES
from app.cases.intake import _resolve_role_owner
from app.cases.models import (
    BlockTriageState,
    CaseRecord,
    MeasurementReadOnly,
    PostDischargeTask,
    ShadowAlertLog,
)
from app.cases.projection import (
    fetch_scoped_case,
    get_active_phc_consent,
    project_case_detail,
    project_case_list_item,
)
from app.cases.schemas import (
    CaseDetailProjection,
    CaseListItemProjection,
    CaseListResponse,
    CaseReferralQrResponse,
    PhcInboxItem,
    PhcInboxResponse,
    PostDischargeMeasurementItem,
    PostDischargeTaskItem,
    PostDischargeTimelineResponse,
)
from app.cases.triage_controls import get_mo_daily_cap_limit, get_mo_urgent_cap_count
from app.consent.service import active_consent_filters
from app.handovers.qr import sign_referral_slip_qr
from app.identity.crypto import decrypt_pii
from app.identity.models import BeneficiaryPii, ConsentGrant
from app.shared import clock
from app.shared.audit_stub import log_audit_event
from app.shared.auth_stub import Principal, apply_rls_context
from app.shared.enums import CaseStatus, QrPayloadType, Role
from app.shared.pagination import decode_keyset_cursor, encode_keyset_cursor


def _case_scope_filters(principal: Principal) -> list[Any]:
    """Explicit tenant scope filters mirroring PostgreSQL RLS (defense-in-depth)."""
    if principal.role == Role.AWW:
        return [CaseRecord.awc_id == (principal.awc_id or "")]
    if principal.role == Role.ASHA:
        if principal.village_lgd_code:
            return [CaseRecord.village_lgd_code == principal.village_lgd_code]
        return [CaseRecord.awc_id == (principal.awc_id or "")]
    if principal.role == Role.SUPERVISOR:
        return [CaseRecord.sector_id == (principal.sector_id or "")]
    if principal.role == Role.PHC_MO:
        return [CaseRecord.phc_id == (principal.phc_id or "")]
    if principal.role == Role.CDPO:
        return [CaseRecord.block_id == (principal.block_id or "")]
    if principal.role == Role.DPO and principal.district_id:
        return [CaseRecord.district_id == principal.district_id]
    return []


def sam_nrc_open_case_filters() -> list[Any]:
    """Shared predicate for open SAM / NRC cases used across cases list & CDPO block summary."""
    return [
        ~CaseRecord.status.like("CLOSED_%"),
        or_(
            CaseRecord.care_level.ilike("%SAM%"),
            CaseRecord.care_level.ilike("%NRC%"),
            CaseRecord.tier1_primary_flag.ilike("%SAM%"),
        ),
    ]


def _build_case_cursor_filter(cur: dict[str, Any]):
    try:
        cur_e = bool(cur["e"])
        cur_s = datetime.fromisoformat(str(cur["s"])) if cur.get("s") is not None else None
        cur_c = datetime.fromisoformat(str(cur["c"]))
        cur_id = str(cur["id"])
    except (KeyError, TypeError, ValueError) as exc:
        raise HTTPException(status_code=400, detail="Invalid pagination cursor") from exc

    tie_c_id = or_(
        CaseRecord.created_at < cur_c,
        and_(CaseRecord.created_at == cur_c, CaseRecord.case_id < cur_id),
    )
    if cur_s is not None:
        same_e_tail = or_(
            CaseRecord.sla_due_at.is_(None),
            CaseRecord.sla_due_at > cur_s,
            and_(CaseRecord.sla_due_at == cur_s, tie_c_id),
        )
    else:
        same_e_tail = and_(CaseRecord.sla_due_at.is_(None), tie_c_id)

    if cur_e:
        return or_(
            CaseRecord.is_express_lane.is_(False),
            and_(CaseRecord.is_express_lane.is_(True), same_e_tail),
        )
    return and_(CaseRecord.is_express_lane.is_(False), same_e_tail)


class CaseQueryService:
    async def get_case(
        self, db: AsyncSession, principal: Principal, case_id: str
    ) -> CaseDetailProjection:
        case = await fetch_scoped_case(db, principal, case_id)
        await log_audit_event(
            db,
            actor_id=principal.user_id,
            action="CASE_READ",
            target_id=case_id,
            payload={"role": principal.role.value},
        )
        await db.commit()
        return await project_case_detail(db, principal, case)

    async def get_case_by_referral_code(
        self, db: AsyncSession, principal: Principal, sig8: str
    ) -> CaseDetailProjection:
        await apply_rls_context(db, principal)
        normalized = sig8.strip().upper()
        if not normalized:
            raise HTTPException(status_code=400, detail="Referral code sig8 is required")
        if ":" in normalized:
            normalized = normalized.split(":")[-1]

        case = await db.scalar(
            select(CaseRecord).where(
                func.upper(CaseRecord.referral_qr_sig8) == normalized
            )
        )
        if case is None:
            referred_cases = (
                await db.scalars(
                    select(CaseRecord).where(
                        CaseRecord.status == CaseStatus.REFERRED.value
                    )
                )
            ).all()
            for candidate in referred_cases:
                _, computed_sig8 = sign_referral_slip_qr(
                    candidate.case_id, candidate.pseudonym_id
                )
                if computed_sig8.upper() == normalized:
                    case = candidate
                    break
        if case is None:
            raise HTTPException(
                status_code=404, detail="Case not found for referral code"
            )
        await log_audit_event(
            db,
            actor_id=principal.user_id,
            action="CASE_REFERRAL_LOOKUP",
            target_id=case.case_id,
            payload={"role": principal.role.value, "sig8": normalized},
        )
        await db.commit()
        return await project_case_detail(db, principal, case)

    async def list_cases(
        self,
        db: AsyncSession,
        principal: Principal,
        *,
        status: CaseStatus | None = None,
        is_express_lane: bool | None = None,
        sam_nrc_only: bool = False,
        awc_id: str | None = None,
        pseudonym_id: str | None = None,
        limit: int = 50,
        offset: int | None = None,
        cursor: str | None = None,
    ) -> CaseListResponse:
        if cursor is not None and offset is not None:
            raise HTTPException(
                status_code=422,
                detail=(
                    "Cannot specify both 'cursor' and 'offset'; choose either keyset "
                    "pagination (cursor) or offset pagination (offset)."
                ),
            )
        await apply_rls_context(db, principal)
        filters = _case_scope_filters(principal)
        if status is not None:
            filters.append(CaseRecord.status == status.value)
        if is_express_lane is not None:
            filters.append(CaseRecord.is_express_lane.is_(is_express_lane))
        if sam_nrc_only:
            filters.extend(sam_nrc_open_case_filters())
        if awc_id:
            filters.append(CaseRecord.awc_id == awc_id.strip())
        if pseudonym_id:
            filters.append(CaseRecord.pseudonym_id == pseudonym_id.strip())

        total = int(
            (await db.scalar(select(func.count(CaseRecord.case_id)).where(*filters))) or 0
        )

        page_filters = list(filters)
        effective_offset = offset if offset is not None else 0
        stmt = select(CaseRecord)
        if cursor is not None:
            cur = decode_keyset_cursor(cursor)
            page_filters.append(_build_case_cursor_filter(cur))
            effective_offset = 0
        else:
            stmt = stmt.offset(effective_offset)

        stmt = (
            stmt.where(*page_filters)
            .order_by(
                CaseRecord.is_express_lane.desc(),
                CaseRecord.sla_due_at.asc().nulls_last(),
                CaseRecord.created_at.desc(),
                CaseRecord.case_id.desc(),
            )
            .limit(limit + 1)
        )
        rows = (await db.scalars(stmt)).all()
        has_more = len(rows) > limit
        rows = rows[:limit]
        next_cursor: str | None = None
        if has_more and rows:
            last = rows[-1]
            next_cursor = encode_keyset_cursor(
                {
                    "e": bool(last.is_express_lane),
                    "s": last.sla_due_at.isoformat() if last.sla_due_at else None,
                    "c": last.created_at.isoformat(),
                    "id": last.case_id,
                }
            )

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
                        ConsentGrant.phc_referral_sharing.is_(True),
                        *active_consent_filters(clock.get_now()),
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
            consented_pids = (
                await db.scalars(
                    select(ConsentGrant.pseudonym_id).where(
                        ConsentGrant.pseudonym_id.in_(pids),
                        ConsentGrant.phc_referral_sharing.is_(True),
                        *active_consent_filters(clock.get_now()),
                    )
                )
            ).all()
            active_consent_pids = set(consented_pids)

        items: list[CaseListItemProjection] = [
            project_case_list_item(
                principal,
                case,
                pii_map=pii_map,
                active_consent_pids=active_consent_pids,
            )
            for case in rows
        ]

        return CaseListResponse(
            items=items,
            total=total,
            limit=limit,
            offset=effective_offset,
            next_cursor=next_cursor,
        )

    async def get_post_discharge_timeline(
        self, db: AsyncSession, principal: Principal, case_id: str
    ) -> PostDischargeTimelineResponse:
        case = await fetch_scoped_case(db, principal, case_id)

        consented_row = await get_active_phc_consent(db, case.pseudonym_id)
        phc_consented = consented_row is not None
        redacted = principal.role == Role.PHC_MO and not phc_consented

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
            counter_referral_note=case.counter_referral_note if phc_consented else None,
            counter_referral_feeding_plan=case.counter_referral_feeding_plan if phc_consented else None,
            counter_referral_signed_by=None if redacted else case.counter_referral_signed_by,
            counter_referral_signed_at=None if redacted else case.counter_referral_signed_at,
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

    async def get_phc_inbox(
        self, db: AsyncSession, principal: Principal
    ) -> PhcInboxResponse:
        await apply_rls_context(db, principal)
        now = clock.get_now()
        terminal_vals = [s.value for s in TERMINAL_STATUSES]

        cases = (
            await db.scalars(
                select(CaseRecord)
                .where(CaseRecord.status.notin_(terminal_vals), *_case_scope_filters(principal))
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
                consented = await get_active_phc_consent(db, case.pseudonym_id)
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
            if case.status in {
                CaseStatus.IN_NRC_CARE.value,
                CaseStatus.IN_FOLLOWUP.value,
                CaseStatus.POST_DISCHARGE_FOLLOWUP.value,
            }:
                continue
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
            awc_id=principal.awc_id or (cases[0].awc_id if cases else "AWC-GDC-001"),
            village_lgd_code=principal.village_lgd_code or (cases[0].village_lgd_code if cases else "538401"),
            sector_id=principal.sector_id or (cases[0].sector_id if cases else "GDC-SEC-01"),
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
        shadow_mode_until: datetime | None = None
        if block_ids:
            block_states = (
                await db.scalars(
                    select(BlockTriageState).where(
                        BlockTriageState.block_id.in_(list(block_ids)),
                    )
                )
            ).all()
            for state in block_states:
                if state.batch_triage_active and (
                    state.batch_triage_expires_at is None
                    or state.batch_triage_expires_at > now
                ):
                    batch_triage_active = True
                if state.shadow_mode_until is not None and state.shadow_mode_until > now:
                    if shadow_mode_until is None or state.shadow_mode_until > shadow_mode_until:
                        shadow_mode_until = state.shadow_mode_until

        return PhcInboxResponse(
            express_lane=express_lane,
            same_day_overflow=same_day_overflow,
            routine_referrals=routine_referrals,
            shadow_alerts_count=shadow_alerts_count,
            daily_cap_used=await get_mo_urgent_cap_count(mo_id, now),
            daily_cap_limit=get_mo_daily_cap_limit(),
            batch_triage_active=batch_triage_active,
            shadow_mode_until=shadow_mode_until,
            shadow_mode_active=shadow_mode_until is not None,
        )

    async def get_referral_qr(
        self,
        db: AsyncSession,
        principal: Principal,
        case_id: str,
    ) -> CaseReferralQrResponse:
        case = await fetch_scoped_case(db, principal, case_id)
        _, expected_sig8 = sign_referral_slip_qr(case.case_id, case.pseudonym_id)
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
