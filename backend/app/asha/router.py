from __future__ import annotations

from datetime import date, timedelta
from typing import Any, Literal
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.asha.models import (
    AshaVisit,
    CommunityMuacScreening,
    FrontlineFlag,
    VhsndMobilization,
)
from app.cases.intake import _load_awc_hierarchy_map, _resolve_role_owner
from app.cases.models import CaseEvent, CaseRecord
from app.handovers.qr import sign_referral_slip_qr
from app.identity.models import Beneficiary
from app.shared.audit_stub import log_audit_event
from app.shared.auth_stub import (
    AshaPrincipal,
    ClinicalCarePrincipal,
    RequireAnyAuthenticated,
    apply_rls_context,
    set_system_rls_context,
)
from app.shared.clock import get_now
from app.shared.db import get_db
from app.shared.enums import CareLevel, CaseStatus, ClinicalFlag, Role

router = APIRouter(tags=["asha"])


class AshaVisitCompleteRequest(BaseModel):
    vitals: dict[str, Any] = Field(default_factory=dict)
    breastfeeding_ok: bool | None = None
    cord_care_ok: bool | None = None
    danger_signs: list[str] = Field(default_factory=list, max_length=20)
    pnc_danger_signs: list[str] = Field(default_factory=list, max_length=20)
    ifa_adherence: Literal["REGULAR", "MISSED_DOSES", "NOT_STARTED"] | None = None
    urgent_phc_referred: bool = False
    notes: str | None = Field(default=None, max_length=1000)


class AshaVisitCreateRequest(AshaVisitCompleteRequest):
    pseudonym_id: str | None = Field(default=None, max_length=64)
    case_id: str | None = Field(default=None, max_length=64)
    awc_id: str | None = Field(default=None, max_length=64)
    village_lgd_code: str | None = Field(default=None, max_length=32)
    visit_type: Literal["HBNC", "HIGH_RISK_ANC"] = "HBNC"
    day_offset: int | None = Field(default=None, ge=1, le=90)
    due_date: date | None = None
    complete_now: bool = True


class AshaVisitResponse(BaseModel):
    asha_visit_id: str
    pseudonym_id: str | None = None
    case_id: str | None = None
    awc_id: str
    village_lgd_code: str
    visit_type: str
    day_offset: int | None = None
    due_date: date
    status: str
    vitals_json: dict[str, Any] | None = None
    breastfeeding_ok: bool | None = None
    cord_care_ok: bool | None = None
    danger_signs_json: list[str] | None = None
    pnc_danger_signs_json: list[str] | None = None
    ifa_adherence: str | None = None
    clinical_flags_json: list[str] | None = None
    urgent_phc_referred: bool
    asha_user_id: str | None = None
    completed_at: str | None = None


class VhsndItemResponse(BaseModel):
    mobilization_id: str
    session_month: str
    awc_id: str
    village_lgd_code: str
    pseudonym_id: str
    due_category: str
    due_detail: str | None = None
    mobilized: bool
    mobilized_by: str | None = None
    mobilized_at: str | None = None


class FrontlineFlagCreateRequest(BaseModel):
    flag_type: Literal["NEW_PREGNANCY", "HOME_BIRTH", "RED_MUAC"]
    awc_id: str | None = Field(default=None, max_length=64)
    village_lgd_code: str | None = Field(default=None, max_length=32)
    pseudonym_id: str | None = Field(default=None, max_length=64)
    mother_name: str | None = Field(default=None, max_length=120)
    husband_name: str | None = Field(default=None, max_length=120)
    event_date: date | None = None
    birth_weight_kg: float | None = Field(default=None, ge=0.3, le=10.0)
    muac_cm: float | None = Field(default=None, ge=5.0, le=30.0)
    notes: str | None = Field(default=None, max_length=1000)


