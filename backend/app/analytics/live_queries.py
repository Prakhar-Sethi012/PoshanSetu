from __future__ import annotations

from collections import defaultdict
from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.analytics.district_summary import DistrictSummaryKPI
from app.analytics.supply_forecast import BlockSupplyForecast
from app.identity.lgd_registry import get_lgd_hierarchy_map
from app.quality.live_queries import query_live_awc_quality_scores
from app.shared.auth_stub import Principal, apply_rls_context, set_system_rls_context
from app.shared.clock import get_now
from app.shared.enums import ClinicalFlag, LBW_THRESHOLD_KG, QualityStatus, Role


def _parse_flags(raw: Any) -> list[str]:
    if isinstance(raw, list):
        return [str(x) for x in raw]
    return []


async def _prepare_scope(db: AsyncSession, principal: Principal) -> tuple[str, dict[str, Any]]:
    params: dict[str, Any] = {}
    if principal.role == Role.DPO:
        await set_system_rls_context(db)
        if principal.district_id:
            params["district_id"] = principal.district_id
            return "b.merged_into_pseudonym_id IS NULL AND b.district_id = :district_id", params
        return "b.merged_into_pseudonym_id IS NULL", params

    await apply_rls_context(db, principal)
    return "b.merged_into_pseudonym_id IS NULL", params


async def query_live_district_summary(
    db: AsyncSession,
    principal: Principal,
) -> DistrictSummaryKPI:
    """Compute live RLS-scoped KPI summary directly from clinical_core PostgreSQL tables."""
    now = get_now()
    ref_date = now.date()
    where_sql, params = await _prepare_scope(db, principal)

    total_children = int(
        (
            await db.scalar(
                text(
                    f"""
                    SELECT COUNT(*)
                    FROM clinical_core.beneficiaries b
                    WHERE {where_sql}
                    """
                ),
                params,
            )
        )
        or 0
    )

    meas_agg = (
        await db.execute(
            text(
                f"""
                SELECT
                    COUNT(*)::int AS total_measurements,
                    COUNT(*) FILTER (WHERE m.quality_status = :valid_status)::int AS valid_measurements,
                    COUNT(*) FILTER (WHERE m.quality_status = :biv_status)::int AS biv_flagged_count
                FROM clinical_core.measurements m
                JOIN clinical_core.beneficiaries b ON b.pseudonym_id = m.pseudonym_id
                WHERE {where_sql}
                """
            ),
            {
                **params,
                "valid_status": QualityStatus.VALID.value,
                "biv_status": QualityStatus.FLAGGED_BIV.value,
            },
        )
    ).mappings().one()

    latest_whz_agg = (
        await db.execute(
            text(
                f"""
                WITH latest_whz AS (
                    SELECT DISTINCT ON (m.pseudonym_id)
                           m.pseudonym_id,
                           m.whz
                    FROM clinical_core.measurements m
                    JOIN clinical_core.beneficiaries b ON b.pseudonym_id = m.pseudonym_id
                    WHERE {where_sql}
                      AND m.quality_status = :valid_status
                      AND m.whz IS NOT NULL
                    ORDER BY m.pseudonym_id, m.measurement_date DESC, m.ingested_at DESC
                )
                SELECT
                    COUNT(*)::int AS whz_total,
                    COUNT(*) FILTER (WHERE whz < -2.0)::int AS wasted,
                    COUNT(*) FILTER (WHERE whz < -3.0)::int AS severely_wasted
                FROM latest_whz
                """
            ),
            {**params, "valid_status": QualityStatus.VALID.value},
        )
    ).mappings().one()

    whz_total = int(latest_whz_agg["whz_total"] or 0)
    wasting_pct = round(100.0 * int(latest_whz_agg["wasted"] or 0) / whz_total, 2) if whz_total > 0 else 0.0
    severe_wasting_pct = (
        round(100.0 * int(latest_whz_agg["severely_wasted"] or 0) / whz_total, 2)
        if whz_total > 0
        else 0.0
    )

    eval_rows = (
        await db.execute(
            text(
                f"""
                SELECT DISTINCT ON (ev.pseudonym_id)
                       ev.pseudonym_id,
                       ev.tier1_flags_json,
                       ev.requires_express_lane
                FROM clinical_core.clinical_evaluations ev
                JOIN clinical_core.beneficiaries b ON b.pseudonym_id = ev.pseudonym_id
                WHERE {where_sql}
                ORDER BY ev.pseudonym_id, ev.evaluated_at DESC
                """
            ),
            params,
        )
    ).mappings().all()

    sam_count = 0
    mam_count = 0
    express_lane_count = 0
    for row in eval_rows:
        flags = _parse_flags(row["tier1_flags_json"])
        if (
            ClinicalFlag.SAM_UNCOMPLICATED.value in flags
            or ClinicalFlag.SAM_COMPLICATED.value in flags
        ):
            sam_count += 1
        if ClinicalFlag.MAM.value in flags:
            mam_count += 1
        if bool(row["requires_express_lane"]):
            express_lane_count += 1

    lbw_watchlist_count = int(
        (
            await db.scalar(
                text(
                    f"""
                    SELECT COUNT(*)
                    FROM clinical_core.birth_records br
                    JOIN clinical_core.beneficiaries b ON b.pseudonym_id = br.child_pseudonym_id
                    WHERE {where_sql}
                      AND br.birth_weight_kg < :lbw_threshold
                    """
                ),
                {**params, "lbw_threshold": LBW_THRESHOLD_KG},
            )
        )
        or 0
    )

    pw_severe_anaemia_count = int(
        (
            await db.scalar(
                text(
                    f"""
                    SELECT COUNT(*)
                    FROM clinical_core.maternal_profiles mp
                    JOIN clinical_core.beneficiaries b ON b.pseudonym_id = mp.mother_pseudonym_id
                    WHERE {where_sql}
                      AND mp.hb_g_dl IS NOT NULL
                      AND mp.hb_g_dl < 7.0
                    """
                ),
                params,
            )
        )
        or 0
    )

    awc_scores = await query_live_awc_quality_scores(db, principal, ref_date)
    mean_awc_score = (
        round(sum(s.quality_score for s in awc_scores) / len(awc_scores), 2)
        if awc_scores
        else 0.0
    )
    scale_drift_alerts = sum(1 for s in awc_scores if s.scale_drift_alert)
    digit_heaping_alerts = sum(1 for s in awc_scores if s.digit_heaping_alert)

    return DistrictSummaryKPI(
        computed_at=now,
        district_id=principal.district_id or "GDC",
        total_children=total_children,
        total_measurements=int(meas_agg["total_measurements"] or 0),
        valid_measurements=int(meas_agg["valid_measurements"] or 0),
        biv_flagged_count=int(meas_agg["biv_flagged_count"] or 0),
        sam_count=sam_count,
        mam_count=mam_count,
        wasting_pct=wasting_pct,
        severe_wasting_pct=severe_wasting_pct,
        express_lane_count=express_lane_count,
        lbw_watchlist_count=lbw_watchlist_count,
        pw_severe_anaemia_count=pw_severe_anaemia_count,
        mean_awc_quality_score=mean_awc_score,
        scale_drift_alerts=scale_drift_alerts,
        digit_heaping_alerts=digit_heaping_alerts,
    )


