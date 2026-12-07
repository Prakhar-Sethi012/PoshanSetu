from __future__ import annotations

from datetime import date
from typing import Any, Literal
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.cases.intake import _load_awc_hierarchy_map
from app.cases.models import CaseRecord
from app.asha.models import AshaVisit
from app.cdpo.models import AwcDirectory
from app.clinical.engine import (
    ClinicalEvaluateApiRequest,
    evaluate_clinical_measurement,
)
from app.clinical.maternal_continuity import build_maternal_timeline
from app.clinical.maternal_newborn import (
    MaternalAncInput,
    NewbornBirthInput,
    evaluate_maternal_anc,
    evaluate_newborn_birth,
)
from app.clinical.models import AncIntervention, MaternalAncVisit, MaternalProfile
from app.clinical.protocol_2023 import evaluate_appetite_test
from app.identity.models import Beneficiary
from app.shared.audit_stub import log_audit_event
from app.shared.auth_stub import (
    ClinicalCarePrincipal,
    PhcOversightPrincipal,
    Principal,
    RequireAnyAuthenticated,
    RequireClinicalCare,
    apply_rls_context,
    require_role,
    set_system_rls_context,
)
from app.shared.clinical_dto import EvaluatedMeasurementDTO
from app.shared.clock import get_now
from app.shared.db import get_db
from app.shared.enums import Role

router = APIRouter(tags=["clinical"])


class MaternalExitRequest(BaseModel):
    outcome: Literal["MISCARRIAGE", "STILLBIRTH", "MATERNAL_DEATH"]
    event_date: date
    outcome_notes: str | None = Field(default=None, max_length=4000)


def _parse_hypertension(bp_mmhg: str | None, danger_signs: list[str]) -> bool:
    if any(
        k in s.lower()
        for s in danger_signs
        for k in ("hypertension", "eclampsia", "convulsion", "blurred", "bp")
    ):
        return True
    if not bp_mmhg or "/" not in bp_mmhg:
        return False
    try:
        sys_str, dia_str = bp_mmhg.split("/", 1)
        return int(sys_str.strip()) >= 140 or int(dia_str.strip()) >= 90
    except ValueError:
        return False


class AppetiteTestRequest(BaseModel):
    weight_kg: float = Field(ge=0.3, le=60.0)
    age_months: float | None = Field(default=None, ge=0.0, le=72.0)
    consumed_g: float = Field(ge=0.0, le=500.0)
    pseudonym_id: str | None = Field(default=None, max_length=64)
    case_id: str | None = Field(default=None, max_length=64)


class AppetiteTestResponse(BaseModel):
    required_min_dose_g: float
    passed: bool
    age_months_used: float


class MaternalVisitRequest(BaseModel):
    mother_pseudonym_id: str = Field(min_length=3, max_length=64)
    awc_id: str | None = Field(default=None, max_length=64)
    visit_date: date | None = None
    gestational_week: int | None = Field(default=None, ge=1, le=45)
    hb_g_dl: float | None = Field(default=None, ge=2.0, le=20.0)
    weight_kg: float | None = Field(default=None, ge=25.0, le=150.0)
    bp_mmhg: str | None = Field(default=None, max_length=16)
    ifa_compliant: bool | None = None
    danger_signs: list[str] = Field(default_factory=list, max_length=20)
    photo_object_id: str | None = Field(default=None, max_length=64)


class MaternalVisitResponse(BaseModel):
    anc_visit_id: str
    mother_pseudonym_id: str
    awc_id: str
    visit_date: date
    hypertension_flag: bool
    auto_alert_created: bool
    intervention_id: str | None = None


class AncInterventionRequest(BaseModel):
    mother_pseudonym_id: str = Field(min_length=3, max_length=64)
    intervention_id: str | None = Field(default=None, max_length=64)
    action: Literal[
        "IV_IRON_SUCROSE",
        "BLOOD_TRANSFUSION",
        "FRU_REFERRAL",
        "CLINICAL_CLEARANCE",
    ]
    clearance_status: Literal[
        "REFERRED",
        "UNDER_STABILIZATION",
        "STABILIZED",
        "FRU_REFERRED",
        "CLEARED",
    ]
    note: str = Field(min_length=3, max_length=1500)
    gestational_week: int | None = Field(default=None, ge=1, le=45)
    hb_g_dl: float | None = Field(default=None, ge=2.0, le=20.0)
    bp_mmhg: str | None = Field(default=None, max_length=16)