class FrontlineFlagResponse(BaseModel):
    flag_id: str
    flag_type: str
    awc_id: str
    village_lgd_code: str
    pseudonym_id: str | None = None
    mother_name: str | None = None
    husband_name: str | None = None
    event_date: date
    birth_weight_kg: float | None = None
    muac_cm: float | None = None
    notes: str | None = None
    urgent: bool
    status: str
    flagged_by: str
    acknowledged_by: str | None = None
    acknowledged_at: str | None = None
    created_at: str


class CommunityMuacRequest(BaseModel):
    pseudonym_id: str = Field(min_length=3, max_length=64)
    muac_cm: float = Field(ge=5.0, le=30.0)


class CommunityMuacResponse(BaseModel):
    screening_id: str
    pseudonym_id: str
    awc_id: str
    village_lgd_code: str
    muac_cm: float
    band: str
    urgent_flag_id: str | None = None
    screened_by: str
    screened_at: str


def _serialize_visit(row: AshaVisit) -> AshaVisitResponse:
    return AshaVisitResponse(
        asha_visit_id=row.asha_visit_id,
        pseudonym_id=row.pseudonym_id,
        case_id=row.case_id,
        awc_id=row.awc_id,
        village_lgd_code=row.village_lgd_code,
        visit_type=row.visit_type,
        day_offset=row.day_offset,
        due_date=row.due_date,
        status=row.status,
        vitals_json=row.vitals_json,
        breastfeeding_ok=row.breastfeeding_ok,
        cord_care_ok=row.cord_care_ok,
        danger_signs_json=row.danger_signs_json,
        pnc_danger_signs_json=row.pnc_danger_signs_json,
        ifa_adherence=row.ifa_adherence,
        clinical_flags_json=row.clinical_flags_json,
        urgent_phc_referred=row.urgent_phc_referred,
        asha_user_id=row.asha_user_id,
        completed_at=row.completed_at.isoformat() if row.completed_at else None,
    )


def _serialize_flag(row: FrontlineFlag) -> FrontlineFlagResponse:
    return FrontlineFlagResponse(
        flag_id=row.flag_id,
        flag_type=row.flag_type,
        awc_id=row.awc_id,
        village_lgd_code=row.village_lgd_code,
        pseudonym_id=row.pseudonym_id,
        mother_name=row.mother_name,
        husband_name=row.husband_name,
        event_date=row.event_date,
        birth_weight_kg=row.birth_weight_kg,
        muac_cm=row.muac_cm,
        notes=row.notes,
        urgent=row.urgent,
        status=row.status,
        flagged_by=row.flagged_by,
        acknowledged_by=row.acknowledged_by,
        acknowledged_at=row.acknowledged_at.isoformat() if row.acknowledged_at else None,
        created_at=row.created_at.isoformat(),
    )


def _derive_visit_flags(req: AshaVisitCompleteRequest) -> list[str]:
    flags: list[str] = []
    temp_c = req.vitals.get("temperature_c")
    if temp_c is not None:
        try:
            t_val = float(temp_c)
            if t_val >= 37.5:
                flags.append("FEVER")
            elif t_val < 35.5:
                flags.append("HYPOTHERMIA")
        except (TypeError, ValueError):
            pass
    weight_kg = req.vitals.get("weight_kg")
    if weight_kg is not None:
        try:
            if float(weight_kg) < 2.5:
                flags.append(ClinicalFlag.DAY1_LBW_WATCHLIST.value)
        except (TypeError, ValueError):
            pass
    if req.breastfeeding_ok is False:
        flags.append("FEEDING_DIFFICULTY")
    if req.cord_care_ok is False:
        flags.append("CORD_INFECTION_RISK")
    if req.danger_signs:
        flags.append("NEWBORN_DANGER_SIGNS")
    if req.pnc_danger_signs:
        flags.append("MATERNAL_PNC_DANGER_SIGNS")
    if req.ifa_adherence in {"MISSED_DOSES", "NOT_STARTED"}:
        flags.append("IFA_NON_ADHERENCE")
    return flags


