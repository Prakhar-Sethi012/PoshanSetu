from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.clinical.longitudinal_trends import PostDischargeContext, PriorClinicalVisit


@dataclass(frozen=True)
class LongitudinalPriors:
    prior_visits: list[PriorClinicalVisit] = field(default_factory=list)
    prior_weights_and_whz: list[tuple[date, float, float | None]] = field(
        default_factory=list
    )
    birth_weight_kg: float | None = None
    maternal_hb_g_dl: float | None = None
    awc_quality_score: float = 85.0
    prior_missed_followups: int = 0
    prior_nrc_discharge_flag: int = 0
    post_discharge: PostDischargeContext | None = None


async def load_longitudinal_priors(
    db: AsyncSession,
    *,
    pseudonym_id: str,
    awc_id: str,
    before_date: date,
) -> LongitudinalPriors:
    """Load non-PII longitudinal clinical, birth, maternal, case, and AWC priors from DB."""
    meas_rows = (
        await db.execute(
            text(
                """
                SELECT measurement_date, weight_kg, height_cm, whz, muac_cm
                FROM clinical_core.measurements
                WHERE pseudonym_id = :pid
                  AND quality_status = 'VALID'
                  AND measurement_date < :before_date
                ORDER BY measurement_date DESC, ingested_at DESC
                LIMIT 6
                """
            ),
            {"pid": pseudonym_id, "before_date": before_date},
        )
    ).mappings().all()

    ordered_meas = list(reversed(meas_rows))
    prior_visits = [
        PriorClinicalVisit(
            measurement_date=r["measurement_date"],
            weight_kg=float(r["weight_kg"]),
            height_cm=float(r["height_cm"]) if r["height_cm"] is not None else None,
            whz=float(r["whz"]) if r["whz"] is not None else None,
            muac_cm=float(r["muac_cm"]) if r["muac_cm"] is not None else None,
        )
        for r in ordered_meas
        if r["weight_kg"] is not None
    ]
    prior_weights_and_whz = [
        (v.measurement_date, v.weight_kg, v.whz) for v in prior_visits
    ]

    birth_row = (
        await db.execute(
            text(
                """
                SELECT birth_weight_kg
                FROM clinical_core.birth_records
                WHERE child_pseudonym_id = :pid
                ORDER BY delivery_date DESC, created_at DESC
                LIMIT 1
                """
            ),
            {"pid": pseudonym_id},
        )
    ).mappings().first()
    birth_weight_kg = (
        float(birth_row["birth_weight_kg"])
        if birth_row and birth_row["birth_weight_kg"] is not None
        else None
    )

    maternal_row = (
        await db.execute(
            text(
                """
                SELECT mp.hb_g_dl
                FROM clinical_core.maternal_profiles mp
                JOIN clinical_core.mother_child_links mcl
                  ON mcl.mother_pseudonym_id = mp.mother_pseudonym_id
                WHERE mcl.child_pseudonym_id = :pid
                ORDER BY mp.updated_at DESC
                LIMIT 1
                """
            ),
            {"pid": pseudonym_id},
        )
    ).mappings().first()
    maternal_hb_g_dl = (
        float(maternal_row["hb_g_dl"])
        if maternal_row and maternal_row["hb_g_dl"] is not None
        else None
    )

    awc_row = (
        await db.execute(
            text(
                """
                SELECT quality_score
                FROM clinical_core.awc_quality_scores
                WHERE awc_id = :awc_id
                ORDER BY computed_date DESC
                LIMIT 1
                """
            ),
            {"awc_id": awc_id},
        )
    ).mappings().first()
    awc_quality_score = (
        float(awc_row["quality_score"])
        if awc_row and awc_row["quality_score"] is not None
        else 85.0
    )

    case_rows = (
        await db.execute(
            text(
                """
                SELECT status, escalation_level, discharge_weight_kg, target_weight_kg, created_at
                FROM clinical_core.cases
                WHERE pseudonym_id = :pid
                ORDER BY created_at DESC
                LIMIT 10
                """
            ),
            {"pid": pseudonym_id},
        )
    ).mappings().all()

    prior_missed_followups = sum(
        1 for c in case_rows if int(c["escalation_level"] or 0) > 0
    )
    prior_nrc_discharge_flag = (
        1
        if any(
            c["status"] in {"POST_DISCHARGE_FOLLOWUP", "CLOSED"}
            and c["discharge_weight_kg"] is not None
            for c in case_rows
        )
        else 0
    )

    post_discharge: PostDischargeContext | None = None
    active_post = next(
        (
            c
            for c in case_rows
            if c["status"] == "POST_DISCHARGE_FOLLOWUP"
            and c["discharge_weight_kg"] is not None
        ),
        None,
    )
    if active_post is not None:
        discharge_dt = (
            active_post["created_at"].date()
            if hasattr(active_post["created_at"], "date")
            else before_date
        )
        post_discharge = PostDischargeContext(
            discharge_date=discharge_dt,
            discharge_weight_kg=float(active_post["discharge_weight_kg"]),
            target_weight_kg=(
                float(active_post["target_weight_kg"])
                if active_post["target_weight_kg"] is not None
                else None
            ),
        )

    return LongitudinalPriors(
        prior_visits=prior_visits,
        prior_weights_and_whz=prior_weights_and_whz,
        birth_weight_kg=birth_weight_kg,
        maternal_hb_g_dl=maternal_hb_g_dl,
        awc_quality_score=awc_quality_score,
        prior_missed_followups=prior_missed_followups,
        prior_nrc_discharge_flag=prior_nrc_discharge_flag,
        post_discharge=post_discharge,
    )


async def sync_tier2_ml_mode_from_db(db: AsyncSession | None) -> str:
    """Synchronize cached Tier-2 ML mode from durable system_runtime_config when present."""
    import json
    from app.ml_ranker.scorer import get_tier2_mode, set_tier2_mode

    if db is None or not hasattr(db, "execute"):
        return get_tier2_mode()

    row = (
        await db.execute(
            text(
                """
                SELECT value_json
                FROM clinical_core.system_runtime_config
                WHERE config_key = 'tier2_ml_mode'
                """
            )
        )
    ).first()
    if row and row[0] is not None:
        raw = row[0]
        if isinstance(raw, str):
            raw = json.loads(raw)
        mode_val = raw.get("mode") if isinstance(raw, dict) else None
        if mode_val in {"off", "shadow_only", "active"}:
            set_tier2_mode(mode_val)
            return str(mode_val)
    return get_tier2_mode()


async def persist_tier2_ml_mode(
    db: AsyncSession,
    *,
    mode: str,
    updated_by: str,
    updated_at: datetime,
) -> None:
    """Persist Tier-2 ML mode into clinical_core.system_runtime_config."""
    import json

    await db.execute(
        text(
            """
            INSERT INTO clinical_core.system_runtime_config (
                config_key, value_json, updated_by, updated_at
            ) VALUES (
                'tier2_ml_mode', CAST(:val_json AS jsonb), :updated_by, :updated_at
            )
            ON CONFLICT (config_key) DO UPDATE SET
                value_json = EXCLUDED.value_json,
                updated_by = EXCLUDED.updated_by,
                updated_at = EXCLUDED.updated_at
            """
        ),
        {
            "val_json": json.dumps({"mode": mode}),
            "updated_by": updated_by,
            "updated_at": updated_at,
        },
    )
