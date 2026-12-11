from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

from app.shared.enums import StockItemType


class StockIntakeRequest(BaseModel):
    item_type: StockItemType
    quantity: int = Field(gt=0, le=100_000)
    batch_id: str | None = Field(default=None, max_length=64)
    notes: str | None = Field(default=None, max_length=500)
    awc_id: str | None = None


class StockCountRequest(BaseModel):
    item_type: StockItemType
    counted_qty: int = Field(ge=0, le=100_000)
    notes: str | None = Field(default=None, max_length=500)
    awc_id: str | None = None


class StockLedgerEntryResponse(BaseModel):
    entry_id: str
    scope_type: str
    scope_id: str
    item_type: str
    txn_type: str
    delta_units: int
    balance_after: int
    ref_handover_id: str | None = None
    batch_id: str | None = None
    notes: str | None = None
    recorded_by: str
    recorded_at: datetime


class StockCountResponse(BaseModel):
    entry: StockLedgerEntryResponse
    prior_balance: int
    discrepancy: int
    warning: str | None = None


class StockOrderCreateRequest(BaseModel):
    item_type: StockItemType
    requested_qty: int = Field(gt=0, le=100_000)
    notes: str | None = Field(default=None, max_length=500)
    awc_id: str | None = None


class StockOrderReceiveRequest(BaseModel):
    received_qty: int = Field(ge=0, le=100_000)
    batch_id: str | None = Field(default=None, max_length=64)
    notes: str | None = Field(default=None, max_length=500)


class StockOrderResponse(BaseModel):
    order_id: str
    scope_type: str
    scope_id: str
    item_type: str
    requested_qty: int
    received_qty: int
    status: Literal["ORDERED", "PARTIAL", "RECEIVED"] | str
    ordered_by: str
    received_by: str | None = None
    notes: str | None = None
    ordered_at: datetime
    received_at: datetime | None = None
    short_qty: int = 0
    warning: str | None = None


class LowStockAlert(BaseModel):
    item_type: str
    display_name: str | None = None
    balance: int
    threshold: int


class StockSummaryResponse(BaseModel):
    scope_type: str
    scope_id: str
    scope_name: str | None = None
    balances: dict[str, int]
    low_stock_alerts: list[LowStockAlert]
    recent_entries: list[StockLedgerEntryResponse]
    open_orders: list[StockOrderResponse]