async def _ensure_urgent_phc_case(
    db: AsyncSession,
    *,
    visit: AshaVisit,
    actor_id: str,
    notes: str | None,
    now_utc: Any,
) -> str | None:
    if visit.case_id:
        existing = await db.scalar(
            select(CaseRecord).where(CaseRecord.case_id == visit.case_id)
        )
        if existing is not None:
            from_status = existing.status
            if existing.status not in {
                CaseStatus.REFERRED.value,
                CaseStatus.ARRIVED_VERIFIED.value,
                CaseStatus.IN_NRC_CARE.value,
            }:
                existing.status = CaseStatus.REFERRED.value
            existing.is_express_lane = True
            existing.owner_role = Role.PHC_MO.value
            if not existing.referral_qr_sig8:
                _, existing.referral_qr_sig8 = sign_referral_slip_qr(
                    existing.case_id, existing.pseudonym_id
                )
            db.add(
                CaseEvent(
                    event_id=f"ce-{uuid4().hex[:12]}",
                    case_id=existing.case_id,
                    from_status=from_status,
                    to_status=existing.status,
                    actor_id=actor_id,
                    notes=notes or "Urgent PHC referral escalated from ASHA HBNC/ANC visit",
                    metadata_json={
                        "asha_visit_id": visit.asha_visit_id,
                        "danger_signs": visit.danger_signs_json or [],
                        "pnc_danger_signs": visit.pnc_danger_signs_json or [],
                    },
                )
            )
            return existing.case_id

    if not visit.pseudonym_id:
        return None

    await set_system_rls_context(db)
    ben = await db.scalar(
        select(Beneficiary).where(Beneficiary.pseudonym_id == visit.pseudonym_id)
    )
    hierarchy = _load_awc_hierarchy_map()
    sector_id, block_id, phc_id = hierarchy.get(
        visit.awc_id,
        (
            ben.sector_id if ben else "GDC-SEC-01",
            ben.block_id if ben else "GDC-BLK-01",
            "PHC-GDC-01",
        ),
    )
    mo_id = await _resolve_role_owner(
        db,
        Role.PHC_MO,
        awc_id=visit.awc_id,
        village_lgd_code=visit.village_lgd_code,
        sector_id=sector_id,
        block_id=block_id,
        phc_id=phc_id,
    )
    case_id = f"CASE-ASHA-{uuid4().hex[:10].upper()}"
    _, sig8 = sign_referral_slip_qr(case_id, visit.pseudonym_id)
    primary_flag = (
        ClinicalFlag.DAY1_LBW_WATCHLIST.value
        if ClinicalFlag.DAY1_LBW_WATCHLIST.value in (visit.clinical_flags_json or [])
        else ClinicalFlag.SICK_NEWBORN_DANGER.value
        if visit.visit_type == "HBNC"
        else ClinicalFlag.PW_SEVERE_ANAEMIA.value
    )
    care_level = (
        CareLevel.SNCU_FACILITY_REFERRAL.value
        if visit.visit_type == "HBNC"
        else CareLevel.PW_EXPRESS_PHC.value
    )
    new_case = CaseRecord(
        case_id=case_id,
        pseudonym_id=visit.pseudonym_id,
        awc_id=visit.awc_id,
        village_lgd_code=visit.village_lgd_code,
        sector_id=sector_id,
        block_id=block_id,
        phc_id=phc_id,
        status=CaseStatus.REFERRED.value,
        tier1_primary_flag=primary_flag,
        care_level=care_level,
        is_express_lane=True,
        is_overflow_queue=False,
        owner_user_id=mo_id,
        owner_role=Role.PHC_MO.value,
        sla_due_at=now_utc + timedelta(hours=2),
        referral_qr_sig8=sig8,
    )
    db.add(new_case)
    await db.flush()
    db.add(
        CaseEvent(
            event_id=f"ce-{uuid4().hex[:12]}",
            case_id=case_id,
            from_status=None,
            to_status=CaseStatus.REFERRED.value,
            actor_id=actor_id,
            notes=notes or "Urgent PHC referral created by ASHA visit",
            metadata_json={
                "asha_visit_id": visit.asha_visit_id,
                "visit_type": visit.visit_type,
                "day_offset": visit.day_offset,
                "vitals": visit.vitals_json or {},
                "danger_signs": visit.danger_signs_json or [],
            },
        )
    )
    visit.case_id = case_id
    return case_id


