from __future__ import annotations

import ast
import csv
from datetime import date, datetime, timedelta, timezone
import json
from pathlib import Path
import re
import subprocess
import sys
import time
from uuid import uuid4

import httpx
from httpx import ASGITransport, AsyncClient
import numpy as np
from pydantic import ValidationError
import pytest
import pytest_asyncio
from sqlalchemy import text

from app.analytics.supply_forecast import (
    BlockSupplyForecast,
    compute_supply_forecast,
    suppress_supply_forecasts,
)
from app.cases.intake import CaseIntakeService
from app.cases.triage_controls import reset_local_mo_caps
from app.clinical.engine import ClinicalMeasurementRequest, evaluate_clinical_measurement
from app.clinical.longitudinal_trends import PriorClinicalVisit
from app.clinical.maternal_newborn import (
    MaternalAncInput,
    NewbornBirthInput,
    build_hbnc_schedule,
    evaluate_maternal_anc,
    evaluate_newborn_birth,
)
from app.clinical.protocol_2023 import evaluate_child_protocol_2023
from app.core.celery_app import celery_app
from app.main import app
from app.ml_ranker.features import ChildMlFeatures
from app.ml_ranker.scorer import (
    MlRankResult,
    _format_shap_reason,
    enrich_evaluated_dto_with_ml,
    score_child_ml,
    set_tier2_mode,
)
from app.ml_ranker.trainer import train_and_save_tier2_models
from app.notifications.dispatcher import (
    _DEMO_OUTBOX,
    _LOCAL_ROUTINE_DAILY_COUNTS,
    SafeNotificationPayload,
    render_and_dispatch_notification,
)
from app.notifications.firewall import assert_no_pii_in_template_vars, assert_no_pii_in_text
from app.notifications.templates import render_template
from app.quality.evaluator import evaluate_measurement_quality
from app.quality.longitudinal import PriorMeasurement
from app.quality.tasks import run_nightly_quality_analytics
from app.quality.validators import MeasurementInput
from app.quality.who_lms import REFERENCE_DIR, calculate_who_zscores
from app.shared.auth_stub import set_system_rls_context
from app.shared.clock import get_now
from app.shared.db import AsyncSessionLocal, engine
from app.shared.enums import (
    BivRootCause,
    CareLevel,
    CaseStatus,
    ClinicalFlag,
    HBNC_VISIT_DAYS,
    POST_DISCHARGE_VISIT_DAYS,
    QualityStatus,
    UrgencyTier,
)
from app.shared.notification_dto import SafeTemplateVars
from app.voice import bhashini_client
from app.voice.bhashini_client import run_voice_triage
from app.voice.clinical_voice_parser import VoiceTriageRequest, parse_clinical_voice
from scripts.seed_gadchiroli import (
    HOOK_EW1_REF,
    HOOK_LBW_REF,
    HOOK_NRC_DISCHARGE_REF,
    HOOK_PW_ANAEMIA_REF,
    generate_gadchiroli_dataset,
)

BACKEND_DIR = Path(__file__).resolve().parents[2]
DEV_B_DIRS = (
    BACKEND_DIR / "app" / "ingestion",
    BACKEND_DIR / "app" / "quality",
    BACKEND_DIR / "app" / "clinical",
    BACKEND_DIR / "app" / "ml_ranker",
    BACKEND_DIR / "app" / "voice",
    BACKEND_DIR / "app" / "notifications",
    BACKEND_DIR / "app" / "analytics",
)
SEED_SCRIPT = BACKEND_DIR / "scripts" / "seed_gadchiroli.py"


def _iter_dev_b_python_files() -> list[Path]:
    files: list[Path] = []
    for folder in DEV_B_DIRS:
        files.extend(sorted(folder.rglob("*.py")))
    files.append(SEED_SCRIPT)
    return files


@pytest_asyncio.fixture(autouse=True)
async def _dispose_engine_around_tests():
    await engine.dispose()
    yield
    await engine.dispose()


async def _cleanup_audit_records(
    *,
    pseudonym_ids: list[str] | None = None,
    batch_ids: list[str] | None = None,
    notif_ids: list[str] | None = None,
) -> None:
    pids = list(dict.fromkeys(pseudonym_ids or []))
    bids = list(dict.fromkeys(batch_ids or []))
    nids = list(dict.fromkeys(notif_ids or []))

    for item in list(_DEMO_OUTBOX):
        if item.get("notif_id") in nids or item.get("beneficiary_pseudonym_id") in pids:
            _DEMO_OUTBOX.remove(item)
    _LOCAL_ROUTINE_DAILY_COUNTS.clear()
    reset_local_mo_caps()
    set_tier2_mode(None)

    async with AsyncSessionLocal() as db:
        await set_system_rls_context(db)
        if nids:
            await db.execute(
                text("DELETE FROM clinical_core.notification_logs WHERE notif_id = ANY(:nids)"),
                {"nids": nids},
            )
        if pids:
            cids = list(
                (
                    await db.execute(
                        text("SELECT case_id FROM clinical_core.cases WHERE pseudonym_id = ANY(:pids)"),
                        {"pids": pids},
                    )
                )
                .scalars()
                .all()
            )
            if cids:
                await db.execute(
                    text("DELETE FROM clinical_core.post_discharge_tasks WHERE case_id = ANY(:cids)"),
                    {"cids": cids},
                )
                await db.execute(
                    text("DELETE FROM clinical_core.shadow_alert_logs WHERE case_id = ANY(:cids)"),
                    {"cids": cids},
                )
                await db.execute(
                    text("DELETE FROM clinical_core.case_events WHERE case_id = ANY(:cids)"),
                    {"cids": cids},
                )
                await db.execute(
                    text("DELETE FROM clinical_core.cases WHERE case_id = ANY(:cids)"),
                    {"cids": cids},
                )

            await db.execute(
                text(
                    "DELETE FROM clinical_core.notification_logs WHERE beneficiary_pseudonym_id = ANY(:pids)"
                ),
                {"pids": pids},
            )
            mids = list(
                (
                    await db.execute(
                        text(
                            "SELECT measurement_id FROM clinical_core.measurements WHERE pseudonym_id = ANY(:pids)"
                        ),
                        {"pids": pids},
                    )
                )
                .scalars()
                .all()
            )
            if mids:
                await db.execute(
                    text(
                        "DELETE FROM clinical_core.clinical_evaluations WHERE measurement_id = ANY(:mids)"
                    ),
                    {"mids": mids},
                )
                await db.execute(
                    text("DELETE FROM clinical_core.quality_flags WHERE measurement_id = ANY(:mids)"),
                    {"mids": mids},
                )
            await db.execute(
                text(
                    "DELETE FROM clinical_core.clinical_evaluations WHERE pseudonym_id = ANY(:pids)"
                ),
                {"pids": pids},
            )
            await db.execute(
                text("DELETE FROM clinical_core.ml_risk_scores WHERE pseudonym_id = ANY(:pids)"),
                {"pids": pids},
            )
            await db.execute(
                text("DELETE FROM clinical_core.measurements WHERE pseudonym_id = ANY(:pids)"),
                {"pids": pids},
            )
            await db.execute(
                text(
                    "DELETE FROM clinical_core.birth_records WHERE child_pseudonym_id = ANY(:pids) OR mother_pseudonym_id = ANY(:pids)"
                ),
                {"pids": pids},
            )
            await db.execute(
                text(
                    "DELETE FROM clinical_core.maternal_profiles WHERE mother_pseudonym_id = ANY(:pids)"
                ),
                {"pids": pids},
            )
            await db.execute(
                text("DELETE FROM pii_vault.abha_tokens WHERE pseudonym_id = ANY(:pids)"),
                {"pids": pids},
            )
            await db.execute(
                text("DELETE FROM pii_vault.guardian_contacts WHERE pseudonym_id = ANY(:pids)"),
                {"pids": pids},
            )
            await db.execute(
                text("DELETE FROM pii_vault.beneficiary_pii WHERE pseudonym_id = ANY(:pids)"),
                {"pids": pids},
            )
            await db.execute(
                text("DELETE FROM clinical_core.beneficiaries WHERE pseudonym_id = ANY(:pids)"),
                {"pids": pids},
            )

        if bids:
            await db.execute(
                text("DELETE FROM clinical_core.ingestion_fingerprints WHERE batch_id = ANY(:bids)"),
                {"bids": bids},
            )
            await db.execute(
                text("DELETE FROM clinical_core.ingestion_batches WHERE batch_id = ANY(:bids)"),
                {"bids": bids},
            )
        await db.commit()


# =============================================================================
# GOLDEN RULES 1–5 AUDIT
# =============================================================================


