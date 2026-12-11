from uuid import uuid4

from fastapi import HTTPException
from sqlalchemy import and_, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.cdpo.models import AwcDirectory
from app.identity.lgd_registry import get_lgd_hierarchy_map
from app.oversight.service import awcs_in_principal_scope
from app.shared.audit_stub import log_audit_event
from app.shared.auth_stub import Principal, apply_rls_context
from app.shared.clock import get_now
from app.shared.enums import Role, StockItemType
from app.stock.models import StockLedgerEntry, StockOrder
from app.stock.schemas import (
    LowStockAlert,
    StockCountRequest,
    StockCountResponse,
    StockIntakeRequest,
    StockLedgerEntryResponse,
    StockOrderCreateRequest,
    StockOrderReceiveRequest,
    StockOrderResponse,
    StockSummaryResponse,
)

LOW_STOCK_THRESHOLDS: dict[str, int] = {
    StockItemType.RUTF.value: 20,
    StockItemType.IFA.value: 50,
    StockItemType.THR.value: 15,
    StockItemType.F75_F100.value: 10,
    StockItemType.ORS_ZINC.value: 25,
}
_LOW_STOCK_THRESHOLDS = LOW_STOCK_THRESHOLDS

STOCK_ITEM_DISPLAY_NAMES: dict[str, str] = {
    StockItemType.RUTF.value: "RUTF sachets",
    StockItemType.IFA.value: "IFA tablets",
    StockItemType.THR.value: "THR packets",
    StockItemType.F75_F100.value: "Hospital milk packets (F-75, F-100)",
    StockItemType.ORS_ZINC.value: "ORS + Zinc kits",
}


async def _resolve_stock_scope(
    db: AsyncSession, principal: Principal, awc_id: str | None = None
) -> tuple[str, str]:
    if principal.role == Role.AWW:
        if not principal.awc_id and not awc_id:
            raise HTTPException(status_code=403, detail="AWC scope is required")
        target_awc = (awc_id or principal.awc_id or "").strip()
        if principal.awc_id and target_awc != principal.awc_id:
            raise HTTPException(status_code=403, detail="Cross-AWC stock access denied")
        return "AWC", target_awc
    if awc_id:
        cleaned_awc = awc_id.strip()
        scoped_awcs = await awcs_in_principal_scope(db, principal)
        if scoped_awcs is not None and cleaned_awc not in scoped_awcs:
            raise HTTPException(status_code=403, detail="Requested AWC is outside your scope")
        return "AWC", cleaned_awc
    if principal.block_id:
        return "BLOCK", principal.block_id.strip()
    raise HTTPException(status_code=403, detail="Block or AWC scope is required")


def _to_entry_response(row: StockLedgerEntry) -> StockLedgerEntryResponse:
    return StockLedgerEntryResponse(
        entry_id=row.entry_id,
        scope_type=row.scope_type,
        scope_id=row.scope_id,
        item_type=row.item_type,
        txn_type=row.txn_type,
        delta_units=row.delta_units,
        balance_after=row.balance_after,
        ref_handover_id=row.ref_handover_id,
        batch_id=row.batch_id,
        notes=row.notes,
        recorded_by=row.recorded_by,
        recorded_at=row.recorded_at,
    )


def _to_order_response(
    row: StockOrder, *, short_qty: int = 0, warning: str | None = None
) -> StockOrderResponse:
    return StockOrderResponse(
        order_id=row.order_id,
        scope_type=row.scope_type,
        scope_id=row.scope_id,
        item_type=row.item_type,
        requested_qty=row.requested_qty,
        received_qty=row.received_qty,
        status=row.status,
        ordered_by=row.ordered_by,
        received_by=row.received_by,
        notes=row.notes,
        ordered_at=row.ordered_at,
        received_at=row.received_at,
        short_qty=short_qty,
        warning=warning,
    )


async def _resolve_scope_name(
    db: AsyncSession, scope_type: str, scope_id: str
) -> str:
    if scope_type == "AWC":
        name = await db.scalar(
            select(AwcDirectory.awc_name).where(AwcDirectory.awc_id == scope_id)
        )
        if name:
            return name
        entry = get_lgd_hierarchy_map().get(scope_id)
        return entry.awc_name if entry else scope_id
    for entry in get_lgd_hierarchy_map().values():
        if entry.block_id == scope_id:
            return entry.block_name
    return scope_id


async def _get_latest_balance(
    db: AsyncSession, scope_type: str, scope_id: str, item_type: str
) -> int:
    latest = await db.scalar(
        select(StockLedgerEntry)
        .where(
            StockLedgerEntry.scope_type == scope_type,
            StockLedgerEntry.scope_id == scope_id,
            StockLedgerEntry.item_type == item_type,
        )
        .order_by(StockLedgerEntry.recorded_at.desc(), StockLedgerEntry.entry_id.desc())
        .limit(1)
    )
    return int(latest.balance_after) if latest is not None else 0


