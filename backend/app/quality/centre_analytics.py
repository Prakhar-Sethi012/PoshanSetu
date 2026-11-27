from __future__ import annotations

from collections import defaultdict
from collections.abc import Sequence
from datetime import date, timedelta
from typing import Any
from pydantic import BaseModel

from app.shared.enums import QualityStatus


class AwcQualityScoreResult(BaseModel):
    awc_id: str
    sector_id: str
    computed_date: date
    quality_score: float
    digit_heaping_pct: float
    digit_heaping_alert: bool
    scale_drift_alert: bool
    mean_whz_shift: float | None = None
    trailing_90d_count: int = 0
    trailing_30d_count: int = 0
    valid_rate_pct: float = 100.0
    copy_paste_rate_pct: float = 0.0


def _get_attr(item: Any, key: str, default: Any = None) -> Any:
    if isinstance(item, dict):
        return item.get(key, default)
    return getattr(item, key, default)


def compute_awc_quality_scores(
    measurements: Sequence[Any],
    awc_sector_map: dict[str, str],
    reference_date: date,
) -> list[AwcQualityScoreResult]:
    """Compute per-AWC digit heaping, scale-drift alerts, and composite quality score (0-100)."""
    cutoff_30d = reference_date - timedelta(days=30)
    cutoff_90d = reference_date - timedelta(days=90)
    cutoff_180d = reference_date - timedelta(days=180)

    by_awc: dict[str, list[Any]] = defaultdict(list)
    for m in measurements:
        awc_id = _get_attr(m, "awc_id")
        if awc_id:
            by_awc[awc_id].append(m)

    # Precompute sector-level recent (30d) mean WHZ for peer comparison
    sector_recent_whz: dict[str, list[float]] = defaultdict(list)
    for awc_id, rows in by_awc.items():
        sector_id = awc_sector_map.get(awc_id, "UNKNOWN")
        for m in rows:
            m_date = _get_attr(m, "measurement_date")
            q_status = _get_attr(m, "quality_status")
            whz = _get_attr(m, "whz")
            if m_date >= cutoff_30d and q_status == QualityStatus.VALID.value and whz is not None:
                sector_recent_whz[sector_id].append(float(whz))

    sector_mean_whz = {
        sec: (sum(vals) / len(vals)) if vals else 0.0
        for sec, vals in sector_recent_whz.items()
    }

    results: list[AwcQualityScoreResult] = []
    all_awc_ids = sorted(set(awc_sector_map.keys()) | set(by_awc.keys()))

    for awc_id in all_awc_ids:
        sector_id = awc_sector_map.get(awc_id, "UNKNOWN")
        rows = by_awc.get(awc_id, [])

        # Trailing 90-day rows for valid rate, digit heaping, and copy-paste detection
        rows_90d = [m for m in rows if cutoff_90d <= _get_attr(m, "measurement_date") <= reference_date]
        trailing_90d_count = len(rows_90d)

        if trailing_90d_count > 0:
            valid_count = sum(1 for m in rows_90d if _get_attr(m, "quality_status") == QualityStatus.VALID.value)
            valid_rate_pct = round(100.0 * valid_count / trailing_90d_count, 2)

            heaped_count = sum(
                1 for m in rows_90d if round((float(_get_attr(m, "weight_kg")) * 10.0) % 5.0) == 0
            )
            digit_heaping_pct = round(100.0 * heaped_count / trailing_90d_count, 2)
        else:
            valid_rate_pct = 100.0
            digit_heaping_pct = 0.0

        digit_heaping_alert = trailing_90d_count >= 10 and digit_heaping_pct > 40.0

        # Copy-paste streak rate across consecutive monthly visits per child in this AWC
        by_child: dict[str, list[Any]] = defaultdict(list)
        for m in rows_90d:
            by_child[_get_attr(m, "pseudonym_id")].append(m)

        pair_checks = 0
        copy_paste_hits = 0
        for child_rows in by_child.values():
            ordered = sorted(child_rows, key=lambda x: _get_attr(x, "measurement_date"))
            for prev_m, curr_m in zip(ordered, ordered[1:]):
                pair_checks += 1
                w0, w1 = _get_attr(prev_m, "weight_kg"), _get_attr(curr_m, "weight_kg")
                h0, h1 = _get_attr(prev_m, "height_cm"), _get_attr(curr_m, "height_cm")
                if (
                    w0 is not None
                    and w1 is not None
                    and h0 is not None
                    and h1 is not None
                    and abs(float(w0) - float(w1)) < 1e-6
                    and abs(float(h0) - float(h1)) < 1e-6
                ):
                    copy_paste_hits += 1

        copy_paste_rate_pct = round(100.0 * copy_paste_hits / pair_checks, 2) if pair_checks > 0 else 0.0

        # Scale-drift detector: trailing 30d mean WHZ vs prior 31-180d baseline (and sector peer)
        recent_30d_whz = [
            float(_get_attr(m, "whz"))
            for m in rows
            if cutoff_30d <= _get_attr(m, "measurement_date") <= reference_date
            and _get_attr(m, "quality_status") == QualityStatus.VALID.value
            and _get_attr(m, "whz") is not None
        ]
        baseline_whz = [
            float(_get_attr(m, "whz"))
            for m in rows
            if cutoff_180d <= _get_attr(m, "measurement_date") < cutoff_30d
            and _get_attr(m, "quality_status") == QualityStatus.VALID.value
            and _get_attr(m, "whz") is not None
        ]

        mean_whz_shift: float | None = None
        scale_drift_alert = False
        if len(recent_30d_whz) >= 5 and len(baseline_whz) >= 5:
            recent_mean = sum(recent_30d_whz) / len(recent_30d_whz)
            baseline_mean = sum(baseline_whz) / len(baseline_whz)
            self_shift = recent_mean - baseline_mean
            peer_shift = recent_mean - sector_mean_whz.get(sector_id, baseline_mean)
            mean_whz_shift = round(self_shift, 3)
            scale_drift_alert = abs(self_shift) >= 0.40 and abs(peer_shift) >= 0.25

        # Composite 0-100 quality score
        heaping_penalty = max(0.0, digit_heaping_pct - 25.0) * 0.45 + (10.0 if digit_heaping_alert else 0.0)
        drift_penalty = 20.0 if scale_drift_alert else 0.0
        copy_paste_penalty = copy_paste_rate_pct * 0.30
        raw_score = valid_rate_pct - heaping_penalty - drift_penalty - copy_paste_penalty
        quality_score = round(max(0.0, min(100.0, raw_score)), 2)

        results.append(
            AwcQualityScoreResult(
                awc_id=awc_id,
                sector_id=sector_id,
                computed_date=reference_date,
                quality_score=quality_score,
                digit_heaping_pct=digit_heaping_pct,
                digit_heaping_alert=digit_heaping_alert,
                scale_drift_alert=scale_drift_alert,
                mean_whz_shift=mean_whz_shift,
                trailing_90d_count=trailing_90d_count,
                trailing_30d_count=len(recent_30d_whz),
                valid_rate_pct=valid_rate_pct,
                copy_paste_rate_pct=copy_paste_rate_pct,
            )
        )

    return results
