from __future__ import annotations

from datetime import date
from functools import lru_cache
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.analytics.district_summary import DistrictSummaryKPI, compute_district_summary
from app.analytics.live_queries import query_live_district_summary, query_live_supply_forecast
from app.analytics.supply_forecast import (
    BlockSupplyForecast,
    compute_supply_forecast,
    suppress_supply_forecasts,
)
from app.core.config import get_settings
from app.shared.auth_stub import Principal, require_role
from app.shared.clock import get_now
from app.shared.db import get_db
from app.shared.enums import Role
from scripts.seed_gadchiroli import GadchiroliDataset, generate_gadchiroli_dataset

router = APIRouter(tags=["analytics"])


@lru_cache(maxsize=2)
def _cached_dataset(reference_date: date) -> GadchiroliDataset:
    return generate_gadchiroli_dataset(reference_date=reference_date, seed=42)


@router.get("/status", dependencies=[Depends(require_role())])
async def analytics_status() -> dict[str, str]:
    return {"module": "analytics", "status": "ok"}


@router.get("/district-summary", response_model=DistrictSummaryKPI)
async def district_summary(
    principal: Principal = Depends(require_role(Role.CDPO, Role.DPO)),
    db: AsyncSession | None = Depends(get_db),
) -> DistrictSummaryKPI:
    session = db if isinstance(db, AsyncSession) else None
    if session is not None:
        return await query_live_district_summary(session, principal)
    if get_settings().env != "demo":
        raise HTTPException(status_code=503, detail="Database session required")
    ds = _cached_dataset(get_now().date())
    return compute_district_summary(ds)


@router.get("/supply-forecast", response_model=list[BlockSupplyForecast])
async def supply_forecast(
    principal: Principal = Depends(require_role(Role.SUPERVISOR, Role.CDPO, Role.DPO)),
    db: AsyncSession | None = Depends(get_db),
) -> list[BlockSupplyForecast]:
    session = db if isinstance(db, AsyncSession) else None
    if session is not None:
        return await query_live_supply_forecast(session, principal)
    if get_settings().env != "demo":
        raise HTTPException(status_code=503, detail="Database session required")
    ds = _cached_dataset(get_now().date())
    return compute_supply_forecast(ds)


@router.get("/supply-forecast/suppressed")
async def supply_forecast_suppressed(
    principal: Principal = Depends(require_role(Role.CDPO, Role.DPO)),
    db: AsyncSession | None = Depends(get_db),
) -> list[dict[str, Any]]:
    session = db if isinstance(db, AsyncSession) else None
    if session is not None:
        rows = await query_live_supply_forecast(session, principal)
        return suppress_supply_forecasts(rows)
    if get_settings().env != "demo":
        raise HTTPException(status_code=503, detail="Database session required")
    ds = _cached_dataset(get_now().date())
    return suppress_supply_forecasts(compute_supply_forecast(ds))