@router.get("/status", dependencies=[RequireAnyAuthenticated])
async def asha_status() -> dict[str, str]:
    return {"status": "ok", "module": "asha"}


@router.get("/visits", response_model=list[AshaVisitResponse])
async def list_asha_visits(
    principal: ClinicalCarePrincipal,
    status: str | None = Query(default=None),
    visit_type: str | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
) -> list[AshaVisitResponse]:
    await apply_rls_context(db, principal)
    stmt = select(AshaVisit)
    if status:
        stmt = stmt.where(AshaVisit.status == status)
    if visit_type:
        stmt = stmt.where(AshaVisit.visit_type == visit_type)
    stmt = stmt.order_by(AshaVisit.due_date.asc(), AshaVisit.day_offset.asc())
    rows = (await db.scalars(stmt)).all()
    return [_serialize_visit(r) for r in rows]


@router.post("/visits", response_model=AshaVisitResponse)
async def create_or_log_asha_visit(
    payload: AshaVisitCreateRequest,
    principal: AshaPrincipal,
    db: AsyncSession = Depends(get_db),
) -> AshaVisitResponse:
    await apply_rls_context(db, principal)
    now_utc = get_now()
    awc_id = payload.awc_id or "AWC-GDC-001"
    village = payload.village_lgd_code or principal.village_lgd_code or "538401"
    if payload.pseudonym_id:
        ben = await db.scalar(
            select(Beneficiary).where(Beneficiary.pseudonym_id == payload.pseudonym_id)
        )
        if ben is not None:
            awc_id = payload.awc_id or ben.awc_id
            village = payload.village_lgd_code or ben.village_lgd_code

    flags = _derive_visit_flags(payload) if payload.complete_now else []
    status_val = (
        "REFERRED_PHC"
        if (payload.complete_now and payload.urgent_phc_referred)
        else ("COMPLETED" if payload.complete_now else "DUE")
    )
    visit = AshaVisit(
        asha_visit_id=f"ASHAV-{uuid4().hex[:12].upper()}",
        pseudonym_id=payload.pseudonym_id,
        case_id=payload.case_id,
        awc_id=awc_id,
        village_lgd_code=village,
        visit_type=payload.visit_type,
        day_offset=payload.day_offset,
        due_date=payload.due_date or now_utc.date(),
        status=status_val,
        vitals_json=dict(payload.vitals) if payload.complete_now else None,
        breastfeeding_ok=payload.breastfeeding_ok,
        cord_care_ok=payload.cord_care_ok,
        danger_signs_json=list(payload.danger_signs) if payload.complete_now else None,
        pnc_danger_signs_json=list(payload.pnc_danger_signs) if payload.complete_now else None,
        ifa_adherence=payload.ifa_adherence,
        clinical_flags_json=flags,
        urgent_phc_referred=payload.urgent_phc_referred,
        asha_user_id=principal.user_id if payload.complete_now else None,
        completed_at=now_utc if payload.complete_now else None,
        created_at=now_utc,
    )
    db.add(visit)
    await db.flush()

    if payload.complete_now and payload.urgent_phc_referred:
        await _ensure_urgent_phc_case(
            db,
            visit=visit,
            actor_id=principal.user_id,
            notes=payload.notes,
            now_utc=now_utc,
        )

    await log_audit_event(
        db,
        actor_id=principal.user_id,
        action="ASHA_VISIT_LOGGED",
        target_id=visit.asha_visit_id,
        payload={
            "visit_type": visit.visit_type,
            "day_offset": visit.day_offset,
            "status": visit.status,
            "urgent_phc_referred": visit.urgent_phc_referred,
            "case_id": visit.case_id,
        },
    )
    await db.commit()
    return _serialize_visit(visit)