class AncInterventionResponse(BaseModel):
    intervention_id: str
    mother_pseudonym_id: str
    awc_id: str
    phc_id: str
    action: str
    clearance_status: str
    doctor_user_id: str | None = None
    note: str | None = None
    updated_at: str


@router.get("/status", dependencies=[RequireAnyAuthenticated])
async def clinical_status() -> dict[str, str]:
    return {"status": "ok", "module": "clinical"}


@router.post(
    "/evaluate",
    response_model=EvaluatedMeasurementDTO,
    dependencies=[RequireClinicalCare],
)
async def evaluate_measurement(payload: ClinicalEvaluateApiRequest) -> EvaluatedMeasurementDTO:
    return evaluate_clinical_measurement(payload)


@router.post(
    "/evaluate-maternal",
    response_model=EvaluatedMeasurementDTO,
    dependencies=[RequireClinicalCare],
)
async def evaluate_maternal(payload: MaternalAncInput) -> EvaluatedMeasurementDTO:
    return evaluate_maternal_anc(payload)


@router.post(
    "/evaluate-birth",
    response_model=EvaluatedMeasurementDTO,
    dependencies=[RequireClinicalCare],
)
async def evaluate_birth(payload: NewbornBirthInput) -> EvaluatedMeasurementDTO:
    return evaluate_newborn_birth(payload)


@router.post(
    "/appetite-test",
    response_model=AppetiteTestResponse,
    dependencies=[RequireClinicalCare],
)
async def check_appetite_test(
    payload: AppetiteTestRequest,
    db: AsyncSession = Depends(get_db),
) -> AppetiteTestResponse:
    age_months = payload.age_months
    if payload.case_id or payload.pseudonym_id:
        await set_system_rls_context(db)
        pid = payload.pseudonym_id
        if not pid and payload.case_id:
            pid = await db.scalar(
                select(CaseRecord.pseudonym_id).where(CaseRecord.case_id == payload.case_id)
            )
        if pid:
            dob = await db.scalar(
                select(Beneficiary.dob).where(Beneficiary.pseudonym_id == pid)
            )
            if dob is not None:
                age_months = round((get_now().date() - dob).days / 30.4375, 2)

    if age_months is None:
        raise HTTPException(
            status_code=422,
            detail="age_months (or valid pseudonym_id/case_id) is required",
        )
    if age_months < 6.0:
        raise HTTPException(
            status_code=422,
            detail="RUTF appetite test is contraindicated for infants under 6 months",
        )
    min_dose, passed = evaluate_appetite_test(
        weight_kg=payload.weight_kg,
        age_months=age_months,
        consumed_g=payload.consumed_g,
    )
    return AppetiteTestResponse(
        required_min_dose_g=min_dose,
        passed=passed,
        age_months_used=age_months,
    )


