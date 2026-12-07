"""Idempotently seed Phase 4 governance, incentives, and immunization fixtures."""

import asyncio
from datetime import date, datetime, timedelta, timezone
import json
from uuid import NAMESPACE_URL, uuid5

from sqlalchemy import text

from app.shared.auth_stub import set_system_rls_context
from app.shared.db import AsyncSessionLocal

BLOCK_ID = "BLK-GDC-01"
DISTRICT_ID = "GDC"
AWC_DEFAULTS = {
    "AWC-GDC-001": ("Aheri Central AWC", "538401", "GDC-SEC-01", "PHC-GDC-01"),
    "AWC-GDC-002": ("Aheri Pada AWC", "538402", "GDC-SEC-01", "PHC-GDC-01"),
    "AWC-GDC-003": ("Mulchera AWC", "538403", "GDC-SEC-02", "PHC-GDC-02"),
}


async def _seed_awc_directory(db) -> None:
    rows = (
        await db.execute(
            text(
                """
                SELECT awc_id,
                       max(village_lgd_code) AS village_lgd_code,
                       max(sector_id) AS sector_id,
                       max(block_id) AS block_id,
                       max(phc_id) AS phc_id,
                       max(district_id) AS district_id
                FROM (
                    SELECT awc_id, village_lgd_code, sector_id, block_id, phc_id, district_id
                    FROM clinical_core.users
                    WHERE awc_id IS NOT NULL
                      AND (district_id = :district_id OR block_id = :block_id)
                    UNION ALL
                    SELECT awc_id, village_lgd_code, sector_id, block_id,
                           NULL::text AS phc_id, district_id
                    FROM clinical_core.beneficiaries
                    WHERE awc_id IS NOT NULL
                      AND (district_id = :district_id OR block_id = :block_id)
                ) seeded_awcs
                GROUP BY awc_id
                """
            ),
            {"district_id": DISTRICT_ID, "block_id": BLOCK_ID},
        )
    ).mappings().all()
    awcs = {
        row["awc_id"]: {
            "village_lgd_code": row["village_lgd_code"],
            "sector_id": row["sector_id"],
            "block_id": row["block_id"] or BLOCK_ID,
            "phc_id": row["phc_id"],
            "district_id": row["district_id"] or DISTRICT_ID,
        }
        for row in rows
    }
    for awc_id, (_name, village, sector, phc) in AWC_DEFAULTS.items():
        awcs[awc_id] = {
            "village_lgd_code": village,
            "sector_id": sector,
            "block_id": BLOCK_ID,
            "phc_id": phc,
            "district_id": DISTRICT_ID,
        }

    for awc_id, location in awcs.items():
        name = AWC_DEFAULTS.get(awc_id, (f"Gadchiroli AWC {awc_id}", "", "", ""))[0]
        await db.execute(
            text(
                """
                INSERT INTO clinical_core.awc_directory (
                    awc_id, awc_name, village_lgd_code, sector_id, block_id,
                    phc_id, district_id, is_active, updated_at
                ) VALUES (
                    :awc_id, :awc_name, :village_lgd_code, :sector_id, :block_id,
                    :phc_id, :district_id, true, now()
                )
                ON CONFLICT (awc_id) DO UPDATE SET
                    awc_name = EXCLUDED.awc_name,
                    village_lgd_code = EXCLUDED.village_lgd_code,
                    sector_id = EXCLUDED.sector_id,
                    block_id = EXCLUDED.block_id,
                    phc_id = EXCLUDED.phc_id,
                    district_id = EXCLUDED.district_id,
                    is_active = true,
                    updated_at = now()
                """
            ),
            {"awc_id": awc_id, "awc_name": name, **location},
        )


