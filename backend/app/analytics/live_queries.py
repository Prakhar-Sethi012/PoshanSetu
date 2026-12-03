from __future__ import annotations

from collections import defaultdict
from datetime import date
from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.analytics.district_summary import DistrictSummaryKPI
from app.analytics.supply_forecast import BlockSupplyForecast, build_block_supply_forecast
from app.identity.lgd_registry import get_lgd_hierarchy_map
from app.quality.live_queries import query_live_awc_quality_scores
from app.shared.auth_stub import Principal, apply_rls_context, set_system_rls_context
from app.shared.clock import get_now
from app.shared.enums import (
    ClinicalFlag,
    GADCHIROLI_SEVERE_WASTING_TARGET_PCT,
    GADCHIROLI_WASTING_TARGET_PCT,
    LBW_THRESHOLD_KG,
    QualityStatus,
    Role,
)

_CHILD_ONLY_FILTER_SQL = """
  b.dob >= :child_min_dob
  AND COALESCE(b.source_child_ref, '') NOT LIKE 'MTH-%'
  AND COALESCE(b.source_child_ref, '') NOT LIKE 'MOTHER%'
  AND COALESCE(b.source_child_ref, '') NOT LIKE 'HOOK-PW-%'
  AND NOT EXISTS (
      SELECT 1
      FROM clinical_core.maternal_profiles mp
      WHERE mp.mother_pseudonym_id = b.pseudonym_id
  )
  AND NOT EXISTS (
      SELECT 1
      FROM clinical_core.mother_child_links mcl
      WHERE mcl.mother_pseudonym_id = b.pseudonym_id
  )
"""