@router.post("/visits/{visit_id}/complete", response_model=AshaVisitResponse)
async def complete_asha_visit(
    visit_id: str,
    payload: AshaVisitCompleteRequest,
    principal: AshaPrincipal,
    db: AsyncSession = Depends(get_db),
) -> AshaVisitResponse:
    await apply_rls_context(db, principal)
    visit = await db.scalar(
        select(AshaVisit).where(AshaVisit.asha_visit_id == visit_id)
    )
    if visit is None:
        raise HTTPException(status_code=404, detail="ASHA visit not found")

    now_utc = get_now()
    flags = _derive_visit_flags(payload)
    visit.vitals_json = dict(payload.vitals)
    visit.breastfeeding_ok = payload.breastfeeding_ok
    visit.cord_care_ok = payload.cord_care_ok
    visit.danger_signs_json = list(payload.danger_signs)
    visit.pnc_danger_signs_json = list(payload.pnc_danger_signs)
    visit.ifa_adherence = payload.ifa_adherence
    visit.clinical_flags_json = flags
    visit.urgent_phc_referred = payload.urgent_phc_referred
    visit.status = "REFERRED_PHC" if payload.urgent_phc_referred else "COMPLETED"
    visit.asha_user_id = principal.user_id
    visit.completed_at = now_utc

    if payload.urgent_phc_referred:
        await _ensure_urgent_phc_case(
            db,
            visit=visit,
            actor_id=principal.user_id,
            notes=payload.notes,
            now_utc=now_utc,
        )

    await log_audit_event(
        db,
        actor_id=principal.user_id,
        action="ASHA_VISIT_COMPLETED",
        target_id=visit.asha_visit_id,
        payload={
            "status": visit.status,
            "urgent_phc_referred": visit.urgent_phc_referred,
            "case_id": visit.case_id,
            "flags": flags,
        },
    )
    await db.commit()
    return _serialize_visit(visit)


@router.get("/vhsnd", response_model=list[VhsndItemResponse])
async def list_vhsnd_mobilizations(
    principal: ClinicalCarePrincipal,
    session_month: str | None = Query(default=None, max_length=7),
    db: AsyncSession = Depends(get_db),
) -> list[VhsndItemResponse]:
    await apply_rls_context(db, principal)
    stmt = select(VhsndMobilization)
    if session_month:
        stmt = stmt.where(VhsndMobilization.session_month == session_month)
    stmt = stmt.order_by(VhsndMobilization.mobilized.asc(), VhsndMobilization.created_at.desc())
    rows = (await db.scalars(stmt)).all()
    return [
        VhsndItemResponse(
            mobilization_id=r.mobilization_id,
            session_month=r.session_month,
            awc_id=r.awc_id,
            village_lgd_code=r.village_lgd_code,
            pseudonym_id=r.pseudonym_id,
            due_category=r.due_category,
            due_detail=r.due_detail,
            mobilized=r.mobilized,
            mobilized_by=r.mobilized_by,
            mobilized_at=r.mobilized_at.isoformat() if r.mobilized_at else None,
        )
        for r in rows
    ]


@router.post("/vhsnd/{mobilization_id}/toggle", response_model=VhsndItemResponse)
async def toggle_vhsnd_mobilization(
    mobilization_id: str,
    principal: AshaPrincipal,
    db: AsyncSession = Depends(get_db),
) -> VhsndItemResponse:
    await apply_rls_context(db, principal)
    row = await db.scalar(
        select(VhsndMobilization).where(
            VhsndMobilization.mobilization_id == mobilization_id
        )
    )
    if row is None:
        raise HTTPException(status_code=404, detail="VHSND mobilization record not found")

    now_utc = get_now()
    row.mobilized = not row.mobilized
    row.mobilized_by = principal.user_id if row.mobilized else None
    row.mobilized_at = now_utc if row.mobilized else None

    await log_audit_event(
        db,
        actor_id=principal.user_id,
        action="VHSND_MOBILIZATION_TOGGLED",
        target_id=row.mobilization_id,
        payload={"mobilized": row.mobilized, "pseudonym_id": row.pseudonym_id},
    )
    await db.commit()
    return VhsndItemResponse(
        mobilization_id=row.mobilization_id,
        session_month=row.session_month,
        awc_id=row.awc_id,
        village_lgd_code=row.village_lgd_code,
        pseudonym_id=row.pseudonym_id,
        due_category=row.due_category,
        due_detail=row.due_detail,
        mobilized=row.mobilized,
        mobilized_by=row.mobilized_by,
        mobilized_at=row.mobilized_at.isoformat() if row.mobilized_at else None,
    )


