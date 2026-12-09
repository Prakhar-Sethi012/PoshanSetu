from __future__ import annotations

from datetime import date, timedelta
import re
from typing import Any, Literal
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, model_validator
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.asha.models import AshaVisit
from app.cases.fsm import TERMINAL_STATUSES
from app.cases.intake import _load_awc_hierarchy_map, _resolve_role_owner
from app.cases.models import CaseEvent, CaseRecord
from app.cdpo.models import AwcDirectory
from app.clinical.do_now import (
    DoNowChecklistResponse,
    get_beneficiary_do_now_checklist,
    get_case_do_now_checklist,
)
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
    validate_maternal_lmp_and_week,
)
from app.clinical.models import AncIntervention, MaternalAncVisit, MaternalProfile
from app.clinical.protocol_2023 import (
    evaluate_appetite_test,
    get_appetite_test_thresholds,
)
from app.handovers.qr import sign_referral_slip_qr
from app.identity.models import Beneficiary
from app.notifications.dispatcher import LiveNotificationDispatcher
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
from app.shared.enums import CareLevel, CaseStatus, ClinicalFlag, Role, UrgencyTier
from app.shared.notification_dto import NotificationRequestDTO, SafeTemplateVars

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


def _parse_bp_pair(
    bp_mmhg: str | None,
    bp_systolic: int | None,
    bp_diastolic: int | None,
) -> tuple[str | None, int | None, int | None]:
    if bp_systolic is not None or bp_diastolic is not None:
        if bp_systolic is None or bp_diastolic is None:
            raise HTTPException(
                status_code=422,
                detail="Both bp_systolic and bp_diastolic must be provided together",
            )
        if not (60 <= bp_systolic <= 260 and 30 <= bp_diastolic <= 160) or bp_systolic <= bp_diastolic:
            raise HTTPException(
                status_code=422,
                detail="BP values must satisfy 60 <= systolic <= 260, 30 <= diastolic <= 160, and systolic > diastolic",
            )
        return f"{bp_systolic}/{bp_diastolic}", bp_systolic, bp_diastolic
    if not bp_mmhg or not bp_mmhg.strip():
        return None, None, None
    cleaned = bp_mmhg.strip()
    bp_match = re.fullmatch(r"(\d{2,3})\s*/\s*(\d{2,3})", cleaned)
    if not bp_match:
        raise HTTPException(
            status_code=422,
            detail="bp_mmhg must be formatted as systolic/diastolic (e.g. 120/80)",
        )
    sys_val = int(bp_match.group(1))
    dia_val = int(bp_match.group(2))
    if not (60 <= sys_val <= 260 and 30 <= dia_val <= 160) or sys_val <= dia_val:
        raise HTTPException(
            status_code=422,
            detail="bp_mmhg values must satisfy 60 <= systolic <= 260, 30 <= diastolic <= 160, and systolic > diastolic",
        )
    return f"{sys_val}/{dia_val}", sys_val, dia_val


class AppetiteTestRequest(BaseModel):
    weight_kg: float = Field(ge=0.3, le=60.0)
    age_months: float | None = Field(default=None, ge=0.0, le=72.0)
    consumed_g: float = Field(ge=0.0, le=92.0)
    passed: bool | None = None
    appetite_passed: bool | None = None
    pseudonym_id: str | None = Field(default=None, max_length=64)
    case_id: str | None = Field(default=None, max_length=64)


class AppetiteTestResponse(BaseModel):
    offered_feed_g: float
    minimum_required_g: float
    required_min_dose_g: float
    passed: bool
    result: Literal["PASS", "FAIL"]
    age_months_used: float


