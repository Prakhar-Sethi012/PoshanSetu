from __future__ import annotations

from datetime import date, timedelta, timezone
from typing import Any

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.asha.models import AshaVisit
from app.cases.fsm import TERMINAL_STATUSES
from app.cases.models import CaseRecord, MeasurementReadOnly
from app.clinical.models import MaternalAncVisit
from app.consent.service import has_active_phc_consent
from app.handovers.models import HandoverEvent
from app.identity.models import (
    Beneficiary,
    BirthRecord,
    MaternalProfile,
    MotherChildLink,
)
from app.shared.auth_stub import Principal, set_system_rls_context
from app.shared.clock import get_now
from app.shared.enums import ClinicalFlag, HBNC_VISIT_DAYS, Role


async def get_maternal_risk_carry_forward(
    db: AsyncSession, child_pseudonym_id: str
) -> dict[str, Any]:
    """Lookup linked mother's pregnancy risk history without altering child's Tier 1 status."""
    link = await db.scalar(
        select(MotherChildLink)
        .where(MotherChildLink.child_pseudonym_id == child_pseudonym_id)
        .order_by(MotherChildLink.created_at.desc())
        .limit(1)
    )
    if link is None:
        return {
            "has_maternal_risk": False,
            "maternal_anaemia_flag": False,
            "maternal_flags": [],
            "watch_badge": None,
            "shap_reason": None,
        }

    mother_id = link.mother_pseudonym_id
    profile = await db.scalar(
        select(MaternalProfile).where(MaternalProfile.mother_pseudonym_id == mother_id)
    )
    case_flags = list(
        (
            await db.scalars(
                select(CaseRecord.tier1_primary_flag).where(
                    CaseRecord.pseudonym_id == mother_id,
                    CaseRecord.tier1_primary_flag.in_(
                        (
                            ClinicalFlag.PW_SEVERE_ANAEMIA.value,
                            ClinicalFlag.PW_ANAEMIA.value,
                            ClinicalFlag.PW_POOR_GWG.value,
                            ClinicalFlag.PW_MISSED_ANC.value,
                        )
                    ),
                )
            )
        ).all()
    )

    flags: list[str] = list(dict.fromkeys(case_flags))
    has_severe_anaemia = ClinicalFlag.PW_SEVERE_ANAEMIA.value in flags or (
        profile is not None and profile.hb_g_dl is not None and profile.hb_g_dl < 7.0
    )
    has_anaemia = (
        has_severe_anaemia
        or ClinicalFlag.PW_ANAEMIA.value in flags
        or (profile is not None and profile.hb_g_dl is not None and profile.hb_g_dl < 11.0)
    )
    if has_severe_anaemia and ClinicalFlag.PW_SEVERE_ANAEMIA.value not in flags:
        flags.append(ClinicalFlag.PW_SEVERE_ANAEMIA.value)
    elif has_anaemia and ClinicalFlag.PW_ANAEMIA.value not in flags:
        flags.append(ClinicalFlag.PW_ANAEMIA.value)

    has_risk = bool(flags) or has_anaemia
    watch_badge = (
        "Mother had Severe Anaemia — Watch Early Feeding & Weight Gain"
        if has_severe_anaemia
        else (
            "Mother had Anaemia — Watch Early Feeding & Weight Gain"
            if has_anaemia
            else ("High-Risk Maternal History — Watch Growth" if has_risk else None)
        )
    )
    return {
        "has_maternal_risk": has_risk,
        "maternal_anaemia_flag": has_anaemia,
        "maternal_flags": flags,
        "watch_badge": watch_badge,
        "shap_reason": "High-risk maternal history (Anaemia)" if has_anaemia else None,
    }