@router.get("/flags", response_model=list[FrontlineFlagResponse])
async def list_frontline_flags(
    principal: ClinicalCarePrincipal,
    status: str | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
) -> list[FrontlineFlagResponse]:
    await apply_rls_context(db, principal)
    stmt = select(FrontlineFlag)
    if status:
        stmt = stmt.where(FrontlineFlag.status == status)
    stmt = stmt.order_by(FrontlineFlag.urgent.desc(), FrontlineFlag.created_at.desc())
    rows = (await db.scalars(stmt)).all()
    return [_serialize_flag(r) for r in rows]


@router.post("/flags", response_model=FrontlineFlagResponse)
async def create_frontline_flag(
    payload: FrontlineFlagCreateRequest,
    principal: AshaPrincipal,
    db: AsyncSession = Depends(get_db),
) -> FrontlineFlagResponse:
    await apply_rls_context(db, principal)
    now_utc = get_now()
    awc_id = payload.awc_id or "AWC-GDC-001"
    village = payload.village_lgd_code or principal.village_lgd_code or "538401"
    if payload.pseudonym_id:
        ben = await db.scalar(
            select(Beneficiary).where(Beneficiary.pseudonym_id == payload.pseudonym_id)
        )
        if ben is not None:
            awc_id = payload.awc_id or ben.awc_id
            village = payload.village_lgd_code or ben.village_lgd_code

    urgent = payload.flag_type == "RED_MUAC" or (
        payload.birth_weight_kg is not None and payload.birth_weight_kg < 2.5
    )
    row = FrontlineFlag(
        flag_id=f"FLG-{uuid4().hex[:12].upper()}",
        flag_type=payload.flag_type,
        awc_id=awc_id,
        village_lgd_code=village,
        pseudonym_id=payload.pseudonym_id,
        mother_name=payload.mother_name,
        husband_name=payload.husband_name,
        event_date=payload.event_date or now_utc.date(),
        birth_weight_kg=payload.birth_weight_kg,
        muac_cm=payload.muac_cm,
        notes=payload.notes,
        urgent=urgent,
        status="OPEN",
        flagged_by=principal.user_id,
        created_at=now_utc,
    )
    db.add(row)
    await log_audit_event(
        db,
        actor_id=principal.user_id,
        action="FRONTLINE_FLAG_CREATED",
        target_id=row.flag_id,
        payload={
            "flag_type": row.flag_type,
            "awc_id": row.awc_id,
            "urgent": row.urgent,
        },
    )
    await db.commit()
    return _serialize_flag(row)


@router.post("/flags/{flag_id}/acknowledge", response_model=FrontlineFlagResponse)
async def acknowledge_frontline_flag(
    flag_id: str,
    principal: ClinicalCarePrincipal,
    db: AsyncSession = Depends(get_db),
) -> FrontlineFlagResponse:
    if principal.role not in {Role.AWW, Role.SUPERVISOR, Role.ASHA, Role.CDPO}:
        raise HTTPException(status_code=403, detail="Role cannot acknowledge frontline flags")
    await apply_rls_context(db, principal)
    row = await db.scalar(select(FrontlineFlag).where(FrontlineFlag.flag_id == flag_id))
    if row is None:
        raise HTTPException(status_code=404, detail="Frontline flag not found")

    now_utc = get_now()
    row.status = "ACKNOWLEDGED"
    row.acknowledged_by = principal.user_id
    row.acknowledged_at = now_utc

    await log_audit_event(
        db,
        actor_id=principal.user_id,
        action="FRONTLINE_FLAG_ACKNOWLEDGED",
        target_id=row.flag_id,
        payload={"flag_type": row.flag_type, "awc_id": row.awc_id},
    )
    await db.commit()
    return _serialize_flag(row)


