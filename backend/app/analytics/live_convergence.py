from __future__ import annotations

from datetime import date

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.analytics.convergence import (
    AwcVisitRecord,
    CrossPortalConvergenceResponse,
    RchSharedEvent,
    detect_cross_portal_dropoffs,
)
from app.cases.intake import _load_awc_hierarchy_map
from app.ml_ranker.features import estimate_distance_to_phc_km
from app.shared.auth_stub import Principal, set_system_rls_context
from app.shared.clock import get_now
from app.shared.enums import Role


async def query_live_cross_portal_dropoffs(
    db: AsyncSession,
    principal: Principal,
    *,
    awc_id: str | None = None,
    reference_date: date | None = None,
) -> CrossPortalConvergenceResponse:
    """Query live RCH maternal/birth events against frontline follow-ups."""
    ref_date = reference_date or get_now().date()
    await set_system_rls_context(db)
    hierarchy = _load_awc_hierarchy_map()

    def _awc_in_scope(candidate_awc: str, village: str | None = None) -> bool:
        if awc_id and candidate_awc != awc_id:
            return False
        sec, blk, phc = hierarchy.get(candidate_awc, ("GDC-SEC-01", "GDC-BLK-01", "PHC-GDC-01"))
        if principal.role == Role.AWW:
            return candidate_awc == principal.awc_id
        if principal.role == Role.ASHA:
            return (village or "") == principal.village_lgd_code
        if principal.role == Role.SUPERVISOR:
            return sec == principal.sector_id
        if principal.role == Role.CDPO:
            return blk == principal.block_id
        if principal.role == Role.PHC_MO:
            return phc == principal.phc_id
        return True

    maternal_rows = (
        await db.execute(
            text(
                """
                SELECT mother_pseudonym_id, awc_id, village_lgd_code, hb_g_dl,
                       hypertension_flag, updated_at
                FROM clinical_core.maternal_profiles
                WHERE (hb_g_dl < 9.0 OR hypertension_flag IS TRUE)
                ORDER BY updated_at DESC
                LIMIT 500
                """
            )
        )
    ).mappings().all()
    birth_rows = (
        await db.execute(
            text(
                """
                SELECT child_pseudonym_id, awc_id, delivery_date, birth_weight_kg,
                       gestational_age_weeks
                FROM clinical_core.birth_records
                WHERE child_pseudonym_id IS NOT NULL
                  AND (birth_weight_kg < 2.5 OR gestational_age_weeks < 37)
                ORDER BY delivery_date DESC
                LIMIT 500
                """
            )
        )
    ).mappings().all()

    rch_events: list[RchSharedEvent] = []
    tracked_pids: set[str] = set()
    for row in maternal_rows:
        maternal_awc = str(row["awc_id"])
        village = str(row["village_lgd_code"])
        if not _awc_in_scope(maternal_awc, village):
            continue
        pseudonym_id = str(row["mother_pseudonym_id"])
        tracked_pids.add(pseudonym_id)
        updated_at = row["updated_at"]
        event_date = updated_at.date() if hasattr(updated_at, "date") else ref_date
        hb = float(row["hb_g_dl"]) if row["hb_g_dl"] is not None else None
        rch_events.append(
            RchSharedEvent(
                pseudonym_id=pseudonym_id,
                awc_id=maternal_awc,
                event_type="RCH_ANC_SEVERE_ANAEMIA" if hb is not None and hb < 7.0 else "RCH_ANC_HIGH_RISK",
                event_date=event_date,
                hb_g_dl=hb,
                distance_to_phc_km=estimate_distance_to_phc_km(village),
            )
        )

    for row in birth_rows:
        birth_awc = str(row["awc_id"])
        if not _awc_in_scope(birth_awc):
            continue
        pseudonym_id = str(row["child_pseudonym_id"])
        tracked_pids.add(pseudonym_id)
        birth_weight = float(row["birth_weight_kg"])
        gestational_weeks = (
            int(row["gestational_age_weeks"])
            if row["gestational_age_weeks"] is not None
            else None
        )
        rch_events.append(
            RchSharedEvent(
                pseudonym_id=pseudonym_id,
                awc_id=birth_awc,
                event_type="RCH_DELIVERY_LBW" if birth_weight < 2.5 else "RCH_DELIVERY_PRETERM",
                event_date=row["delivery_date"],
                birth_weight_kg=birth_weight,
                gestational_weeks=gestational_weeks,
                distance_to_phc_km=5.0,
            )
        )

    awc_visits: list[AwcVisitRecord] = []
    if tracked_pids:
        pids = list(tracked_pids)
        measurement_rows = (
            await db.execute(
                text(
                    """
                    SELECT pseudonym_id, awc_id, measurement_date
                    FROM clinical_core.measurements
                    WHERE pseudonym_id = ANY(:pids)
                    """
                ),
                {"pids": pids},
            )
        ).mappings().all()
        for row in measurement_rows:
            awc_visits.append(
                AwcVisitRecord(
                    pseudonym_id=str(row["pseudonym_id"]),
                    awc_id=str(row["awc_id"]),
                    visit_date=row["measurement_date"],
                    visit_type="AWC_MEASUREMENT",
                )
            )
        asha_rows = (
            await db.execute(
                text(
                    """
                    SELECT pseudonym_id, awc_id, COALESCE(completed_at::date, due_date) AS vdate
                    FROM clinical_core.asha_visits
                    WHERE pseudonym_id = ANY(:pids)
                      AND status IN ('COMPLETED', 'REFERRED_PHC')
                    """
                ),
                {"pids": pids},
            )
        ).mappings().all()
        for row in asha_rows:
            awc_visits.append(
                AwcVisitRecord(
                    pseudonym_id=str(row["pseudonym_id"]),
                    awc_id=str(row["awc_id"]),
                    visit_date=row["vdate"],
                    visit_type="ASHA_VISIT",
                )
            )
        anc_rows = (
            await db.execute(
                text(
                    """
                    SELECT mother_pseudonym_id, awc_id, visit_date
                    FROM clinical_core.maternal_anc_visits
                    WHERE mother_pseudonym_id = ANY(:pids)
                    """
                ),
                {"pids": pids},
            )
        ).mappings().all()
        for row in anc_rows:
            awc_visits.append(
                AwcVisitRecord(
                    pseudonym_id=str(row["mother_pseudonym_id"]),
                    awc_id=str(row["awc_id"]),
                    visit_date=row["visit_date"],
                    visit_type="MATERNAL_ANC_VISIT",
                )
            )

    return detect_cross_portal_dropoffs(rch_events, awc_visits, reference_date=ref_date)
