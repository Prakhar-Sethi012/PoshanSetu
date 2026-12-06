from __future__ import annotations

from collections import defaultdict
from datetime import date, timedelta
from functools import lru_cache
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.ml_ranker.features import ChildMlFeatures, estimate_distance_to_phc_km, is_monsoon_month
from app.ml_ranker.scorer import score_batch_ml
from app.shared.clock import get_now
from scripts.seed_gadchiroli import HOOK_LBW_REF, HOOK_PW_ANAEMIA_REF, generate_gadchiroli_dataset


class RchSharedEvent(BaseModel):
    model_config = ConfigDict(extra="forbid")

    pseudonym_id: str
    awc_id: str
    event_type: Literal[
        "RCH_ANC_SEVERE_ANAEMIA",
        "RCH_ANC_HIGH_RISK",
        "RCH_DELIVERY_LBW",
        "RCH_DELIVERY_PRETERM",
    ]
    event_date: date
    hb_g_dl: float | None = None
    birth_weight_kg: float | None = None
    gestational_weeks: int | None = None
    prior_missed_followups: int = 0
    is_migrant_flag: int = 0
    distance_to_phc_km: float = 5.0


class AwcVisitRecord(BaseModel):
    model_config = ConfigDict(extra="forbid")

    pseudonym_id: str
    awc_id: str
    visit_date: date
    visit_type: str


class CrossPortalDropoffAlert(BaseModel):
    model_config = ConfigDict(extra="forbid")

    pseudonym_id: str
    awc_id: str
    gap_type: Literal["UNLINKED_HIGH_RISK_PREGNANCY", "UNLINKED_LBW_PRETERM_NEWBORN"]
    rch_event_type: str
    rch_event_date: date
    days_since_rch_event: int
    days_overdue_beyond_14d: int
    convergence_urgency_score: float
    referral_dropout_prob: float
    shap_reasons: list[str] = Field(default_factory=list)
    assigned_frontline_workflow: str
    sla_window: str
    advisory_only: Literal[True] = True


class CrossPortalConvergenceResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    reference_date: date
    total_rch_high_risk_events: int
    silent_dropoff_count: int
    sla_14d_breach_rate_pct: float
    alerts: list[CrossPortalDropoffAlert] = Field(default_factory=list)


class CrossPortalReconcileRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    rch_events: list[RchSharedEvent]
    awc_visits: list[AwcVisitRecord]
    reference_date: date | None = None


def _classify_high_risk_gap(
    ev: RchSharedEvent,
) -> Literal["UNLINKED_HIGH_RISK_PREGNANCY", "UNLINKED_LBW_PRETERM_NEWBORN"] | None:
    if (ev.hb_g_dl is not None and ev.hb_g_dl < 9.0) or ev.event_type in {
        "RCH_ANC_SEVERE_ANAEMIA",
        "RCH_ANC_HIGH_RISK",
    }:
        return "UNLINKED_HIGH_RISK_PREGNANCY"
    if (
        (ev.birth_weight_kg is not None and ev.birth_weight_kg < 2.5)
        or (ev.gestational_weeks is not None and ev.gestational_weeks < 37)
        or ev.event_type in {"RCH_DELIVERY_LBW", "RCH_DELIVERY_PRETERM"}
    ):
        return "UNLINKED_LBW_PRETERM_NEWBORN"
    return None


def _build_ml_features_for_event(
    ev: RchSharedEvent,
    gap_type: Literal["UNLINKED_HIGH_RISK_PREGNANCY", "UNLINKED_LBW_PRETERM_NEWBORN"],
) -> ChildMlFeatures:
    is_newborn = gap_type == "UNLINKED_LBW_PRETERM_NEWBORN"
    severe = (ev.hb_g_dl is not None and ev.hb_g_dl < 7.0) or (
        ev.birth_weight_kg is not None and ev.birth_weight_kg < 2.0
    )
    return ChildMlFeatures(
        pseudonym_id=ev.pseudonym_id,
        whz=-2.3 if severe else -1.6,
        waz=-2.4 if is_newborn else -1.7,
        haz=-1.5,
        age_months=0.5 if is_newborn else 6.0,
        sex_binary=0,
        whz_velocity_30d=-0.4 if severe else -0.1,
        weight_velocity_30d=-0.15 if severe else 0.05,
        consecutive_faltering_months=1 if severe else 0,
        prior_missed_followups=ev.prior_missed_followups,
        prior_nrc_discharge_flag=0,
        birth_lbw_flag=1 if is_newborn else 0,
        maternal_anaemia_flag=1 if not is_newborn else 0,
        is_migrant_flag=ev.is_migrant_flag,
        awc_quality_score=80.0,
        distance_to_phc_km=ev.distance_to_phc_km,
        monsoon_season_flag=is_monsoon_month(ev.event_date),
    )