async def _seed_watch_actions(db, cdpo_user_id: str, relief_user_id: str | None) -> None:
    actions = (
        {
            "action_id": "PH4-WATCH-AWC-002",
            "awc_id": "AWC-GDC-002",
            "action_type": "ISSUE_NOTICE",
            "reason": "Delayed growth monitoring coverage requires a corrective notice.",
            "target_user_id": None,
            "metadata_json": {"seeded": True, "risk": "growth_monitoring_delay"},
        },
        {
            "action_id": "PH4-WATCH-AWC-003",
            "awc_id": "AWC-GDC-003",
            "action_type": "ASSIGN_RELIEF_WORKER",
            "reason": "Temporary AWW leave coverage for the centre.",
            "target_user_id": relief_user_id,
            "metadata_json": {"seeded": True, "assignment": "temporary_leave_coverage"},
        },
    )
    for action in actions:
        await db.execute(
            text(
                """
                INSERT INTO clinical_core.cdpo_watch_actions (
                    action_id, block_id, awc_id, target_user_id, action_type,
                    reason, metadata_json, actor_user_id, created_at
                ) VALUES (
                    :action_id, :block_id, :awc_id, :target_user_id, :action_type,
                    :reason, CAST(:metadata_json AS jsonb), :actor_user_id, now()
                )
                ON CONFLICT (action_id) DO UPDATE SET
                    block_id = EXCLUDED.block_id,
                    awc_id = EXCLUDED.awc_id,
                    target_user_id = EXCLUDED.target_user_id,
                    action_type = EXCLUDED.action_type,
                    reason = EXCLUDED.reason,
                    metadata_json = EXCLUDED.metadata_json,
                    actor_user_id = EXCLUDED.actor_user_id
                """
            ),
            {
                **action,
                "block_id": BLOCK_ID,
                "actor_user_id": cdpo_user_id,
                "metadata_json": json.dumps(action["metadata_json"]),
            },
        )


async def _seed_incentives(db, cdpo_user_id: str, cycle_month: str) -> None:
    workers = (
        await db.execute(
            text(
                """
                SELECT user_id, role, awc_id
                FROM clinical_core.users
                WHERE block_id = :block_id AND role IN ('AWW', 'ASHA') AND is_active
                ORDER BY role, user_id
                """
            ),
            {"block_id": BLOCK_ID},
        )
    ).mappings().all()
    seeded_at = datetime.now(timezone.utc)
    sample_statuses = ("PENDING", "APPROVED", "HELD")
    for index, worker in enumerate(workers):
        growth_pct = 84.0 + float(index % 5) * 2.5
        home_visit_pct = 62.0 + float(index % 4) * 6.0
        status = sample_statuses[index % len(sample_statuses)]
        amount = 500 if worker["role"] == "AWW" else 250
        await db.execute(
            text(
                """
                INSERT INTO clinical_core.incentive_approvals (
                    approval_id, cycle_month, block_id, awc_id, worker_user_id,
                    worker_role, growth_coverage_pct, home_visit_pct, eligible,
                    amount_inr, status, approved_by, approved_at, notes
                ) VALUES (
                    :approval_id, :cycle_month, :block_id, :awc_id, :worker_user_id,
                    :worker_role, :growth_pct, :home_pct, :eligible,
                    :amount, :status, :approved_by, :approved_at, :notes
                )
                ON CONFLICT (cycle_month, worker_user_id) DO UPDATE SET
                    block_id = EXCLUDED.block_id,
                    awc_id = EXCLUDED.awc_id,
                    worker_role = EXCLUDED.worker_role,
                    growth_coverage_pct = EXCLUDED.growth_coverage_pct,
                    home_visit_pct = EXCLUDED.home_visit_pct,
                    eligible = EXCLUDED.eligible,
                    amount_inr = EXCLUDED.amount_inr
                """
            ),
            {
                "approval_id": f"PH4-PLI-{cycle_month}-{worker['user_id']}",
                "cycle_month": cycle_month,
                "block_id": BLOCK_ID,
                "awc_id": worker["awc_id"] or "AWC-GDC-001",
                "worker_user_id": worker["user_id"],
                "worker_role": worker["role"],
                "growth_pct": growth_pct,
                "home_pct": home_visit_pct,
                "eligible": growth_pct >= 80.0 and home_visit_pct >= 60.0,
                "amount": amount,
                "status": status,
                "approved_by": cdpo_user_id if status == "APPROVED" else None,
                "approved_at": seeded_at if status == "APPROVED" else None,
                "notes": "Seeded review sample." if status == "HELD" else None,
            },
        )


