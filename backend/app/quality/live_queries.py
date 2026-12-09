from __future__ import annotations

from datetime import date, timedelta
from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.identity.lgd_registry import get_lgd_hierarchy_map
from app.quality.centre_analytics import AwcQualityScoreResult, compute_awc_quality_scores
from app.shared.auth_stub import Principal, apply_rls_context, set_system_rls_context
from app.shared.enums import Role


def _scoped_lgd_awcs(principal: Principal) -> dict[str, str]:
    """Return canonical {awc_id: sector_id} map permitted for principal's jurisdiction."""
    lgd_map = get_lgd_hierarchy_map()
    scoped: dict[str, str] = {}
    for awc_id, entry in lgd_map.items():
        if principal.role == Role.AWW and entry.awc_id != principal.awc_id:
            continue
        if principal.role == Role.ASHA and entry.village_lgd_code != principal.village_lgd_code:
            continue
        if principal.role == Role.SUPERVISOR and entry.sector_id != principal.sector_id:
            continue
        if principal.role == Role.CDPO and entry.block_id != principal.block_id:
            continue
        if principal.role == Role.PHC_MO and entry.phc_id != principal.phc_id:
            continue
        if principal.role == Role.DPO and principal.district_id and entry.district_id != principal.district_id:
            continue
        scoped[awc_id] = entry.sector_id
    return scoped


async def query_live_awc_quality_scores(
    db: AsyncSession,
    principal: Principal,
    reference_date: date,
) -> list[AwcQualityScoreResult]:
    """Query live RLS-scoped PostgreSQL measurements & AWC quality scores (zero PII)."""
    cutoff_180d = reference_date - timedelta(days=180)
    params: dict[str, Any] = {"cutoff_180d": cutoff_180d, "reference_date": reference_date}

    extra_ben_filter = ""
    if principal.role == Role.DPO:
        await set_system_rls_context(db)
        if principal.district_id:
            extra_ben_filter = "AND b.district_id = :district_id"
            params["district_id"] = principal.district_id
    else:
        await apply_rls_context(db, principal)

    meas_rows = (
        await db.execute(
            text(
                f"""
                SELECT m.awc_id, m.pseudonym_id, m.measurement_date,
                       m.weight_kg, m.height_cm, m.whz, m.quality_status,
                       b.sector_id
                FROM clinical_core.measurements m
                JOIN clinical_core.beneficiaries b ON b.pseudonym_id = m.pseudonym_id
                WHERE b.merged_into_pseudonym_id IS NULL
                  AND m.measurement_date >= :cutoff_180d
                  AND m.measurement_date <= :reference_date
                  {extra_ben_filter}
                """
            ),
            params,
        )
    ).mappings().all()

    meas_dicts = [dict(r) for r in meas_rows]
    meas_awc_sectors = {
        str(r["awc_id"]): str(r["sector_id"])
        for r in meas_dicts
        if r.get("awc_id") and r.get("sector_id")
    }

    computed_by_awc: dict[str, AwcQualityScoreResult] = {}
    if meas_dicts:
        for res in compute_awc_quality_scores(
            measurements=meas_dicts,
            awc_sector_map=meas_awc_sectors,
            reference_date=reference_date,
        ):
            computed_by_awc[res.awc_id] = res

    # Also check pre-computed clinical_core.awc_quality_scores scoped to principal
    scoped_map = _scoped_lgd_awcs(principal)
    if principal.role == Role.DPO and principal.district_id and principal.district_id != "GDC":
        scoped_map = {}
    dir_filter = ""
    dir_params: dict[str, Any] = {}
    if principal.role == Role.AWW and principal.awc_id:
        dir_filter = "WHERE d.awc_id = :dir_scope"
        dir_params["dir_scope"] = principal.awc_id
    elif principal.role == Role.ASHA and principal.village_lgd_code:
        dir_filter = "WHERE d.village_lgd_code = :dir_scope"
        dir_params["dir_scope"] = principal.village_lgd_code
    elif principal.role == Role.SUPERVISOR and principal.sector_id:
        dir_filter = "WHERE d.sector_id = :dir_scope"
        dir_params["dir_scope"] = principal.sector_id
    elif principal.role == Role.CDPO and principal.block_id:
        dir_filter = "WHERE d.block_id = :dir_scope"
        dir_params["dir_scope"] = principal.block_id
    elif principal.role == Role.PHC_MO and principal.phc_id:
        dir_filter = "WHERE d.phc_id = :dir_scope"
        dir_params["dir_scope"] = principal.phc_id
    elif principal.role == Role.DPO and principal.district_id:
        dir_filter = "WHERE d.district_id = :dir_scope"
        dir_params["dir_scope"] = principal.district_id
    dir_rows = (
        await db.execute(
            text(f"SELECT d.awc_id, d.sector_id FROM clinical_core.awc_directory d {dir_filter}"),
            dir_params,
        )
    ).mappings().all()
    for drow in dir_rows:
        scoped_map[str(drow["awc_id"])] = str(drow["sector_id"])
    score_rows = (
        await db.execute(
            text(
                """
                SELECT DISTINCT ON (awc_id)
                       awc_id, sector_id, computed_date, quality_score,
                       digit_heaping_pct, digit_heaping_alert, scale_drift_alert, mean_whz_shift
                FROM clinical_core.awc_quality_scores
                ORDER BY awc_id, computed_date DESC
                """
            )
        )
    ).mappings().all()

    for row in score_rows:
        awc_id = str(row["awc_id"])
        if awc_id in computed_by_awc:
            continue
        if awc_id not in scoped_map and awc_id not in meas_awc_sectors:
            continue
        computed_by_awc[awc_id] = AwcQualityScoreResult(
            awc_id=awc_id,
            sector_id=str(row["sector_id"]),
            computed_date=row["computed_date"],
            quality_score=float(row["quality_score"]),
            digit_heaping_pct=float(row["digit_heaping_pct"]),
            digit_heaping_alert=bool(row["digit_heaping_alert"]),
            scale_drift_alert=bool(row["scale_drift_alert"]),
            mean_whz_shift=(
                float(row["mean_whz_shift"]) if row["mean_whz_shift"] is not None else None
            ),
        )

    return [computed_by_awc[k] for k in sorted(computed_by_awc.keys())]
