from __future__ import annotations

from typing import Any, Literal

from fastapi import HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.cases.fsm import TERMINAL_STATUSES
from app.cases.models import CaseRecord, MeasurementReadOnly
from app.cdpo.models import AwcDirectory
from app.clinical.maternal_continuity import get_maternal_risk_carry_forward
from app.clinical.models import ClinicalEvaluation, MaternalProfile
from app.identity.models import Beneficiary
from app.ml_ranker.features import extract_features_from_history
from app.ml_ranker.models import MlRiskScore
from app.ml_ranker.scorer import score_child_ml
from app.shared.auth_stub import Principal, apply_rls_context, set_system_rls_context
from app.shared.clock import get_now
from app.shared.enums import ClinicalFlag, Role

_ALLOWED_DO_NOW_ROLES = {
    Role.AWW,
    Role.ASHA,
    Role.SUPERVISOR,
    Role.PHC_MO,
    Role.CDPO,
}

_EARLY_WARNING_FLAGS = {
    ClinicalFlag.MAM.value,
    ClinicalFlag.FALTERING_WEIGHT_2M.value,
    ClinicalFlag.ACUTE_WHZ_DROP.value,
    ClinicalFlag.STAGNANT_MAM.value,
}

_MATERNAL_FLAGS = {
    ClinicalFlag.PW_ANAEMIA.value,
    ClinicalFlag.PW_SEVERE_ANAEMIA.value,
    ClinicalFlag.PW_MISSED_ANC.value,
    ClinicalFlag.PW_POOR_GWG.value,
}


class DoNowChecklistItem(BaseModel):
    """Single actionable item on a frontline Do-Now checklist (Layer 1 or Layer 2)."""

    model_config = ConfigDict(extra="forbid")

    id: str
    layer: Literal["PROTOCOL", "AI_BARRIER"]
    badge_label: str
    title: str
    instruction: str
    priority: Literal["HIGH", "MEDIUM"]
    completed: bool = False


class DoNowChecklistResponse(BaseModel):
    """Prioritized 2-layer Do-Now checklist (max 3 Govt Protocol + max 2 AI Barrier items)."""

    model_config = ConfigDict(extra="forbid")

    pseudonym_id: str
    case_id: str | None = None
    condition_summary: str
    dropout_risk_pct: float = Field(default=0.0, ge=0.0, le=100.0)
    items: list[DoNowChecklistItem] = Field(default_factory=list, max_length=5)


def _add_unique(
    bucket: list[DoNowChecklistItem],
    seen_ids: set[str],
    item: DoNowChecklistItem,
    limit: int,
) -> None:
    if len(bucket) >= limit or item.id in seen_ids:
        return
    seen_ids.add(item.id)
    bucket.append(item)


