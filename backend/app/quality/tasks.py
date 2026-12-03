from __future__ import annotations

import asyncio
from datetime import date, timedelta
from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.celery_app import celery_app
from app.quality.centre_analytics import compute_awc_quality_scores
from app.shared.auth_stub import set_system_rls_context
from app.shared.clock import get_now
from app.shared.db import AsyncSessionLocal, engine


async def run_nightly_quality_analytics(
    db: AsyncSession,
    reference_date: date | None = None,
) -> dict[str, Any]:
    """Compute nightly AWC quality scores over 180-day window and upsert into awc_quality_scores."""
    await set_system_rls_context(db)
    ref_date = reference_date or get_now().date()
    cutoff_180d = ref_date - timedelta(days=180)

    rows = (
        await db.execute(
            text(
                """
                SELECT m.awc_id, m.pseudonym_id, m.measurement_date,
                       m.weight_kg, m.height_cm, m.whz, m.quality_status,
                       b.sector_id
                FROM clinical_core.measurements m
                JOIN clinical_core.beneficiaries b ON b.pseudonym_id = m.pseudonym_id
                WHERE b.merged_into_pseudonym_id IS NULL
                  AND m.measurement_date >= :cutoff_180d
                  AND m.measurement_date <= :ref_date
                """
            ),
            {"cutoff_180d": cutoff_180d, "ref_date": ref_date},
        )
    ).mappings().all()

    meas_dicts = [dict(r) for r in rows]
    awc_sector_map = {
        str(r["awc_id"]): str(r["sector_id"])
        for r in meas_dicts
        if r.get("awc_id") and r.get("sector_id")
    }

    scores = (
        compute_awc_quality_scores(
            measurements=meas_dicts,
            awc_sector_map=awc_sector_map,
            reference_date=ref_date,
        )
        if meas_dicts
        else []
    )

    date_tag = ref_date.strftime("%Y%m%d")
    for res in scores:
        score_id = f"AQS-{res.awc_id}-{date_tag}"
        await db.execute(
            text(
                """
                INSERT INTO clinical_core.awc_quality_scores (
                    score_id, awc_id, sector_id, computed_date, quality_score,
                    digit_heaping_pct, digit_heaping_alert, scale_drift_alert, mean_whz_shift
                ) VALUES (
                    :score_id, :awc_id, :sector_id, :computed_date, :quality_score,
                    :digit_heaping_pct, :digit_heaping_alert, :scale_drift_alert, :mean_whz_shift
                )
                ON CONFLICT (score_id) DO UPDATE SET
                    sector_id = EXCLUDED.sector_id,
                    computed_date = EXCLUDED.computed_date,
                    quality_score = EXCLUDED.quality_score,
                    digit_heaping_pct = EXCLUDED.digit_heaping_pct,
                    digit_heaping_alert = EXCLUDED.digit_heaping_alert,
                    scale_drift_alert = EXCLUDED.scale_drift_alert,
                    mean_whz_shift = EXCLUDED.mean_whz_shift
                """
            ),
            {
                "score_id": score_id,
                "awc_id": res.awc_id,
                "sector_id": res.sector_id,
                "computed_date": ref_date,
                "quality_score": res.quality_score,
                "digit_heaping_pct": res.digit_heaping_pct,
                "digit_heaping_alert": res.digit_heaping_alert,
                "scale_drift_alert": res.scale_drift_alert,
                "mean_whz_shift": res.mean_whz_shift,
            },
        )

    await db.commit()
    return {
        "computed_date": ref_date.isoformat(),
        "awcs_scored": len(scores),
        "scale_drift_alerts": sum(1 for s in scores if s.scale_drift_alert),
        "digit_heaping_alerts": sum(1 for s in scores if s.digit_heaping_alert),
    }


async def _run_with_db(coro_fn, *args) -> dict[str, Any]:
    try:
        async with AsyncSessionLocal() as db:
            return await coro_fn(db, *args)
    finally:
        await engine.dispose()


@celery_app.task(name="app.quality.tasks.compute_nightly_awc_quality_scores")
def compute_nightly_awc_quality_scores() -> dict[str, Any]:
    return asyncio.run(_run_with_db(run_nightly_quality_analytics))