class MaternalVisitRequest(BaseModel):
    mother_pseudonym_id: str = Field(min_length=3, max_length=64)
    awc_id: str | None = Field(default=None, max_length=64)
    visit_date: date | None = None
    lmp_date: date | None = None
    gestational_week: int | None = Field(default=None, ge=1, le=45)
    pregnancy_week: int | None = Field(default=None, ge=1, le=45)
    hb_g_dl: float | None = Field(default=None, ge=2.0, le=25.0)
    weight_kg: float | None = Field(default=None, ge=30.0, le=150.0)
    bp_mmhg: str | None = Field(default=None, max_length=16)
    ifa_compliant: bool | None = None
    danger_signs: list[str] = Field(default_factory=list, max_length=20)
    photo_object_id: str | None = Field(default=None, max_length=64)

    @model_validator(mode="after")
    def _validate_lmp_and_week(self) -> "MaternalVisitRequest":
        if self.gestational_week is None and self.pregnancy_week is not None:
            self.gestational_week = self.pregnancy_week
        ref_date = self.visit_date or get_now().date()
        validate_maternal_lmp_and_week(
            lmp_date=self.lmp_date,
            gestational_week=self.gestational_week,
            visit_date=ref_date,
        )
        if self.bp_mmhg is not None and self.bp_mmhg.strip():
            match = re.fullmatch(r"(\d{2,3})\s*/\s*(\d{2,3})", self.bp_mmhg.strip())
            if not match:
                raise ValueError("bp_mmhg must follow systolic/diastolic format (e.g. 120/80)")
            sys_v, dia_v = int(match.group(1)), int(match.group(2))
            if not (60 <= sys_v <= 260 and 30 <= dia_v <= 160) or sys_v <= dia_v:
                raise ValueError(
                    "bp_mmhg must satisfy 60 <= systolic <= 260, 30 <= diastolic <= 160, and systolic > diastolic"
                )
            self.bp_mmhg = f"{sys_v}/{dia_v}"
        return self


class MaternalVisitResponse(BaseModel):
    anc_visit_id: str
    mother_pseudonym_id: str
    awc_id: str
    visit_date: date
    hypertension_flag: bool
    auto_alert_created: bool
    intervention_id: str | None = None


_CRITICAL_ANC_CRISIS_FLAGS = {
    "CONVULSIONS",
    "ECLAMPSIA",
    "ACTIVE_BLEEDING",
    "UNCONSCIOUS",
    "SEVERE_HYPERTENSION",
}


class AncInterventionRequest(BaseModel):
    mother_pseudonym_id: str = Field(min_length=3, max_length=64)
    intervention_id: str | None = Field(default=None, max_length=64)
    action: Literal[
        "IV_IRON_SUCROSE",
        "BLOOD_TRANSFUSION",
        "FRU_REFERRAL",
        "CLINICAL_CLEARANCE",
    ]
    clearance_status: (
        Literal[
            "REFERRED",
            "UNDER_STABILISATION",
            "UNDER_STABILIZATION",
            "STABILIZED",
            "FRU_REFERRAL",
            "FRU_REFERRED",
            "CLEARED",
        ]
        | None
    ) = None
    note: str | None = Field(default=None, max_length=1500)
    clinical_notes: str | None = Field(default=None, max_length=1500)
    referral_reason: str | None = Field(default=None, max_length=500)
    gestational_week: int | None = Field(default=None, ge=1, le=45)
    hb_g_dl: float | None = Field(default=None, ge=2.0, le=25.0)
    bp_mmhg: str | None = Field(default=None, max_length=16)
    bp_systolic: int | None = Field(default=None, ge=60, le=260)
    bp_diastolic: int | None = Field(default=None, ge=30, le=160)
    doctor_confirmed: bool | None = None
    unresolved_critical_flags: list[str] | None = None