async def query_live_supply_forecast(
    db: AsyncSession,
    principal: Principal,
) -> list[BlockSupplyForecast]:
    """Compute 30-day RUTF, F-75/F-100, and IFA supply forecast per block from live PostgreSQL."""
    where_sql, params = await _prepare_scope(db, principal)
    block_names = {
        entry.block_id: entry.block_name
        for entry in get_lgd_hierarchy_map().values()
    }

    present_blocks = (
        await db.scalars(
            text(
                f"""
                SELECT DISTINCT b.block_id
                FROM clinical_core.beneficiaries b
                WHERE {where_sql}
                ORDER BY b.block_id ASC
                """
            ),
            params,
        )
    ).all()

    if not present_blocks:
        return []

    eval_rows = (
        await db.execute(
            text(
                f"""
                SELECT DISTINCT ON (ev.pseudonym_id)
                       b.block_id,
                       ev.tier1_flags_json
                FROM clinical_core.clinical_evaluations ev
                JOIN clinical_core.beneficiaries b ON b.pseudonym_id = ev.pseudonym_id
                WHERE {where_sql}
                ORDER BY ev.pseudonym_id, ev.evaluated_at DESC
                """
            ),
            params,
        )
    ).mappings().all()

    uncomp_sam: dict[str, int] = defaultdict(int)
    comp_sam: dict[str, int] = defaultdict(int)
    for row in eval_rows:
        blk = str(row["block_id"])
        flags = _parse_flags(row["tier1_flags_json"])
        if ClinicalFlag.SAM_COMPLICATED.value in flags:
            comp_sam[blk] += 1
        elif ClinicalFlag.SAM_UNCOMPLICATED.value in flags:
            uncomp_sam[blk] += 1

    mat_rows = (
        await db.execute(
            text(
                f"""
                SELECT b.block_id, mp.hb_g_dl
                FROM clinical_core.maternal_profiles mp
                JOIN clinical_core.beneficiaries b ON b.pseudonym_id = mp.mother_pseudonym_id
                WHERE {where_sql}
                  AND mp.hb_g_dl IS NOT NULL
                """
            ),
            params,
        )
    ).mappings().all()

    anaemic_pw: dict[str, int] = defaultdict(int)
    severe_anaemic_pw: dict[str, int] = defaultdict(int)
    for row in mat_rows:
        blk = str(row["block_id"])
        hb = float(row["hb_g_dl"])
        if hb < 7.0:
            severe_anaemic_pw[blk] += 1
            anaemic_pw[blk] += 1
        elif hb < 11.0:
            anaemic_pw[blk] += 1

    forecasts: list[BlockSupplyForecast] = []
    for blk_id in sorted(str(b) for b in present_blocks):
        u_sam = uncomp_sam[blk_id]
        c_sam = comp_sam[blk_id]
        a_pw = anaemic_pw[blk_id]
        sev_pw = severe_anaemic_pw[blk_id]

        rutf_30d = u_sam * 75
        f75_30d = c_sam * 40
        ifa_30d = (a_pw - sev_pw) * 30 + sev_pw * 60

        forecasts.append(
            BlockSupplyForecast(
                block_id=blk_id,
                block_name=block_names.get(blk_id, blk_id),
                uncomplicated_sam_count=u_sam,
                complicated_sam_count=c_sam,
                anaemic_pw_count=a_pw,
                rutf_sachets_30d=rutf_30d,
                f75_f100_packets_30d=f75_30d,
                ifa_tablets_30d=ifa_30d,
                current_rutf_stock=0,
                current_ifa_stock=0,
                rutf_days_of_stock=0.0 if rutf_30d > 0 else 999.0,
                ifa_days_of_stock=0.0 if ifa_30d > 0 else 999.0,
                rutf_stockout_alert=rutf_30d > 0,
                ifa_stockout_alert=ifa_30d > 0,
            )
        )
    return forecasts