def test_golden_rules_1_2_3_5_static_invariants(tmp_path: Path) -> None:
    files = _iter_dev_b_python_files()
    assert len(files) >= 40

    pure_math_files = {
        BACKEND_DIR / "app" / "quality" / "validators.py",
        BACKEND_DIR / "app" / "quality" / "who_lms.py",
        BACKEND_DIR / "app" / "quality" / "biv.py",
        BACKEND_DIR / "app" / "quality" / "longitudinal.py",
        BACKEND_DIR / "app" / "quality" / "centre_analytics.py",
        BACKEND_DIR / "app" / "quality" / "evaluator.py",
        BACKEND_DIR / "app" / "clinical" / "engine.py",
        BACKEND_DIR / "app" / "clinical" / "protocol_2023.py",
        BACKEND_DIR / "app" / "clinical" / "longitudinal_trends.py",
        BACKEND_DIR / "app" / "clinical" / "maternal_newborn.py",
    }

    for py_file in files:
        src = py_file.read_text(encoding="utf-8")
        lower_src = src.lower()
        tree = ast.parse(src, filename=str(py_file))

        # Rule 1: No pii_vault access or PII model imports.
        assert "pii_vault" not in lower_src, f"Rule 1 failed in {py_file}"
        identity_imports = [
            node
            for node in ast.walk(tree)
            if isinstance(node, ast.ImportFrom) and node.module == "app.identity.models"
        ]
        assert all(
            {alias.name for alias in node.names}
            <= {"Beneficiary", "MaternalProfile", "BirthRecord", "MotherChildLink"}
            for node in identity_imports
        ), f"Rule 1 failed in {py_file}"

        # Rule 2: Zero SQLAlchemy/SQL in pure math modules
        if py_file in pure_math_files:
            assert "sqlalchemy" not in lower_src, f"Rule 2 failed in {py_file}"
            assert "asyncsession" not in lower_src, f"Rule 2 failed in {py_file}"
            assert not re.search(r"\b(SELECT|INSERT|UPDATE|DELETE)\b", src), (
                f"Rule 2 SQL found in {py_file}"
            )

        # Rule 3: Never call datetime.now / datetime.utcnow / date.today directly
        for node in ast.walk(tree):
            if isinstance(node, ast.Call):
                if isinstance(node.func, ast.Attribute) and node.func.attr in {
                    "now",
                    "utcnow",
                    "today",
                }:
                    raise AssertionError(
                        f"Rule 3 violation at {py_file}:{node.lineno} (.{node.func.attr}())"
                    )

        # Rule 5: CPU-only (no CUDA/GPU dependencies)
        assert "cuda" not in lower_src, f"Rule 5 CUDA ref in {py_file}"

    # Rule 5: Same-process determinism for generator and ML trainer with seed=42
    ref_date = date(2026, 11, 27)
    ds1 = generate_gadchiroli_dataset(reference_date=ref_date, seed=42)
    ds2 = generate_gadchiroli_dataset(reference_date=ref_date, seed=42)
    assert ds1.metadata == ds2.metadata
    assert [m.weight_kg for m in ds1.measurements[:200]] == [
        m.weight_kg for m in ds2.measurements[:200]
    ]

    b1 = train_and_save_tier2_models(artifact_path=tmp_path / "m1.joblib", seed=42)
    b2 = train_and_save_tier2_models(artifact_path=tmp_path / "m2.joblib", seed=42)
    probe = np.asarray(
        [[-2.5, -2.2, -1.8, 12.0, 0, -0.3, -0.1, 1, 1, 0, 1, 0, 0, 85.0, 12.0, 1]],
        dtype=np.float64,
    )
    assert float(b1["deterioration_model"].predict_proba(probe)[0, 1]) == pytest.approx(
        float(b2["deterioration_model"].predict_proba(probe)[0, 1])
    )
    assert float(b1["dropout_model"].predict_proba(probe)[0, 1]) == pytest.approx(
        float(b2["dropout_model"].predict_proba(probe)[0, 1])
    )


def test_golden_rule_4_never_silently_autocorrect_dirty_data() -> None:
    today = date(2026, 11, 27)
    dob_12m = today - timedelta(days=365)

    grams_req = ClinicalMeasurementRequest(
        pseudonym_id="PS-GDC-R4A",
        awc_id="AWC-GDC-001",
        village_lgd_code="538401",
        measurement_id="MEAS-R4A",
        sex="F",
        dob=dob_12m,
        measurement_date=today,
        weight_kg=7800.0,
        height_cm=74.0,
        posture="RECUMBENT",
    )
    grams_dto = evaluate_clinical_measurement(grams_req, reference_today=today)
    assert grams_dto.quality_status != QualityStatus.VALID
    assert "ERR_UNIT_GRAMS" in grams_dto.validation_error_codes
    assert grams_dto.tier1_flags == []
    assert grams_req.weight_kg == 7800.0

    swap_req = ClinicalMeasurementRequest(
        pseudonym_id="PS-GDC-R4B",
        awc_id="AWC-GDC-001",
        village_lgd_code="538401",
        measurement_id="MEAS-R4B",
        sex="M",
        dob=dob_12m,
        measurement_date=today,
        weight_kg=65.0,
        height_cm=12.0,
        posture="RECUMBENT",
    )
    swap_dto = evaluate_clinical_measurement(swap_req, reference_today=today)
    assert swap_dto.quality_status != QualityStatus.VALID
    assert "ERR_SWAPPED_HW" in swap_dto.validation_error_codes
    assert swap_dto.tier1_flags == []
    assert swap_req.weight_kg == 65.0 and swap_req.height_cm == 12.0


# =============================================================================
# MODULE 1: REFERENCE FILES & LIVE SEEDED DATABASE AUDIT
# =============================================================================


@pytest.mark.asyncio
async def test_module1_reference_files_and_live_seeded_database() -> None:
    expected_csvs = [
        "wfa_boys.csv",
        "wfa_girls.csv",
        "lhfa_boys.csv",
        "lhfa_girls.csv",
        "wfl_boys.csv",
        "wfl_girls.csv",
        "wfh_boys.csv",
        "wfh_girls.csv",
        "bfa_boys.csv",
        "bfa_girls.csv",
        "gadchiroli_lgd_hierarchy.csv",
        "who_anthro_golden_20.json",
    ]
    for fname in expected_csvs:
        assert (REFERENCE_DIR / fname).exists(), f"Missing reference file: {fname}"

    with (REFERENCE_DIR / "gadchiroli_lgd_hierarchy.csv").open("r", encoding="utf-8") as fh:
        assert len(list(csv.DictReader(fh))) == 150

    async with AsyncSessionLocal() as db:
        await set_system_rls_context(db)
        awc_cnt = await db.scalar(
            text("SELECT COUNT(DISTINCT awc_id) FROM clinical_core.beneficiaries")
        )
        children_cnt = await db.scalar(
            text(
                "SELECT COUNT(*) FROM clinical_core.beneficiaries "
                "WHERE beneficiary_type = 'CHILD' "
                "AND source_child_ref NOT LIKE 'MTH-%' AND source_child_ref != :pw_ref"
            ),
            {"pw_ref": HOOK_PW_ANAEMIA_REF},
        )
        migrant_children_cnt = await db.scalar(
            text(
                "SELECT COUNT(*) FROM clinical_core.beneficiaries "
                "WHERE migration_status IN ('MIGRANT_IN', 'MIGRATED_OUT') "
                "AND source_child_ref NOT LIKE 'MTH-%'"
            )
        )
        migrant_with_abha = await db.scalar(
            text(
                "SELECT COUNT(*) FROM clinical_core.beneficiaries b "
                "JOIN pii_vault.abha_tokens a ON a.pseudonym_id = b.pseudonym_id "
                "WHERE b.migration_status IN ('MIGRANT_IN', 'MIGRATED_OUT')"
            )
        )
        flag6_children = await db.scalar(
            text(
                "SELECT COUNT(DISTINCT m.pseudonym_id) FROM clinical_core.measurements m "
                "JOIN clinical_core.quality_flags qf ON qf.measurement_id = m.measurement_id "
                "WHERE m.quality_status = 'FLAGGED_BIV' AND qf.biv_root_cause = 'SUSPECT_DOB_AGE'"
            )
        )
        oedema_danger_children = await db.scalar(
            text(
                "SELECT COUNT(DISTINCT ev.pseudonym_id) FROM clinical_core.clinical_evaluations ev "
                "JOIN clinical_core.measurements m ON m.measurement_id = ev.measurement_id "
                "WHERE m.oedema_grade != 'NONE' OR jsonb_array_length(ev.danger_signs_json) > 0"
            )
        )
        hook_rows = (
            await db.execute(
                text(
                    "SELECT source_child_ref, pseudonym_id FROM clinical_core.beneficiaries "
                    "WHERE source_child_ref = ANY(:refs)"
                ),
                {
                    "refs": [
                        HOOK_EW1_REF,
                        HOOK_LBW_REF,
                        HOOK_PW_ANAEMIA_REF,
                        HOOK_NRC_DISCHARGE_REF,
                    ]
                },
            )
        ).all()
        nrc_case = (
            await db.execute(
                text(
                    "SELECT case_id, status, admission_weight_kg, discharge_weight_kg, target_weight_kg "
                    "FROM clinical_core.cases WHERE case_id = 'CASE-HOOK-NRC-DISCHARGE-001'"
                )
            )
        ).mappings().one()

    assert awc_cnt == 150
    assert children_cnt == 6000
    assert migrant_children_cnt == 30
    assert migrant_with_abha == 0
    assert flag6_children == 15
    assert oedema_danger_children == 8
    assert {r[0] for r in hook_rows} == {
        HOOK_EW1_REF,
        HOOK_LBW_REF,
        HOOK_PW_ANAEMIA_REF,
        HOOK_NRC_DISCHARGE_REF,
    }
    assert nrc_case["status"] == "POST_DISCHARGE_FOLLOWUP"
    assert nrc_case["admission_weight_kg"] < nrc_case["discharge_weight_kg"] < nrc_case["target_weight_kg"]

    async with AsyncSessionLocal() as db:
        await set_system_rls_context(db)
        pdt_rows = (
            await db.execute(
                text(
                    "SELECT day_offset, status FROM clinical_core.post_discharge_tasks "
                    "WHERE case_id = 'CASE-HOOK-NRC-DISCHARGE-001' ORDER BY day_offset ASC"
                )
            )
        ).all()
    assert [int(r[0]) for r in pdt_rows] == list(POST_DISCHARGE_VISIT_DAYS)
    assert all(str(r[1]) in {"SCHEDULED", "OVERDUE"} for r in pdt_rows)