class AncInterventionResponse(BaseModel):
    intervention_id: str
    mother_pseudonym_id: str
    awc_id: str
    phc_id: str
    action: str
    clearance_status: str
    doctor_user_id: str | None = None
    note: str | None = None
    clinical_notes: str | None = None
    referral_reason: str | None = None
    hb_g_dl: float | None = None
    bp_mmhg: str | None = None
    doctor_confirmed: bool | None = None
    case_id: str | None = None
    escort_alert_dispatched: bool = False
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
    offered_feed_g, _ = get_appetite_test_thresholds(payload.weight_kg)
    min_dose, passed = evaluate_appetite_test(
        weight_kg=payload.weight_kg,
        age_months=age_months,
        consumed_g=payload.consumed_g,
    )
    return AppetiteTestResponse(
        offered_feed_g=offered_feed_g,
        minimum_required_g=min_dose,
        required_min_dose_g=min_dose,
        passed=passed,
        result="PASS" if passed else "FAIL",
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

    if payload.lmp_date is not None:
        profile.lmp_date = payload.lmp_date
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


def _is_critical_or_worsening_anc_vitals(
    *,
    hb: float | None,
    bp_sys: int | None,
    bp_dia: int | None,
    baseline_hb: float | None,
    baseline_sys: int | None,
    baseline_dia: int | None,
) -> bool:
    if hb is not None and hb < 7.0:
        return True
    if (bp_sys is not None and bp_sys >= 160) or (bp_dia is not None and bp_dia >= 110):
        return True
    if baseline_hb is not None and hb is not None and hb < baseline_hb and hb < 7.0:
        return True
    if (
        baseline_sys is not None
        and baseline_dia is not None
        and bp_sys is not None
        and bp_dia is not None
    ):
        if (bp_sys > baseline_sys and bp_sys >= 140) or (bp_dia > baseline_dia and bp_dia >= 90):
            return True
    return False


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

    row: AncIntervention | None = None
    if payload.intervention_id:
        row = await db.scalar(
            select(AncIntervention).where(
                AncIntervention.intervention_id == payload.intervention_id
            )
        )

    baseline_hb = (
        row.hb_g_dl
        if (row is not None and row.hb_g_dl is not None)
        else profile.hb_g_dl
    )
    baseline_bp_raw = (
        row.bp_mmhg if (row is not None and row.bp_mmhg) else profile.last_bp_mmhg
    )
    try:
        _, base_sys, base_dia = _parse_bp_pair(baseline_bp_raw, None, None)
    except HTTPException:
        base_sys, base_dia = None, None

    raw_status = payload.clearance_status
    if raw_status is None:
        raw_status = "FRU_REFERRAL" if payload.action == "FRU_REFERRAL" else "UNDER_STABILISATION"
    status_aliases = {
        "UNDER_STABILIZATION": "UNDER_STABILISATION",
        "FRU_REFERRED": "FRU_REFERRAL",
    }
    target_status = status_aliases.get(raw_status, raw_status)

    effective_notes = (
        payload.clinical_notes if payload.clinical_notes is not None else (payload.note or "")
    ).strip()
    referral_reason = (payload.referral_reason or "").strip() or None
    bp_formatted, bp_sys, bp_dia = _parse_bp_pair(
        payload.bp_mmhg, payload.bp_systolic, payload.bp_diastolic
    )

    is_critical_vitals = _is_critical_or_worsening_anc_vitals(
        hb=payload.hb_g_dl,
        bp_sys=bp_sys,
        bp_dia=bp_dia,
        baseline_hb=baseline_hb,
        baseline_sys=base_sys,
        baseline_dia=base_dia,
    )

    if target_status == "STABILIZED":
        if not effective_notes:
            raise HTTPException(
                status_code=422,
                detail="clinical_notes is required to mark ANC case as STABILIZED",
            )
        if payload.hb_g_dl is None or bp_sys is None or bp_dia is None:
            raise HTTPException(
                status_code=422,
                detail="Updated hb_g_dl and bp_mmhg are required to mark ANC case as STABILIZED",
            )
        if is_critical_vitals:
            raise HTTPException(
                status_code=422,
                detail="Critical or worsening vitals require immediate FRU Referral; patient cannot be marked STABILIZED.",
                headers={"X-Error-Code": "ERR_CRITICAL_VITALS_REQUIRE_FRU"},
            )
    elif target_status == "FRU_REFERRAL":
        if not effective_notes:
            raise HTTPException(
                status_code=422,
                detail="clinical_notes is required for FRU_REFERRAL",
            )
        if not referral_reason:
            raise HTTPException(
                status_code=422,
                detail="referral_reason is required for FRU_REFERRAL",
            )
    elif target_status == "CLEARED":
        if principal.role != Role.PHC_MO:
            raise HTTPException(
                status_code=403,
                detail="Only PHC Medical Officer can confirm CLINICAL_CLEARANCE",
            )
        if not effective_notes:
            raise HTTPException(
                status_code=422,
                detail="clinical_notes is required before clearing a High-Risk ANC mother",
            )
        if is_critical_vitals:
            raise HTTPException(
                status_code=422,
                detail="Critical or worsening vitals require immediate FRU Referral; patient cannot be marked CLEARED.",
                headers={"X-Error-Code": "ERR_CRITICAL_VITALS_REQUIRE_FRU"},
            )
        if payload.doctor_confirmed is not True:
            raise HTTPException(
                status_code=422,
                detail="Explicit doctor confirmation (doctor_confirmed=true) is required for CLEARED",
            )
        if payload.hb_g_dl is None or payload.hb_g_dl < 7.0:
            raise HTTPException(
                status_code=422,
                detail="Updated hb_g_dl >= 7.0 is required before clearing a High-Risk ANC mother",
            )
        if bp_sys is None or bp_dia is None or bp_sys >= 140 or bp_dia >= 90:
            raise HTTPException(
                status_code=422,
                detail="Updated BP < 140/90 is required before clearing a High-Risk ANC mother",
            )
        if payload.unresolved_critical_flags:
            raise HTTPException(
                status_code=422,
                detail="Cannot clear High-Risk ANC case while critical flags remain unresolved",
            )
        if payload.unresolved_critical_flags is None:
            latest_visit = await db.scalar(
                select(MaternalAncVisit)
                .where(MaternalAncVisit.mother_pseudonym_id == profile.mother_pseudonym_id)
                .order_by(MaternalAncVisit.visit_date.desc(), MaternalAncVisit.created_at.desc())
                .limit(1)
            )
            latest_signs = {
                str(s).strip().upper()
                for s in ((latest_visit.danger_signs_json or []) if latest_visit else [])
            }
            if latest_signs & _CRITICAL_ANC_CRISIS_FLAGS:
                raise HTTPException(
                    status_code=422,
                    detail="Cannot clear High-Risk ANC case while critical danger flags remain unresolved",
                )

    now_utc = get_now()
    hierarchy = _load_awc_hierarchy_map()
    sector_id, block_id, phc_id = hierarchy.get(
        profile.awc_id, ("GDC-SEC-01", "GDC-BLK-01", "PHC-GDC-01")
    )

    if payload.hb_g_dl is not None:
        profile.hb_g_dl = payload.hb_g_dl
    if bp_formatted is not None and bp_sys is not None and bp_dia is not None:
        profile.last_bp_mmhg = bp_formatted
        profile.hypertension_flag = bp_sys >= 140 or bp_dia >= 90
    if target_status == "CLEARED":
        profile.hypertension_flag = False
    profile.updated_at = now_utc

    previous_status = row.clearance_status if row is not None else None
    stored_note = effective_notes or f"ANC {payload.action} logged ({target_status})"
    if referral_reason and referral_reason not in stored_note:
        stored_note = f"{stored_note} [Referral reason: {referral_reason}]"

    if row is None:
        row = AncIntervention(
            intervention_id=f"ANCI-{uuid4().hex[:12].upper()}",
            mother_pseudonym_id=profile.mother_pseudonym_id,
            awc_id=profile.awc_id,
            phc_id=principal.phc_id or phc_id,
            gestational_week=payload.gestational_week or profile.gestational_week,
            hb_g_dl=payload.hb_g_dl if payload.hb_g_dl is not None else profile.hb_g_dl,
            bp_mmhg=bp_formatted or profile.last_bp_mmhg,
            hypertension_flag=profile.hypertension_flag,
            action=payload.action,
            clearance_status=target_status,
            doctor_user_id=principal.user_id,
            note=stored_note,
            created_at=now_utc,
            updated_at=now_utc,
        )
        db.add(row)
    else:
        row.action = payload.action
        row.clearance_status = target_status
        row.doctor_user_id = principal.user_id
        row.note = stored_note
        row.hypertension_flag = profile.hypertension_flag
        if payload.hb_g_dl is not None:
            row.hb_g_dl = payload.hb_g_dl
        if bp_formatted is not None:
            row.bp_mmhg = bp_formatted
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
            "from_status": previous_status,
            "to_status": target_status,
            "clearance_status": row.clearance_status,
            "hb_g_dl": row.hb_g_dl,
            "bp_mmhg": row.bp_mmhg,
            "referral_reason": referral_reason,
            "doctor_confirmed": payload.doctor_confirmed,
        },
    )

    escalation_case_id: str | None = None
    escort_dispatched = False
    if target_status == "FRU_REFERRAL":
        await set_system_rls_context(db)
        ben = await db.scalar(
            select(Beneficiary).where(Beneficiary.pseudonym_id == profile.mother_pseudonym_id)
        )
        eff_sector = ben.sector_id if ben else sector_id
        eff_block = ben.block_id if ben else block_id
        eff_phc = principal.phc_id or phc_id
        asha_id = await _resolve_role_owner(
            db,
            Role.ASHA,
            awc_id=profile.awc_id,
            village_lgd_code=profile.village_lgd_code,
            sector_id=eff_sector,
            block_id=eff_block,
            phc_id=eff_phc,
        )
        terminal_vals = [s.value for s in TERMINAL_STATUSES]
        anc_case = await db.scalar(
            select(CaseRecord)
            .where(
                CaseRecord.pseudonym_id == profile.mother_pseudonym_id,
                CaseRecord.status.notin_(terminal_vals),
            )
            .order_by(CaseRecord.created_at.desc())
            .limit(1)
        )
        escort_sla = now_utc + timedelta(hours=2)
        if anc_case is None:
            new_cid = f"CASE-ANC-{uuid4().hex[:10].upper()}"
            _, sig8 = sign_referral_slip_qr(new_cid, profile.mother_pseudonym_id)
            anc_case = CaseRecord(
                case_id=new_cid,
                pseudonym_id=profile.mother_pseudonym_id,
                awc_id=profile.awc_id,
                village_lgd_code=profile.village_lgd_code,
                sector_id=eff_sector,
                block_id=eff_block,
                phc_id=eff_phc,
                status=CaseStatus.REFERRED.value,
                tier1_primary_flag=ClinicalFlag.PW_SEVERE_ANAEMIA.value,
                care_level=CareLevel.PW_EXPRESS_PHC.value,
                is_express_lane=True,
                is_overflow_queue=False,
                owner_user_id=asha_id,
                owner_role=Role.ASHA.value,
                escalation_level=0,
                acknowledged_at=now_utc,
                sla_due_at=escort_sla,
                escort_status="PENDING",
                referral_qr_sig8=sig8,
            )
            db.add(anc_case)
            await db.flush()
            prev_case_status: str | None = None
        else:
            prev_case_status = anc_case.status
            anc_case.status = CaseStatus.REFERRED.value
            anc_case.care_level = CareLevel.PW_EXPRESS_PHC.value
            anc_case.is_express_lane = True
            anc_case.owner_role = Role.ASHA.value
            anc_case.owner_user_id = asha_id
            anc_case.escalation_level = 0
            anc_case.acknowledged_at = anc_case.acknowledged_at or now_utc
            anc_case.sla_due_at = escort_sla
            anc_case.escort_status = "PENDING"

        db.add(
            CaseEvent(
                event_id=f"ce-{uuid4().hex[:12]}",
                case_id=anc_case.case_id,
                from_status=prev_case_status,
                to_status=anc_case.status,
                actor_id=principal.user_id,
                notes=f"ANC_CRITICAL_FRU_ESCALATION: {stored_note}",
                metadata_json={
                    "event_type": "ANC_CRITICAL_FRU_ESCALATION",
                    "intervention_id": row.intervention_id,
                    "referral_reason": referral_reason,
                    "hb_g_dl": row.hb_g_dl,
                    "bp_mmhg": row.bp_mmhg,
                    "asha_user_id": asha_id,
                },
            )
        )
        await log_audit_event(
            db,
            actor_id=principal.user_id,
            action="ANC_CRITICAL_FRU_ESCALATION",
            target_id=anc_case.case_id,
            payload={
                "mother_pseudonym_id": profile.mother_pseudonym_id,
                "intervention_id": row.intervention_id,
                "asha_user_id": asha_id,
                "hb_g_dl": row.hb_g_dl,
                "bp_mmhg": row.bp_mmhg,
                "referral_reason": referral_reason,
                "sla_due_at": escort_sla.isoformat(),
            },
        )
        dispatcher = LiveNotificationDispatcher()
        await dispatcher.dispatch(
            db,
            NotificationRequestDTO(
                recipient_user_id=asha_id,
                beneficiary_pseudonym_id=profile.mother_pseudonym_id,
                channel_preference="SMS",
                template_key="PW_SEVERE_ANAEMIA",
                locale="mr",
                urgency=UrgencyTier.EXPRESS,
                template_vars=SafeTemplateVars(
                    pseudonym_id=profile.mother_pseudonym_id,
                    urgency_tier="EXPRESS",
                    sla_deadline=escort_sla.isoformat(),
                    deep_link=f"/asha/referrals?case={anc_case.case_id}",
                ),
            ),
        )
        escalation_case_id = anc_case.case_id
        escort_dispatched = True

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
        clinical_notes=effective_notes or None,
        referral_reason=referral_reason,
        hb_g_dl=row.hb_g_dl,
        bp_mmhg=row.bp_mmhg,
        doctor_confirmed=payload.doctor_confirmed,
        case_id=escalation_case_id,
        escort_alert_dispatched=escort_dispatched,
        updated_at=row.updated_at.isoformat(),
    )