def build_do_now_checklist(
    *,
    pseudonym_id: str,
    case_id: str | None = None,
    age_months: float | None = None,
    flags: list[str] | None = None,
    danger_signs: list[str] | None = None,
    case_status: str | None = None,
    shap_reasons: list[str] | None = None,
    dropout_risk_prob: float = 0.0,
) -> DoNowChecklistResponse:
    """Build up to 5 prioritized actionable tasks from 2023 clinical rules and SHAP drivers."""
    norm_flags = {str(f).strip().upper() for f in (flags or []) if str(f).strip()}
    norm_danger = [str(d).strip().lower() for d in (danger_signs or []) if str(d).strip()]
    norm_status = str(case_status).strip().upper() if case_status else ""

    has_diarrhoea_or_vomiting = any(
        "diarrh" in d or "vomit" in d for d in norm_danger
    )
    has_feeding_difficulty = any("feeding" in d for d in norm_danger)
    is_young_infant = age_months is not None and age_months < 6.0

    # Layer 1: Clinical Protocol Tasks (max 3)
    protocol_items: list[DoNowChecklistItem] = []
    seen_proto: set[str] = set()

    if has_diarrhoea_or_vomiting:
        _add_unique(
            protocol_items,
            seen_proto,
            DoNowChecklistItem(
                id="proto-ors-zinc-kit",
                layer="PROTOCOL",
                badge_label="Govt Protocol",
                title="Provide ORS-Zinc kit & check dehydration",
                instruction="Check sunken eyes, skin pinch, and dry mouth; start ORS immediately.",
                priority="HIGH",
            ),
            3,
        )
        _add_unique(
            protocol_items,
            seen_proto,
            DoNowChecklistItem(
                id="proto-ors-post-stool",
                layer="PROTOCOL",
                badge_label="Govt Protocol",
                title="Counsel mother on post-stool ORS dosing",
                instruction="Explain giving ORS sips after every loose stool and continuing feeding.",
                priority="HIGH",
            ),
            3,
        )

    if is_young_infant or has_feeding_difficulty:
        _add_unique(
            protocol_items,
            seen_proto,
            DoNowChecklistItem(
                id="proto-infant-weight-oedema",
                layer="PROTOCOL",
                badge_label="Govt Protocol",
                title="Weight & oedema check only (MUAC blocked <6m)",
                instruction="Record unclothed weight and check bilateral pedal oedema; do not measure MUAC under 6 months.",
                priority="HIGH",
            ),
            3,
        )
        _add_unique(
            protocol_items,
            seen_proto,
            DoNowChecklistItem(
                id="proto-infant-latch-feeds",
                layer="PROTOCOL",
                badge_label="Govt Protocol",
                title="Verify breastfeeding latch & 8+ feeds/day",
                instruction="Observe positioning/attachment and confirm exclusive breastfeeding without water or top-feeds.",
                priority="HIGH",
            ),
            3,
        )

    if ClinicalFlag.SAM_UNCOMPLICATED.value in norm_flags:
        _add_unique(
            protocol_items,
            seen_proto,
            DoNowChecklistItem(
                id="proto-sam-supervisor-reweigh",
                layer="PROTOCOL",
                badge_label="Govt Protocol",
                title="Confirm same-day Supervisor re-weighing",
                instruction="Verify weight/height with Supervisor today before routine PHC referral.",
                priority="HIGH",
            ),
            3,
        )
        if not is_young_infant:
            _add_unique(
                protocol_items,
                seen_proto,
                DoNowChecklistItem(
                    id="proto-sam-appetite-75",
                    layer="PROTOCOL",
                    badge_label="Govt Protocol",
                    title="Run weight-based Appetite Test (75% pass rule)",
                    instruction="Offer RUTF by weight (15g if <5kg -> pass >=11.25g; 30g if 5–9.9kg -> pass >=22.5g; 45g if >=10kg -> pass >=33.75g) and start AWC SNP.",
                    priority="HIGH",
                ),
                3,
            )

    if (
        norm_status == "POST_DISCHARGE_FOLLOWUP"
        or ClinicalFlag.POST_DISCHARGE_RELAPSE.value in norm_flags
    ):
        _add_unique(
            protocol_items,
            seen_proto,
            DoNowChecklistItem(
                id="proto-post-discharge-weight",
                layer="PROTOCOL",
                badge_label="Govt Protocol",
                title="Compare today's weight vs NRC discharge weight",
                instruction="Weigh child now; any drop below discharge weight triggers immediate relapse referral.",
                priority="HIGH",
            ),
            3,
        )
        _add_unique(
            protocol_items,
            seen_proto,
            DoNowChecklistItem(
                id="proto-post-discharge-rutf",
                layer="PROTOCOL",
                badge_label="Govt Protocol",
                title="Verify RUTF continuation & oedema check",
                instruction="Confirm prescribed RUTF sachets are consumed and feet have zero pedal oedema.",
                priority="HIGH",
            ),
            3,
        )

    if norm_flags & _EARLY_WARNING_FLAGS:
        _add_unique(
            protocol_items,
            seen_proto,
            DoNowChecklistItem(
                id="proto-mam-diet-recall",
                layer="PROTOCOL",
                badge_label="Govt Protocol",
                title="7-day dietary recall (meals + oil/protein)",
                instruction="Check daily meal frequency and addition of oil, dal, eggs, or local protein.",
                priority="MEDIUM",
            ),
            3,
        )
        _add_unique(
            protocol_items,
            seen_proto,
            DoNowChecklistItem(
                id="proto-mam-reweigh-7d",
                layer="PROTOCOL",
                badge_label="Govt Protocol",
                title="Lock 7-day centre re-weighing date",
                instruction="Schedule and record next weight check at the Anganwadi centre within 7 days.",
                priority="MEDIUM",
            ),
            3,
        )

    if norm_flags & _MATERNAL_FLAGS:
        maternal_prio: Literal["HIGH", "MEDIUM"] = (
            "HIGH" if ClinicalFlag.PW_SEVERE_ANAEMIA.value in norm_flags else "MEDIUM"
        )
        _add_unique(
            protocol_items,
            seen_proto,
            DoNowChecklistItem(
                id="proto-pw-ifa-stock",
                layer="PROTOCOL",
                badge_label="Govt Protocol",
                title="Verify IFA tablet stock & daily intake",
                instruction="Count remaining IFA tablets and check for side-effects or missed doses.",
                priority=maternal_prio,
            ),
            3,
        )
        _add_unique(
            protocol_items,
            seen_proto,
            DoNowChecklistItem(
                id="proto-pw-anc-hb",
                layer="PROTOCOL",
                badge_label="Govt Protocol",
                title="Book next PHC ANC checkup & Hb test",
                instruction="Confirm transport and next ANC visit date with ANM/PHC.",
                priority=maternal_prio,
            ),
            3,
        )

    if not protocol_items:
        _add_unique(
            protocol_items,
            seen_proto,
            DoNowChecklistItem(
                id="proto-routine-growth",
                layer="PROTOCOL",
                badge_label="Govt Protocol",
                title="Routine growth & dietary diversity check",
                instruction="Verify monthly weight/height entry and age-appropriate home feeding.",
                priority="MEDIUM",
            ),
            3,
        )

    # Layer 2: LightGBM + SHAP Barrier-Removal Tasks (max 2)
    ai_items: list[DoNowChecklistItem] = []
    seen_ai: set[str] = set()
    for raw_reason in shap_reasons or []:
        reason = str(raw_reason).strip().lower()
        if not reason:
            continue
        if "distance" in reason or "phc" in reason:
            _add_unique(
                ai_items,
                seen_ai,
                DoNowChecklistItem(
                    id="ai-transport-escort",
                    layer="AI_BARRIER",
                    badge_label="AI Priority Tip",
                    title="Arrange transport/escort & verify referral slip",
                    instruction="High PHC distance detected — confirm 108/transport plan and printed referral slip with family.",
                    priority="HIGH",
                ),
                2,
            )
        elif "missed" in reason:
            _add_unique(
                ai_items,
                seen_ai,
                DoNowChecklistItem(
                    id="ai-buddy-mother",
                    layer="AI_BARRIER",
                    badge_label="AI Priority Tip",
                    title="Pair household with Buddy Mother",
                    instruction="Prior missed visits detected — assign a nearby Buddy Mother for weekly home check-ins.",
                    priority="HIGH",
                ),
                2,
            )
        elif "monsoon" in reason or "migration" in reason or "migrant" in reason:
            _add_unique(
                ai_items,
                seen_ai,
                DoNowChecklistItem(
                    id="ai-migration-qr",
                    layer="AI_BARRIER",
                    badge_label="AI Priority Tip",
                    title="Lock seasonal migration contact & Child QR",
                    instruction="Monsoon/migration risk — verify next month's destination, phone contact, and Child Nutrition QR card.",
                    priority="HIGH",
                ),
                2,
            )
        elif "phone" in reason:
            _add_unique(
                ai_items,
                seen_ai,
                DoNowChecklistItem(
                    id="ai-printed-offline",
                    layer="AI_BARRIER",
                    badge_label="AI Priority Tip",
                    title="Use printed slip & offline/ASHA co-sign",
                    instruction="No household phone — issue printed slip and use offline canvas or ASHA co-sign verification.",
                    priority="MEDIUM",
                ),
                2,
            )
        elif "maternal" in reason or "anaemia" in reason or "anemia" in reason:
            _add_unique(
                ai_items,
                seen_ai,
                DoNowChecklistItem(
                    id="ai-maternal-watch",
                    layer="AI_BARRIER",
                    badge_label="AI Priority Tip",
                    title="Extra early-growth & breastfeeding watch",
                    instruction="Mother had severe anaemia in pregnancy — monitor early weight gain and exclusive breastfeeding closely.",
                    priority="HIGH",
                ),
                2,
            )

    summary_parts: list[str] = []
    if norm_flags - {"NORMAL"}:
        summary_parts.extend(sorted(norm_flags - {"NORMAL"}))
    if norm_status and norm_status not in summary_parts:
        summary_parts.append(norm_status)
    if has_diarrhoea_or_vomiting:
        summary_parts.append("DIARRHOEA/VOMITING")
    condition_summary = " · ".join(summary_parts) if summary_parts else "ROUTINE_GROWTH_WATCH"

    clamped_prob = max(0.0, min(1.0, float(dropout_risk_prob or 0.0)))
    combined = (protocol_items[:3] + ai_items[:2])[:5]

    return DoNowChecklistResponse(
        pseudonym_id=pseudonym_id,
        case_id=case_id,
        condition_summary=condition_summary,
        dropout_risk_pct=round(clamped_prob * 100.0, 1),
        items=combined,
    )