# =============================================================================
# MODULE 2: LIVE INGESTION PIPELINE AUDIT
# =============================================================================


@pytest.mark.asyncio
async def test_module2_live_ingestion_messy_csv_idempotency_bulk_and_fhir(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("ENV", "demo")
    monkeypatch.setenv("AUTH_STUB_MODE", "true")

    today = get_now().date()
    dob_iso = (today - timedelta(days=365)).isoformat()
    dob_dmy = (today - timedelta(days=365)).strftime("%d/%m/%Y")
    m_iso = today.isoformat()
    m_dmy = today.strftime("%d/%m/%Y")
    tag = uuid4().hex[:6]

    created_pids: list[str] = []
    created_batches: list[str] = []
    headers = {"X-Dev-Role": "CDPO", "X-Dev-Scope-Id": "GDC-BLK-01"}

    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as client:
            messy_csv = (
                "AWC_Code,Beneficiary_ID,Child_Name,Mother_Name,Gender,DOB,Weighing_Date,"
                "Weight_kg,Height_cm,Posture,MUAC_cm,Oedema,ABHA_ID,migration_status\n"
                f"AWC-GDC-001,PT-AUD1-{tag},Aarohi,Savita,F,{dob_dmy},{m_dmy},8.9,74.0,RECUMBENT,13.5,NONE,,MIGRATED_OUT\n"
                f"AWC-GDC-001,PT-AUD2-{tag},Kavya,Rekha,F,{dob_iso},{m_iso},6.1,74.0,RECUMBENT,11.0,++,91-3333-4444-{tag[:4].ljust(4,'1')},RESIDENT\n"
                f"AWC-GDC-001,PT-BAD-{tag},BadChild,BadMom,M,NOT-A-DATE,{m_iso},9.0,75.0,RECUMBENT,13.0,NONE,,RESIDENT\n"
            ).encode("utf-8")

            r1 = await client.post(
                "/api/v1/ingest/poshan-csv",
                headers=headers,
                files={"file": ("messy_audit.csv", messy_csv, "text/csv")},
            )
            assert r1.status_code == 200, r1.text
            j1 = r1.json()
            created_batches.append(j1["batch_id"])
            created_pids.extend(e["pseudonym_id"] for e in j1["evaluations"])
            assert j1["total_rows"] == 3
            assert j1["new_rows"] == 2
            assert j1["skipped_duplicates"] == 0
            assert len(j1["row_errors"]) == 1

            # Exact re-upload idempotency
            r2 = await client.post(
                "/api/v1/ingest/poshan-csv",
                headers=headers,
                files={"file": ("messy_audit.csv", messy_csv, "text/csv")},
            )
            assert r2.status_code == 200
            j2 = r2.json()
            created_batches.append(j2["batch_id"])
            assert j2["new_rows"] == 0
            assert j2["skipped_duplicates"] == 2

            # Register bulk
            rb = await client.post(
                "/api/v1/ingest/register-bulk",
                headers=headers,
                json={
                    "rows": [
                        {
                            "awc_id": "AWC-GDC-001",
                            "source_child_ref": f"REG-AUD-{tag}",
                            "child_name": "BulkAud",
                            "mother_name": "BulkMom",
                            "sex": "M",
                            "dob": dob_iso,
                            "measurement_date": m_iso,
                            "weight_kg": 9.5,
                            "height_cm": 75.0,
                            "posture": "RECUMBENT",
                        }
                    ]
                },
            )
            assert rb.status_code == 200, rb.text
            jb = rb.json()
            created_batches.append(jb["batch_id"])
            created_pids.extend(e["pseudonym_id"] for e in jb["evaluations"])
            assert jb["new_rows"] == 1

            # RCH FHIR Bundle populating maternal_profiles + birth_records + triggering Module 4
            fhir_bundle = {
                "resourceType": "Bundle",
                "type": "collection",
                "entry": [
                    {
                        "fullUrl": f"Patient/MAT-{tag}",
                        "resource": {
                            "resourceType": "Patient",
                            "id": f"MAT-{tag}",
                            "identifier": [
                                {"system": "urn:rch", "value": f"RCH-AUD-{tag}"},
                                {"system": "urn:awc", "value": "AWC-GDC-001"},
                            ],
                            "name": [{"text": "Radha Audit"}],
                        },
                    },
                    {
                        "resource": {
                            "resourceType": "Observation",
                            "status": "final",
                            "code": {"coding": [{"system": "http://loinc.org", "code": "718-7"}]},
                            "subject": {"reference": f"Patient/MAT-{tag}"},
                            "effectiveDateTime": m_iso,
                            "valueQuantity": {"value": 6.8, "unit": "g/dL"},
                        }
                    },
                    {
                        "fullUrl": f"Patient/NB-{tag}",
                        "resource": {
                            "resourceType": "Patient",
                            "id": f"NB-{tag}",
                            "identifier": [
                                {"system": "urn:uwin", "value": f"UWIN-AUD-{tag}"},
                                {"system": "urn:awc", "value": "AWC-GDC-001"},
                            ],
                            "birthDate": m_iso,
                        },
                    },
                    {
                        "resource": {
                            "resourceType": "Observation",
                            "status": "final",
                            "code": {"coding": [{"system": "http://loinc.org", "code": "8339-4"}]},
                            "subject": {"reference": f"Patient/NB-{tag}"},
                            "effectiveDateTime": m_iso,
                            "valueQuantity": {"value": 2.1, "unit": "kg", "code": "kg"},
                        }
                    },
                ],
            }
            rf = await client.post("/api/v1/ingest/rch-uwin", headers=headers, json=fhir_bundle)
            assert rf.status_code == 200, rf.text
            jf = rf.json()
            created_batches.append(jf["batch_id"])
            created_pids.extend(e["pseudonym_id"] for e in jf["evaluations"])
            assert jf["new_rows"] == 2
            assert len(jf["evaluations"]) == 2

            async with AsyncSessionLocal() as db:
                await set_system_rls_context(db)
                meas_rows = (
                    await db.execute(
                        text(
                            "SELECT measurement_date, ingested_at FROM clinical_core.measurements "
                            "WHERE pseudonym_id = :pid"
                        ),
                        {"pid": created_pids[0]},
                    )
                ).all()
                assert len(meas_rows) == 1
                assert meas_rows[0][0] == today
                assert meas_rows[0][1] is not None

                mat_cnt = await db.scalar(
                    text(
                        "SELECT COUNT(*) FROM clinical_core.maternal_profiles "
                        "WHERE mother_pseudonym_id = ANY(:pids)"
                    ),
                    {"pids": created_pids},
                )
                birth_cnt = await db.scalar(
                    text(
                        "SELECT COUNT(*) FROM clinical_core.birth_records "
                        "WHERE child_pseudonym_id = ANY(:pids)"
                    ),
                    {"pids": created_pids},
                )
                assert mat_cnt == 1
                assert birth_cnt == 1

            # Intra-batch deduplication, Child Weight (kg)/wt_kg aliases, poshan_sync_timestamp,
            # School-Going / Migrated Out flags, batch receipt endpoint & routed_express_lane
            sync_ts_str = "2026-11-27T04:15:00Z"
            alias_csv = (
                "AWC_Code,Beneficiary_ID,Child_Name,Mother_Name,Gender,Child_DOB,Weighing_Date,"
                "Child Weight (kg),Height_cm,Posture,MUAC_cm,Oedema,School-Going,migration_status,poshan_sync_timestamp\n"
                f"AWC-GDC-001,PT-ALIAS1-{tag},Meera,Lata,F,{dob_dmy},{m_dmy},5.9,74.0,RECUMBENT,10.9,++,School-Going,Migrated Out,{sync_ts_str}\n"
                f"AWC-GDC-001,PT-ALIAS1-{tag},Meera,Lata,F,{dob_dmy},{m_dmy},5.9,74.0,RECUMBENT,10.9,++,School-Going,Migrated Out,{sync_ts_str}\n"
            ).encode("utf-8")
            r_alias = await client.post(
                "/api/v1/ingest/poshan-csv",
                headers=headers,
                files={"file": ("alias_dup.csv", alias_csv, "text/csv")},
            )
            assert r_alias.status_code == 200, r_alias.text
            ja = r_alias.json()
            created_batches.append(ja["batch_id"])
            created_pids.extend(e["pseudonym_id"] for e in ja["evaluations"])
            assert ja["total_rows"] == 2
            assert ja["new_rows"] == 1
            assert ja["skipped_duplicates"] == 1
            assert ja["routed_express_lane"] == 1

            r_rcpt = await client.get(
                f"/api/v1/ingest/batches/{ja['batch_id']}/receipt",
                headers=headers,
            )
            assert r_rcpt.status_code == 200, r_rcpt.text
            assert r_rcpt.json()["batch_id"] == ja["batch_id"]
            assert r_rcpt.json()["routed_express_lane"] == 1

            r_missing_rcpt = await client.get(
                "/api/v1/ingest/batches/BATCH-DOES-NOT-EXIST/receipt",
                headers=headers,
            )
            assert r_missing_rcpt.status_code == 404

            # wt_kg alias via register-bulk
            r_wt = await client.post(
                "/api/v1/ingest/register-bulk",
                headers=headers,
                json={
                    "rows": [
                        {
                            "awc_id": "AWC-GDC-001",
                            "source_child_ref": f"REG-WT-{tag}",
                            "child_name": "WtAlias",
                            "mother_name": "WtMom",
                            "sex": "M",
                            "dob": dob_iso,
                            "measurement_date": m_iso,
                            "wt_kg": 9.4,
                            "height_cm": 75.0,
                            "posture": "RECUMBENT",
                        }
                    ]
                },
            )
            assert r_wt.status_code == 200, r_wt.text
            created_batches.append(r_wt.json()["batch_id"])
            created_pids.extend(e["pseudonym_id"] for e in r_wt.json()["evaluations"])

            async with AsyncSessionLocal() as db:
                await set_system_rls_context(db)
                alias_pid = ja["evaluations"][0]["pseudonym_id"]
                b_flags = (
                    await db.execute(
                        text(
                            "SELECT school_going_flag, migration_status "
                            "FROM clinical_core.beneficiaries WHERE pseudonym_id = :pid"
                        ),
                        {"pid": alias_pid},
                    )
                ).one()
                assert b_flags[0] is True
                assert b_flags[1] == "MIGRATED_OUT"

                ts_row = (
                    await db.execute(
                        text(
                            "SELECT measurement_date, poshan_sync_timestamp, ingested_at "
                            "FROM clinical_core.measurements WHERE pseudonym_id = :pid"
                        ),
                        {"pid": alias_pid},
                    )
                ).one()
                assert ts_row[0] == today
                assert ts_row[1] is not None and ts_row[1].isoformat().startswith("2026-11-27T04:15:00")
                assert ts_row[2] is not None

                ml_mode_val = await db.scalar(
                    text(
                        "SELECT mode FROM clinical_core.ml_risk_scores WHERE pseudonym_id = :pid"
                    ),
                    {"pid": r_wt.json()["evaluations"][0]["pseudonym_id"]},
                )
                assert ml_mode_val == "shadow_only"

            # RCH CSV ingestion via /api/v1/ingest/rch-uwin (text/csv) + strict 400 on non-Bundle JSON
            r_bad_json = await client.post(
                "/api/v1/ingest/rch-uwin",
                headers=headers,
                json={"resourceType": "Patient"},
            )
            assert r_bad_json.status_code == 400

            rch_csv = (
                "record_type,source_ref,awc_id,mother_name,gestational_week,hb_g_dl,delivery_date,birth_weight_kg\n"
                f"MATERNAL,RCHCSV-MAT-{tag},AWC-GDC-001,Sunita CSV,30,6.7,,\n"
                f"BIRTH,RCHCSV-NB-{tag},AWC-GDC-001,Newborn CSV,,,{m_iso},2.15\n"
                f"BIRTH,,AWC-GDC-001,MalformedRow,,,{m_iso},2.2\n"
            ).encode("utf-8")
            r_rch_csv = await client.post(
                "/api/v1/ingest/rch-uwin",
                headers={**headers, "Content-Type": "text/csv"},
                content=rch_csv,
            )
            assert r_rch_csv.status_code == 200, r_rch_csv.text
            jr = r_rch_csv.json()
            created_batches.append(jr["batch_id"])
            created_pids.extend(e["pseudonym_id"] for e in jr["evaluations"])
            assert jr["source_type"] == "RCH_CSV"
            assert jr["total_rows"] == 3
            assert jr["new_rows"] == 2
            assert len(jr["row_errors"]) == 1
    finally:
        await _cleanup_audit_records(pseudonym_ids=created_pids, batch_ids=created_batches)


# =============================================================================
# MODULE 3: QUALITY GUARDIAN AUDIT
# =============================================================================


@pytest.mark.asyncio
async def test_module3_quality_guardian_endpoints_and_live_centre_analytics(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("ENV", "demo")
    monkeypatch.setenv("AUTH_STUB_MODE", "true")

    # WHO Golden 20 within +/- 0.01 SD
    golden = json.loads((REFERENCE_DIR / "who_anthro_golden_20.json").read_text(encoding="utf-8"))
    for case in golden:
        dob = date(2023, 1, 1)
        res = calculate_who_zscores(
            sex=case["sex"],
            weight_kg=case["weight_kg"],
            height_cm=case["height_cm"],
            posture=case["posture"],
            dob=dob,
            measurement_date=dob + timedelta(days=case["age_days"]),
        )
        assert abs(res.whz - case["expected_whz"]) <= 0.01
        assert abs(res.waz - case["expected_waz"]) <= 0.01
        assert abs(res.haz - case["expected_haz"]) <= 0.01

    today = get_now().date()
    # Future date and age > 59m traps
    fut = evaluate_measurement_quality(
        MeasurementInput(
            sex="F",
            dob=today - timedelta(days=365),
            measurement_date=today + timedelta(days=1),
            weight_kg=8.9,
            height_cm=74.0,
            posture="RECUMBENT",
        ),
        reference_today=today,
    )
    assert "ERR_FUTURE_DATE" in fut.validation_error_codes

    over59 = evaluate_measurement_quality(
        MeasurementInput(
            sex="M",
            dob=today - timedelta(days=1860),
            measurement_date=today,
            weight_kg=16.0,
            height_cm=105.0,
            posture="STANDING",
        ),
        reference_today=today,
    )
    assert "ERR_AGE_OUT_OF_BOUNDS" in over59.validation_error_codes

    # > 15% single-month weight jump
    wt_jump = evaluate_measurement_quality(
        MeasurementInput(
            sex="F",
            dob=today - timedelta(days=365),
            measurement_date=today,
            weight_kg=10.5,
            height_cm=75.0,
            posture="RECUMBENT",
        ),
        prior_valid_measurements=[
            PriorMeasurement(
                measurement_date=today - timedelta(days=30),
                weight_kg=8.5,
                height_cm=74.0,
            )
        ],
        reference_today=today,
    )
    assert wt_jump.quality_status == QualityStatus.FLAGGED_LONGITUDINAL
    assert "ERR_EXTREME_WEIGHT_DELTA" in wt_jump.validation_error_codes

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as client:
        # Age-gated MUAC HTTP 422 on /api/v1/quality/evaluate
        dob_4m = (today - timedelta(days=120)).isoformat()
        r_muac_422 = await client.post(
            "/api/v1/quality/evaluate",
            headers={"X-Dev-Role": "AWW", "X-Dev-Scope-Id": "AWC-GDC-001"},
            json={
                "sex": "F",
                "dob": dob_4m,
                "measurement_date": today.isoformat(),
                "weight_kg": 6.2,
                "height_cm": 62.0,
                "posture": "RECUMBENT",
                "muac_cm": 11.0,
            },
        )
        assert r_muac_422.status_code == 422

        # Live DB centre analytics via DPO endpoints (anchor reference date to seeded cohort max measurement date)
        async with AsyncSessionLocal() as db:
            await set_system_rls_context(db)
            latest_meas_date = await db.scalar(
                text(
                    "SELECT MAX(measurement_date) FROM clinical_core.measurements "
                    "WHERE pseudonym_id IN (SELECT pseudonym_id FROM clinical_core.beneficiaries WHERE source_child_ref LIKE 'PT-GDC-%')"
                )
            )
        if latest_meas_date is not None:
            monkeypatch.setattr(
                "app.quality.router.get_now",
                lambda: datetime.combine(latest_meas_date, datetime.min.time(), tzinfo=timezone.utc),
            )
        dpo_headers = {"X-Dev-Role": "DPO", "X-Dev-Scope-Id": "GDC"}
        r_scores = await client.get("/api/v1/quality/awc-scores", headers=dpo_headers)
        assert r_scores.status_code == 200
        scores = r_scores.json()
        assert len(scores) == 150
        heaping_awcs = {s["awc_id"] for s in scores if s["digit_heaping_alert"]}
        drift_awcs = {s["awc_id"] for s in scores if s["scale_drift_alert"]}
        assert heaping_awcs == {
            "AWC-GDC-001",
            "AWC-GDC-002",
            "AWC-GDC-003",
            "AWC-GDC-004",
            "AWC-GDC-005",
        }
        assert drift_awcs == {"AWC-GDC-006", "AWC-GDC-007"}

        r_drift = await client.get("/api/v1/quality/scale-drift-alerts", headers=dpo_headers)
        assert r_drift.status_code == 200
        assert {s["awc_id"] for s in r_drift.json()} == {"AWC-GDC-006", "AWC-GDC-007"}


@pytest.mark.asyncio
async def test_module3_nightly_quality_analytics_celery_task() -> None:
    assert "compute-nightly-awc-quality-scores" in celery_app.conf.beat_schedule
    assert "app.quality.tasks.compute_nightly_awc_quality_scores" in celery_app.tasks

    test_ref = date(2026, 12, 3)
    score_prefix = f"%-{test_ref.strftime('%Y%m%d')}"
    try:
        async with AsyncSessionLocal() as db:
            summary = await run_nightly_quality_analytics(db, reference_date=test_ref)
            assert summary["awcs_scored"] == 150
            assert summary["scale_drift_alerts"] == 2
            assert summary["digit_heaping_alerts"] == 5

            cnt = await db.scalar(
                text("SELECT COUNT(*) FROM clinical_core.awc_quality_scores WHERE score_id LIKE :pat"),
                {"pat": score_prefix},
            )
            assert cnt == 150
    finally:
        async with AsyncSessionLocal() as db:
            await set_system_rls_context(db)
            await db.execute(
                text("DELETE FROM clinical_core.awc_quality_scores WHERE score_id LIKE :pat"),
                {"pat": score_prefix},
            )
            await db.commit()


# =============================================================================
# MODULE 4: CLINICAL DECISION ENGINE AUDIT
# =============================================================================


@pytest.mark.asyncio
async def test_module4_clinical_cutoffs_trends_maternal_newborn_and_intake_handoff() -> None:
    today = date(2026, 11, 27)

    # Exact WHZ, MUAC, WAZ, HAZ boundaries
    assert (
        ClinicalFlag.SAM_UNCOMPLICATED
        in evaluate_child_protocol_2023(age_months=12, weight_kg=6.5, whz=-3.01, waz=-2.0, haz=-1.0).tier1_flags
    )
    assert (
        ClinicalFlag.MAM
        in evaluate_child_protocol_2023(age_months=12, weight_kg=7.0, whz=-2.99, waz=-1.9, haz=-1.0).tier1_flags
    )
    assert (
        ClinicalFlag.NORMAL
        in evaluate_child_protocol_2023(age_months=12, weight_kg=8.0, whz=-2.00, waz=-1.5, haz=-1.0).tier1_flags
    )
    assert (
        ClinicalFlag.SAM_UNCOMPLICATED
        in evaluate_child_protocol_2023(age_months=12, weight_kg=8.5, whz=-1.0, waz=-1.0, haz=-1.0, muac_cm=11.4).tier1_flags
    )
    assert (
        ClinicalFlag.MAM
        in evaluate_child_protocol_2023(age_months=12, weight_kg=8.5, whz=-1.0, waz=-1.0, haz=-1.0, muac_cm=11.5).tier1_flags
    )
    assert (
        ClinicalFlag.NORMAL
        in evaluate_child_protocol_2023(age_months=12, weight_kg=8.5, whz=-1.0, waz=-1.0, haz=-1.0, muac_cm=12.5).tier1_flags
    )
    suw_stunt = evaluate_child_protocol_2023(age_months=12, weight_kg=6.5, whz=-1.0, waz=-3.01, haz=-3.01)
    assert ClinicalFlag.SUW in suw_stunt.tier1_flags
    assert ClinicalFlag.STUNTED in suw_stunt.tier1_flags
    muw_stunt = evaluate_child_protocol_2023(age_months=12, weight_kg=7.5, whz=-1.0, waz=-2.01, haz=-2.01)
    assert ClinicalFlag.MUW in muw_stunt.tier1_flags
    assert ClinicalFlag.STUNTED in muw_stunt.tier1_flags

    # EW-1 negative control [7.5, 7.6, 7.6] vs positive [7.5, 7.5, 7.4]
    dob_12m = today - timedelta(days=365)
    ew1_pos = evaluate_clinical_measurement(
        ClinicalMeasurementRequest(
            pseudonym_id="PS-EW1P",
            awc_id="AWC-GDC-001",
            village_lgd_code="538401",
            measurement_id="MEAS-EW1P",
            sex="F",
            dob=dob_12m,
            measurement_date=today,
            weight_kg=7.4,
            height_cm=74.0,
            posture="RECUMBENT",
            prior_visits=[
                PriorClinicalVisit(measurement_date=today - timedelta(days=60), weight_kg=7.5, height_cm=73.0),
                PriorClinicalVisit(measurement_date=today - timedelta(days=30), weight_kg=7.5, height_cm=73.5),
            ],
        ),
        reference_today=today,
    )
    assert ClinicalFlag.FALTERING_WEIGHT_2M in ew1_pos.tier1_flags

    ew1_neg = evaluate_clinical_measurement(
        ClinicalMeasurementRequest(
            pseudonym_id="PS-EW1N",
            awc_id="AWC-GDC-001",
            village_lgd_code="538401",
            measurement_id="MEAS-EW1N",
            sex="F",
            dob=dob_12m,
            measurement_date=today,
            weight_kg=7.6,
            height_cm=74.0,
            posture="RECUMBENT",
            prior_visits=[
                PriorClinicalVisit(measurement_date=today - timedelta(days=60), weight_kg=7.5, height_cm=73.0),
                PriorClinicalVisit(measurement_date=today - timedelta(days=30), weight_kg=7.6, height_cm=73.5),
            ],
        ),
        reference_today=today,
    )
    assert ClinicalFlag.FALTERING_WEIGHT_2M not in ew1_neg.tier1_flags

    # Maternal Hb 6.9 / 7.0 / 11.0 + Newborn 2.49 / 1.79 / 1.49 / 36w + HBNC schedule
    assert ClinicalFlag.PW_SEVERE_ANAEMIA in evaluate_maternal_anc(
        MaternalAncInput(
            mother_pseudonym_id="PS-M1",
            source_record_id="M1",
            awc_id="AWC-GDC-001",
            village_lgd_code="538401",
            visit_date=today,
            hb_g_dl=6.9,
        )
    ).tier1_flags
    assert ClinicalFlag.PW_ANAEMIA in evaluate_maternal_anc(
        MaternalAncInput(
            mother_pseudonym_id="PS-M2",
            source_record_id="M2",
            awc_id="AWC-GDC-001",
            village_lgd_code="538401",
            visit_date=today,
            hb_g_dl=7.0,
        )
    ).tier1_flags
    assert ClinicalFlag.NORMAL in evaluate_maternal_anc(
        MaternalAncInput(
            mother_pseudonym_id="PS-M3",
            source_record_id="M3",
            awc_id="AWC-GDC-001",
            village_lgd_code="538401",
            visit_date=today,
            hb_g_dl=11.0,
        )
    ).tier1_flags

    assert ClinicalFlag.DAY1_LBW_WATCHLIST in evaluate_newborn_birth(
        NewbornBirthInput(
            pseudonym_id="PS-B1",
            source_record_id="B1",
            awc_id="AWC-GDC-001",
            village_lgd_code="538401",
            delivery_date=today,
            birth_weight_kg=2.49,
        )
    ).tier1_flags
    assert ClinicalFlag.DAY1_FACILITY_CARE_LBW in evaluate_newborn_birth(
        NewbornBirthInput(
            pseudonym_id="PS-B2",
            source_record_id="B2",
            awc_id="AWC-GDC-001",
            village_lgd_code="538401",
            delivery_date=today,
            birth_weight_kg=1.79,
        )
    ).tier1_flags
    vlbw = evaluate_newborn_birth(
        NewbornBirthInput(
            pseudonym_id="PS-B3",
            source_record_id="B3",
            awc_id="AWC-GDC-001",
            village_lgd_code="538401",
            delivery_date=today,
            birth_weight_kg=1.49,
            gestational_age_weeks=36,
        )
    )
    assert ClinicalFlag.DAY1_VLBW_URGENT in vlbw.tier1_flags
    assert ClinicalFlag.DAY1_PRETERM in vlbw.tier1_flags
    assert [d for d, _ in build_hbnc_schedule(today)] == list(HBNC_VISIT_DAYS)

    # Stateless byte-identical JSON + CaseIntakeService DTO handoff
    fixed_ts = get_now()
    sam_req = ClinicalMeasurementRequest(
        pseudonym_id="PS-STAT",
        awc_id="AWC-GDC-001",
        village_lgd_code="538401",
        measurement_id="MEAS-STAT",
        sex="F",
        dob=dob_12m,
        measurement_date=today,
        weight_kg=6.1,
        height_cm=74.0,
        posture="RECUMBENT",
        oedema_grade="++",
    )
    dto_1 = evaluate_clinical_measurement(sam_req, reference_today=today, ingested_at=fixed_ts)
    dto_2 = evaluate_clinical_measurement(sam_req, reference_today=today, ingested_at=fixed_ts)
    assert dto_1.model_dump_json() == dto_2.model_dump_json()

    intake = CaseIntakeService()
    intake_res = await intake.process_evaluation(None, dto_1)
    assert intake_res.resulting_status == CaseStatus.FLAGGED
    assert intake_res.routed_to_express_lane is True

    # EW-3 velocity check: MAM child with < 5 g/kg/day over >= 28 days triggers STAGNANT_MAM (2 visits)
    ew3_slow = evaluate_clinical_measurement(
        ClinicalMeasurementRequest(
            pseudonym_id="PS-EW3-SLOW",
            awc_id="AWC-GDC-001",
            village_lgd_code="538401",
            measurement_id="MEAS-EW3-SLOW",
            sex="F",
            dob=dob_12m,
            measurement_date=today,
            weight_kg=7.1,  # 7.0 -> 7.1 over 30d = 0.48 g/kg/day (< 5 g/kg/day)
            height_cm=74.0,
            posture="RECUMBENT",
            prior_visits=[
                PriorClinicalVisit(
                    measurement_date=today - timedelta(days=30),
                    weight_kg=7.0,
                    height_cm=73.5,
                )
            ],
        ),
        reference_today=today,
    )
    assert ClinicalFlag.MAM in ew3_slow.tier1_flags
    assert ClinicalFlag.STAGNANT_MAM in ew3_slow.tier1_flags

    ew3_fast = evaluate_clinical_measurement(
        ClinicalMeasurementRequest(
            pseudonym_id="PS-EW3-FAST",
            awc_id="AWC-GDC-001",
            village_lgd_code="538401",
            measurement_id="MEAS-EW3-FAST",
            sex="F",
            dob=dob_12m,
            measurement_date=today,
            weight_kg=7.25,  # 6.0 -> 7.25 over 30d = 6.94 g/kg/day (>= 5 g/kg/day)
            height_cm=74.0,
            posture="RECUMBENT",
            prior_visits=[
                PriorClinicalVisit(
                    measurement_date=today - timedelta(days=30),
                    weight_kg=6.0,
                    height_cm=73.5,
                )
            ],
        ),
        reference_today=today,
    )
    assert ClinicalFlag.STAGNANT_MAM not in ew3_fast.tier1_flags


# =============================================================================
# MODULE 5: TIER 2 ML RANKER AUDIT
# =============================================================================


def test_module5_ml_ranker_non_suppression_and_50_child_latency(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("TIER2_MODEL_ENABLED", "shadow_only")

    # MlRankResult schema contains zero clinical diagnosis/status/severity fields
    forbidden_schema_fields = {"clinical_flag", "tier1_flags", "case_status", "severity"}
    assert forbidden_schema_fields.isdisjoint(set(MlRankResult.model_fields.keys()))

    # Tier 1 SAM child with low ML risk features retains SAM untouched
    today = date(2026, 11, 27)
    sam_dto = evaluate_clinical_measurement(
        ClinicalMeasurementRequest(
            pseudonym_id="PS-M5-SAM",
            awc_id="AWC-GDC-001",
            village_lgd_code="538401",
            measurement_id="MEAS-M5",
            sex="M",
            dob=today - timedelta(days=365),
            measurement_date=today,
            weight_kg=6.3,
            height_cm=74.0,
            posture="RECUMBENT",
        ),
        reference_today=today,
    )
    low_risk = ChildMlFeatures(
        pseudonym_id="PS-M5-SAM",
        whz=-3.1,
        waz=-2.0,
        haz=0.0,
        age_months=36.0,
        sex_binary=1,
        awc_quality_score=98.0,
        distance_to_phc_km=2.0,
    )
    enriched = enrich_evaluated_dto_with_ml(sam_dto, low_risk)
    assert enriched.tier1_flags == sam_dto.tier1_flags
    assert ClinicalFlag.SAM_UNCOMPLICATED in enriched.tier1_flags

    # 50-child CPU SHAP latency < 250 ms (warm explainer)
    batch50 = [
        ChildMlFeatures(
            pseudonym_id=f"PS-B50-{i:02d}",
            whz=-2.8 + (i % 5) * 0.4,
            waz=-2.4,
            haz=-1.5,
            age_months=12.0 + (i % 36),
            sex_binary=i % 2,
            whz_velocity_30d=-0.2,
            weight_velocity_30d=0.1,
            consecutive_faltering_months=i % 3,
            prior_missed_followups=i % 2,
            birth_lbw_flag=i % 2,
            is_migrant_flag=i % 2,
            awc_quality_score=80.0,
            distance_to_phc_km=5.0 + i * 0.3,
            monsoon_season_flag=i % 2,
        )
        for i in range(50)
    ]
    # Ensure cached bundle/explainer is loaded before timing worklist execution
    _ = score_child_ml(batch50[0])

    t0 = time.perf_counter()
    results = [score_child_ml(item) for item in batch50]
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    assert elapsed_ms < 250.0, f"50-child SHAP latency exceeded 250 ms: {elapsed_ms:.2f} ms"
    assert all(1 <= len(r.shap_reasons) <= 3 for r in results)
    assert _format_shap_reason("sex_binary", low_risk) == "Sex-stratified growth-risk profile"


@pytest.mark.asyncio
async def test_module5_ml_cross_process_determinism_metrics_and_toggle(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    # 1. Cross-process determinism across separate Python subprocesses
    script = (
        "import json, pathlib; "
        "from app.ml_ranker.trainer import train_and_save_tier2_models, MODEL_ARTIFACT_PATH; "
        "import numpy as np; "
        "tmp = pathlib.Path({out!r}); "
        "b = train_and_save_tier2_models(artifact_path=tmp, seed=42); "
        "x = np.ones((2, len(b['feature_names']))); "
        "p = b['deterioration_model'].predict_proba(x)[:, 1].tolist(); "
        "print(json.dumps({{'p': p, 'metrics': b['evaluation_metrics']}}))"
    )
    res1 = subprocess.check_output(
        [sys.executable, "-c", script.format(out=str(tmp_path / "p1.joblib"))],
        cwd=str(BACKEND_DIR),
        text=True,
    ).strip().splitlines()[-1]
    res2 = subprocess.check_output(
        [sys.executable, "-c", script.format(out=str(tmp_path / "p2.joblib"))],
        cwd=str(BACKEND_DIR),
        text=True,
    ).strip().splitlines()[-1]
    d1, d2 = json.loads(res1), json.loads(res2)
    assert d1["p"] == d2["p"]
    assert d1["metrics"] == d2["metrics"]

    # 2. Live /api/v1/ml/evaluation-metrics and /api/v1/ml/toggle-mode endpoints
    monkeypatch.setenv("ENV", "demo")
    monkeypatch.setenv("AUTH_STUB_MODE", "true")
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as client:
            dpo_hdr = {"X-Dev-Role": "DPO", "X-Dev-Scope-Id": "GDC"}
            aww_hdr = {"X-Dev-Role": "AWW", "X-Dev-Scope-Id": "AWC-GDC-001"}

            r_eval = await client.get("/api/v1/ml/evaluation-metrics", headers=dpo_hdr)
            assert r_eval.status_code == 200, r_eval.text
            ej = r_eval.json()
            assert "artifact_path" not in ej
            assert ej["metrics"]["deterioration_pr_auc"] > 0.5
            assert "tier1_baseline_f1" in ej["metrics"]

            assert (await client.post("/api/v1/ml/toggle-mode", headers=aww_hdr, json={"mode": "active"})).status_code == 403
            r_tog = await client.post("/api/v1/ml/toggle-mode", headers=dpo_hdr, json={"mode": "active"})
            assert r_tog.status_code == 200, r_tog.text
            assert r_tog.json()["mode"] == "active"

            r_score = await client.post(
                "/api/v1/ml/score",
                headers=aww_hdr,
                json={
                    "pseudonym_id": "PS-GDC-TOG",
                    "whz": -2.5,
                    "waz": -2.2,
                    "haz": -1.5,
                    "age_months": 14.0,
                    "sex_binary": 1,
                },
            )
            assert r_score.status_code == 200
            assert r_score.json()["mode"] == "active"

            r_restore = await client.post("/api/v1/ml/toggle-mode", headers=dpo_hdr, json={"mode": "shadow_only"})
            assert r_restore.status_code == 200
    finally:
        set_tier2_mode(None)


# =============================================================================
# MODULE 6: BHASHINI VOICE & NOTIFICATIONS AUDIT
# =============================================================================


@pytest.mark.asyncio
async def test_module6_voice_httpx_mock_and_notifications_mock_outbox(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # 0. Marathi/Hindi spoken numbers + Devanagari digits offline parser
    mr_spoken = parse_clinical_voice(
        VoiceTriageRequest(
            pseudonym_id="PS-GDC-SP1",
            awc_id="AWC-GDC-001",
            language="mr",
            transcript_text="वजन सात पॉईंट आठ किलो, उंची अडुसष्ट पॉईंट पाच सेमी",
        )
    )
    assert mr_spoken.extracted_measurements["weight_kg"] == 7.8
    assert mr_spoken.extracted_measurements["height_cm"] == 68.5

    hi_spoken = parse_clinical_voice(
        VoiceTriageRequest(
            pseudonym_id="PS-GDC-SP2",
            awc_id="AWC-GDC-001",
            language="hi",
            transcript_text="वजन ७.८ किलो, ऊंचाई अड़सठ पॉइंट पांच सेमी",
        )
    )
    assert hi_spoken.extracted_measurements["weight_kg"] == 7.8
    assert hi_spoken.extracted_measurements["height_cm"] == 68.5

    # 1. Mocked live Bhashini ULCA discovery + Dhruva inference vs mock_bhashini=true gate
    bhashini_client._LOCAL_ULCA_CACHE.clear()
    monkeypatch.setenv("BHASHINI_API_KEY", "test-key")
    monkeypatch.setenv("BHASHINI_USER_ID", "test-user")
    monkeypatch.setenv("MOCK_BHASHINI", "true")

    gated_res = await run_voice_triage(
        VoiceTriageRequest(
            pseudonym_id="PS-GDC-VOICE00",
            awc_id="AWC-GDC-001",
            language="mr",
            transcript_text="वजन 7.8 किलो",
            audio_base64="ZmFrZS1hdWRpbw==",
        )
    )
    assert gated_res.mode == "offline_fallback"

    monkeypatch.setenv("MOCK_BHASHINI", "false")
    calls = 0

    class _MockResp:
        def __init__(self, payload: dict) -> None:
            self._payload = payload

        def raise_for_status(self) -> None:
            return None

        def json(self) -> dict:
            return self._payload

    class _MockClient:
        def __init__(self, *args, **kwargs):
            del args, kwargs

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return False

        async def post(self, url, *args, **kwargs):
            del args, kwargs
            nonlocal calls
            calls += 1
            if "getModelsPipeline" in str(url):
                return _MockResp(
                    {
                        "pipelineInferenceAPIEndPoint": {
                            "callbackUrl": "https://dhruva-api.bhashini.gov.in/services/inference/pipeline",
                            "inferenceApiKey": {"name": "Authorization", "value": "inf-key"},
                        },
                        "pipelineResponseConfig": [
                            {"taskType": "asr", "config": [{"serviceId": "ai4bharat/conformer-mr"}]}
                        ],
                    }
                )
            return _MockResp({"pipelineResponse": [{"output": [{"source": "वजन 7.8 किलो, उंची 74 सेमी"}]}]})

    monkeypatch.setattr(httpx, "AsyncClient", _MockClient)
    v_res = await run_voice_triage(
        VoiceTriageRequest(
            pseudonym_id="PS-GDC-VOICE99",
            awc_id="AWC-GDC-001",
            language="mr",
            audio_base64="ZmFrZS1hdWRpbw==",
        )
    )
    assert calls == 2  # ULCA config discovery + Dhruva ASR inference
    assert v_res.mode == "bhashini_live"
    assert v_res.extracted_measurements["weight_kg"] == 7.8
    assert v_res.extracted_measurements["height_cm"] == 74.0

    # Second call reuses 24h cached ULCA config (only 1 inference POST)
    _ = await run_voice_triage(
        VoiceTriageRequest(
            pseudonym_id="PS-GDC-VOICE99",
            awc_id="AWC-GDC-001",
            language="mr",
            audio_base64="ZmFrZS1hdWRpbw==",
        )
    )
    assert calls == 3

    # 2. Zero-PII guards on SafeTemplateVars, SafeNotificationPayload, and sanitizer
    for bad_field in ("child_name", "mother_name", "diagnosis_text"):
        with pytest.raises(ValidationError):
            SafeTemplateVars(**{bad_field: "Forbidden"})
        with pytest.raises(ValidationError):
            SafeNotificationPayload(
                pseudonym_id="PS-GDC-617604",
                template_code="EXPRESS_SAM_REFERRAL",
                **{bad_field: "Forbidden"},
            )

    with pytest.raises(ValueError, match="PII_LEAK_BLOCKED"):
        assert_no_pii_in_text("Call 9876543210")

    for lang in ("en", "mr", "hi"):
        msg = render_template(
            "EXPRESS_SAM_REFERRAL",
            lang,
            {
                "pseudonym_id": "PS-GDC-617604",
                "awc_name": "AWC Porla",
                "village_name": "Porla",
                "visit_window": "2h",
                "action_summary": "NRC",
            },
        )
        assert "PS-GDC-617604" in msg

    # 3. Live MOCK_SMS dispatch writes to notification_logs & surfaces in mock-sms-outbox
    monkeypatch.setenv("ENV", "demo")
    monkeypatch.setenv("MOCK_SMS", "true")
    monkeypatch.setenv("AUTH_STUB_MODE", "true")

    created_notifs: list[str] = []
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as client:
            r_disp = await client.post(
                "/api/v1/webhooks/dispatch-safe",
                headers={"X-Dev-Role": "AWW", "X-Dev-Scope-Id": "AWC-GDC-001"},
                json={
                    "pseudonym_id": "PS-GDC-617604",
                    "template_code": "EXPRESS_SAM_REFERRAL",
                    "language": "mr",
                    "urgency": "EXPRESS",
                    "awc_name": "AWC Porla",
                    "village_name": "Porla",
                    "visit_window": "2h",
                    "action_summary": "Express NRC check",
                    "recipient_user_id": "stub-aww-01",
                },
            )
            assert r_disp.status_code == 200, r_disp.text
            nid = r_disp.json()["notif_id"]
            created_notifs.append(nid)

            async with AsyncSessionLocal() as db:
                await set_system_rls_context(db)
                status_val = await db.scalar(
                    text("SELECT delivery_status FROM clinical_core.notification_logs WHERE notif_id = :nid"),
                    {"nid": nid},
                )
                assert status_val == "MOCK_SENT"

            r_outbox = await client.get("/api/v1/demo/mock-sms-outbox")
            assert r_outbox.status_code == 200
            outbox_ids = {m["notif_id"] for m in r_outbox.json()["messages"]}
            assert nid in outbox_ids

            # Delivery receipt webhook progression (SENT -> DELIVERED -> CLICKED) + 404 missing
            r_wh_del = await client.post(
                "/api/v1/webhooks/notifications",
                headers={"X-Dev-Role": "AWW", "X-Dev-Scope-Id": "AWC-GDC-001"},
                json={"notif_id": nid, "event": "DELIVERED"},
            )
            assert r_wh_del.status_code == 200, r_wh_del.text
            assert r_wh_del.json()["delivery_status"] == "DELIVERED"
            assert r_wh_del.json()["delivered_at"] is not None

            r_wh_clk = await client.post(
                "/api/v1/webhooks/notifications",
                headers={"X-Dev-Role": "AWW", "X-Dev-Scope-Id": "AWC-GDC-001"},
                json={"notif_id": nid, "event": "CLICKED"},
            )
            assert r_wh_clk.status_code == 200
            assert r_wh_clk.json()["delivery_status"] == "CLICKED"
            assert r_wh_clk.json()["clicked_at"] is not None

            assert (
                await client.post(
                    "/api/v1/webhooks/notifications",
                    headers={"X-Dev-Role": "AWW", "X-Dev-Scope-Id": "AWC-GDC-001"},
                    json={"notif_id": "notif-does-not-exist", "event": "FAILED"},
                )
            ).status_code == 404

            # Routine fatigue cap (max 3/day -> 4th becomes DIGEST_QUEUED; EXPRESS bypasses cap)
            cap_recipient = f"cap-user-{uuid4().hex[:6]}"
            cap_statuses: list[str] = []
            for _ in range(4):
                r_r = await client.post(
                    "/api/v1/webhooks/dispatch-safe",
                    headers={"X-Dev-Role": "AWW", "X-Dev-Scope-Id": "AWC-GDC-001"},
                    json={
                        "pseudonym_id": "PS-GDC-617604",
                        "template_code": "POST_DISCHARGE_FOLLOWUP",
                        "language": "mr",
                        "urgency": "ROUTINE",
                        "awc_name": "AWC Porla",
                        "village_name": "Porla",
                        "visit_window": "Day 15",
                        "action_summary": "Routine follow-up",
                        "recipient_user_id": cap_recipient,
                    },
                )
                assert r_r.status_code == 200
                created_notifs.append(r_r.json()["notif_id"])
                cap_statuses.append(r_r.json()["delivery_status"])
            assert cap_statuses == ["MOCK_SENT", "MOCK_SENT", "MOCK_SENT", "DIGEST_QUEUED"]

            r_exp = await client.post(
                "/api/v1/webhooks/dispatch-safe",
                headers={"X-Dev-Role": "AWW", "X-Dev-Scope-Id": "AWC-GDC-001"},
                json={
                    "pseudonym_id": "PS-GDC-617604",
                    "template_code": "EXPRESS_SAM_REFERRAL",
                    "language": "mr",
                    "urgency": "EXPRESS",
                    "awc_name": "AWC Porla",
                    "village_name": "Porla",
                    "visit_window": "2h",
                    "action_summary": "Urgent referral",
                    "recipient_user_id": cap_recipient,
                },
            )
            assert r_exp.status_code == 200
            created_notifs.append(r_exp.json()["notif_id"])
            assert r_exp.json()["delivery_status"] == "MOCK_SENT"
    finally:
        await _cleanup_audit_records(notif_ids=created_notifs)


# =============================================================================
# MODULE 7: DPO SUPPLY-DEMAND FORECAST & SUPPRESSION AUDIT
# =============================================================================


@pytest.mark.asyncio
async def test_module7_analytics_supply_math_suppression_and_zero_pii(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("ENV", "demo")
    monkeypatch.setenv("AUTH_STUB_MODE", "true")

    # Small-cell 2D suppression (1..4 -> "<5" + complementary secondary suppression)
    fc_rows = [
        BlockSupplyForecast(
            block_id="BLK-SMALL",
            block_name="Small Block",
            uncomplicated_sam_count=2,
            complicated_sam_count=1,
            anaemic_pw_count=5,
            rutf_sachets_30d=2 * 75,
            f75_f100_packets_30d=1 * 40,
            ifa_tablets_30d=5 * 30,
            current_rutf_stock=0,
            current_ifa_stock=0,
            rutf_days_of_stock=0.0,
            ifa_days_of_stock=0.0,
            rutf_stockout_alert=True,
            ifa_stockout_alert=True,
        ),
        BlockSupplyForecast(
            block_id="BLK-TEST",
            block_name="Test Block",
            uncomplicated_sam_count=10,
            complicated_sam_count=6,
            anaemic_pw_count=8,
            rutf_sachets_30d=10 * 75,
            f75_f100_packets_30d=6 * 40,
            ifa_tablets_30d=8 * 30,
            current_rutf_stock=0,
            current_ifa_stock=0,
            rutf_days_of_stock=0.0,
            ifa_days_of_stock=0.0,
            rutf_stockout_alert=True,
            ifa_stockout_alert=True,
        ),
    ]
    suppressed = suppress_supply_forecasts(fc_rows)
    assert suppressed[0]["uncomplicated_sam_count"] == "<5"
    assert suppressed[1]["uncomplicated_sam_count"] == "<5"  # Secondary complementary masking
    assert suppressed[0]["rutf_sachets_30d"] == "<5"
    assert suppressed[0]["f75_f100_packets_30d"] == "<5"
    assert suppressed[0]["weekly_thr_packets"] == "<5"
    assert suppressed[0]["weekly_ors_zinc_kits"] == "<5"
    assert suppressed[0]["nrc_bed_utilization_pct"] == "<5"

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as client:
        dpo_headers = {"X-Dev-Role": "DPO", "X-Dev-Scope-Id": "GDC"}
        aww_headers = {"X-Dev-Role": "AWW", "X-Dev-Scope-Id": "AWC-GDC-001"}
        r_sum = await client.get("/api/v1/analytics/district-summary", headers=dpo_headers)
        r_fc = await client.get("/api/v1/analytics/supply-forecast", headers=dpo_headers)
        r_fcs = await client.get("/api/v1/analytics/supply-forecast/suppressed", headers=dpo_headers)
        r_nfhs = await client.get("/api/v1/analytics/nfhs-benchmarks", headers=dpo_headers)
        r_aud = await client.get("/api/v1/analytics/random-audit-sample?sample_size=10", headers=dpo_headers)

        assert r_sum.status_code == 200
        assert r_fc.status_code == 200
        assert r_fcs.status_code == 200
        assert r_nfhs.status_code == 200
        assert r_aud.status_code == 200
        assert (await client.get("/api/v1/analytics/random-audit-sample", headers=aww_headers)).status_code == 403

        # Mothers must be excluded from total_children (exactly 6,000 children)
        assert r_sum.json()["total_children"] == 6000

        # NFHS benchmark alignment
        nfhs_j = r_nfhs.json()
        assert nfhs_j["nfhs5_gadchiroli_wasting_pct"] == 30.0
        assert nfhs_j["nfhs5_gadchiroli_severe_wasting_pct"] == 16.5

        # Random audit sample strictly unflagged NORMAL valid children with zero PII
        aud_j = r_aud.json()
        assert aud_j["sample_size"] == 10
        assert aud_j["criteria"] == "NORMAL_VALID_UNFLAGGED"
        for item in aud_j["items"]:
            assert item["care_level"] == "ROUTINE_AWC"
            assert item["quality_status"] == "VALID"
            for forbidden in ("child_name", "mother_name", "guardian_phone", "abha"):
                assert forbidden not in item

        # Zero individual beneficiary PII leaked on DPO aggregate endpoints
        for payload in (r_sum.text, r_fc.text, r_fcs.text, r_nfhs.text):
            assert "PS-GDC-" not in payload
            assert "child_name" not in payload
            assert "mother_name" not in payload

        # Verify exact live RUTF/F-75/IFA + weekly/NRC demand math against block counts
        for blk in r_fc.json():
            assert blk["rutf_sachets_30d"] == blk["uncomplicated_sam_count"] * 75
            assert blk["f75_f100_packets_30d"] == blk["complicated_sam_count"] * 40
            assert blk["ifa_tablets_30d"] >= blk["anaemic_pw_count"] * 30
            assert blk["weekly_thr_packets"] == blk["uncomplicated_sam_count"] * 7
            assert blk["weekly_ors_zinc_kits"] == blk["uncomplicated_sam_count"] + blk["complicated_sam_count"]
            assert 0.0 <= blk["nrc_bed_utilization_pct"] <= 100.0