@router.get("/muac-screenings", response_model=list[CommunityMuacResponse])
async def list_muac_screenings(
    principal: ClinicalCarePrincipal,
    db: AsyncSession = Depends(get_db),
) -> list[CommunityMuacResponse]:
    await apply_rls_context(db, principal)
    rows = (
        await db.scalars(
            select(CommunityMuacScreening).order_by(
                CommunityMuacScreening.screened_at.desc()
            )
        )
    ).all()
    return [
        CommunityMuacResponse(
            screening_id=r.screening_id,
            pseudonym_id=r.pseudonym_id,
            awc_id=r.awc_id,
            village_lgd_code=r.village_lgd_code,
            muac_cm=r.muac_cm,
            band=r.band,
            urgent_flag_id=r.urgent_flag_id,
            screened_by=r.screened_by,
            screened_at=r.screened_at.isoformat(),
        )
        for r in rows
    ]


@router.post("/muac-screenings", response_model=CommunityMuacResponse)
async def create_muac_screening(
    payload: CommunityMuacRequest,
    principal: AshaPrincipal,
    db: AsyncSession = Depends(get_db),
) -> CommunityMuacResponse:
    await apply_rls_context(db, principal)
    ben = await db.scalar(
        select(Beneficiary).where(Beneficiary.pseudonym_id == payload.pseudonym_id)
    )
    if ben is None:
        raise HTTPException(status_code=404, detail="Beneficiary not found in jurisdiction")

    now_utc = get_now()
    if payload.muac_cm < 11.5:
        band = "RED"
    elif payload.muac_cm <= 12.5:
        band = "AMBER"
    else:
        band = "GREEN"

    urgent_flag_id: str | None = None
    if band == "RED":
        urgent_flag_id = f"FLG-{uuid4().hex[:12].upper()}"
        db.add(
            FrontlineFlag(
                flag_id=urgent_flag_id,
                flag_type="RED_MUAC",
                awc_id=ben.awc_id,
                village_lgd_code=ben.village_lgd_code,
                pseudonym_id=ben.pseudonym_id,
                event_date=now_utc.date(),
                muac_cm=payload.muac_cm,
                notes=f"Community MUAC screening RED ({payload.muac_cm} cm) by ASHA {principal.user_id}",
                urgent=True,
                status="OPEN",
                flagged_by=principal.user_id,
                created_at=now_utc,
            )
        )
        await db.flush()

    row = CommunityMuacScreening(
        screening_id=f"MUAC-{uuid4().hex[:12].upper()}",
        pseudonym_id=ben.pseudonym_id,
        awc_id=ben.awc_id,
        village_lgd_code=ben.village_lgd_code,
        muac_cm=payload.muac_cm,
        band=band,
        urgent_flag_id=urgent_flag_id,
        screened_by=principal.user_id,
        screened_at=now_utc,
    )
    db.add(row)
    await log_audit_event(
        db,
        actor_id=principal.user_id,
        action="COMMUNITY_MUAC_SCREENED",
        target_id=row.screening_id,
        payload={
            "pseudonym_id": ben.pseudonym_id,
            "muac_cm": payload.muac_cm,
            "band": band,
            "urgent_flag_id": urgent_flag_id,
        },
    )
    await db.commit()
    return CommunityMuacResponse(
        screening_id=row.screening_id,
        pseudonym_id=row.pseudonym_id,
        awc_id=row.awc_id,
        village_lgd_code=row.village_lgd_code,
        muac_cm=row.muac_cm,
        band=row.band,
        urgent_flag_id=row.urgent_flag_id,
        screened_by=row.screened_by,
        screened_at=row.screened_at.isoformat(),
    )
