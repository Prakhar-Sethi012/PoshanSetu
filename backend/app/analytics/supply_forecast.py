from __future__ import annotations

from collections import defaultdict
from typing import Any
from pydantic import BaseModel, Field, model_validator

from app.governance.suppression import suppress_table_rows
from app.shared.enums import ClinicalFlag, StockItemType
from app.stock.service import LOW_STOCK_THRESHOLDS, STOCK_ITEM_DISPLAY_NAMES
from scripts.seed_gadchiroli import GadchiroliDataset


FORECAST_ITEM_CODES: tuple[str, ...] = (
    StockItemType.RUTF.value,
    StockItemType.IFA.value,
    StockItemType.F75_F100.value,
    StockItemType.ORS_ZINC.value,
)


class SupplyItemSnapshot(BaseModel):
    item_code: str
    display_name: str
    in_stock: int
    min_threshold: int
    target_stock: int
    on_order_qty: int = 0
    recommended_order_qty: int = 0
    is_low_stock: bool = False

    @model_validator(mode="after")
    def _compute_derived_fields(self) -> "SupplyItemSnapshot":
        self.recommended_order_qty = max(0, self.target_stock - self.in_stock - self.on_order_qty)
        self.is_low_stock = self.in_stock < self.min_threshold
        return self


class BlockSupplyForecast(BaseModel):
    block_id: str
    block_name: str
    uncomplicated_sam_count: int
    complicated_sam_count: int
    anaemic_pw_count: int
    rutf_sachets_30d: int
    f75_f100_packets_30d: int
    ifa_tablets_30d: int
    current_rutf_stock: int
    current_ifa_stock: int
    rutf_days_of_stock: float
    ifa_days_of_stock: float
    rutf_stockout_alert: bool
    ifa_stockout_alert: bool
    weekly_thr_packets: int = 0
    weekly_ifa_doses: int = 0
    weekly_ors_zinc_kits: int = 0
    nrc_bed_utilization_pct: float = 0.0
    items: list[SupplyItemSnapshot] = Field(default_factory=list)
    low_stock_items_count: int = 0

    @model_validator(mode="after")
    def _sync_low_stock_items_count(self) -> "BlockSupplyForecast":
        if self.items:
            self.low_stock_items_count = sum(1 for item in self.items if item.is_low_stock)
        return self