async def _seed_security_incidents(db, dpo_user_id: str, district_id: str) -> None:
    incidents = (
        {
            "incident_id": "PH4-INCIDENT-DATA-INTEGRITY-RESOLVED",
            "incident_type": "DATA_INTEGRITY",
            "status": "RESOLVED",
            "exports_frozen": False,
            "notes": "Historical checksum mismatch was reviewed.",
            "resolution_notes": "Source batch was reconciled and integrity verified.",
            "resolved": True,
        },
        {
            "incident_id": "PH4-INCIDENT-ACCESS-REVIEW",
            "incident_type": "UNAUTHORIZED_ACCESS",
            "status": "INVESTIGATING",
            "exports_frozen": False,
            "notes": "Review of a flagged access event is in progress.",
            "resolution_notes": None,
            "resolved": False,
        },
    )
    now = datetime.now(timezone.utc)
    for incident in incidents:
        await db.execute(
            text(
                """
                INSERT INTO clinical_core.security_incidents (
                    incident_id, district_id, incident_type, severity, status,
                    exports_frozen, reported_by, notes, resolution_notes,
                    resolved_by, created_at, resolved_at
                ) VALUES (
                    :incident_id, :district_id, :incident_type, 'HIGH', :status,
                    :exports_frozen, :reported_by, :notes, :resolution_notes,
                    :resolved_by, :created_at, :resolved_at
                )
                ON CONFLICT (incident_id) DO UPDATE SET
                    district_id = EXCLUDED.district_id,
                    incident_type = EXCLUDED.incident_type,
                    severity = EXCLUDED.severity,
                    status = EXCLUDED.status,
                    exports_frozen = EXCLUDED.exports_frozen,
                    notes = EXCLUDED.notes,
                    resolution_notes = EXCLUDED.resolution_notes,
                    resolved_by = EXCLUDED.resolved_by,
                    resolved_at = EXCLUDED.resolved_at
                """
            ),
            {
                **incident,
                "district_id": district_id,
                "reported_by": dpo_user_id,
                "resolved_by": dpo_user_id if incident["resolved"] else None,
                "created_at": now - timedelta(days=30 if incident["resolved"] else 1),
                "resolved_at": now - timedelta(days=25) if incident["resolved"] else None,
            },
        )