@router.get("/maternal/{mother_pseudonym_id}/timeline")
async def get_maternal_timeline(
    mother_pseudonym_id: str,
    by_child: bool = False,
    principal: Principal = Depends(
        require_role(
            Role.AWW,
            Role.ASHA,
            Role.SUPERVISOR,
            Role.PHC_MO,
            Role.CDPO,
            Role.BENEFICIARY,
        )
    ),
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


@router.get("/cases/{case_id}/do-now-checklist", response_model=DoNowChecklistResponse)
async def get_case_do_now_checklist_endpoint(
    case_id: str,
    principal: Principal = Depends(
        require_role(Role.AWW, Role.ASHA, Role.SUPERVISOR, Role.PHC_MO, Role.CDPO)
    ),
    db: AsyncSession = Depends(get_db),
) -> DoNowChecklistResponse:
    return await get_case_do_now_checklist(db, principal, case_id)


@router.get(
    "/beneficiaries/{pseudonym_id}/do-now-checklist",
    response_model=DoNowChecklistResponse,
)
async def get_beneficiary_do_now_checklist_endpoint(
    pseudonym_id: str,
    principal: Principal = Depends(
        require_role(Role.AWW, Role.ASHA, Role.SUPERVISOR, Role.PHC_MO, Role.CDPO)
    ),
    db: AsyncSession = Depends(get_db),
) -> DoNowChecklistResponse:
    return await get_beneficiary_do_now_checklist(db, principal, pseudonym_id)
