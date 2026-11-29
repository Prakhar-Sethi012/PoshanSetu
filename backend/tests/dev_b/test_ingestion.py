from datetime import date, timedelta
import io
from pathlib import Path

import pytest

from app.ingestion.fingerprints import DEFAULT_FINGERPRINT_REGISTRY, InMemoryFingerprintRegistry
from app.ingestion.pipeline import ingest_poshan_file, ingest_rch_fhir_bundle, ingest_register_bulk
from app.main import app
from app.shared.clock import get_now
from app.shared.enums import CareLevel, ClinicalFlag, QualityStatus


def _run_sync_no_await(coro):
    try:
        coro.send(None)
    except StopIteration as exc:
        return exc.value
    raise AssertionError("Expected coroutine to complete without awaiting I/O")


def _sample_poshan_csv() -> bytes:
    today = get_now().date()
    dob_12m = (today - timedelta(days=365)).isoformat()
    m_date = today.isoformat()
    lines = [
        "AWC_Code,Beneficiary_ID,Child_Name,Mother_Name,Gender,DOB,Weighing_Date,Weight_kg,Height_cm,Posture,MUAC_cm,Oedema,ABHA_ID,migration_status",
        # 1. Healthy child (VALID, NORMAL)
        f"AWC-GDC-001,PT-ING-001,Aarohi Madavi,Savita Madavi,F,{dob_12m},{m_date},8.9,74.0,RECUMBENT,13.5,NONE,91-1111-2222-3333,RESIDENT",
        # 2. SAM complicated child (VALID, SAM_COMPLICATED, Express Lane)
        f"AWC-GDC-001,PT-ING-002,Diya Pendor,Meena Pendor,F,{dob_12m},{m_date},6.1,74.0,RECUMBENT,11.0,++,91-4444-5555-6666,RESIDENT",
        # 3. Structural typo row (weight_kg=7800 -> FLAGGED_STRUCTURAL, zero clinical flags)
        f"AWC-GDC-001,PT-ING-003,Kavya Atram,Rekha Atram,F,{dob_12m},{m_date},7800,74.0,RECUMBENT,13.0,NONE,91-7777-8888-9999,RESIDENT",
        # 4. Migrant child with blank ABHA (routed_splink == 1)
        f"AWC-GDC-002,PT-ING-004,Vivaan Kove,Sunita Kove,M,{dob_12m},{m_date},9.5,75.5,RECUMBENT,13.2,NONE,,MIGRANT_IN",
        # 5. Malformed date row (captured in row_errors without crashing batch)
        f"AWC-GDC-002,PT-ING-005,BadDate Child,Anita,M,NOT-A-DATE,{m_date},9.0,75.0,RECUMBENT,13.0,NONE,91-0000-1111-2222,RESIDENT",
    ]
    return "\n".join(lines).encode("utf-8")


def test_poshan_csv_end_to_end_and_idempotent_dedup() -> None:
    registry = InMemoryFingerprintRegistry()
    csv_bytes = _sample_poshan_csv()

    # First upload
    receipt1 = _run_sync_no_await(
        ingest_poshan_file(raw_bytes=csv_bytes, filename="poshan_batch.csv", registry=registry)
    )
    assert receipt1.source_type == "POSHAN_CSV"
    assert receipt1.total_rows == 5
    assert receipt1.new_rows == 4
    assert receipt1.skipped_duplicates == 0
    assert receipt1.routed_quality_guardian == 1
    assert receipt1.routed_clinical_valid == 3
    assert receipt1.routed_express_lane == 1
    assert receipt1.routed_splink == 1
    assert len(receipt1.row_errors) == 1
    assert receipt1.row_errors[0]["row_index"] == 5

    evals = receipt1.evaluations
    assert len(evals) == 4
    assert ClinicalFlag.NORMAL in evals[0].tier1_flags
    assert ClinicalFlag.SAM_COMPLICATED in evals[1].tier1_flags
    assert evals[1].requires_express_lane is True
    assert evals[2].quality_status == QualityStatus.FLAGGED_STRUCTURAL
    assert evals[2].tier1_flags == []

    # Second upload of identical CSV -> idempotent SHA-256 skip
    receipt2 = _run_sync_no_await(
        ingest_poshan_file(raw_bytes=csv_bytes, filename="poshan_batch.csv", registry=registry)
    )
    assert receipt2.total_rows == 5
    assert receipt2.new_rows == 0
    assert receipt2.skipped_duplicates == 4
    assert receipt2.evaluations == []
    assert len(receipt2.row_errors) == 1