async def _seed_immunizations(db) -> None:
    children = (
        await db.execute(
            text(
                """
                SELECT pseudonym_id, awc_id, dob
                FROM clinical_core.beneficiaries
                WHERE awc_id = 'AWC-GDC-001'
                  AND beneficiary_type = 'CHILD'
                  AND status = 'ACTIVE'
                  AND deleted_at IS NULL
                ORDER BY dob, pseudonym_id
                LIMIT 3
                """
            )
        )
    ).mappings().all()
    if len(children) < 3:
        raise RuntimeError("Phase 4 seed requires three active children at AWC-GDC-001")
    mother = (
        await db.execute(
            text(
                """
                SELECT m.mother_pseudonym_id AS pseudonym_id, m.awc_id, m.lmp_date
                FROM clinical_core.maternal_profiles m
                WHERE m.status = 'PREGNANT'
                ORDER BY m.mother_pseudonym_id
                LIMIT 1
                """
            )
        )
    ).mappings().first()
    if mother is None:
        raise RuntimeError("Phase 4 seed requires one existing pregnant beneficiary")

    today = date.today()
    vaccine_plan = (
        ("BCG", 1, "ADMINISTERED"),
        ("OPV_0", 1, "ADMINISTERED"),
        ("PENTA_1", 1, "ADMINISTERED"),
        ("PENTA_2", 2, "DUE"),
        ("PENTA_3", 3, "DUE"),
        ("MR_1", 1, "ADMINISTERED"),
    )
    for child_index, child in enumerate(children):
        for vaccine_code, dose_number, default_status in vaccine_plan:
            status = default_status
            administered_date = None
            if vaccine_code == "PENTA_2" and child_index == 0:
                due_date = today + timedelta(days=7)
            elif vaccine_code == "PENTA_3" and child_index == 0:
                due_date = today - timedelta(days=2)
            elif vaccine_code == "PENTA_2" and child_index == 2:
                due_date = today - timedelta(days=5)
            elif vaccine_code == "PENTA_3":
                due_date = today + timedelta(days=21 + child_index * 7)
            elif vaccine_code == "PENTA_2":
                due_date = today + timedelta(days=14)
            elif vaccine_code == "MR_1":
                due_date = child["dob"] + timedelta(days=274)
            elif vaccine_code == "PENTA_1":
                due_date = child["dob"] + timedelta(days=42)
            else:
                due_date = child["dob"]
            if status == "ADMINISTERED":
                administered_date = min(today, due_date)
            else:
                if due_date <= today and vaccine_code == "PENTA_3" and child_index == 0:
                    status = "DUE"
                elif due_date <= today and vaccine_code == "PENTA_2" and child_index == 2:
                    status = "DUE"
            record_id = uuid5(
                NAMESPACE_URL,
                f"poshansetu-phase4:{child['pseudonym_id']}:{vaccine_code}:{dose_number}",
            ).hex
            await db.execute(
                text(
                    """
                    INSERT INTO clinical_core.immunization_records (
                        immunization_id, pseudonym_id, awc_id, vaccine_code, dose_number,
                        due_date, administered_date, status, facility_or_awc_id,
                        source, recorded_by, recorded_role, notes
                    ) VALUES (
                        :immunization_id, :pseudonym_id, :awc_id, :vaccine_code, :dose_number,
                        :due_date, :administered_date, :status, :facility_or_awc_id,
                        'MANUAL', 'seed_phase4', 'SYSTEM', 'Phase 4 UIP demo fixture.'
                    )
                    ON CONFLICT (pseudonym_id, vaccine_code, dose_number) DO UPDATE SET
                        awc_id = EXCLUDED.awc_id,
                        due_date = EXCLUDED.due_date,
                        administered_date = EXCLUDED.administered_date,
                        status = EXCLUDED.status,
                        facility_or_awc_id = EXCLUDED.facility_or_awc_id,
                        notes = EXCLUDED.notes,
                        updated_at = now()
                    """
                ),
                {
                    "immunization_id": record_id,
                    "pseudonym_id": child["pseudonym_id"],
                    "awc_id": child["awc_id"],
                    "vaccine_code": vaccine_code,
                    "dose_number": dose_number,
                    "due_date": due_date,
                    "administered_date": administered_date,
                    "status": status,
                    "facility_or_awc_id": child["awc_id"],
                },
            )

    lmp_date = mother["lmp_date"] or today
    for vaccine_code, dose_number, status, due_days in (
        ("TD_1", 1, "ADMINISTERED", 84),
        ("TD_2", 2, "DUE", 112),
    ):
        due_date = today + timedelta(days=14) if vaccine_code == "TD_2" else lmp_date + timedelta(days=due_days)
        administered_date = min(today, due_date) if status == "ADMINISTERED" else None
        record_id = uuid5(
            NAMESPACE_URL,
            f"poshansetu-phase4:{mother['pseudonym_id']}:{vaccine_code}:{dose_number}",
        ).hex
        await db.execute(
            text(
                """
                INSERT INTO clinical_core.immunization_records (
                    immunization_id, pseudonym_id, awc_id, vaccine_code, dose_number,
                    due_date, administered_date, status, facility_or_awc_id,
                    source, recorded_by, recorded_role, notes
                ) VALUES (
                    :immunization_id, :pseudonym_id, :awc_id, :vaccine_code, :dose_number,
                    :due_date, :administered_date, :status, :facility_or_awc_id,
                    'MANUAL', 'seed_phase4', 'SYSTEM', 'Phase 4 maternal UIP demo fixture.'
                )
                ON CONFLICT (pseudonym_id, vaccine_code, dose_number) DO UPDATE SET
                    awc_id = EXCLUDED.awc_id,
                    due_date = EXCLUDED.due_date,
                    administered_date = EXCLUDED.administered_date,
                    status = EXCLUDED.status,
                    facility_or_awc_id = EXCLUDED.facility_or_awc_id,
                    notes = EXCLUDED.notes,
                    updated_at = now()
                """
            ),
            {
                "immunization_id": record_id,
                "pseudonym_id": mother["pseudonym_id"],
                "awc_id": mother["awc_id"],
                "vaccine_code": vaccine_code,
                "dose_number": dose_number,
                "due_date": due_date,
                "administered_date": administered_date,
                "status": status,
                "facility_or_awc_id": mother["awc_id"],
            },
        )


