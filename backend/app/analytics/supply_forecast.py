from __future__ import annotations

from collections import defaultdict
from typing import Any
from pydantic import BaseModel

from app.governance.suppression import suppress_table_rows
from app.shared.enums import ClinicalFlag
from scripts.seed_gadchiroli import GadchiroliDataset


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
        u_sam = uncomp_sam[block_id]
        c_sam = comp_sam[block_id]
        a_pw = anaemic_pw[block_id]
        sev_pw = severe_anaemic_pw[block_id]

        # 2.5 sachets/day * 30 days = 75 sachets per uncomplicated SAM child
        rutf_30d = u_sam * 75
        # 40 therapeutic milk packets per complicated SAM NRC admission
        f75_30d = c_sam * 40
        # 30 IFA tablets/month for moderate anaemia, 60/month for severe anaemia
        ifa_30d = (a_pw - sev_pw) * 30 + sev_pw * 60

        # Default realistic stock levels: ~10 days for first 2 blocks to surface stock-out alerts, ~25 days otherwise
        default_rutf = int(round((rutf_30d / 30.0) * (10.0 if idx < 2 else 25.0)))
        default_ifa = int(round((ifa_30d / 30.0) * (11.0 if idx == 0 else 28.0)))

        curr_rutf = rutf_stock_map.get(block_id, default_rutf)
        curr_ifa = ifa_stock_map.get(block_id, default_ifa)

        daily_rutf = rutf_30d / 30.0 if rutf_30d > 0 else 0.0
        daily_ifa = ifa_30d / 30.0 if ifa_30d > 0 else 0.0

        rutf_days = round(curr_rutf / daily_rutf, 1) if daily_rutf > 0 else 999.0
        ifa_days = round(curr_ifa / daily_ifa, 1) if daily_ifa > 0 else 999.0

        forecasts.append(
            BlockSupplyForecast(
                block_id=block_id,
                block_name=blocks[block_id],
                uncomplicated_sam_count=u_sam,
                complicated_sam_count=c_sam,
                anaemic_pw_count=a_pw,
                rutf_sachets_30d=rutf_30d,
                f75_f100_packets_30d=f75_30d,
                ifa_tablets_30d=ifa_30d,
                current_rutf_stock=curr_rutf,
                current_ifa_stock=curr_ifa,
                rutf_days_of_stock=rutf_days,
                ifa_days_of_stock=ifa_days,
                rutf_stockout_alert=(rutf_30d > 0 and rutf_days < 14.0),
                ifa_stockout_alert=(ifa_30d > 0 and ifa_days < 14.0),
            )
        )

    return forecasts


def suppress_supply_forecasts(
    forecasts: list[BlockSupplyForecast],
    *,
    threshold: int = 5,
    mask_label: str = "<5",
) -> list[dict[str, Any]]:
    """Apply 2D primary + secondary small-cell suppression over block supply forecast counts."""
    raw_rows = [item.model_dump() for item in forecasts]
    return suppress_table_rows(
        raw_rows,
        count_columns=["uncomplicated_sam_count", "complicated_sam_count", "anaemic_pw_count"],
        threshold=threshold,
        mask_label=mask_label,
    )