def detect_cross_portal_dropoffs(
    rch_events: list[RchSharedEvent],
    awc_visits: list[AwcVisitRecord],
    reference_date: date | None = None,
) -> CrossPortalConvergenceResponse:
    """Reconcile RCH/U-WIN high-risk events against AWC visits to catch >14-day silent drop-offs."""
    ref_date = reference_date or get_now().date()
    visits_by_pid: dict[str, list[AwcVisitRecord]] = defaultdict(list)
    for visit in awc_visits:
        visits_by_pid[visit.pseudonym_id].append(visit)

    high_risk_items: list[
        tuple[RchSharedEvent, Literal["UNLINKED_HIGH_RISK_PREGNANCY", "UNLINKED_LBW_PRETERM_NEWBORN"]]
    ] = []
    for ev in rch_events:
        gap_type = _classify_high_risk_gap(ev)
        if gap_type is not None:
            high_risk_items.append((ev, gap_type))

    unlinked_candidates: list[
        tuple[RchSharedEvent, Literal["UNLINKED_HIGH_RISK_PREGNANCY", "UNLINKED_LBW_PRETERM_NEWBORN"], int]
    ] = []
    for ev, gap_type in high_risk_items:
        days_since = (ref_date - ev.event_date).days
        if days_since <= 14:
            continue
        has_awc_visit = any(v.visit_date >= ev.event_date for v in visits_by_pid.get(ev.pseudonym_id, ()))
        if not has_awc_visit:
            unlinked_candidates.append((ev, gap_type, days_since))

    if not unlinked_candidates:
        return CrossPortalConvergenceResponse(
            reference_date=ref_date,
            total_rch_high_risk_events=len(high_risk_items),
            silent_dropoff_count=0,
            sla_14d_breach_rate_pct=0.0,
            alerts=[],
        )

    ml_features = [_build_ml_features_for_event(ev, gap_type) for ev, gap_type, _ in unlinked_candidates]
    ml_results_by_pid = {r.pseudonym_id: r for r in score_batch_ml(ml_features)}

    alerts: list[CrossPortalDropoffAlert] = []
    for ev, gap_type, days_since in unlinked_candidates:
        ml_res = ml_results_by_pid[ev.pseudonym_id]
        dropout_prob = ml_res.referral_dropout_prob if ml_res.referral_dropout_prob is not None else 0.0
        days_overdue = days_since - 14

        is_severe = (
            ev.event_type == "RCH_ANC_SEVERE_ANAEMIA"
            or (ev.hb_g_dl is not None and ev.hb_g_dl < 7.0)
            or (ev.birth_weight_kg is not None and ev.birth_weight_kg < 2.0)
        )
        clinical_acuity = 45.0 if is_severe else 30.0
        overdue_pts = min(30.0, days_overdue * 2.5)
        dropout_pts = dropout_prob * 25.0
        urgency_score = round(min(100.0, max(0.0, clinical_acuity + overdue_pts + dropout_pts)), 1)

        sla_window = "Within 48h" if (days_since >= 21 or is_severe) else "Within 72h"
        workflow = (
            "ASHA + AWW Joint 14-Day Home Visit, Hb Re-Check & MCP Card Sync"
            if gap_type == "UNLINKED_HIGH_RISK_PREGNANCY"
            else "ASHA + AWW Joint HBNC Home Visit, Thermal/Feeding Check & MCP Card Sync"
        )

        alerts.append(
            CrossPortalDropoffAlert(
                pseudonym_id=ev.pseudonym_id,
                awc_id=ev.awc_id,
                gap_type=gap_type,
                rch_event_type=ev.event_type,
                rch_event_date=ev.event_date,
                days_since_rch_event=days_since,
                days_overdue_beyond_14d=days_overdue,
                convergence_urgency_score=urgency_score,
                referral_dropout_prob=round(dropout_prob, 4),
                shap_reasons=list(ml_res.shap_reasons),
                assigned_frontline_workflow=workflow,
                sla_window=sla_window,
                advisory_only=True,
            )
        )

    alerts.sort(
        key=lambda a: (-a.convergence_urgency_score, -a.days_overdue_beyond_14d, a.pseudonym_id)
    )
    total_hr = len(high_risk_items)
    breach_pct = round(100.0 * len(alerts) / max(1, total_hr), 2)

    return CrossPortalConvergenceResponse(
        reference_date=ref_date,
        total_rch_high_risk_events=total_hr,
        silent_dropoff_count=len(alerts),
        sla_14d_breach_rate_pct=breach_pct,
        alerts=alerts,
    )


