from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.analytics.convergence import (
    CrossPortalConvergenceResponse,
    CrossPortalReconcileRequest,
    detect_cross_portal_dropoffs,
    run_gadchiroli_convergence_demo,
)
from app.analytics.live_convergence import query_live_cross_portal_dropoffs
from app.analytics.district_summary import DistrictSummaryKPI
from app.analytics.live_queries import (
    query_accountability_kpis,
    query_centre_scorecards,
    query_live_district_summary,
    query_live_supply_forecast,
    query_nfhs_benchmarks,
    query_random_audit_sample,
)
from app.analytics.supply_forecast import (
    BlockSupplyForecast,
    suppress_supply_forecasts,
)
from app.shared.auth_stub import (
    AnyAuthenticatedPrincipal,
    DistrictExecutivePrincipal,
    DistrictQualityAlertsPrincipal,
    RequireAnyAuthenticated,
)
from app.shared.db import get_db

router = APIRouter(tags=["analytics"])


@router.get("/status", dependencies=[RequireAnyAuthenticated])
async def analytics_status() -> dict[str, str]:
    return {"status": "ok", "module": "analytics"}


@router.get("/district-summary", response_model=DistrictSummaryKPI)
async def district_summary(
    principal: DistrictExecutivePrincipal,
    db: AsyncSession = Depends(get_db),
) -> DistrictSummaryKPI:
    return await query_live_district_summary(db, principal)


@router.get("/supply-forecast", response_model=list[BlockSupplyForecast])
async def supply_forecast(
    principal: DistrictQualityAlertsPrincipal,
    awc_id: str | None = Query(default=None, max_length=64),
    db: AsyncSession = Depends(get_db),
) -> list[BlockSupplyForecast]:
    return await query_live_supply_forecast(db, principal, awc_id=awc_id)


@router.get("/supply-forecast/suppressed")
async def supply_forecast_suppressed(
    principal: DistrictExecutivePrincipal,
    awc_id: str | None = Query(default=None, max_length=64),
    db: AsyncSession = Depends(get_db),
) -> list[dict[str, Any]]:
    rows = await query_live_supply_forecast(db, principal, awc_id=awc_id)
    return suppress_supply_forecasts(rows)


@router.get("/nfhs-benchmarks")
async def nfhs_benchmarks(
    principal: DistrictExecutivePrincipal,
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    return await query_nfhs_benchmarks(db, principal)


@router.get("/random-audit-sample")
async def random_audit_sample(
    principal: DistrictQualityAlertsPrincipal,
    sample_size: int = Query(default=10, ge=1, le=50),
    block_id: str | None = Query(default=None, max_length=64),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    return await query_random_audit_sample(
        db,
        principal,
        sample_size=sample_size,
        block_id=block_id,
    )


@router.get(
    "/cross-portal-dropoffs",
    response_model=CrossPortalConvergenceResponse,
)
async def cross_portal_dropoffs(
    principal: AnyAuthenticatedPrincipal = None,  # type: ignore[assignment]
    awc_id: str | None = Query(default=None, max_length=64),
    db: AsyncSession = Depends(get_db),
) -> CrossPortalConvergenceResponse:
    if db is None or not hasattr(db, "execute") or principal is None:
        return run_gadchiroli_convergence_demo(awc_id=awc_id)
    return await query_live_cross_portal_dropoffs(db, principal, awc_id=awc_id)


@router.post(
    "/cross-portal-dropoffs/reconcile",
    response_model=CrossPortalConvergenceResponse,
    dependencies=[RequireAnyAuthenticated],
)
async def reconcile_cross_portal_dropoffs(
    payload: CrossPortalReconcileRequest,
) -> CrossPortalConvergenceResponse:
    return detect_cross_portal_dropoffs(
        rch_events=payload.rch_events,
        awc_visits=payload.awc_visits,
        reference_date=payload.reference_date,
    )


@router.get("/centre-scorecards")
async def centre_scorecards(
    principal: DistrictQualityAlertsPrincipal,
    month: str | None = Query(default=None, pattern=r"^\d{4}-\d{2}$"),
    awc_id: str | None = Query(default=None, max_length=64),
    db: AsyncSession = Depends(get_db),
) -> list[dict[str, Any]]:
    return await query_centre_scorecards(
        db,
        principal,
        month=month,
        awc_id=awc_id,
    )


@router.get("/accountability-kpis")
async def accountability_kpis(
    principal: DistrictQualityAlertsPrincipal,
    days: int = Query(default=30, ge=0, le=3650),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    return await query_accountability_kpis(db, principal, days=days)