def build_block_supply_forecast(
    *,
    block_id: str,
    block_name: str,
    uncomplicated_sam_count: int,
    complicated_sam_count: int,
    anaemic_pw_count: int,
    severe_anaemic_pw_count: int,
    current_rutf_stock: int | None = None,
    current_ifa_stock: int | None = None,
    current_f75_f100_stock: int | None = None,
    current_ors_zinc_stock: int | None = None,
    on_order_by_item: dict[str, int] | None = None,
    min_thresholds: dict[str, int] | None = None,
    target_stocks: dict[str, int] | None = None,
    default_stock_index: int | None = None,
) -> BlockSupplyForecast:
    """Construct a single block supply forecast from live/synthetic counts."""
    rutf_30d = uncomplicated_sam_count * 75
    f75_30d = complicated_sam_count * 40
    ifa_30d = (anaemic_pw_count - severe_anaemic_pw_count) * 30 + severe_anaemic_pw_count * 60

    if current_rutf_stock is None:
        if default_stock_index is not None:
            curr_rutf = int(round((rutf_30d / 30.0) * (10.0 if default_stock_index < 2 else 25.0)))
        else:
            curr_rutf = 0
    else:
        curr_rutf = current_rutf_stock

    if current_ifa_stock is None:
        if default_stock_index is not None:
            curr_ifa = int(round((ifa_30d / 30.0) * (11.0 if default_stock_index == 0 else 28.0)))
        else:
            curr_ifa = 0
    else:
        curr_ifa = current_ifa_stock

    weekly_thr_packets = uncomplicated_sam_count * 7
    weekly_ifa_doses = int(round((ifa_30d * 7) / 30.0)) if ifa_30d > 0 else 0
    weekly_ors_zinc_kits = uncomplicated_sam_count + complicated_sam_count
    ors_30d = weekly_ors_zinc_kits * 4

    if current_f75_f100_stock is None:
        if default_stock_index is not None:
            curr_f75 = int(round((f75_30d / 30.0) * (10.0 if default_stock_index < 2 else 25.0)))
        else:
            curr_f75 = 0
    else:
        curr_f75 = current_f75_f100_stock

    if current_ors_zinc_stock is None:
        if default_stock_index is not None:
            curr_ors = int(round((ors_30d / 30.0) * (10.0 if default_stock_index < 2 else 25.0)))
        else:
            curr_ors = 0
    else:
        curr_ors = current_ors_zinc_stock

    daily_rutf = rutf_30d / 30.0 if rutf_30d > 0 else 0.0
    daily_ifa = ifa_30d / 30.0 if ifa_30d > 0 else 0.0
    rutf_days = round(curr_rutf / daily_rutf, 1) if daily_rutf > 0 else 999.0
    ifa_days = round(curr_ifa / daily_ifa, 1) if daily_ifa > 0 else 999.0
    nrc_bed_utilization_pct = round(min(100.0, (complicated_sam_count / 10.0) * 100.0), 1)

    thresholds = {**LOW_STOCK_THRESHOLDS, **(min_thresholds or {})}
    order_map = on_order_by_item or {}
    in_stock_map = {
        StockItemType.RUTF.value: curr_rutf,
        StockItemType.IFA.value: curr_ifa,
        StockItemType.F75_F100.value: curr_f75,
        StockItemType.ORS_ZINC.value: curr_ors,
    }
    default_target_map = {
        StockItemType.RUTF.value: max(thresholds[StockItemType.RUTF.value], rutf_30d),
        StockItemType.IFA.value: max(thresholds[StockItemType.IFA.value], ifa_30d),
        StockItemType.F75_F100.value: max(thresholds[StockItemType.F75_F100.value], f75_30d),
        StockItemType.ORS_ZINC.value: max(thresholds[StockItemType.ORS_ZINC.value], ors_30d),
    }
    target_map = {**default_target_map, **(target_stocks or {})}

    items: list[SupplyItemSnapshot] = []
    for item_code in FORECAST_ITEM_CODES:
        in_stock = int(in_stock_map[item_code])
        min_thresh = int(thresholds[item_code])
        target = int(target_map[item_code])
        on_order = int(order_map.get(item_code, 0))
        items.append(
            SupplyItemSnapshot(
                item_code=item_code,
                display_name=STOCK_ITEM_DISPLAY_NAMES[item_code],
                in_stock=in_stock,
                min_threshold=min_thresh,
                target_stock=target,
                on_order_qty=on_order,
                recommended_order_qty=max(0, target - in_stock - on_order),
                is_low_stock=in_stock < min_thresh,
            )
        )

    low_stock_items_count = sum(1 for item in items if item.is_low_stock)

    return BlockSupplyForecast(
        block_id=block_id,
        block_name=block_name,
        uncomplicated_sam_count=uncomplicated_sam_count,
        complicated_sam_count=complicated_sam_count,
        anaemic_pw_count=anaemic_pw_count,
        rutf_sachets_30d=rutf_30d,
        f75_f100_packets_30d=f75_30d,
        ifa_tablets_30d=ifa_30d,
        current_rutf_stock=curr_rutf,
        current_ifa_stock=curr_ifa,
        rutf_days_of_stock=rutf_days,
        ifa_days_of_stock=ifa_days,
        rutf_stockout_alert=(rutf_30d > 0 and rutf_days < 14.0),
        ifa_stockout_alert=(ifa_30d > 0 and ifa_days < 14.0),
        weekly_thr_packets=weekly_thr_packets,
        weekly_ifa_doses=weekly_ifa_doses,
        weekly_ors_zinc_kits=weekly_ors_zinc_kits,
        nrc_bed_utilization_pct=nrc_bed_utilization_pct,
        items=items,
        low_stock_items_count=low_stock_items_count,
    )


