from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.analytics.district_summary import DistrictSummaryKPI
from app.analytics.live_queries import query_live_district_summary, query_live_supply_forecast
from app.analytics.supply_forecast import (
    BlockSupplyForecast,
    suppress_supply_forecasts,
)
from app.shared.auth_stub import (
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
    db: AsyncSession = Depends(get_db),
) -> list[BlockSupplyForecast]:
    return await query_live_supply_forecast(db, principal)


@router.get("/supply-forecast/suppressed")
async def supply_forecast_suppressed(
    principal: DistrictExecutivePrincipal,
    db: AsyncSession = Depends(get_db),
) -> list[dict[str, Any]]:
    rows = await query_live_supply_forecast(db, principal)
    return suppress_supply_forecasts(rows)