async def seed_phase4() -> None:
    async with AsyncSessionLocal() as db:
        await set_system_rls_context(db)
        district_id = await db.scalar(
            text(
                """
                SELECT coalesce(
                    (SELECT district_id FROM clinical_core.users
                     WHERE role = 'DPO' AND district_id IS NOT NULL LIMIT 1),
                    (SELECT district_id FROM clinical_core.beneficiaries
                     WHERE district_id IS NOT NULL LIMIT 1),
                    :district_id
                )
                """
            ),
            {"district_id": DISTRICT_ID},
        )
        cdpo_user_id = await db.scalar(
            text(
                """
                SELECT user_id FROM clinical_core.users
                WHERE role = 'CDPO'
                  AND (block_id = :block_id OR district_id = :district_id)
                ORDER BY (block_id = :block_id) DESC, user_id
                LIMIT 1
                """
            ),
            {"block_id": BLOCK_ID, "district_id": district_id},
        )
        if not cdpo_user_id:
            raise RuntimeError("No seeded CDPO user found for the Gadchiroli block")
        relief_user_id = await db.scalar(
            text(
                """
                SELECT user_id FROM clinical_core.users
                WHERE role = 'AWW' AND is_active
                  AND (awc_id = 'AWC-GDC-003' OR block_id = :block_id)
                ORDER BY (awc_id = 'AWC-GDC-003') DESC, user_id
                LIMIT 1
                """
            ),
            {"block_id": BLOCK_ID},
        )
        dpo_user_id = await db.scalar(
            text(
                """
                SELECT user_id FROM clinical_core.users
                WHERE role = 'DPO' AND (district_id = :district_id OR district_id IS NULL)
                ORDER BY (district_id = :district_id) DESC, user_id
                LIMIT 1
                """
            ),
            {"district_id": district_id},
        ) or cdpo_user_id

        await _seed_awc_directory(db)
        await _seed_watch_actions(db, cdpo_user_id, relief_user_id)
        await _seed_incentives(
            db, cdpo_user_id, datetime.now(timezone.utc).strftime("%Y-%m")
        )
        await _seed_security_incidents(db, dpo_user_id, district_id)
        await _seed_immunizations(db)
        await _seed_maternal_continuity(db)
        await db.commit()
        print("Phase 4 seed complete")