async def _assert_scope(
    db: AsyncSession,
    principal: Principal,
    beneficiary: Beneficiary,
    case: CaseRecord | None,
) -> None:
    if principal.role not in _ALLOWED_DO_NOW_ROLES:
        raise HTTPException(
            status_code=403,
            detail="Role not permitted to access Do-Now checklist",
        )
    if principal.role == Role.AWW:
        if not principal.awc_id or beneficiary.awc_id != principal.awc_id:
            raise HTTPException(status_code=403, detail="Outside assigned AWC scope")
    elif principal.role == Role.ASHA:
        awc_ok = bool(principal.awc_id and beneficiary.awc_id == principal.awc_id)
        village_ok = bool(
            principal.village_lgd_code
            and beneficiary.village_lgd_code == principal.village_lgd_code
        )
        if not (awc_ok or village_ok):
            raise HTTPException(status_code=403, detail="Outside assigned ASHA village/AWC scope")
    elif principal.role == Role.SUPERVISOR:
        if not principal.sector_id or beneficiary.sector_id != principal.sector_id:
            raise HTTPException(status_code=403, detail="Outside assigned sector scope")
    elif principal.role == Role.CDPO:
        if not principal.block_id or beneficiary.block_id != principal.block_id:
            raise HTTPException(status_code=403, detail="Outside assigned block scope")
    elif principal.role == Role.PHC_MO:
        if not principal.phc_id:
            raise HTTPException(status_code=403, detail="PHC scope is required")
        case_phc_ok = bool(case is not None and case.phc_id == principal.phc_id)
        if not case_phc_ok:
            awc_phc = await db.scalar(
                select(AwcDirectory.phc_id).where(AwcDirectory.awc_id == beneficiary.awc_id)
            )
            if awc_phc != principal.phc_id:
                raise HTTPException(status_code=403, detail="Outside assigned PHC scope")


