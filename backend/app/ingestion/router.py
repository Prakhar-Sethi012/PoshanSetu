from __future__ import annotations

from typing import Any
from fastapi import APIRouter, Body, File, HTTPException, UploadFile

from app.ingestion.fingerprints import DEFAULT_FINGERPRINT_REGISTRY
from app.ingestion.pipeline import (
    ingest_poshan_file,
    ingest_rch_fhir_bundle,
    ingest_register_bulk,
)
from app.ingestion.schemas import IngestionReceiptDTO

router = APIRouter(tags=["ingestion"])
measurements_router = APIRouter(tags=["measurements"])


@router.get("/status")
async def ingest_status() -> dict[str, str]:
    return {"module": "ingestion", "status": "ok"}


@measurements_router.get("/status")
async def measurements_status() -> dict[str, str]:
    return {"module": "measurements", "status": "ok"}


@router.post("/poshan-csv", response_model=IngestionReceiptDTO)
async def upload_poshan_csv(file: UploadFile = File(...)) -> IngestionReceiptDTO:
    raw_bytes = await file.read()
    if not raw_bytes:
        raise HTTPException(status_code=400, detail="Uploaded file is empty")
    return await ingest_poshan_file(
        raw_bytes=raw_bytes,
        filename=file.filename or "poshan_export.csv",
    )


@router.post("/rch-uwin", response_model=IngestionReceiptDTO)
async def ingest_rch_uwin(bundle_json: dict[str, Any] = Body(...)) -> IngestionReceiptDTO:
    return await ingest_rch_fhir_bundle(bundle_json=bundle_json)


@router.post("/register-bulk", response_model=IngestionReceiptDTO)
async def ingest_register_bulk_endpoint(
    payload: list[dict[str, Any]] | dict[str, Any] = Body(...),
) -> IngestionReceiptDTO:
    rows = payload["rows"] if isinstance(payload, dict) else payload
    return await ingest_register_bulk(rows=rows)


@router.get("/batches", response_model=list[IngestionReceiptDTO])
async def list_ingestion_batches() -> list[IngestionReceiptDTO]:
    return list(reversed(DEFAULT_FINGERPRINT_REGISTRY.batches))
