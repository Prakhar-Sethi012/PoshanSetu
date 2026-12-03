from __future__ import annotations

from datetime import date, timedelta
from pathlib import Path

from fastapi.routing import APIRoute

from app.analytics.convergence import (
    AwcVisitRecord,
    CrossPortalReconcileRequest,
    RchSharedEvent,
    detect_cross_portal_dropoffs,
)
from app.analytics.router import (
    cross_portal_dropoffs,
    reconcile_cross_portal_dropoffs,
    router as analytics_router,
)


def _run_sync_no_await(coro):
    try:
        coro.send(None)
    except StopIteration as exc:
        return exc.value
    raise AssertionError("Expected coroutine to complete without awaiting I/O")


def test_detect_cross_portal_dropoffs_and_exclude_visited_dyads() -> None:
    ref_date = date(2026, 12, 3)

    rch_events = [
        # 1. Severe anaemia mother, 19 days elapsed, 0 AWC visits -> CAUGHT (highest urgency)
        RchSharedEvent(
            pseudonym_id="PS-GDC-88F79D",
            awc_id="AWC-GDC-010",
            event_type="RCH_ANC_SEVERE_ANAEMIA",
            event_date=ref_date - timedelta(days=19),
            hb_g_dl=6.8,
            prior_missed_followups=2,
            is_migrant_flag=1,
            distance_to_phc_km=18.5,
        ),
        # 2. LBW newborn, 16 days elapsed, 0 AWC visits -> CAUGHT
        RchSharedEvent(
            pseudonym_id="PS-GDC-06776E",
            awc_id="AWC-GDC-009",
            event_type="RCH_DELIVERY_LBW",
            event_date=ref_date - timedelta(days=16),
            birth_weight_kg=2.1,
            gestational_weeks=37,
            prior_missed_followups=0,
            is_migrant_flag=0,
            distance_to_phc_km=6.0,
        ),
        # 3. High-risk dyad WITH an AWC visit within 14 days -> EXCLUDED (zero false positives)
        RchSharedEvent(
            pseudonym_id="PS-GDC-LINKED01",
            awc_id="AWC-GDC-001",
            event_type="RCH_ANC_HIGH_RISK",
            event_date=ref_date - timedelta(days=18),
            hb_g_dl=8.2,
        ),
        # 4. Recent RCH event (10 days elapsed <= 14d SLA) -> EXCLUDED
        RchSharedEvent(
            pseudonym_id="PS-GDC-RECENT01",
            awc_id="AWC-GDC-001",
            event_type="RCH_DELIVERY_LBW",
            event_date=ref_date - timedelta(days=10),
            birth_weight_kg=2.2,
        ),
    ]

    awc_visits = [
        AwcVisitRecord(
            pseudonym_id="PS-GDC-LINKED01",
            awc_id="AWC-GDC-001",
            visit_date=ref_date - timedelta(days=12),
            visit_type="HOME_VISIT",
        )
    ]

    res = detect_cross_portal_dropoffs(rch_events, awc_visits, reference_date=ref_date)
    assert res.total_rch_high_risk_events == 4
    assert res.silent_dropoff_count == 2
    assert res.sla_14d_breach_rate_pct == 50.0
    assert [a.pseudonym_id for a in res.alerts] == ["PS-GDC-88F79D", "PS-GDC-06776E"]

    top = res.alerts[0]
    assert top.gap_type == "UNLINKED_HIGH_RISK_PREGNANCY"
    assert top.days_since_rch_event == 19
    assert top.days_overdue_beyond_14d == 5
    assert top.sla_window == "Within 48h"
    assert top.advisory_only is True
    assert 0.0 <= top.referral_dropout_prob <= 1.0
    assert len(top.shap_reasons) > 0

    second = res.alerts[1]
    assert second.gap_type == "UNLINKED_LBW_PRETERM_NEWBORN"
    assert second.days_since_rch_event == 16
    assert second.days_overdue_beyond_14d == 2
    assert second.sla_window == "Within 72h"
    assert second.advisory_only is True


def test_cross_portal_router_endpoints_and_hygiene() -> None:
    route_paths = {getattr(r, "path", None) for r in analytics_router.routes if isinstance(r, APIRoute)}
    assert "/cross-portal-dropoffs" in route_paths
    assert "/cross-portal-dropoffs/reconcile" in route_paths

    demo_res = _run_sync_no_await(cross_portal_dropoffs(awc_id=None))
    assert demo_res.total_rch_high_risk_events > 0
    assert demo_res.silent_dropoff_count > 0
    assert all(a.advisory_only is True for a in demo_res.alerts)

    reconcile_req = CrossPortalReconcileRequest(
        rch_events=[
            RchSharedEvent(
                pseudonym_id="PS-GDC-REC01",
                awc_id="AWC-GDC-010",
                event_type="RCH_ANC_SEVERE_ANAEMIA",
                event_date=date(2026, 11, 10),
                hb_g_dl=6.5,
            )
        ],
        awc_visits=[],
        reference_date=date(2026, 12, 3),
    )
    rec_res = _run_sync_no_await(reconcile_cross_portal_dropoffs(reconcile_req))
    assert rec_res.silent_dropoff_count == 1
    assert rec_res.alerts[0].advisory_only is True

    convergence_src = (
        Path(__file__).resolve().parents[2] / "app" / "analytics" / "convergence.py"
    ).read_text(encoding="utf-8")
    lower_src = convergence_src.lower()
    assert "sqlalchemy" not in lower_src
    assert "pii_vault" not in lower_src
    assert "datetime.now(" not in lower_src
    assert "date.today(" not in lower_src
