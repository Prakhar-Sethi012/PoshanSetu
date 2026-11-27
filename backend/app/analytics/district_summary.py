from __future__ import annotations

from datetime import datetime
from pydantic import BaseModel

from app.quality.centre_analytics import compute_awc_quality_scores
from app.shared.clock import get_now
from app.shared.enums import ClinicalFlag, LBW_THRESHOLD_KG, QualityStatus
from scripts.seed_gadchiroli import GadchiroliDataset


class DistrictSummaryKPI(BaseModel):
    computed_at: datetime
    district_id: str
    total_children: int
    total_measurements: int
    valid_measurements: int
    biv_flagged_count: int
    sam_count: int
    mam_count: int
    wasting_pct: float
    severe_wasting_pct: float
    express_lane_count: int
    lbw_watchlist_count: int
    pw_severe_anaemia_count: int
    mean_awc_quality_score: float
    scale_drift_alerts: int
    digit_heaping_alerts: int


def compute_district_summary(dataset: GadchiroliDataset) -> DistrictSummaryKPI:
    """Pure KPI aggregator over the Gadchiroli cohort (zero SQL)."""
    awc_sector_map = {a.awc_id: a.sector_id for a in dataset.awcs}
    awc_scores = compute_awc_quality_scores(
        measurements=dataset.measurements,
        awc_sector_map=awc_sector_map,
        reference_date=dataset.reference_date,
    )

    valid_measurements = sum(
        1 for m in dataset.measurements if m.quality_status == QualityStatus.VALID.value
    )
    biv_flagged = sum(
        1 for m in dataset.measurements if m.quality_status == QualityStatus.FLAGGED_BIV.value
    )

    sam_count = sum(
        1
        for ev in dataset.clinical_evaluations
        if (
            ClinicalFlag.SAM_UNCOMPLICATED.value in ev.tier1_flags
            or ClinicalFlag.SAM_COMPLICATED.value in ev.tier1_flags
        )
    )
    mam_count = sum(
        1 for ev in dataset.clinical_evaluations if ClinicalFlag.MAM.value in ev.tier1_flags
    )
    express_lane_count = sum(
        1 for ev in dataset.clinical_evaluations if ev.requires_express_lane
    )
    lbw_watchlist_count = sum(
        1 for br in dataset.birth_records if br.birth_weight_kg < LBW_THRESHOLD_KG
    )
    pw_severe_anaemia_count = sum(
        1 for mp in dataset.maternal_profiles if mp.hb_g_dl < 7.0
    )

    mean_awc_score = round(
        sum(s.quality_score for s in awc_scores) / max(1, len(awc_scores)), 2
    )
    scale_drift_alerts = sum(1 for s in awc_scores if s.scale_drift_alert)
    digit_heaping_alerts = sum(1 for s in awc_scores if s.digit_heaping_alert)

    return DistrictSummaryKPI(
        computed_at=get_now(),
        district_id="GDC",
        total_children=len(dataset.children),
        total_measurements=len(dataset.measurements),
        valid_measurements=valid_measurements,
        biv_flagged_count=biv_flagged,
        sam_count=sam_count,
        mam_count=mam_count,
        wasting_pct=float(dataset.metadata["empirical_wasting_pct"]),
        severe_wasting_pct=float(dataset.metadata["empirical_severe_wasting_pct"]),
        express_lane_count=express_lane_count,
        lbw_watchlist_count=lbw_watchlist_count,
        pw_severe_anaemia_count=pw_severe_anaemia_count,
        mean_awc_quality_score=mean_awc_score,
        scale_drift_alerts=scale_drift_alerts,
        digit_heaping_alerts=digit_heaping_alerts,
    )