def test_register_bulk_ingestion() -> None:
    registry = InMemoryFingerprintRegistry()
    today = get_now().date()
    dob_12m = (today - timedelta(days=365)).isoformat()
    m_date = today.isoformat()

    bulk_receipt = _run_sync_no_await(
        ingest_register_bulk(
            rows=[
                {
                    "awc_id": "AWC-GDC-003",
                    "source_child_ref": "REG-BULK-01",
                    "child_name": "Kabir",
                    "mother_name": "Priya",
                    "sex": "M",
                    "dob": dob_12m,
                    "measurement_date": m_date,
                    "weight_kg": 9.6,
                    "height_cm": 75.7,
                    "posture": "RECUMBENT",
                }
            ],
            registry=registry,
        )
    )
    assert bulk_receipt.source_type == "REGISTER_BULK"
    assert bulk_receipt.new_rows == 1
    assert bulk_receipt.routed_clinical_valid == 1


def test_poshan_xlsx_ingestion() -> None:
    openpyxl = pytest.importorskip("openpyxl")
    registry = InMemoryFingerprintRegistry()
    today = get_now().date()
    dob_12m = (today - timedelta(days=365)).isoformat()
    m_date = today.isoformat()

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.append(["awc_id", "source_child_ref", "child_name", "mother_name", "sex", "dob", "measurement_date", "weight_kg", "height_cm", "posture"])
    ws.append(["AWC-GDC-001", "PT-XLSX-01", "Gauri", "Lata", "F", dob_12m, m_date, 8.9, 74.0, "RECUMBENT"])
    buf = io.BytesIO()
    wb.save(buf)

    xlsx_receipt = _run_sync_no_await(
        ingest_poshan_file(raw_bytes=buf.getvalue(), filename="export.xlsx", registry=registry)
    )
    assert xlsx_receipt.new_rows == 1
    assert xlsx_receipt.routed_clinical_valid == 1


def test_rch_uwin_fhir_bundle_ingestion_and_router() -> None:
    DEFAULT_FINGERPRINT_REGISTRY.clear()
    route_paths = set(app.openapi()["paths"].keys())
    assert "/api/v1/ingest/poshan-csv" in route_paths
    assert "/api/v1/ingest/rch-uwin" in route_paths
    assert "/api/v1/ingest/register-bulk" in route_paths
    assert "/api/v1/ingest/batches" in route_paths

    bundle = {
        "resourceType": "Bundle",
        "type": "collection",
        "entry": [{"resource": {"resourceType": "Observation"}}],
    }
    receipt = _run_sync_no_await(
        ingest_rch_fhir_bundle(bundle_json=bundle, registry=DEFAULT_FINGERPRINT_REGISTRY)
    )
    assert receipt.source_type == "RCH_FHIR"
    assert receipt.new_rows == 1
    assert receipt.routed_clinical_valid == 1
    assert len(receipt.evaluations) == 1
    assert ClinicalFlag.DAY1_LBW_WATCHLIST in receipt.evaluations[0].tier1_flags
    assert receipt.evaluations[0].care_level == CareLevel.HBNC_LBW_WATCHLIST

    # Duplicate FHIR bundle is idempotently skipped
    dup_receipt = _run_sync_no_await(
        ingest_rch_fhir_bundle(bundle_json=bundle, registry=DEFAULT_FINGERPRINT_REGISTRY)
    )
    assert dup_receipt.new_rows == 0
    assert dup_receipt.skipped_duplicates == 1

    batches = list(reversed(DEFAULT_FINGERPRINT_REGISTRY.batches))
    assert len(batches) >= 2


def test_ingestion_has_zero_pii_vault_references() -> None:
    ingest_dir = Path(__file__).resolve().parents[2] / "app" / "ingestion"
    for py_file in ingest_dir.glob("*.py"):
        src = py_file.read_text(encoding="utf-8").lower()
        assert "pii_vault" not in src, f"Forbidden pii_vault reference in {py_file.name}"