async def _seed_maternal_continuity(db) -> None:
    """Idempotently seed 2 maternal continuity demo records in AWC-GDC-001."""
    from app.cases.tasks import run_missed_anc_watchdog

    now = datetime.now(timezone.utc)
    today = now.date()

    # 1. Active pregnant woman with last ANC 34 days ago (Hb = 9.4) -> triggers PW_MISSED_ANC
    pw_id = "GDC-PW-DEMO-ANC34"
    await db.execute(
        text(
            """
            INSERT INTO clinical_core.beneficiaries (
                pseudonym_id, beneficiary_type, dob, sex, awc_id, village_lgd_code,
                sector_id, block_id, district_id, status, updated_at
            ) VALUES (
                :pid, 'PREGNANT_WOMAN', :dob, 'F', 'AWC-GDC-001', '538401',
                'GDC-SEC-01', :block_id, :district_id, 'ACTIVE', :stale_ts
            )
            ON CONFLICT (pseudonym_id) DO NOTHING
            """
        ),
        {
            "pid": pw_id,
            "dob": date(1999, 5, 14),
            "block_id": BLOCK_ID,
            "district_id": DISTRICT_ID,
            "stale_ts": now - timedelta(days=34),
        },
    )
    await db.execute(
        text(
            """
            INSERT INTO clinical_core.maternal_profiles (
                mother_pseudonym_id, awc_id, lmp_date, edd_date, gestational_week,
                hb_g_dl, ifa_compliant, status, updated_at
            ) VALUES (
                :pid, 'AWC-GDC-001', :lmp, :edd, 26,
                9.4, true, 'ACTIVE', :stale_ts
            )
            ON CONFLICT (mother_pseudonym_id) DO NOTHING
            """
        ),
        {
            "pid": pw_id,
            "lmp": today - timedelta(weeks=26),
            "edd": today + timedelta(weeks=14),
            "stale_ts": now - timedelta(days=34),
        },
    )

    # 2. Delivered mother with past PW_SEVERE_ANAEMIA (Hb = 6.6) linked to 2.55 kg NORMAL newborn in HBNC window
    mom_id = "GDC-PW-DEMO-SEV66"
    baby_id = "GDC-CH-DEMO-NB255"
    delivery_dt = today - timedelta(days=10)
    for pid, btype, dob in (
        (mom_id, "LACTATING_MOTHER", date(1997, 8, 20)),
        (baby_id, "CHILD", delivery_dt),
    ):
        await db.execute(
            text(
                """
                INSERT INTO clinical_core.beneficiaries (
                    pseudonym_id, beneficiary_type, dob, sex, awc_id, village_lgd_code,
                    sector_id, block_id, district_id, status, updated_at
                ) VALUES (
                    :pid, :btype, :dob, 'F', 'AWC-GDC-001', '538401',
                    'GDC-SEC-01', :block_id, :district_id, 'ACTIVE', :now_ts
                )
                ON CONFLICT (pseudonym_id) DO NOTHING
                """
            ),
            {
                "pid": pid,
                "btype": btype,
                "dob": dob,
                "block_id": BLOCK_ID,
                "district_id": DISTRICT_ID,
                "now_ts": now,
            },
        )

    await db.execute(
        text(
            """
            INSERT INTO clinical_core.maternal_profiles (
                mother_pseudonym_id, awc_id, lmp_date, edd_date, gestational_week,
                hb_g_dl, ifa_compliant, delivery_date, status, updated_at
            ) VALUES (
                :pid, 'AWC-GDC-001', :lmp, :edd, 39,
                6.6, true, :delivery_dt, 'DELIVERED', :now_ts
            )
            ON CONFLICT (mother_pseudonym_id) DO NOTHING
            """
        ),
        {
            "pid": mom_id,
            "lmp": delivery_dt - timedelta(weeks=39),
            "edd": delivery_dt,
            "delivery_dt": delivery_dt,
            "now_ts": now,
        },
    )
    await db.execute(
        text(
            """
            INSERT INTO clinical_core.mother_child_links (
                link_id, mother_pseudonym_id, child_pseudonym_id, linked_at
            ) VALUES (
                'LINK-DEMO-M1', :mom_id, :baby_id, :now_ts
            )
            ON CONFLICT (link_id) DO NOTHING
            """
        ),
        {"mom_id": mom_id, "baby_id": baby_id, "now_ts": now},
    )
    await db.execute(
        text(
            """
            INSERT INTO clinical_core.birth_records (
                birth_id, mother_pseudonym_id, child_pseudonym_id, awc_id,
                delivery_date, birth_weight_kg, gestational_age_weeks, hospital_id, created_at
            ) VALUES (
                'BIRTH-DEMO-M1', :mom_id, :baby_id, 'AWC-GDC-001',
                :delivery_dt, 2.55, 39, 'PHC-GDC-01', :now_ts
            )
            ON CONFLICT (birth_id) DO NOTHING
            """
        ),
        {"mom_id": mom_id, "baby_id": baby_id, "delivery_dt": delivery_dt, "now_ts": now},
    )

    await run_missed_anc_watchdog(db)


if __name__ == "__main__":
    asyncio.run(seed_phase4())
