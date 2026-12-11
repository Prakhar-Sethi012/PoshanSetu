from __future__ import annotations

from collections import defaultdict
from datetime import date, timedelta
import statistics
from typing import Any

from fastapi import HTTPException
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.analytics.district_summary import DistrictSummaryKPI
from app.analytics.supply_forecast import BlockSupplyForecast, build_block_supply_forecast
from app.identity.lgd_registry import get_lgd_hierarchy_map
from app.oversight.service import awcs_in_principal_scope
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
    if principal.role == Role.CDPO:
        if not principal.block_id:
            return "1 = 0", params
        params["scope_block_id"] = principal.block_id
        return "b.merged_into_pseudonym_id IS NULL AND b.block_id = :scope_block_id", params
    if principal.role == Role.SUPERVISOR:
        if not principal.sector_id:
            return "1 = 0", params
        params["scope_sector_id"] = principal.sector_id
        return "b.merged_into_pseudonym_id IS NULL AND b.sector_id = :scope_sector_id", params
    if principal.role == Role.AWW:
        if not principal.awc_id:
            return "1 = 0", params
        params["scope_awc_id"] = principal.awc_id
        return "b.merged_into_pseudonym_id IS NULL AND b.awc_id = :scope_awc_id", params
    if principal.role == Role.ASHA:
        if not principal.village_lgd_code:
            return "1 = 0", params
        params["scope_village"] = principal.village_lgd_code
        return "b.merged_into_pseudonym_id IS NULL AND b.village_lgd_code = :scope_village", params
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
    *,
    awc_id: str | None = None,
) -> list[BlockSupplyForecast]:
    """Compute 30-day RUTF, F-75/F-100, and IFA supply forecast per block (or single AWC) from live PostgreSQL."""
    cleaned_awc = awc_id.strip() if awc_id and awc_id.strip() else None
    if cleaned_awc is not None:
        scoped_awcs = await awcs_in_principal_scope(db, principal)
        if scoped_awcs is not None and cleaned_awc not in scoped_awcs:
            raise HTTPException(status_code=403, detail="Requested AWC is outside your scope")

    where_sql, params = await _prepare_scope(db, principal)
    qparams = dict(params)
    if cleaned_awc is not None:
        where_sql = f"{where_sql} AND b.awc_id = :filter_awc_id"
        qparams["filter_awc_id"] = cleaned_awc

    block_names = {
        entry.block_id: entry.block_name
        for entry in get_lgd_hierarchy_map().values()
    }

    if cleaned_awc is not None:
        awc_name = (
            await db.scalar(
                text("SELECT awc_name FROM clinical_core.awc_directory WHERE awc_id = :awc_id"),
                {"awc_id": cleaned_awc},
            )
        ) or (
            get_lgd_hierarchy_map().get(cleaned_awc).awc_name
            if cleaned_awc in get_lgd_hierarchy_map()
            else cleaned_awc
        )
        present_targets = [cleaned_awc]
        block_names[cleaned_awc] = f"{cleaned_awc} — {awc_name}" if awc_name != cleaned_awc else cleaned_awc
    else:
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
                qparams,
            )
        ).all()
        if not present_blocks:
            return []
        present_targets = sorted(str(b) for b in present_blocks)

    group_col = "b.awc_id" if cleaned_awc is not None else "b.block_id"

    eval_rows = (
        await db.execute(
            text(
                f"""
                SELECT DISTINCT ON (ev.pseudonym_id)
                       {group_col} AS target_id,
                       ev.tier1_flags_json
                FROM clinical_core.clinical_evaluations ev
                JOIN clinical_core.beneficiaries b ON b.pseudonym_id = ev.pseudonym_id
                WHERE {where_sql}
                ORDER BY ev.pseudonym_id, ev.evaluated_at DESC
                """
            ),
            qparams,
        )
    ).mappings().all()

    uncomp_sam: dict[str, int] = defaultdict(int)
    comp_sam: dict[str, int] = defaultdict(int)
    for row in eval_rows:
        tgt = str(row["target_id"])
        flags = _parse_flags(row["tier1_flags_json"])
        if ClinicalFlag.SAM_COMPLICATED.value in flags:
            comp_sam[tgt] += 1
        elif ClinicalFlag.SAM_UNCOMPLICATED.value in flags:
            uncomp_sam[tgt] += 1

    mat_rows = (
        await db.execute(
            text(
                f"""
                SELECT {group_col} AS target_id, mp.hb_g_dl
                FROM clinical_core.maternal_profiles mp
                JOIN clinical_core.beneficiaries b ON b.pseudonym_id = mp.mother_pseudonym_id
                WHERE {where_sql}
                  AND mp.hb_g_dl IS NOT NULL
                """
            ),
            qparams,
        )
    ).mappings().all()

    anaemic_pw: dict[str, int] = defaultdict(int)
    severe_anaemic_pw: dict[str, int] = defaultdict(int)
    for row in mat_rows:
        tgt = str(row["target_id"])
        hb = float(row["hb_g_dl"])
        if hb < 7.0:
            severe_anaemic_pw[tgt] += 1
            anaemic_pw[tgt] += 1
        elif hb < 11.0:
            anaemic_pw[tgt] += 1

    stock_by_target: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))
    on_order_by_target: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))

    if cleaned_awc is not None:
        stock_rows = (
            await db.execute(
                text(
                    """
                    SELECT DISTINCT ON (sl.item_type)
                           sl.scope_id AS target_id,
                           sl.item_type,
                           sl.balance_after
                    FROM clinical_core.stock_ledger sl
                    WHERE sl.scope_type = 'AWC'
                      AND sl.scope_id = :filter_awc_id
                      AND sl.item_type IN ('RUTF', 'IFA', 'F75_F100', 'ORS_ZINC')
                    ORDER BY sl.item_type, sl.recorded_at DESC, sl.entry_id DESC
                    """
                ),
                {"filter_awc_id": cleaned_awc},
            )
        ).mappings().all()
        order_rows = (
            await db.execute(
                text(
                    """
                    SELECT so.scope_id AS target_id,
                           so.item_type,
                           SUM(GREATEST(0, so.requested_qty - so.received_qty))::int AS open_qty
                    FROM clinical_core.stock_orders so
                    WHERE so.scope_type = 'AWC'
                      AND so.scope_id = :filter_awc_id
                      AND so.status IN ('ORDERED', 'PARTIAL')
                      AND so.item_type IN ('RUTF', 'IFA', 'F75_F100', 'ORS_ZINC')
                    GROUP BY 1, 2
                    """
                ),
                {"filter_awc_id": cleaned_awc},
            )
        ).mappings().all()
    else:
        stock_rows = (
            await db.execute(
                text(
                    f"""
                    WITH awc_blocks AS (
                        SELECT DISTINCT b.awc_id, b.block_id
                        FROM clinical_core.beneficiaries b
                        WHERE {where_sql}
                    ),
                    latest_ledger AS (
                        SELECT DISTINCT ON (sl.scope_type, sl.scope_id, sl.item_type)
                               sl.scope_type,
                               sl.scope_id,
                               sl.item_type,
                               sl.balance_after
                        FROM clinical_core.stock_ledger sl
                        WHERE sl.item_type IN ('RUTF', 'IFA', 'F75_F100', 'ORS_ZINC')
                        ORDER BY sl.scope_type, sl.scope_id, sl.item_type, sl.recorded_at DESC, sl.entry_id DESC
                    )
                    SELECT
                        CASE
                            WHEN ll.scope_type = 'BLOCK' THEN ll.scope_id
                            ELSE ab.block_id
                        END AS target_id,
                        ll.item_type,
                        ll.balance_after
                    FROM latest_ledger ll
                    LEFT JOIN awc_blocks ab
                      ON ll.scope_type = 'AWC' AND ll.scope_id = ab.awc_id
                    WHERE (ll.scope_type = 'BLOCK' AND ll.scope_id = ANY(:block_ids))
                       OR (ll.scope_type = 'AWC' AND ab.block_id IS NOT NULL)
                    """
                ),
                {**qparams, "block_ids": present_targets},
            )
        ).mappings().all()
        order_rows = (
            await db.execute(
                text(
                    f"""
                    WITH awc_blocks AS (
                        SELECT DISTINCT b.awc_id, b.block_id
                        FROM clinical_core.beneficiaries b
                        WHERE {where_sql}
                    )
                    SELECT
                        CASE
                            WHEN so.scope_type = 'BLOCK' THEN so.scope_id
                            ELSE ab.block_id
                        END AS target_id,
                        so.item_type,
                        SUM(GREATEST(0, so.requested_qty - so.received_qty))::int AS open_qty
                    FROM clinical_core.stock_orders so
                    LEFT JOIN awc_blocks ab
                      ON so.scope_type = 'AWC' AND so.scope_id = ab.awc_id
                    WHERE so.status IN ('ORDERED', 'PARTIAL')
                      AND so.item_type IN ('RUTF', 'IFA', 'F75_F100', 'ORS_ZINC')
                      AND (
                          (so.scope_type = 'BLOCK' AND so.scope_id = ANY(:block_ids))
                          OR (so.scope_type = 'AWC' AND ab.block_id IS NOT NULL)
                      )
                    GROUP BY 1, 2
                    """
                ),
                {**qparams, "block_ids": present_targets},
            )
        ).mappings().all()

    for srow in stock_rows:
        tgt = str(srow["target_id"])
        item_type = str(srow["item_type"])
        stock_by_target[tgt][item_type] += int(srow["balance_after"] or 0)

    for orow in order_rows:
        tgt = str(orow["target_id"])
        item_type = str(orow["item_type"])
        on_order_by_target[tgt][item_type] += int(orow["open_qty"] or 0)

    forecasts: list[BlockSupplyForecast] = []
    for tgt_id in present_targets:
        tgt_stock = stock_by_target[tgt_id]
        forecasts.append(
            build_block_supply_forecast(
                block_id=tgt_id,
                block_name=block_names.get(tgt_id, tgt_id),
                uncomplicated_sam_count=uncomp_sam[tgt_id],
                complicated_sam_count=comp_sam[tgt_id],
                anaemic_pw_count=anaemic_pw[tgt_id],
                severe_anaemic_pw_count=severe_anaemic_pw[tgt_id],
                current_rutf_stock=tgt_stock.get("RUTF", 0),
                current_ifa_stock=tgt_stock.get("IFA", 0),
                current_f75_f100_stock=tgt_stock.get("F75_F100", 0),
                current_ors_zinc_stock=tgt_stock.get("ORS_ZINC", 0),
                on_order_by_item=dict(on_order_by_target[tgt_id]),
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


def _shift_month(year: int, month: int, delta: int) -> tuple[str, date, date]:
    """Return ('YYYY-MM', first_day, next_month_first_day) shifted by delta months."""
    total = year * 12 + (month - 1) + delta
    y, m_zero = divmod(total, 12)
    m = m_zero + 1
    start = date(y, m, 1)
    ny, nm_zero = divmod(total + 1, 12)
    end = date(ny, nm_zero + 1, 1)
    return f"{y:04d}-{m:02d}", start, end


async def query_centre_scorecards(
    db: AsyncSession,
    principal: Principal,
    *,
    month: str | None = None,
    awc_id: str | None = None,
) -> list[dict[str, Any]]:
    """Aggregate server-side centre scorecards (growth, cases, handovers, quality, 3-month trend), weakest-first."""
    where_sql, params = await _prepare_scope(db, principal)
    now = get_now()
    if month:
        y_str, m_str = month.split("-")
        sel_year, sel_month = int(y_str), int(m_str)
    else:
        sel_year, sel_month = now.year, now.month

    month_specs = [
        _shift_month(sel_year, sel_month, -2),
        _shift_month(sel_year, sel_month, -1),
        _shift_month(sel_year, sel_month, 0),
    ]
    target_label, target_start, target_end = month_specs[-1]
    trend_start = month_specs[0][1]

    awc_filter_sql = "AND b.awc_id = :filter_awc_id" if awc_id else ""
    qparams = {
        **params,
        "trend_start": trend_start,
        "target_start": target_start,
        "target_end": target_end,
    }
    if awc_id:
        qparams["filter_awc_id"] = awc_id

    awc_rows = (
        await db.execute(
            text(
                f"""
                SELECT DISTINCT b.awc_id, b.sector_id, b.block_id
                FROM clinical_core.beneficiaries b
                WHERE {where_sql}
                  {awc_filter_sql}
                ORDER BY b.awc_id ASC
                """
            ),
            qparams,
        )
    ).mappings().all()

    if not awc_rows:
        return []

    awc_ids = [str(r["awc_id"]) for r in awc_rows]
    meta_by_awc = {
        str(r["awc_id"]): {
            "sector_id": str(r["sector_id"]),
            "block_id": str(r["block_id"]),
        }
        for r in awc_rows
    }
    qparams["awc_ids"] = awc_ids

    # 1. Growth monitoring & clinical flags across the 3-month window
    meas_rows = (
        await db.execute(
            text(
                """
                SELECT m.awc_id,
                       to_char(m.measurement_date, 'YYYY-MM') AS ym,
                       m.quality_status,
                       ev.tier1_flags_json
                FROM clinical_core.measurements m
                LEFT JOIN LATERAL (
                    SELECT ev.tier1_flags_json
                    FROM clinical_core.clinical_evaluations ev
                    WHERE ev.measurement_id = m.measurement_id
                    ORDER BY ev.evaluated_at DESC
                    LIMIT 1
                ) ev ON TRUE
                WHERE m.awc_id = ANY(:awc_ids)
                  AND m.measurement_date >= :trend_start
                  AND m.measurement_date < :target_end
                """
            ),
            qparams,
        )
    ).mappings().all()

    gm_stats: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))
    trend_meas: dict[tuple[str, str], dict[str, int]] = defaultdict(lambda: defaultdict(int))
    for r in meas_rows:
        a = str(r["awc_id"])
        ym = str(r["ym"])
        flags = _parse_flags(r["tier1_flags_json"])
        is_sam = (
            ClinicalFlag.SAM_UNCOMPLICATED.value in flags
            or ClinicalFlag.SAM_COMPLICATED.value in flags
        )
        is_mam = ClinicalFlag.MAM.value in flags
        trend_meas[(a, ym)]["measured_count"] += 1
        if is_sam:
            trend_meas[(a, ym)]["sam_count"] += 1
        if ym == target_label:
            gm_stats[a]["measured_count"] += 1
            if str(r["quality_status"]) == "VALID":
                gm_stats[a]["valid_count"] += 1
            else:
                gm_stats[a]["flagged_count"] += 1
            if is_sam:
                gm_stats[a]["sam_count"] += 1
            if is_mam:
                gm_stats[a]["mam_count"] += 1

    # 2. Cases breakdown
    case_rows = (
        await db.execute(
            text(
                """
                SELECT c.awc_id, c.status, COUNT(*) AS cnt
                FROM clinical_core.cases c
                WHERE c.awc_id = ANY(:awc_ids)
                GROUP BY c.awc_id, c.status
                """
            ),
            qparams,
        )
    ).mappings().all()
    case_stats: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))
    for r in case_rows:
        a = str(r["awc_id"])
        st = str(r["status"])
        cnt = int(r["cnt"])
        if st in {"FLAGGED", "PENDING_REMEASURE", "CONFIRMED_CASE", "IN_FOLLOWUP"}:
            case_stats[a]["open_cases"] += cnt
        elif st in {"REFERRED", "ARRIVED_VERIFIED"}:
            case_stats[a]["referred_cases"] += cnt
        elif st == "IN_NRC_CARE":
            case_stats[a]["in_nrc_cases"] += cnt
        elif st == "POST_DISCHARGE_FOLLOWUP":
            case_stats[a]["discharged_cases"] += cnt
        elif st.startswith("CLOSED_"):
            case_stats[a]["closed_cases"] += cnt

    # 3. Handovers across 3-month window
    ho_rows = (
        await db.execute(
            text(
                """
                SELECT h.awc_id,
                       to_char(h.initiated_at, 'YYYY-MM') AS ym,
                       h.status,
                       h.flagged_for_review
                FROM clinical_core.handover_events h
                WHERE h.awc_id = ANY(:awc_ids)
                  AND h.initiated_at >= :trend_start
                  AND h.initiated_at < :target_end
                """
            ),
            qparams,
        )
    ).mappings().all()
    ho_stats: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))
    trend_ho: dict[tuple[str, str], int] = defaultdict(int)
    for r in ho_rows:
        a = str(r["awc_id"])
        ym = str(r["ym"])
        st = str(r["status"])
        is_confirmed = st in {"VERIFIED_COMPLETED", "VERIFIED_BY_ASHA_COSIGN"}
        if is_confirmed:
            trend_ho[(a, ym)] += 1
        if ym == target_label:
            ho_stats[a]["total_handovers"] += 1
            if is_confirmed:
                ho_stats[a]["confirmed_count"] += 1
            elif st == "DISPUTED":
                ho_stats[a]["disputed_count"] += 1
            elif st == "FALLBACK_COMPLETED":
                ho_stats[a]["fallback_completed_count"] += 1
            if bool(r["flagged_for_review"]) or st == "FLAGGED_FOR_REVIEW":
                ho_stats[a]["flagged_for_review_count"] += 1

    # 4. Quality scores, supervision visits, open grievances & fraud alerts
    qual_rows = (
        await db.execute(
            text(
                """
                SELECT DISTINCT ON (q.awc_id) q.awc_id, q.quality_score
                FROM clinical_core.awc_quality_scores q
                WHERE q.awc_id = ANY(:awc_ids)
                ORDER BY q.awc_id, q.computed_date DESC
                """
            ),
            qparams,
        )
    ).mappings().all()
    qual_map = {str(r["awc_id"]): float(r["quality_score"]) for r in qual_rows}

    sup_rows = (
        await db.execute(
            text(
                """
                SELECT DISTINCT ON (sv.awc_id) sv.awc_id, sv.score_pct
                FROM clinical_core.supervision_visits sv
                WHERE sv.awc_id = ANY(:awc_ids)
                  AND sv.visited_at >= :target_start
                  AND sv.visited_at < :target_end
                ORDER BY sv.awc_id, sv.visited_at DESC
                """
            ),
            qparams,
        )
    ).mappings().all()
    sup_map = {str(r["awc_id"]): int(r["score_pct"]) for r in sup_rows}

    grv_rows = (
        await db.execute(
            text(
                """
                SELECT g.awc_id, COUNT(*) AS cnt
                FROM clinical_core.grievance_tickets g
                WHERE g.awc_id = ANY(:awc_ids)
                  AND g.status != 'RESOLVED'
                GROUP BY g.awc_id
                """
            ),
            qparams,
        )
    ).mappings().all()
    grv_map = {str(r["awc_id"]): int(r["cnt"]) for r in grv_rows}

    frd_rows = (
        await db.execute(
            text(
                """
                SELECT f.awc_id, COUNT(*) AS cnt
                FROM clinical_core.handover_anticollusion_alerts f
                WHERE f.awc_id = ANY(:awc_ids)
                  AND f.status = 'OPEN'
                GROUP BY f.awc_id
                """
            ),
            qparams,
        )
    ).mappings().all()
    frd_map = {str(r["awc_id"]): int(r["cnt"]) for r in frd_rows}

    scorecards: list[dict[str, Any]] = []
    for a in awc_ids:
        gm = gm_stats[a]
        cs = case_stats[a]
        ho = ho_stats[a]
        if a in qual_map:
            q_score = qual_map[a]
        elif gm["measured_count"] > 0:
            q_score = round(100.0 * gm["valid_count"] / gm["measured_count"], 1)
        else:
            q_score = 100.0

        trend = [
            {
                "month": ym_label,
                "measured_count": trend_meas[(a, ym_label)]["measured_count"],
                "confirmed_rations": trend_ho[(a, ym_label)],
                "sam_count": trend_meas[(a, ym_label)]["sam_count"],
            }
            for ym_label, _, _ in month_specs
        ]
        open_grv = grv_map.get(a, 0)
        open_frd = frd_map.get(a, 0)
        scorecards.append(
            {
                "awc_id": a,
                "sector_id": meta_by_awc[a]["sector_id"],
                "block_id": meta_by_awc[a]["block_id"],
                "month": target_label,
                "measured_count": gm["measured_count"],
                "valid_count": gm["valid_count"],
                "flagged_count": gm["flagged_count"],
                "sam_count": gm["sam_count"],
                "mam_count": gm["mam_count"],
                "open_cases": cs["open_cases"],
                "referred_cases": cs["referred_cases"],
                "in_nrc_cases": cs["in_nrc_cases"],
                "discharged_cases": cs["discharged_cases"],
                "closed_cases": cs["closed_cases"],
                "total_handovers": ho["total_handovers"],
                "confirmed_count": ho["confirmed_count"],
                "disputed_count": ho["disputed_count"],
                "flagged_for_review_count": ho["flagged_for_review_count"],
                "fallback_completed_count": ho["fallback_completed_count"],
                "quality_score": q_score,
                "visited_this_month": a in sup_map,
                "last_visit_score_pct": sup_map.get(a),
                "open_grievances_count": open_grv,
                "open_fraud_alerts_count": open_frd,
                "trend": trend,
            }
        )

    scorecards.sort(
        key=lambda x: (
            x["quality_score"],
            -(x["open_grievances_count"] + x["open_fraud_alerts_count"] + x["open_cases"]),
            x["awc_id"],
        )
    )
    return scorecards