class StockService:
    """Service layer for AWC/Block stock ledger and replenishment orders."""

    async def get_summary(
        self,
        db: AsyncSession,
        principal: Principal,
        awc_id: str | None = None,
    ) -> StockSummaryResponse:
        scope_type, scope_id = await _resolve_stock_scope(db, principal, awc_id)
        await apply_rls_context(db, principal)
        scope_name = await _resolve_scope_name(db, scope_type, scope_id)

        scoped_awcs: set[str] = set()
        if scope_type == "BLOCK":
            raw_awcs = await awcs_in_principal_scope(db, principal)
            if raw_awcs:
                scoped_awcs = set(raw_awcs)

        balances: dict[str, int] = {}
        low_alerts: list[LowStockAlert] = []
        for item in StockItemType:
            if scope_type == "AWC":
                bal = await _get_latest_balance(db, scope_type, scope_id, item.value)
            else:
                bal = await _get_latest_balance(db, "BLOCK", scope_id, item.value)
                for member_awc in sorted(scoped_awcs):
                    bal += await _get_latest_balance(db, "AWC", member_awc, item.value)
            balances[item.value] = bal
            thresh = _LOW_STOCK_THRESHOLDS[item.value]
            if bal < thresh:
                low_alerts.append(
                    LowStockAlert(
                        item_type=item.value,
                        display_name=STOCK_ITEM_DISPLAY_NAMES.get(item.value),
                        balance=bal,
                        threshold=thresh,
                    )
                )

        if scope_type == "AWC":
            entry_filter = and_(
                StockLedgerEntry.scope_type == scope_type,
                StockLedgerEntry.scope_id == scope_id,
            )
            order_filter = and_(
                StockOrder.scope_type == scope_type,
                StockOrder.scope_id == scope_id,
            )
        else:
            entry_branches = [
                and_(
                    StockLedgerEntry.scope_type == "BLOCK",
                    StockLedgerEntry.scope_id == scope_id,
                )
            ]
            order_branches = [
                and_(
                    StockOrder.scope_type == "BLOCK",
                    StockOrder.scope_id == scope_id,
                )
            ]
            if scoped_awcs:
                awc_list = sorted(scoped_awcs)
                entry_branches.append(
                    and_(
                        StockLedgerEntry.scope_type == "AWC",
                        StockLedgerEntry.scope_id.in_(awc_list),
                    )
                )
                order_branches.append(
                    and_(
                        StockOrder.scope_type == "AWC",
                        StockOrder.scope_id.in_(awc_list),
                    )
                )
            entry_filter = or_(*entry_branches)
            order_filter = or_(*order_branches)

        recent = (
            await db.scalars(
                select(StockLedgerEntry)
                .where(entry_filter)
                .order_by(StockLedgerEntry.recorded_at.desc(), StockLedgerEntry.entry_id.desc())
                .limit(25)
            )
        ).all()

        orders = (
            await db.scalars(
                select(StockOrder)
                .where(
                    order_filter,
                    StockOrder.status.in_(["ORDERED", "PARTIAL"]),
                )
                .order_by(StockOrder.ordered_at.desc())
            )
        ).all()

        return StockSummaryResponse(
            scope_type=scope_type,
            scope_id=scope_id,
            scope_name=scope_name,
            balances=balances,
            low_stock_alerts=low_alerts,
            recent_entries=[_to_entry_response(e) for e in recent],
            open_orders=[
                _to_order_response(
                    o, short_qty=max(0, o.requested_qty - o.received_qty)
                )
                for o in orders
            ],
        )

    async def record_intake(
        self,
        db: AsyncSession,
        principal: Principal,
        req: StockIntakeRequest,
    ) -> StockLedgerEntryResponse:
        scope_type, scope_id = await _resolve_stock_scope(db, principal, req.awc_id)
        await apply_rls_context(db, principal)
        prior = await _get_latest_balance(db, scope_type, scope_id, req.item_type.value)
        new_balance = prior + req.quantity

        entry = StockLedgerEntry(
            entry_id=f"STK-{uuid4().hex[:12].upper()}",
            scope_type=scope_type,
            scope_id=scope_id,
            item_type=req.item_type.value,
            txn_type="RECEIVE",
            delta_units=req.quantity,
            balance_after=new_balance,
            batch_id=req.batch_id,
            notes=req.notes,
            recorded_by=principal.user_id,
            recorded_at=get_now(),
        )
        db.add(entry)
        await log_audit_event(
            db,
            actor_id=principal.user_id,
            action="STOCK_INTAKE_RECORDED",
            target_id=entry.entry_id,
            payload={
                "scope_type": scope_type,
                "scope_id": scope_id,
                "item_type": req.item_type.value,
                "delta_units": req.quantity,
                "balance_after": new_balance,
            },
        )
        await db.commit()
        await db.refresh(entry)
        return _to_entry_response(entry)

    async def record_count(
        self,
        db: AsyncSession,
        principal: Principal,
        req: StockCountRequest,
    ) -> StockCountResponse:
        scope_type, scope_id = await _resolve_stock_scope(db, principal, req.awc_id)
        await apply_rls_context(db, principal)
        prior = await _get_latest_balance(db, scope_type, scope_id, req.item_type.value)
        discrepancy = req.counted_qty - prior

        entry = StockLedgerEntry(
            entry_id=f"STK-{uuid4().hex[:12].upper()}",
            scope_type=scope_type,
            scope_id=scope_id,
            item_type=req.item_type.value,
            txn_type="COUNT",
            delta_units=discrepancy,
            balance_after=req.counted_qty,
            notes=req.notes,
            recorded_by=principal.user_id,
            recorded_at=get_now(),
        )
        db.add(entry)
        warning = (
            f"Physical count discrepancy of {discrepancy:+d} units for {req.item_type.value}"
            if discrepancy != 0
            else None
        )
        await log_audit_event(
            db,
            actor_id=principal.user_id,
            action="STOCK_PHYSICAL_COUNT",
            target_id=entry.entry_id,
            payload={
                "scope_type": scope_type,
                "scope_id": scope_id,
                "item_type": req.item_type.value,
                "prior_balance": prior,
                "counted_qty": req.counted_qty,
                "discrepancy": discrepancy,
            },
        )
        await db.commit()
        await db.refresh(entry)
        return StockCountResponse(
            entry=_to_entry_response(entry),
            prior_balance=prior,
            discrepancy=discrepancy,
            warning=warning,
        )

    async def create_order(
        self,
        db: AsyncSession,
        principal: Principal,
        req: StockOrderCreateRequest,
    ) -> StockOrderResponse:
        scope_type, scope_id = await _resolve_stock_scope(db, principal, req.awc_id)
        await apply_rls_context(db, principal)
        order = StockOrder(
            order_id=f"ORD-{uuid4().hex[:12].upper()}",
            scope_type=scope_type,
            scope_id=scope_id,
            item_type=req.item_type.value,
            requested_qty=req.requested_qty,
            received_qty=0,
            status="ORDERED",
            ordered_by=principal.user_id,
            notes=req.notes,
            ordered_at=get_now(),
        )
        db.add(order)
        await log_audit_event(
            db,
            actor_id=principal.user_id,
            action="STOCK_ORDER_CREATED",
            target_id=order.order_id,
            payload={
                "scope_type": scope_type,
                "scope_id": scope_id,
                "item_type": req.item_type.value,
                "requested_qty": req.requested_qty,
            },
        )
        await db.commit()
        await db.refresh(order)
        return _to_order_response(order)

    async def receive_order(
        self,
        db: AsyncSession,
        principal: Principal,
        order_id: str,
        req: StockOrderReceiveRequest,
    ) -> StockOrderResponse:
        scoped_awcs = await awcs_in_principal_scope(db, principal)
        await apply_rls_context(db, principal)
        order = await db.scalar(
            select(StockOrder).where(StockOrder.order_id == order_id)
        )
        if order is None:
            raise HTTPException(status_code=404, detail="Stock order not found")
        if order.scope_type == "AWC" and scoped_awcs is not None and order.scope_id not in scoped_awcs:
            raise HTTPException(status_code=403, detail="Stock order outside your scope")
        if order.scope_type == "BLOCK" and principal.block_id and order.scope_id != principal.block_id:
            raise HTTPException(status_code=403, detail="Stock order outside your block scope")

        now = get_now()
        order.received_qty = order.received_qty + req.received_qty
        order.received_by = principal.user_id
        order.received_at = now
        if order.received_qty >= order.requested_qty:
            order.status = "RECEIVED"
            short_qty = 0
            warning = None
        else:
            order.status = "PARTIAL"
            short_qty = order.requested_qty - order.received_qty
            warning = f"Partial delivery: {short_qty} units short of requested {order.requested_qty}"

        if req.received_qty > 0:
            prior = await _get_latest_balance(
                db, order.scope_type, order.scope_id, order.item_type
            )
            db.add(
                StockLedgerEntry(
                    entry_id=f"STK-{uuid4().hex[:12].upper()}",
                    scope_type=order.scope_type,
                    scope_id=order.scope_id,
                    item_type=order.item_type,
                    txn_type="RECEIVE",
                    delta_units=req.received_qty,
                    balance_after=prior + req.received_qty,
                    batch_id=req.batch_id,
                    notes=req.notes or f"Order {order.order_id} receipt",
                    recorded_by=principal.user_id,
                    recorded_at=now,
                )
            )

        await log_audit_event(
            db,
            actor_id=principal.user_id,
            action="STOCK_ORDER_RECEIVED",
            target_id=order.order_id,
            payload={
                "received_qty": req.received_qty,
                "total_received": order.received_qty,
                "status": order.status,
                "short_qty": short_qty,
            },
        )
        await db.commit()
        await db.refresh(order)
        return _to_order_response(order, short_qty=short_qty, warning=warning)
