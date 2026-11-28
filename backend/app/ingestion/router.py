from __future__ import annotations

import json
from typing import Any

from fastapi import APIRouter, Body, Depends, File, HTTPException, Query, UploadFile
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.consent.service import get_active_phc_consent_map
from app.ingestion.fingerprints import DEFAULT_FINGERPRINT_REGISTRY
from app.ingestion.pipeline import (
    ingest_poshan_file,
    ingest_rch_fhir_bundle,
    ingest_register_bulk,
)
from app.ingestion.schemas import (
    IngestionReceiptDTO,
    MeasurementHistoryItem,
    MeasurementListResponse,
)
from app.shared.auth_stub import (
    Principal,
    apply_rls_context,
    require_role,
    set_system_rls_context,
)
from app.shared.db import get_db
from app.shared.enums import QualityStatus, Role

router = APIRouter(tags=["ingestion"])
measurements_router = APIRouter(tags=["measurements"])


@router.get("/status", dependencies=[Depends(require_role())])
async def ingest_status() -> dict[str, str]:
    return {"module": "ingestion", "status": "ok"}


@measurements_router.get("/status", dependencies=[Depends(require_role())])
async def measurements_status() -> dict[str, str]:
    return {"module": "measurements", "status": "ok"}


@measurements_router.get("", response_model=MeasurementListResponse)
async def list_measurements(
    pseudonym_id: str | None = Query(default=None),
    awc_id: str | None = Query(default=None),
    quality_status: QualityStatus | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    principal: Principal = Depends(
        require_role(Role.AWW, Role.ASHA, Role.SUPERVISOR, Role.CDPO, Role.PHC_MO)
    ),
    db: AsyncSession = Depends(get_db),
) -> MeasurementListResponse:
    await apply_rls_context(db, principal)
    where_clauses: list[str] = ["1=1"]
    params: dict[str, Any] = {"limit": limit, "offset": offset}
    if pseudonym_id:
        where_clauses.append("m.pseudonym_id = :pseudonym_id")
        params["pseudonym_id"] = pseudonym_id.strip()
    if awc_id:
        where_clauses.append("m.awc_id = :awc_id")
        params["awc_id"] = awc_id.strip()
    if quality_status is not None:
        where_clauses.append("m.quality_status = :quality_status")
        params["quality_status"] = quality_status.value

    where_sql = " AND ".join(where_clauses)
    total = int(
        (
            await db.scalar(
                text(
                    f"""
                    SELECT COUNT(*)
                    FROM clinical_core.measurements m
                    JOIN clinical_core.beneficiaries b ON b.pseudonym_id = m.pseudonym_id
                    WHERE {where_sql}
                    """
                ),
                params,
            )
        )
        or 0
    )
    rows = (
        await db.execute(
            text(
                f"""
                SELECT m.measurement_id, m.pseudonym_id, m.awc_id, m.measurement_date,
                       m.poshan_sync_timestamp, m.ingested_at, m.weight_kg, m.height_cm,
                       m.posture, m.muac_cm, m.oedema_grade, m.feeding_difficulty_flag,
                       m.whz, m.waz, m.haz, m.baz, m.quality_status, m.source, m.client_event_id
                FROM clinical_core.measurements m
                JOIN clinical_core.beneficiaries b ON b.pseudonym_id = m.pseudonym_id
                WHERE {where_sql}
                ORDER BY m.measurement_date DESC, m.ingested_at DESC
                LIMIT :limit OFFSET :offset
                """
            ),
            params,
        )
    ).mappings().all()

    consented_pids: set[str] | None = None
    if principal.role == Role.PHC_MO and rows:
        pids = list({str(r["pseudonym_id"]) for r in rows})
        consented_pids = await get_active_phc_consent_map(db, pids)

    items: list[MeasurementHistoryItem] = []
    for r in rows:
        pid = str(r["pseudonym_id"])
        consent_flag: bool | None = None
        is_masked = False
        if principal.role == Role.PHC_MO:
            consent_flag = pid in (consented_pids or set())
            is_masked = not consent_flag

        items.append(
            MeasurementHistoryItem(
                measurement_id=str(r["measurement_id"]),
                pseudonym_id=pid,
                awc_id=str(r["awc_id"]),
                measurement_date=r["measurement_date"],
                poshan_sync_timestamp=r["poshan_sync_timestamp"],
                ingested_at=r["ingested_at"],
                weight_kg=None if is_masked else r["weight_kg"],
                height_cm=None if is_masked else r["height_cm"],
                posture=None if is_masked else r["posture"],
                muac_cm=None if is_masked else r["muac_cm"],
                oedema_grade=None if is_masked else r["oedema_grade"],
                feeding_difficulty_flag=bool(r["feeding_difficulty_flag"]),
                whz=None if is_masked else r["whz"],
                waz=None if is_masked else r["waz"],
                haz=None if is_masked else r["haz"],
                baz=None if is_masked else r["baz"],
                quality_status=str(r["quality_status"]),
                source=str(r["source"]),
                client_event_id=(
                    str(r["client_event_id"]) if r["client_event_id"] is not None else None
                ),
                consent_active=consent_flag,
            )
        )

    return MeasurementListResponse(items=items, total=total, limit=limit, offset=offset)


