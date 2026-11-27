from __future__ import annotations

import json
from typing import Any

from fastapi import APIRouter, Body, Depends, File, HTTPException, UploadFile
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.ingestion.fingerprints import DEFAULT_FINGERPRINT_REGISTRY
from app.ingestion.pipeline import (
    ingest_poshan_file,
    ingest_rch_fhir_bundle,
    ingest_register_bulk,
)
from app.ingestion.schemas import IngestionReceiptDTO
from app.shared.auth_stub import set_system_rls_context
from app.shared.db import get_db

router = APIRouter(tags=["ingestion"])
measurements_router = APIRouter(tags=["measurements"])


@router.get("/status")
async def ingest_status() -> dict[str, str]:
    return {"module": "ingestion", "status": "ok"}


@measurements_router.get("/status")
async def measurements_status() -> dict[str, str]:
    return {"module": "measurements", "status": "ok"}


@router.post("/poshan-csv", response_model=IngestionReceiptDTO)
async def upload_poshan_csv(
    file: UploadFile = File(...),
    db: AsyncSession | None = Depends(get_db),
) -> IngestionReceiptDTO:
    raw_bytes = await file.read()
    if not raw_bytes:
        raise HTTPException(status_code=400, detail="Uploaded file is empty")
    session = db if isinstance(db, AsyncSession) else None
    return await ingest_poshan_file(
        raw_bytes=raw_bytes,
        filename=file.filename or "poshan_export.csv",
        db=session,
    )


@router.post("/rch-uwin", response_model=IngestionReceiptDTO)
async def ingest_rch_uwin(
    bundle_json: dict[str, Any] = Body(...),
    db: AsyncSession | None = Depends(get_db),
) -> IngestionReceiptDTO:
    session = db if isinstance(db, AsyncSession) else None
    try:
        return await ingest_rch_fhir_bundle(bundle_json=bundle_json, db=session)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=f"Invalid FHIR RCH bundle: {exc}") from exc


@router.post("/register-bulk", response_model=IngestionReceiptDTO)
async def ingest_register_bulk_endpoint(
    payload: list[dict[str, Any]] | dict[str, Any] = Body(...),
    db: AsyncSession | None = Depends(get_db),
) -> IngestionReceiptDTO:
    rows = payload["rows"] if isinstance(payload, dict) else payload
    session = db if isinstance(db, AsyncSession) else None
    return await ingest_register_bulk(rows=rows, db=session)


@router.get("/batches", response_model=list[IngestionReceiptDTO])
async def list_ingestion_batches(
    db: AsyncSession | None = Depends(get_db),
) -> list[IngestionReceiptDTO]:
    session = db if isinstance(db, AsyncSession) else None
    if session is not None:
        await set_system_rls_context(session)
        rows = (
            await session.execute(
                text(
                    """
                    SELECT batch_id, source_type, total_rows, new_rows,
                           skipped_duplicates, routed_quality_guardian,
                           routed_splink, row_errors_json, created_at
                    FROM clinical_core.ingestion_batches
                    ORDER BY created_at DESC
                    LIMIT 50
                    """
                )
            )
        ).mappings().all()
        if rows:
            return [
                IngestionReceiptDTO(
                    batch_id=row["batch_id"],
                    source_type=row["source_type"],
                    total_rows=row["total_rows"],
                    new_rows=row["new_rows"],
                    skipped_duplicates=row["skipped_duplicates"],
                    routed_quality_guardian=row["routed_quality_guardian"],
                    routed_splink=row["routed_splink"],
                    row_errors=(
                        json.loads(row["row_errors_json"])
                        if isinstance(row["row_errors_json"], str)
                        else (row["row_errors_json"] or [])
                    ),
                    evaluations=[],
                    created_at=row["created_at"],
                )
                for row in rows
            ]
    return list(reversed(DEFAULT_FINGERPRINT_REGISTRY.batches))