async def build_maternal_timeline(
    db: AsyncSession,
    principal: Principal,
    target_pseudonym_id: str,
    *,
    by_child: bool = False,
) -> dict[str, Any]:
    """Build 4-stage Pregnancy -> Newborn Connected Care Timeline with strict privacy matrix."""
    if principal.role == Role.DPO:
        raise HTTPException(
            status_code=403,
            detail="FORBIDDEN: DPO does not have individual timeline access",
        )

    await set_system_rls_context(db)

    mother_id = target_pseudonym_id
    if by_child:
        link = await db.scalar(
            select(MotherChildLink)
            .where(MotherChildLink.child_pseudonym_id == target_pseudonym_id)
            .order_by(MotherChildLink.created_at.desc())
            .limit(1)
        )
        if link is None:
            raise HTTPException(status_code=404, detail="Linked mother not found for child")
        mother_id = link.mother_pseudonym_id

    profile = await db.scalar(
        select(MaternalProfile).where(MaternalProfile.mother_pseudonym_id == mother_id)
    )
    beneficiary = await db.scalar(
        select(Beneficiary).where(Beneficiary.pseudonym_id == mother_id)
    )
    if profile is None or beneficiary is None:
        raise HTTPException(status_code=404, detail="Maternal profile not found")

    # Jurisdiction & DPDP consent checks
    if principal.role == Role.PHC_MO:
        if not await has_active_phc_consent(db, mother_id):
            raise HTTPException(
                status_code=403,
                detail="CONSENT_REQUIRED: Active DPDP consent is required for PHC_MO timeline access",
            )
    elif principal.role == Role.CDPO:
        if principal.block_id and beneficiary.block_id != principal.block_id:
            raise HTTPException(status_code=404, detail="Maternal profile not found")
    elif principal.role == Role.SUPERVISOR:
        if principal.sector_id and beneficiary.sector_id != principal.sector_id:
            raise HTTPException(status_code=404, detail="Maternal profile not found")
    elif principal.role in (Role.AWW, Role.ASHA):
        if principal.awc_id and beneficiary.awc_id != principal.awc_id:
            raise HTTPException(status_code=404, detail="Maternal profile not found")

    now = get_now()
    today = now.date()

    # Stage 1: Pregnancy Care
    hb = profile.hb_g_dl
    hb_status = (
        "RED"
        if (hb is not None and hb < 7.0)
        else ("AMBER" if (hb is not None and hb < 11.0) else ("GREEN" if hb is not None else "UNKNOWN"))
    )
    poor_weight_gain = (
        profile.anc_weight_kg is not None
        and profile.prior_anc_weight_kg is not None
        and (profile.anc_weight_kg - profile.prior_anc_weight_kg) < 1.0
    )

    thr_rows = (
        await db.scalars(
            select(HandoverEvent)
            .where(
                HandoverEvent.pseudonym_id == mother_id,
                HandoverEvent.item_type == "THR",
                HandoverEvent.status.in_(
                    ("VERIFIED_COMPLETED", "VERIFIED_BY_ASHA_COSIGN", "FALLBACK_COMPLETED")
                ),
            )
            .order_by(HandoverEvent.initiated_at.desc())
        )
    ).all()
    thr_dates = [h.initiated_at.date().isoformat() for h in thr_rows]

    latest_visit = await db.scalar(
        select(MaternalAncVisit)
        .where(MaternalAncVisit.mother_pseudonym_id == mother_id)
        .order_by(MaternalAncVisit.created_at.desc())
        .limit(1)
    )
    last_anc_ts = latest_visit.created_at if latest_visit else profile.updated_at
    if last_anc_ts.tzinfo is None:
        last_anc_ts = last_anc_ts.replace(tzinfo=timezone.utc)
    days_since_last_anc = max(0, (now - last_anc_ts).days)
    is_high_risk_anc = (hb is not None and hb < 11.0) or poor_weight_gain
    threshold_days = 15 if is_high_risk_anc else 30

    terminal_vals = [s.value for s in TERMINAL_STATUSES]
    open_missed_anc = await db.scalar(
        select(CaseRecord.case_id).where(
            CaseRecord.pseudonym_id == mother_id,
            CaseRecord.tier1_primary_flag == ClinicalFlag.PW_MISSED_ANC.value,
            CaseRecord.status.notin_(terminal_vals),
        )
    )

    stage_1 = {
        "gestational_week": profile.gestational_week,
        "lmp_date": profile.lmp_date.isoformat() if profile.lmp_date else None,
        "edd_date": profile.edd_date.isoformat() if profile.edd_date else None,
        "hb_g_dl": hb,
        "hb_status": hb_status,
        "poor_weight_gain": poor_weight_gain,
        "ifa_compliant": profile.ifa_compliant,
        "thr_handover_count": len(thr_rows),
        "thr_handover_dates": thr_dates,
        "missed_anc_alert": {
            "active": open_missed_anc is not None,
            "case_id": open_missed_anc,
            "days_since_last_anc": days_since_last_anc,
            "threshold_days": threshold_days,
        },
    }

    # Stage 2: Pre-Delivery Watch
    days_to_edd = (profile.edd_date - today).days if profile.edd_date else None
    delivery_due_soon = days_to_edd is not None and 0 <= days_to_edd <= 30
    high_risk_delivery_prep = (hb is not None and hb < 11.0) or poor_weight_gain
    stage_2 = {
        "delivery_due_soon": delivery_due_soon,
        "days_to_edd": days_to_edd,
        "high_risk_delivery_prep": high_risk_delivery_prep,
        "prep_actions": {
            "institutional_delivery_plan": True if (delivery_due_soon or high_risk_delivery_prep) else False,
            "ambulance_108_readiness": True if high_risk_delivery_prep else False,
        },
    }

    # Stage 3: Delivery Bridge
    birth = await db.scalar(
        select(BirthRecord)
        .where(BirthRecord.mother_pseudonym_id == mother_id)
        .order_by(BirthRecord.delivery_date.desc())
        .limit(1)
    )
    child_link = await db.scalar(
        select(MotherChildLink)
        .where(MotherChildLink.mother_pseudonym_id == mother_id)
        .order_by(MotherChildLink.created_at.desc())
        .limit(1)
    )
    child_id = (
        birth.child_pseudonym_id
        if birth and birth.child_pseudonym_id
        else (child_link.child_pseudonym_id if child_link else None)
    )
    delivery_dt = birth.delivery_date if birth else profile.delivery_date
    bw = birth.birth_weight_kg if birth else None
    ga = birth.gestational_age_weeks if birth else None
    if bw is not None:
        if bw < 1.5:
            day1_class = "URGENT_VLBW_SNCU"
        elif bw < 1.8:
            day1_class = "FACILITY_SNCU"
        elif bw < 2.5 or (ga is not None and ga < 37):
            day1_class = "DAY1_LBW_WATCHLIST"
        else:
            day1_class = "NORMAL_BIRTH_WEIGHT"
    else:
        day1_class = None

    stage_3 = {
        "delivered": delivery_dt is not None,
        "delivery_date": delivery_dt.isoformat() if delivery_dt else None,
        "birth_weight_kg": bw,
        "gestational_age_weeks": ga,
        "hospital_id": birth.hospital_id if birth else None,
        "child_pseudonym_id": child_id,
        "day1_classification": day1_class,
    }

    # Stage 4: Postpartum Joint Care
    postpartum_day = (today - delivery_dt).days if delivery_dt else None
    in_hbnc_window = postpartum_day is not None and 1 <= postpartum_day <= 42
    hbnc_schedule: list[dict[str, Any]] = []
    if delivery_dt and child_id:
        asha_visits = (
            await db.scalars(
                select(AshaVisit).where(AshaVisit.pseudonym_id == child_id)
            )
        ).all()
        completed_dates = {
            v.completed_at.date()
            for v in asha_visits
            if v.status == "COMPLETED" and v.completed_at is not None
        }
        for day_offset in HBNC_VISIT_DAYS:
            due_dt = delivery_dt + timedelta(days=day_offset)
            if any(abs((cd - due_dt).days) <= 2 for cd in completed_dates):
                v_status = "COMPLETED"
            elif today > due_dt:
                v_status = "OVERDUE"
            elif today == due_dt:
                v_status = "DUE"
            else:
                v_status = "UPCOMING"
            hbnc_schedule.append(
                {
                    "day": day_offset,
                    "due_date": due_dt.isoformat(),
                    "status": v_status,
                }
            )

    latest_child_meas = (
        await db.scalar(
            select(MeasurementReadOnly)
            .where(MeasurementReadOnly.pseudonym_id == child_id)
            .order_by(MeasurementReadOnly.measurement_date.desc())
            .limit(1)
        )
        if child_id
        else None
    )
    baby_age_months = (postpartum_day / 30.4375) if postpartum_day is not None else None
    muac_blocked = baby_age_months is not None and baby_age_months < 6.0

    stage_4 = {
        "postpartum_day": postpartum_day,
        "in_hbnc_window": in_hbnc_window,
        "hbnc_schedule": hbnc_schedule,
        "muac_blocked_under_6m": muac_blocked,
        "baby_feeding_difficulty": (
            latest_child_meas.feeding_difficulty_flag if latest_child_meas else False
        ),
        "baby_oedema_grade": (
            latest_child_meas.oedema_grade if latest_child_meas else "NONE"
        ),
        "baby_latest_weight_kg": (
            latest_child_meas.weight_kg if latest_child_meas else bw
        ),
        "lactating_thr_handover_count": len(thr_rows) if delivery_dt else 0,
        "postpartum_ifa_calcium_status": (
            "ACTIVE" if profile.ifa_compliant else "PENDING"
        ),
        "transitioned_to_0_59m_growth": (
            postpartum_day is not None and postpartum_day > 42
        ),
    }

    # Zero-PII for CDPO
    display_label = (
        mother_id
        if principal.role == Role.CDPO
        else f"Beneficiary {mother_id}"
    )

    return {
        "mother_pseudonym_id": mother_id,
        "display_label": display_label,
        "awc_id": beneficiary.awc_id,
        "block_id": beneficiary.block_id,
        "stage_1_pregnancy_care": stage_1,
        "stage_2_pre_delivery_watch": stage_2,
        "stage_3_delivery_bridge": stage_3,
        "stage_4_postpartum_joint": stage_4,
    }