@router.post("/poshan-csv", response_model=IngestionReceiptDTO)
async def upload_poshan_csv(
    file: UploadFile = File(...),
    db: AsyncSession | None = Depends(get_db),
    principal: Principal = Depends(require_role(Role.AWW, Role.SUPERVISOR, Role.CDPO)),
) -> IngestionReceiptDTO:
    raw_bytes = await file.read()
    if not raw_bytes:
        raise HTTPException(status_code=400, detail="Uploaded file is empty")
    session = db if isinstance(db, AsyncSession) else None
    actor = principal.user_id if isinstance(principal, Principal) else "system-ingest"
    return await ingest_poshan_file(
        raw_bytes=raw_bytes,
        filename=file.filename or "poshan_export.csv",
        db=session,
        uploaded_by=actor,
    )


@router.post("/rch-uwin", response_model=IngestionReceiptDTO)
async def ingest_rch_uwin(
    bundle_json: dict[str, Any] = Body(...),
    db: AsyncSession | None = Depends(get_db),
    principal: Principal = Depends(
        require_role(Role.AWW, Role.ASHA, Role.SUPERVISOR, Role.PHC_MO, Role.CDPO)
    ),
) -> IngestionReceiptDTO:
    session = db if isinstance(db, AsyncSession) else None
    actor = principal.user_id if isinstance(principal, Principal) else "rch-fhir"
    try:
        return await ingest_rch_fhir_bundle(
            bundle_json=bundle_json,
            db=session,
            uploaded_by=actor,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=f"Invalid FHIR RCH bundle: {exc}") from exc


@router.post("/register-bulk", response_model=IngestionReceiptDTO)
async def ingest_register_bulk_endpoint(
    payload: list[dict[str, Any]] | dict[str, Any] = Body(...),
    db: AsyncSession | None = Depends(get_db),
    principal: Principal = Depends(require_role(Role.AWW, Role.SUPERVISOR, Role.CDPO)),
) -> IngestionReceiptDTO:
    rows = payload["rows"] if isinstance(payload, dict) else payload
    session = db if isinstance(db, AsyncSession) else None
    actor = principal.user_id if isinstance(principal, Principal) else "register-bulk"
    return await ingest_register_bulk(
        rows=rows,
        db=session,
        uploaded_by=actor,
    )


@router.get("/batches", response_model=list[IngestionReceiptDTO])
async def list_ingestion_batches(
    db: AsyncSession | None = Depends(get_db),
    principal: Principal = Depends(require_role(Role.AWW, Role.SUPERVISOR, Role.CDPO, Role.DPO)),
) -> list[IngestionReceiptDTO]:
    del principal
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