async def _resolve_checklist_context(
    db: AsyncSession,
    principal: Principal,
    beneficiary: Beneficiary,
    case: CaseRecord | None,
) -> DoNowChecklistResponse:
    await _assert_scope(db, principal, beneficiary, case)
    await set_system_rls_context(db)

    today = get_now().date()
    age_months: float | None = None
    if beneficiary.dob is not None and str(beneficiary.beneficiary_type).upper() != "PREGNANT_WOMAN":
        age_months = round((today - beneficiary.dob).days / 30.4375, 2)

    latest_eval = await db.scalar(
        select(ClinicalEvaluation)
        .where(ClinicalEvaluation.pseudonym_id == beneficiary.pseudonym_id)
        .order_by(ClinicalEvaluation.evaluated_at.desc())
        .limit(1)
    )
    latest_meas = await db.scalar(
        select(MeasurementReadOnly)
        .where(MeasurementReadOnly.pseudonym_id == beneficiary.pseudonym_id)
        .order_by(MeasurementReadOnly.measurement_date.desc(), MeasurementReadOnly.ingested_at.desc())
        .limit(1)
    )
    maternal_profile = await db.scalar(
        select(MaternalProfile).where(
            MaternalProfile.mother_pseudonym_id == beneficiary.pseudonym_id
        )
    )

    flags: list[str] = []
    if case is not None and case.tier1_primary_flag:
        flags.append(case.tier1_primary_flag)
    if latest_eval is not None and isinstance(latest_eval.tier1_flags_json, list):
        flags.extend(str(x) for x in latest_eval.tier1_flags_json)
    if maternal_profile is not None and maternal_profile.hb_g_dl is not None:
        if maternal_profile.hb_g_dl < 7.0:
            flags.append(ClinicalFlag.PW_SEVERE_ANAEMIA.value)
        elif maternal_profile.hb_g_dl < 11.0:
            flags.append(ClinicalFlag.PW_ANAEMIA.value)

    danger_signs: list[str] = []
    if latest_eval is not None and isinstance(latest_eval.danger_signs_json, list):
        danger_signs.extend(str(x) for x in latest_eval.danger_signs_json)
    if case is not None and isinstance(case.triage_complications_json, list):
        danger_signs.extend(str(x) for x in case.triage_complications_json)
    if latest_meas is not None and latest_meas.feeding_difficulty_flag:
        danger_signs.append("feeding_difficulty")

    latest_ml = await db.scalar(
        select(MlRiskScore)
        .where(MlRiskScore.pseudonym_id == beneficiary.pseudonym_id)
        .order_by(MlRiskScore.scored_at.desc())
        .limit(1)
    )
    shap_reasons: list[str] = (
        [str(r) for r in latest_ml.shap_reasons_json]
        if latest_ml is not None and isinstance(latest_ml.shap_reasons_json, list)
        else []
    )
    if latest_ml is not None and float(latest_ml.referral_dropout_prob) > 0.0:
        dropout_prob = float(latest_ml.referral_dropout_prob)
    else:
        prior_rows = (
            await db.scalars(
                select(MeasurementReadOnly)
                .where(
                    MeasurementReadOnly.pseudonym_id == beneficiary.pseudonym_id,
                    MeasurementReadOnly.quality_status == "VALID",
                )
                .order_by(MeasurementReadOnly.measurement_date.asc())
                .limit(6)
            )
        ).all()
        prior_series = [(row.weight_kg, row.whz) for row in prior_rows]
        features = extract_features_from_history(
            pseudonym_id=beneficiary.pseudonym_id,
            sex=beneficiary.sex,
            age_months=age_months if age_months is not None else 18.0,
            measurement_date=latest_meas.measurement_date if latest_meas is not None else today,
            whz=latest_meas.whz if latest_meas is not None else None,
            waz=latest_meas.waz if latest_meas is not None else None,
            haz=latest_meas.haz if latest_meas is not None else None,
            current_weight_kg=float(latest_meas.weight_kg) if latest_meas is not None else 9.0,
            prior_weights_and_whz=prior_series,
            prior_missed_followups=0,
            prior_nrc_discharge_flag=(case is not None and case.status == "POST_DISCHARGE_FOLLOWUP"),
            birth_weight_kg=None,
            maternal_hb_g_dl=maternal_profile.hb_g_dl if maternal_profile is not None else None,
            migration_status=beneficiary.migration_status,
            awc_quality_score=75.0,
            village_lgd_code=beneficiary.village_lgd_code,
        )
        ml_res = score_child_ml(features)
        computed_prob = float(ml_res.referral_dropout_prob or 0.12)
        flag_set = set(flags)
        if ClinicalFlag.SAM_COMPLICATED.value in flag_set or ClinicalFlag.POST_DISCHARGE_RELAPSE.value in flag_set:
            computed_prob = max(computed_prob, 0.72)
        elif ClinicalFlag.SAM_UNCOMPLICATED.value in flag_set:
            computed_prob = max(computed_prob, 0.56)
        elif case is not None and case.status == "POST_DISCHARGE_FOLLOWUP":
            computed_prob = max(computed_prob, 0.50)
        elif flag_set.intersection(_EARLY_WARNING_FLAGS):
            computed_prob = max(computed_prob, 0.42)
        elif flag_set.intersection(_MATERNAL_FLAGS):
            computed_prob = max(computed_prob, 0.46)
        dropout_prob = round(min(0.98, max(0.08, computed_prob)), 4)
        if not shap_reasons and ml_res.shap_reasons:
            shap_reasons = [str(r) for r in ml_res.shap_reasons]

    # Carry forward maternal anaemia risk for infants < 12 months
    if age_months is not None and age_months < 12.0:
        carry = await get_maternal_risk_carry_forward(db, beneficiary.pseudonym_id)
        if carry.get("has_maternal_risk"):
            carry_reason = carry.get("shap_reason") or "High-risk maternal history"
            shap_reasons.append(str(carry_reason))

    # Also reflect seasonal migration if beneficiary flag is set
    if str(beneficiary.migration_status or "").upper() in {"MIGRANT", "SEASONAL_MIGRANT"}:
        shap_reasons.append("Seasonal migration risk")

    return build_do_now_checklist(
        pseudonym_id=beneficiary.pseudonym_id,
        case_id=case.case_id if case is not None else None,
        age_months=age_months,
        flags=flags,
        danger_signs=danger_signs,
        case_status=case.status if case is not None else None,
        shap_reasons=shap_reasons,
        dropout_risk_prob=dropout_prob,
    )