def compute_supply_forecast(
    dataset: GadchiroliDataset,
    current_rutf_stock_by_block: dict[str, int] | None = None,
    current_ifa_stock_by_block: dict[str, int] | None = None,
) -> list[BlockSupplyForecast]:
    """Compute 30-day RUTF, F-75/F-100, and IFA tablet demand & <14-day stock-out alerts per block."""
    awc_to_block = {a.awc_id: (a.block_id, a.block_name) for a in dataset.awcs}
    child_to_awc = {c.pseudonym_id: c.awc_id for c in dataset.children}

    uncomp_sam: dict[str, int] = defaultdict(int)
    comp_sam: dict[str, int] = defaultdict(int)
    anaemic_pw: dict[str, int] = defaultdict(int)
    severe_anaemic_pw: dict[str, int] = defaultdict(int)

    for ev in dataset.clinical_evaluations:
        awc_id = child_to_awc.get(ev.pseudonym_id)
        if not awc_id or awc_id not in awc_to_block:
            continue
        block_id, _ = awc_to_block[awc_id]
        if ClinicalFlag.SAM_COMPLICATED.value in ev.tier1_flags:
            comp_sam[block_id] += 1
        elif ClinicalFlag.SAM_UNCOMPLICATED.value in ev.tier1_flags:
            uncomp_sam[block_id] += 1

    for mp in dataset.maternal_profiles:
        if mp.awc_id not in awc_to_block:
            continue
        block_id, _ = awc_to_block[mp.awc_id]
        if mp.hb_g_dl < 7.0:
            severe_anaemic_pw[block_id] += 1
            anaemic_pw[block_id] += 1
        elif mp.hb_g_dl < 11.0:
            anaemic_pw[block_id] += 1

    blocks: dict[str, str] = {}
    for a in dataset.awcs:
        blocks[a.block_id] = a.block_name

    rutf_stock_map = current_rutf_stock_by_block or {}
    ifa_stock_map = current_ifa_stock_by_block or {}

    forecasts: list[BlockSupplyForecast] = []
    for idx, block_id in enumerate(sorted(blocks.keys())):
        forecasts.append(
            build_block_supply_forecast(
                block_id=block_id,
                block_name=blocks[block_id],
                uncomplicated_sam_count=uncomp_sam[block_id],
                complicated_sam_count=comp_sam[block_id],
                anaemic_pw_count=anaemic_pw[block_id],
                severe_anaemic_pw_count=severe_anaemic_pw[block_id],
                current_rutf_stock=rutf_stock_map.get(block_id),
                current_ifa_stock=ifa_stock_map.get(block_id),
                default_stock_index=idx,
            )
        )

    return forecasts


def suppress_supply_forecasts(
    forecasts: list[BlockSupplyForecast],
    *,
    threshold: int = 5,
    mask_label: str = "<5",
) -> list[dict[str, Any]]:
    """Apply 2D primary + secondary small-cell suppression over counts and derived supply quantities."""
    raw_rows = [item.model_dump() for item in forecasts]
    suppressed = suppress_table_rows(
        raw_rows,
        count_columns=["uncomplicated_sam_count", "complicated_sam_count", "anaemic_pw_count"],
        threshold=threshold,
        mask_label=mask_label,
    )
    for row in suppressed:
        u_masked = row.get("uncomplicated_sam_count") == mask_label
        c_masked = row.get("complicated_sam_count") == mask_label
        a_masked = row.get("anaemic_pw_count") == mask_label
        if u_masked:
            row["rutf_sachets_30d"] = mask_label
            row["current_rutf_stock"] = mask_label
            row["rutf_days_of_stock"] = mask_label
            row["weekly_thr_packets"] = mask_label
            row["weekly_ors_zinc_kits"] = mask_label
        if c_masked:
            row["f75_f100_packets_30d"] = mask_label
            row["nrc_bed_utilization_pct"] = mask_label
            row["weekly_ors_zinc_kits"] = mask_label
        if a_masked:
            row["ifa_tablets_30d"] = mask_label
            row["current_ifa_stock"] = mask_label
            row["ifa_days_of_stock"] = mask_label
            row["weekly_ifa_doses"] = mask_label
        masked_codes: set[str] = set()
        if u_masked:
            masked_codes.update({StockItemType.RUTF.value, StockItemType.ORS_ZINC.value})
        if c_masked:
            masked_codes.update({StockItemType.F75_F100.value, StockItemType.ORS_ZINC.value})
        if a_masked:
            masked_codes.add(StockItemType.IFA.value)
        if masked_codes and isinstance(row.get("items"), list):
            for snap in row["items"]:
                if isinstance(snap, dict) and snap.get("item_code") in masked_codes:
                    snap["target_stock"] = mask_label
                    snap["recommended_order_qty"] = mask_label
    return suppressed