@router.post("/maternal-visits", response_model=MaternalVisitResponse)
async def record_maternal_visit(
    payload: MaternalVisitRequest,
    principal: ClinicalCarePrincipal,
    db: AsyncSession = Depends(get_db),
) -> MaternalVisitResponse:
    await apply_rls_context(db, principal)
    profile = await db.scalar(
        select(MaternalProfile).where(
            MaternalProfile.mother_pseudonym_id == payload.mother_pseudonym_id
        )
    )
    if profile is None:
        raise HTTPException(status_code=404, detail="Maternal profile not found")

    status_upper = (payload.clearance_status or "").strip().upper()
    if status_upper in {"CLEARED", "STABILIZED", "STABILISED", "FRU_REFERRED", "FRU_REFERRAL"}:
        if not (payload.note or "").strip():
            raise HTTPException(
                status_code=422,
                detail="clinical_notes is required for CLEARED or FRU_REFERRAL",
            )
    if status_upper in {"CLEARED", "STABILIZED", "STABILISED"}:
        if payload.hb_g_dl is None or payload.hb_g_dl < 7.0:
            raise HTTPException(
                status_code=422,
                detail="Cannot mark CLEARED: updated hb_g_dl must be >= 7.0 g/dL",
            )
        bp_match = re.match(r"^\s*(\d{2,3})\s*/\s*(\d{2,3})\s*$", payload.bp_mmhg or "")
        if not bp_match or int(bp_match.group(1)) >= 140 or int(bp_match.group(2)) >= 90:
            raise HTTPException(
                status_code=422,
                detail="Cannot mark CLEARED: updated BP must be < 140/90 mmHg",
            )

    now_utc = get_now()
    visit_dt = payload.visit_date or now_utc.date()
    awc_id = payload.awc_id or profile.awc_id
    hypertension = _parse_hypertension(payload.bp_mmhg, payload.danger_signs)

    visit = MaternalAncVisit(
        anc_visit_id=f"ANCV-{uuid4().hex[:12].upper()}",
        mother_pseudonym_id=profile.mother_pseudonym_id,
        awc_id=awc_id,
        visit_date=visit_dt,
        gestational_week=payload.gestational_week,
        hb_g_dl=payload.hb_g_dl,
        weight_kg=payload.weight_kg,
        bp_mmhg=payload.bp_mmhg,
        ifa_compliant=payload.ifa_compliant,
        danger_signs_json=list(payload.danger_signs),
        photo_object_id=payload.photo_object_id,
        recorded_by=principal.user_id,
        recorded_role=principal.role.value,
        created_at=now_utc,
    )
    db.add(visit)

    if payload.gestational_week is not None:
        profile.gestational_week = payload.gestational_week
    if payload.hb_g_dl is not None:
        profile.hb_g_dl = payload.hb_g_dl
    if payload.weight_kg is not None:
        profile.prior_anc_weight_kg = profile.anc_weight_kg
        profile.anc_weight_kg = payload.weight_kg
    if payload.ifa_compliant is not None:
        profile.ifa_compliant = payload.ifa_compliant
    if payload.bp_mmhg is not None:
        profile.last_bp_mmhg = payload.bp_mmhg
    if hypertension:
        profile.hypertension_flag = True
    if payload.photo_object_id is not None:
        profile.photo_object_id = payload.photo_object_id
    profile.updated_at = now_utc

    auto_alert_created = False
    intervention_id: str | None = None
    severe_hb = payload.hb_g_dl is not None and payload.hb_g_dl < 7.0
    if severe_hb or hypertension or payload.danger_signs:
        hierarchy = _load_awc_hierarchy_map()
        _, _, phc_id = hierarchy.get(awc_id, ("GDC-SEC-01", "GDC-BLK-01", "PHC-GDC-01"))
        intervention_id = f"ANCI-{uuid4().hex[:12].upper()}"
        action = "FRU_REFERRAL" if (hypertension or payload.danger_signs) else "IV_IRON_SUCROSE"
        db.add(
            AncIntervention(
                intervention_id=intervention_id,
                mother_pseudonym_id=profile.mother_pseudonym_id,
                awc_id=awc_id,
                phc_id=phc_id,
                gestational_week=profile.gestational_week,
                hb_g_dl=profile.hb_g_dl,
                bp_mmhg=profile.last_bp_mmhg,
                hypertension_flag=profile.hypertension_flag,
                action=action,
                clearance_status="REFERRED",
                note=(
                    f"Auto-flagged ANC visit: Hb={profile.hb_g_dl}, BP={profile.last_bp_mmhg}, "
                    f"danger_signs={payload.danger_signs}"
                ),
                created_at=now_utc,
                updated_at=now_utc,
            )
        )
        auto_alert_created = True

    await log_audit_event(
        db,
        actor_id=principal.user_id,
        action="MATERNAL_ANC_VISIT_RECORDED",
        target_id=visit.anc_visit_id,
        payload={
            "mother_pseudonym_id": profile.mother_pseudonym_id,
            "hb_g_dl": payload.hb_g_dl,
            "hypertension_flag": hypertension,
            "auto_alert_created": auto_alert_created,
        },
    )
    await db.commit()
    return MaternalVisitResponse(
        anc_visit_id=visit.anc_visit_id,
        mother_pseudonym_id=visit.mother_pseudonym_id,
        awc_id=awc_id,
        visit_date=visit_dt,
        hypertension_flag=hypertension,
        auto_alert_created=auto_alert_created,
        intervention_id=intervention_id,
    )