async def get_case_do_now_checklist(
    db: AsyncSession,
    principal: Principal,
    case_id: str,
) -> DoNowChecklistResponse:
    await apply_rls_context(db, principal)
    case = await db.scalar(select(CaseRecord).where(CaseRecord.case_id == case_id))
    if case is None:
        raise HTTPException(status_code=404, detail="Case not found")
    beneficiary = await db.scalar(
        select(Beneficiary).where(Beneficiary.pseudonym_id == case.pseudonym_id)
    )
    if beneficiary is None:
        raise HTTPException(status_code=404, detail="Beneficiary not found")
    return await _resolve_checklist_context(db, principal, beneficiary, case)


async def get_beneficiary_do_now_checklist(
    db: AsyncSession,
    principal: Principal,
    pseudonym_id: str,
) -> DoNowChecklistResponse:
    await apply_rls_context(db, principal)
    beneficiary = await db.scalar(
        select(Beneficiary).where(Beneficiary.pseudonym_id == pseudonym_id)
    )
    if beneficiary is None:
        raise HTTPException(status_code=404, detail="Beneficiary not found")

    open_case = await db.scalar(
        select(CaseRecord)
        .where(
            CaseRecord.pseudonym_id == pseudonym_id,
            ~CaseRecord.status.in_(tuple(TERMINAL_STATUSES)),
        )
        .order_by(CaseRecord.created_at.desc())
        .limit(1)
    )
    if open_case is None:
        open_case = await db.scalar(
            select(CaseRecord)
            .where(CaseRecord.pseudonym_id == pseudonym_id)
            .order_by(CaseRecord.created_at.desc())
            .limit(1)
        )
    return await _resolve_checklist_context(db, principal, beneficiary, open_case)