@lru_cache(maxsize=2)
def _build_gadchiroli_convergence_inputs(
    ref_date: date,
) -> tuple[list[RchSharedEvent], list[AwcVisitRecord]]:
    ds = generate_gadchiroli_dataset(reference_date=ref_date, seed=42)
    hooks = ds.metadata["hook_pseudonym_ids"]
    pw_hook_pid = hooks[HOOK_PW_ANAEMIA_REF]
    lbw_hook_pid = hooks[HOOK_LBW_REF]

    rch_events: list[RchSharedEvent] = []
    awc_visits: list[AwcVisitRecord] = []

    # High-risk maternal events from Gadchiroli maternal_profiles
    for idx, mp in enumerate(ds.maternal_profiles):
        if mp.hb_g_dl >= 9.0 and mp.mother_pseudonym_id != pw_hook_pid:
            continue
        is_hook = mp.mother_pseudonym_id == pw_hook_pid
        days_ago = 19 if is_hook else (16 + (idx % 10))
        ev_date = ref_date - timedelta(days=days_ago)
        rch_events.append(
            RchSharedEvent(
                pseudonym_id=mp.mother_pseudonym_id,
                awc_id=mp.awc_id,
                event_type="RCH_ANC_SEVERE_ANAEMIA" if mp.hb_g_dl < 7.0 else "RCH_ANC_HIGH_RISK",
                event_date=ev_date,
                hb_g_dl=mp.hb_g_dl,
                prior_missed_followups=2 if is_hook else (idx % 3),
                is_migrant_flag=1 if (idx % 4 == 0) else 0,
                distance_to_phc_km=estimate_distance_to_phc_km(mp.village_lgd_code),
            )
        )
        # Keep ~65% linked via AWC visit within 14d; leave hook + ~35% unlinked as silent drop-offs
        if not is_hook and (idx % 3 != 0):
            awc_visits.append(
                AwcVisitRecord(
                    pseudonym_id=mp.mother_pseudonym_id,
                    awc_id=mp.awc_id,
                    visit_date=ev_date + timedelta(days=5),
                    visit_type="HOME_VISIT",
                )
            )

    # High-risk LBW / preterm newborn events from Gadchiroli birth_records
    awc_lgd = {a.awc_id: a.village_lgd_code for a in ds.awcs}
    for idx, br in enumerate(ds.birth_records):
        if br.birth_weight_kg >= 2.5 and br.gestational_age_weeks >= 37 and br.child_pseudonym_id != lbw_hook_pid:
            continue
        is_hook = br.child_pseudonym_id == lbw_hook_pid
        days_ago = 16 if is_hook else (15 + (idx % 9))
        ev_date = ref_date - timedelta(days=days_ago)
        rch_events.append(
            RchSharedEvent(
                pseudonym_id=br.child_pseudonym_id,
                awc_id=br.awc_id,
                event_type="RCH_DELIVERY_LBW" if br.birth_weight_kg < 2.5 else "RCH_DELIVERY_PRETERM",
                event_date=ev_date,
                birth_weight_kg=br.birth_weight_kg,
                gestational_weeks=br.gestational_age_weeks,
                prior_missed_followups=1 if is_hook else (idx % 2),
                is_migrant_flag=1 if (idx % 5 == 0) else 0,
                distance_to_phc_km=estimate_distance_to_phc_km(awc_lgd.get(br.awc_id, "538401")),
            )
        )
        if not is_hook and (idx % 3 != 0):
            awc_visits.append(
                AwcVisitRecord(
                    pseudonym_id=br.child_pseudonym_id,
                    awc_id=br.awc_id,
                    visit_date=ev_date + timedelta(days=4),
                    visit_type="GROWTH_MONITORING",
                )
            )

    return rch_events, awc_visits


def run_gadchiroli_convergence_demo(
    reference_date: date | None = None,
    awc_id: str | None = None,
) -> CrossPortalConvergenceResponse:
    """Run cross-portal RCH-to-AWC convergence over the deterministic Gadchiroli cohort."""
    ref_date = reference_date or get_now().date()
    rch_events, awc_visits = _build_gadchiroli_convergence_inputs(ref_date)
    if awc_id is not None:
        rch_events = [e for e in rch_events if e.awc_id == awc_id]
        awc_visits = [v for v in awc_visits if v.awc_id == awc_id]
    return detect_cross_portal_dropoffs(rch_events, awc_visits, reference_date=ref_date)