@router.post("/anc-interventions", response_model=AncInterventionResponse)
async def log_anc_intervention(
    payload: AncInterventionRequest,
    principal: PhcOversightPrincipal,
    db: AsyncSession = Depends(get_db),
) -> AncInterventionResponse:
    await apply_rls_context(db, principal)
    profile = await db.scalar(
        select(MaternalProfile).where(
            MaternalProfile.mother_pseudonym_id == payload.mother_pseudonym_id
        )
    )
    if profile is None:
        raise HTTPException(status_code=404, detail="Maternal profile not found")

    status_upper = (payload.clearance_status or "").strip().upper()
    if status_upper in {"CLEARED", "STABILIZED", "STABILISED", "FRU_REFERRED", "FRU_REFERRAL"}:
        if not (payload.note or "").strip():
            raise HTTPException(
                status_code=422,
                detail="clinical_notes is required for CLEARED or FRU_REFERRAL",
            )
    if status_upper in {"CLEARED", "STABILIZED", "STABILISED"}:
        if payload.hb_g_dl is None or payload.hb_g_dl < 7.0:
            raise HTTPException(
                status_code=422,
                detail="Cannot mark CLEARED: updated hb_g_dl must be >= 7.0 g/dL",
            )
        bp_match = re.match(r"^\s*(\d{2,3})\s*/\s*(\d{2,3})\s*$", payload.bp_mmhg or "")
        if not bp_match or int(bp_match.group(1)) >= 140 or int(bp_match.group(2)) >= 90:
            raise HTTPException(
                status_code=422,
                detail="Cannot mark CLEARED: updated BP must be < 140/90 mmHg",
            )

    now_utc = get_now()
    hierarchy = _load_awc_hierarchy_map()
    _, _, phc_id = hierarchy.get(profile.awc_id, ("GDC-SEC-01", "GDC-BLK-01", "PHC-GDC-01"))

    row: AncIntervention | None = None
    if payload.intervention_id:
        row = await db.scalar(
            select(AncIntervention).where(
                AncIntervention.intervention_id == payload.intervention_id
            )
        )
    if row is None:
        row = AncIntervention(
            intervention_id=f"ANCI-{uuid4().hex[:12].upper()}",
            mother_pseudonym_id=profile.mother_pseudonym_id,
            awc_id=profile.awc_id,
            phc_id=principal.phc_id or phc_id,
            gestational_week=payload.gestational_week or profile.gestational_week,
            hb_g_dl=payload.hb_g_dl if payload.hb_g_dl is not None else profile.hb_g_dl,
            bp_mmhg=payload.bp_mmhg or profile.last_bp_mmhg,
            hypertension_flag=profile.hypertension_flag,
            action=payload.action,
            clearance_status=payload.clearance_status,
            doctor_user_id=principal.user_id,
            note=payload.note.strip(),
            created_at=now_utc,
            updated_at=now_utc,
        )
        db.add(row)
    else:
        row.action = payload.action
        row.clearance_status = payload.clearance_status
        row.doctor_user_id = principal.user_id
        row.note = payload.note.strip()
        if payload.hb_g_dl is not None:
            row.hb_g_dl = payload.hb_g_dl
        if payload.bp_mmhg is not None:
            row.bp_mmhg = payload.bp_mmhg
        if payload.gestational_week is not None:
            row.gestational_week = payload.gestational_week
        row.updated_at = now_utc

    await log_audit_event(
        db,
        actor_id=principal.user_id,
        action="ANC_INTERVENTION_LOGGED",
        target_id=row.intervention_id,
        payload={
            "mother_pseudonym_id": profile.mother_pseudonym_id,
            "action": row.action,
            "clearance_status": row.clearance_status,
        },
    )
    await db.commit()
    return AncInterventionResponse(
        intervention_id=row.intervention_id,
        mother_pseudonym_id=row.mother_pseudonym_id,
        awc_id=row.awc_id,
        phc_id=row.phc_id,
        action=row.action,
        clearance_status=row.clearance_status,
        doctor_user_id=row.doctor_user_id,
        note=row.note,
        updated_at=row.updated_at.isoformat(),
    )


