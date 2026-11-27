from __future__ import annotations

from datetime import date
from functools import lru_cache
from typing import Any
from fastapi import APIRouter

from app.analytics.district_summary import DistrictSummaryKPI, compute_district_summary
from app.analytics.supply_forecast import (
    BlockSupplyForecast,
    compute_supply_forecast,
    suppress_supply_forecasts,
)
from app.shared.clock import get_now
from scripts.seed_gadchiroli import GadchiroliDataset, generate_gadchiroli_dataset

router = APIRouter(tags=["analytics"])


@lru_cache(maxsize=2)
def _cached_dataset(reference_date: date) -> GadchiroliDataset:
    return generate_gadchiroli_dataset(reference_date=reference_date, seed=42)


@router.get("/status")
async def analytics_status() -> dict[str, str]:
    return {"module": "analytics", "status": "ok"}


@router.get("/district-summary", response_model=DistrictSummaryKPI)
async def district_summary() -> DistrictSummaryKPI:
    ds = _cached_dataset(get_now().date())
    return compute_district_summary(ds)


@router.get("/supply-forecast", response_model=list[BlockSupplyForecast])
async def supply_forecast() -> list[BlockSupplyForecast]:
    ds = _cached_dataset(get_now().date())
    return compute_supply_forecast(ds)


@router.get("/supply-forecast/suppressed")
async def supply_forecast_suppressed() -> list[dict[str, Any]]:
    ds = _cached_dataset(get_now().date())
    return suppress_supply_forecasts(compute_supply_forecast(ds))
