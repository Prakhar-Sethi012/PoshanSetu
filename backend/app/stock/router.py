from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.shared.auth_stub import StockOpsPrincipal
from app.shared.db import get_db
from app.stock.schemas import (
    StockCountRequest,
    StockCountResponse,
    StockIntakeRequest,
    StockLedgerEntryResponse,
    StockOrderCreateRequest,
    StockOrderReceiveRequest,
    StockOrderResponse,
    StockSummaryResponse,
)
from app.stock.service import StockService

router = APIRouter(tags=["stock"])
_stock_service = StockService()


@router.get("/summary", response_model=StockSummaryResponse)
async def get_stock_summary(
    principal: StockOpsPrincipal,
    awc_id: str | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
) -> StockSummaryResponse:
    return await _stock_service.get_summary(db, principal, awc_id=awc_id)


@router.post("/intake", response_model=StockLedgerEntryResponse)
async def record_stock_intake(
    payload: StockIntakeRequest,
    principal: StockOpsPrincipal,
    db: AsyncSession = Depends(get_db),
) -> StockLedgerEntryResponse:
    return await _stock_service.record_intake(db, principal, payload)


@router.post("/count", response_model=StockCountResponse)
async def record_stock_count(
    payload: StockCountRequest,
    principal: StockOpsPrincipal,
    db: AsyncSession = Depends(get_db),
) -> StockCountResponse:
    return await _stock_service.record_count(db, principal, payload)


@router.post("/orders", response_model=StockOrderResponse)
async def create_stock_order(
    payload: StockOrderCreateRequest,
    principal: StockOpsPrincipal,
    db: AsyncSession = Depends(get_db),
) -> StockOrderResponse:
    return await _stock_service.create_order(db, principal, payload)


@router.post("/orders/{order_id}/receive", response_model=StockOrderResponse)
async def receive_stock_order(
    order_id: str,
    payload: StockOrderReceiveRequest,
    principal: StockOpsPrincipal,
    db: AsyncSession = Depends(get_db),
) -> StockOrderResponse:
    return await _stock_service.receive_order(db, principal, order_id, payload)