@router.get("/maternal/{mother_pseudonym_id}/timeline")
async def get_maternal_timeline(
    mother_pseudonym_id: str,
    by_child: bool = False,
    principal: Principal = RequireAnyAuthenticated,
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    return await build_maternal_timeline(
        db,
        principal,
        mother_pseudonym_id,
        by_child=by_child,
    )


@router.post("/maternal/{mother_pseudonym_id}/exit")
async def maternal_lifecycle_exit(
    mother_pseudonym_id: str,
    payload: MaternalExitRequest,
    principal: Principal = Depends(
        require_role(Role.PHC_MO, Role.AWW, Role.SUPERVISOR)
    ),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    await apply_rls_context(db, principal)
    profile = await db.scalar(
        select(MaternalProfile)
        .where(MaternalProfile.mother_pseudonym_id == mother_pseudonym_id)
        .with_for_update()
    )
    beneficiary = await db.scalar(
        select(Beneficiary)
        .where(Beneficiary.pseudonym_id == mother_pseudonym_id)
        .with_for_update()
    )
    if profile is None or beneficiary is None:
        raise HTTPException(status_code=404, detail="Maternal profile not found")
    if payload.event_date > get_now().date():
        raise HTTPException(status_code=422, detail="event_date cannot be in the future")

    in_scope = False
    if principal.role == Role.AWW:
        in_scope = bool(principal.awc_id and beneficiary.awc_id == principal.awc_id)
    elif principal.role == Role.SUPERVISOR:
        in_scope = bool(principal.sector_id and beneficiary.sector_id == principal.sector_id)
    elif principal.role == Role.PHC_MO and principal.phc_id:
        assigned_phc = await db.scalar(
            select(AwcDirectory.phc_id).where(
                AwcDirectory.awc_id == beneficiary.awc_id
            )
        )
        in_scope = assigned_phc == principal.phc_id
    if not in_scope:
        raise HTTPException(status_code=404, detail="Maternal profile not found")

    now = get_now()
    profile.status = payload.outcome
    profile.outcome_notes = payload.outcome_notes.strip() if payload.outcome_notes else None
    if payload.outcome == "MISCARRIAGE":
        profile.miscarriage_date = payload.event_date
    elif payload.outcome == "STILLBIRTH":
        profile.delivery_date = payload.event_date
    profile.updated_at = now

    cancelled_followups = 0
    if payload.outcome == "MATERNAL_DEATH":
        beneficiary.status = "DECEASED"
        beneficiary.updated_at = now
        cancelled_followups = (
            await db.execute(
                update(AshaVisit)
                .where(
                    AshaVisit.pseudonym_id == mother_pseudonym_id,
                    AshaVisit.status.in_(("DUE", "PENDING", "SCHEDULED")),
                )
                .values(status="CANCELLED", completed_at=now)
            )
        ).rowcount or 0

    await log_audit_event(
        db,
        principal.user_id,
        "MATERNAL_LIFECYCLE_EXIT",
        mother_pseudonym_id,
        {
            "outcome": payload.outcome,
            "event_date": payload.event_date,
            "cancelled_followups": cancelled_followups,
        },
    )
    await db.commit()
    return {
        "mother_pseudonym_id": profile.mother_pseudonym_id,
        "status": profile.status,
        "event_date": payload.event_date,
        "delivery_date": profile.delivery_date,
        "miscarriage_date": profile.miscarriage_date,
        "beneficiary_status": beneficiary.status,
        "cancelled_followups": cancelled_followups,
    }
