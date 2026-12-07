from __future__ import annotations

from collections import defaultdict
from typing import Any
from pydantic import BaseModel

from app.governance.suppression import suppress_table_rows
from app.shared.enums import ClinicalFlag
from scripts.seed_gadchiroli import GadchiroliDataset


class SupplyItemSnapshot(BaseModel):
    item_code: str
    display_name: str
    in_stock: int
    min_threshold: int
    target_stock: int
    on_order_qty: int = 0
    recommended_order_qty: int
    is_low_stock: bool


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
    items: list[SupplyItemSnapshot] = []
    low_stock_items_count: int = 0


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

    daily_rutf = rutf_30d / 30.0 if rutf_30d > 0 else 0.0
    daily_ifa = ifa_30d / 30.0 if ifa_30d > 0 else 0.0
    rutf_days = round(curr_rutf / daily_rutf, 1) if daily_rutf > 0 else 999.0
    ifa_days = round(curr_ifa / daily_ifa, 1) if daily_ifa > 0 else 999.0

    weekly_thr_packets = uncomplicated_sam_count * 7
    weekly_ifa_doses = int(round((ifa_30d * 7) / 30.0)) if ifa_30d > 0 else 0
    weekly_ors_zinc_kits = uncomplicated_sam_count + complicated_sam_count
    nrc_bed_utilization_pct = round(min(100.0, (complicated_sam_count / 10.0) * 100.0), 1)

    rutf_target = max(rutf_30d, 100)
    ifa_target = max(ifa_30d, 100)
    f75_target = max(f75_30d, 40)
    ors_target = max(weekly_ors_zinc_kits * 4, 20)

    rutf_min = max(1, int(round(rutf_target * 0.4)))
    ifa_min = max(1, int(round(ifa_target * 0.4)))
    f75_min = max(1, int(round(f75_target * 0.4)))
    ors_min = 20

    rutf_on_order = 50 if curr_rutf < rutf_min else 0
    f75_in_stock = max(0, int(round(f75_30d * 0.5)))
    ors_in_stock = max(0, weekly_ors_zinc_kits * 2)

    items = [
        SupplyItemSnapshot(
            item_code="RUTF",
            display_name="RUTF therapeutic packets",
            in_stock=curr_rutf,
            min_threshold=rutf_min,
            target_stock=rutf_target,
            on_order_qty=rutf_on_order,
            recommended_order_qty=max(0, rutf_target - curr_rutf - rutf_on_order),
            is_low_stock=curr_rutf < rutf_min,
        ),
        SupplyItemSnapshot(
            item_code="IFA",
            display_name="Iron / IFA tablets",
            in_stock=curr_ifa,
            min_threshold=ifa_min,
            target_stock=ifa_target,
            on_order_qty=0,
            recommended_order_qty=max(0, ifa_target - curr_ifa),
            is_low_stock=curr_ifa < ifa_min,
        ),
        SupplyItemSnapshot(
            item_code="F75_F100",
            display_name="Hospital milk packets (F-75, F-100)",
            in_stock=f75_in_stock,
            min_threshold=f75_min,
            target_stock=f75_target,
            on_order_qty=0,
            recommended_order_qty=max(0, f75_target - f75_in_stock),
            is_low_stock=f75_in_stock < f75_min,
        ),
        SupplyItemSnapshot(
            item_code="ORS_ZINC",
            display_name="ORS & Zinc kits",
            in_stock=ors_in_stock,
            min_threshold=ors_min,
            target_stock=ors_target,
            on_order_qty=0,
            recommended_order_qty=max(0, ors_target - ors_in_stock),
            is_low_stock=ors_in_stock < ors_min,
        ),
    ]
    low_stock_items_count = sum(1 for it in items if it.is_low_stock)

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
    return suppressed