async def query_accountability_kpis(
    db: AsyncSession,
    principal: Principal,
    *,
    days: int = 30,
) -> dict[str, Any]:
    """Compute aggregate accountability KPIs from clinical_core.cases (zero PII)."""
    where_sql, params = await _prepare_scope(db, principal)
    now = get_now()
    qparams = dict(params)
    window_sql = ""
    if days > 0:
        qparams["cutoff_ts"] = now - timedelta(days=days)
        window_sql = "AND c.created_at >= :cutoff_ts"

    rows = (
        await db.execute(
            text(
                f"""
                SELECT c.status,
                       c.care_level,
                       c.created_at,
                       c.acknowledged_at,
                       c.arrival_verified_at,
                       c.sla_due_at,
                       c.escalation_level,
                       c.closed_at,
                       c.nrc_facility_id,
                       c.nrc_admission_date
                FROM clinical_core.cases c
                JOIN clinical_core.beneficiaries b ON b.pseudonym_id = c.pseudonym_id
                WHERE {where_sql}
                  {window_sql}
                """
            ),
            qparams,
        )
    ).mappings().all()

    total_cases = len(rows)
    acknowledged_count = sum(1 for r in rows if r["acknowledged_at"] is not None)
    ack_rate_pct = (
        round(100.0 * acknowledged_count / total_cases, 1) if total_cases > 0 else 0.0
    )

    action_hours = [
        max(0.0, (r["acknowledged_at"] - r["created_at"]).total_seconds() / 3600.0)
        for r in rows
        if r["acknowledged_at"] is not None and r["created_at"] is not None
    ]
    avg_time_to_action_hours = (
        round(sum(action_hours) / len(action_hours), 1) if action_hours else 0.0
    )
    median_time_to_action_hours = (
        round(statistics.median(action_hours), 1) if action_hours else 0.0
    )

    referred_statuses = {
        "REFERRED",
        "ARRIVED_VERIFIED",
        "IN_NRC_CARE",
        "POST_DISCHARGE_FOLLOWUP",
    }
    referred_rows = [
        r
        for r in rows
        if (
            str(r["status"]) in referred_statuses
            or str(r["care_level"]) == "EXPRESS_LANE_NRC"
            or r["nrc_facility_id"] is not None
            or r["nrc_admission_date"] is not None
            or r["arrival_verified_at"] is not None
        )
    ]
    referred_total = len(referred_rows)
    arrivals_verified = sum(
        1 for r in referred_rows if r["arrival_verified_at"] is not None
    )
    referral_arrival_rate_pct = (
        round(100.0 * arrivals_verified / referred_total, 1)
        if referred_total > 0
        else 0.0
    )

    overdue_or_escalated = [
        r
        for r in rows
        if (r["sla_due_at"] is not None and now > r["sla_due_at"])
        or int(r["escalation_level"] or 0) > 0
    ]
    overdue_unacted_count = sum(
        1
        for r in rows
        if (
            r["sla_due_at"] is not None
            and now > r["sla_due_at"]
            and r["acknowledged_at"] is None
            and r["closed_at"] is None
            and int(r["escalation_level"] or 0) == 0
        )
    )
    sla_compliant_count = sum(
        1
        for r in overdue_or_escalated
        if (
            (r["acknowledged_at"] is not None and r["sla_due_at"] is not None and r["acknowledged_at"] <= r["sla_due_at"])
            or (r["closed_at"] is not None and r["sla_due_at"] is not None and r["closed_at"] <= r["sla_due_at"])
            or int(r["escalation_level"] or 0) > 0
        )
    )
    sla_escalation_compliance_pct = (
        round(100.0 * sla_compliant_count / len(overdue_or_escalated), 1)
        if overdue_or_escalated
        else 100.0
    )

    return {
        "window_days": days,
        "scope_level": principal.role.value,
        "computed_at": now.isoformat(),
        "total_cases": total_cases,
        "acknowledged_count": acknowledged_count,
        "ack_rate_pct": ack_rate_pct,
        "avg_time_to_action_hours": avg_time_to_action_hours,
        "median_time_to_action_hours": median_time_to_action_hours,
        "referred_total": referred_total,
        "arrivals_verified": arrivals_verified,
        "referral_arrival_rate_pct": referral_arrival_rate_pct,
        "overdue_unacted_count": overdue_unacted_count,
        "sla_escalation_compliance_pct": sla_escalation_compliance_pct,
    }