def _child_min_dob(ref_date: date) -> date:
    try:
        return ref_date.replace(year=ref_date.year - 6)
    except ValueError:
        return ref_date.replace(year=ref_date.year - 6, day=28)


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
    child_min_dob = _child_min_dob(ref_date)
    where_sql, params = await _prepare_scope(db, principal)
    child_params = {**params, "child_min_dob": child_min_dob}

    total_children = int(
        (
            await db.scalar(
                text(
                    f"""
                    SELECT COUNT(*)
                    FROM clinical_core.beneficiaries b
                    WHERE {where_sql}
                      AND {_CHILD_ONLY_FILTER_SQL}
                    """
                ),
                child_params,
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
        forecasts.append(
            build_block_supply_forecast(
                block_id=blk_id,
                block_name=block_names.get(blk_id, blk_id),
                uncomplicated_sam_count=uncomp_sam[blk_id],
                complicated_sam_count=comp_sam[blk_id],
                anaemic_pw_count=anaemic_pw[blk_id],
                severe_anaemic_pw_count=severe_anaemic_pw[blk_id],
                current_rutf_stock=0,
                current_ifa_stock=0,
            )
        )
    return forecasts


async def query_nfhs_benchmarks(
    db: AsyncSession,
    principal: Principal,
) -> dict[str, Any]:
    """Compare live district/block wasting prevalence against NFHS-5 Gadchiroli & national baselines."""
    summary = await query_live_district_summary(db, principal)
    return {
        "district_id": summary.district_id,
        "computed_at": summary.computed_at.isoformat(),
        "total_children": summary.total_children,
        "sam_count": summary.sam_count,
        "mam_count": summary.mam_count,
        "live_wasting_pct": summary.wasting_pct,
        "live_severe_wasting_pct": summary.severe_wasting_pct,
        "nfhs5_gadchiroli_wasting_pct": GADCHIROLI_WASTING_TARGET_PCT,
        "nfhs5_gadchiroli_severe_wasting_pct": GADCHIROLI_SEVERE_WASTING_TARGET_PCT,
        "nfhs5_maharashtra_wasting_pct": 25.6,
        "nfhs5_maharashtra_severe_wasting_pct": 10.9,
        "nfhs5_india_wasting_pct": 19.3,
        "nfhs5_india_severe_wasting_pct": 7.7,
        "wasting_delta_vs_gadchiroli_pp": round(
            summary.wasting_pct - GADCHIROLI_WASTING_TARGET_PCT, 2
        ),
        "severe_wasting_delta_vs_gadchiroli_pp": round(
            summary.severe_wasting_pct - GADCHIROLI_SEVERE_WASTING_TARGET_PCT, 2
        ),
    }


async def query_random_audit_sample(
    db: AsyncSession,
    principal: Principal,
    *,
    sample_size: int = 10,
    block_id: str | None = None,
) -> dict[str, Any]:
    """Select an unflagged NORMAL child audit sample (zero PII) for false-negative review."""
    now = get_now()
    ref_date = now.date()
    where_sql, params = await _prepare_scope(db, principal)
    query_params: dict[str, Any] = {
        **params,
        "child_min_dob": _child_min_dob(ref_date),
        "audit_seed": ref_date.isoformat(),
        "sample_size": sample_size,
    }
    block_filter_sql = ""
    if block_id:
        block_filter_sql = "AND b.block_id = :filter_block_id"
        query_params["filter_block_id"] = block_id

    rows = (
        await db.execute(
            text(
                f"""
                WITH latest_meas AS (
                    SELECT DISTINCT ON (m.pseudonym_id)
                           m.measurement_id, m.pseudonym_id, m.awc_id,
                           m.measurement_date, m.whz, m.waz, m.haz, m.quality_status
                    FROM clinical_core.measurements m
                    ORDER BY m.pseudonym_id, m.measurement_date DESC, m.ingested_at DESC
                ),
                latest_eval AS (
                    SELECT DISTINCT ON (ev.measurement_id)
                           ev.measurement_id, ev.care_level, ev.tier1_flags_json, ev.requires_express_lane
                    FROM clinical_core.clinical_evaluations ev
                    ORDER BY ev.measurement_id, ev.evaluated_at DESC
                )
                SELECT b.pseudonym_id, lm.awc_id, b.village_lgd_code,
                       b.sector_id, b.block_id,
                       lm.measurement_id, lm.measurement_date,
                       lm.whz, lm.waz, lm.haz,
                       le.care_level, lm.quality_status
                FROM clinical_core.beneficiaries b
                JOIN latest_meas lm ON lm.pseudonym_id = b.pseudonym_id
                JOIN latest_eval le ON le.measurement_id = lm.measurement_id
                WHERE {where_sql}
                  AND {_CHILD_ONLY_FILTER_SQL}
                  {block_filter_sql}
                  AND lm.quality_status = 'VALID'
                  AND le.care_level = 'ROUTINE_AWC'
                  AND le.requires_express_lane = FALSE
                  AND (
                      le.tier1_flags_json = CAST('["NORMAL"]' AS jsonb)
                      OR jsonb_array_length(le.tier1_flags_json) = 0
                  )
                  AND NOT EXISTS (
                      SELECT 1 FROM clinical_core.quality_flags qf
                      WHERE qf.measurement_id = lm.measurement_id
                  )
                  AND NOT EXISTS (
                      SELECT 1 FROM clinical_core.cases c
                      WHERE c.pseudonym_id = b.pseudonym_id
                        AND c.status NOT IN (
                            'DISCHARGED_RECOVERED',
                            'CLOSED_RECOVERED',
                            'CLOSED_MIGRATED_OUT',
                            'CLOSED_DUPLICATE'
                        )
                  )
                ORDER BY md5(b.pseudonym_id || :audit_seed), lm.measurement_date DESC
                LIMIT :sample_size
                """
            ),
            query_params,
        )
    ).mappings().all()

    items = [
        {
            "pseudonym_id": str(r["pseudonym_id"]),
            "awc_id": str(r["awc_id"]),
            "village_lgd_code": str(r["village_lgd_code"]),
            "sector_id": str(r["sector_id"]),
            "block_id": str(r["block_id"]),
            "measurement_id": str(r["measurement_id"]),
            "measurement_date": r["measurement_date"].isoformat(),
            "whz": float(r["whz"]) if r["whz"] is not None else None,
            "waz": float(r["waz"]) if r["waz"] is not None else None,
            "haz": float(r["haz"]) if r["haz"] is not None else None,
            "care_level": str(r["care_level"]),
            "quality_status": str(r["quality_status"]),
        }
        for r in rows
    ]
    return {
        "computed_at": now.isoformat(),
        "requested_sample_size": sample_size,
        "sample_size": len(items),
        "criteria": "NORMAL_VALID_UNFLAGGED",
        "items": items,
    }
