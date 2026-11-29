from __future__ import annotations

from datetime import date, datetime
import json
from typing import Any

from fastapi import APIRouter, Body, Depends, File, HTTPException, Query, UploadFile
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.consent.service import get_active_phc_consent_map
from app.ingestion.fingerprints import DEFAULT_FINGERPRINT_REGISTRY
from app.ingestion.parsers import (
    MAX_UPLOAD_BYTES,
    UploadFormatError,
    UploadTooLargeError,
)
from app.ingestion.pipeline import (
    ingest_poshan_file,
    ingest_rch_fhir_bundle,
    ingest_register_bulk,
)
from app.ingestion.schemas import (
    IngestionReceiptDTO,
    MeasurementHistoryItem,
    MeasurementListResponse,
    RegisterBulkRequest,
)
from app.shared.auth_stub import (
    ClinicalCarePrincipal,
    IngestReadPrincipal,
    IngestWritePrincipal,
    RequireAnyAuthenticated,
    apply_rls_context,
    set_system_rls_context,
)
from app.shared.db import get_db
from app.shared.enums import QualityStatus, Role
from app.shared.pagination import decode_keyset_cursor, encode_keyset_cursor

router = APIRouter(tags=["ingestion"])
measurements_router = APIRouter(tags=["measurements"])


@router.get("/status", dependencies=[RequireAnyAuthenticated])
async def ingest_status() -> dict[str, str]:
    return {"status": "ok", "module": "ingestion"}


@measurements_router.get("/status", dependencies=[RequireAnyAuthenticated])
async def measurements_status() -> dict[str, str]:
    return {"status": "ok", "module": "measurements"}


@measurements_router.get("", response_model=MeasurementListResponse)
async def list_measurements(
    principal: ClinicalCarePrincipal,
    pseudonym_id: str | None = Query(default=None),
    awc_id: str | None = Query(default=None),
    quality_status: QualityStatus | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int | None = Query(
        default=None,
        ge=0,
        description="Offset pagination (mutually exclusive with cursor).",
    ),
    cursor: str | None = Query(
        default=None,
        description="Keyset pagination cursor from previous next_cursor (mutually exclusive with offset).",
    ),
    db: AsyncSession = Depends(get_db),
) -> MeasurementListResponse:
    if cursor is not None and offset is not None:
        raise HTTPException(
            status_code=422,
            detail=(
                "Cannot specify both 'cursor' and 'offset'; choose either keyset "
                "pagination (cursor) or offset pagination (offset)."
            ),
        )
    await apply_rls_context(db, principal)
    base_clauses: list[str] = ["1=1"]
    params: dict[str, Any] = {"fetch_limit": limit + 1}
    if pseudonym_id:
        base_clauses.append("m.pseudonym_id = :pseudonym_id")
        params["pseudonym_id"] = pseudonym_id.strip()
    if awc_id:
        base_clauses.append("m.awc_id = :awc_id")
        params["awc_id"] = awc_id.strip()
    if quality_status is not None:
        base_clauses.append("m.quality_status = :quality_status")
        params["quality_status"] = quality_status.value

    base_where_sql = " AND ".join(base_clauses)
    total = int(
        (
            await db.scalar(
                text(
                    f"""
                    SELECT COUNT(*)
                    FROM clinical_core.measurements m
                    JOIN clinical_core.beneficiaries b ON b.pseudonym_id = m.pseudonym_id
                    WHERE {base_where_sql}
                    """
                ),
                params,
            )
        )
        or 0
    )

    page_clauses = list(base_clauses)
    effective_offset = offset if offset is not None else 0
    pagination_sql = "LIMIT :fetch_limit OFFSET :offset"
    if cursor is not None:
        cur = decode_keyset_cursor(cursor)
        try:
            c_date = date.fromisoformat(str(cur["d"]))
            c_ingested = datetime.fromisoformat(str(cur["t"]))
            c_id = str(cur["id"])
        except (KeyError, TypeError, ValueError) as exc:
            raise HTTPException(status_code=400, detail="Invalid pagination cursor") from exc
        page_clauses.append(
            "(m.measurement_date < :c_date OR "
            "(m.measurement_date = :c_date AND ("
            "m.ingested_at < :c_ingested OR "
            "(m.ingested_at = :c_ingested AND m.measurement_id < :c_id)"
            ")))"
        )
        params["c_date"] = c_date
        params["c_ingested"] = c_ingested
        params["c_id"] = c_id
        effective_offset = 0
        pagination_sql = "LIMIT :fetch_limit"
    else:
        params["offset"] = effective_offset

    page_where_sql = " AND ".join(page_clauses)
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
                WHERE {page_where_sql}
                ORDER BY m.measurement_date DESC, m.ingested_at DESC, m.measurement_id DESC
                {pagination_sql}
                """
            ),
            params,
        )
    ).mappings().all()

    has_more = len(rows) > limit
    rows = rows[:limit]
    next_cursor: str | None = None
    if has_more and rows:
        last_row = rows[-1]
        next_cursor = encode_keyset_cursor(
            {
                "d": last_row["measurement_date"].isoformat(),
                "t": last_row["ingested_at"].isoformat(),
                "id": str(last_row["measurement_id"]),
            }
        )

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

    return MeasurementListResponse(
        items=items,
        total=total,
        limit=limit,
        offset=effective_offset,
        next_cursor=next_cursor,
    )


@router.post("/poshan-csv", response_model=IngestionReceiptDTO)
async def upload_poshan_csv(
    principal: IngestWritePrincipal,
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
) -> IngestionReceiptDTO:
    chunks: list[bytes] = []
    total_bytes = 0
    while True:
        chunk = await file.read(65536)
        if not chunk:
            break
        total_bytes += len(chunk)
        if total_bytes > MAX_UPLOAD_BYTES:
            raise HTTPException(
                status_code=413,
                detail=f"Uploaded file exceeds maximum allowed size ({MAX_UPLOAD_BYTES} bytes)",
            )
        chunks.append(chunk)
    raw_bytes = b"".join(chunks)
    if not raw_bytes:
        raise HTTPException(status_code=400, detail="Uploaded file is empty")
    try:
        return await ingest_poshan_file(
            raw_bytes=raw_bytes,
            filename=file.filename or "poshan_export.csv",
            db=db,
            uploaded_by=principal.user_id,
        )
    except UploadTooLargeError as exc:
        raise HTTPException(status_code=413, detail=str(exc)) from exc
    except (UploadFormatError, ValueError, KeyError, UnicodeDecodeError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/rch-uwin", response_model=IngestionReceiptDTO)
async def ingest_rch_uwin(
    principal: ClinicalCarePrincipal,
    bundle_json: dict[str, Any] = Body(...),
    db: AsyncSession = Depends(get_db),
) -> IngestionReceiptDTO:
    if not isinstance(bundle_json, dict) or bundle_json.get("resourceType") != "Bundle":
        raise HTTPException(
            status_code=400,
            detail="Invalid FHIR RCH bundle: resourceType must be 'Bundle'",
        )
    try:
        return await ingest_rch_fhir_bundle(
            bundle_json=bundle_json,
            db=db,
            uploaded_by=principal.user_id,
        )
    except (ValueError, KeyError) as exc:
        raise HTTPException(status_code=400, detail=f"Invalid FHIR RCH bundle: {exc}") from exc


@router.post("/register-bulk", response_model=IngestionReceiptDTO)
async def ingest_register_bulk_endpoint(
    payload: RegisterBulkRequest,
    principal: IngestWritePrincipal,
    db: AsyncSession = Depends(get_db),
) -> IngestionReceiptDTO:
    rows = [row.model_dump(exclude_none=True) for row in payload.rows]
    return await ingest_register_bulk(
        rows=rows,
        db=db,
        uploaded_by=principal.user_id,
    )


@router.get("/batches", response_model=list[IngestionReceiptDTO])
async def list_ingestion_batches(
    principal: IngestReadPrincipal,
    db: AsyncSession = Depends(get_db),
) -> list[IngestionReceiptDTO]:
    del principal
    await set_system_rls_context(db)
    rows = (
        await db.execute(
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
        receipts: list[IngestionReceiptDTO] = []
        for row in rows:
            new_rows = int(row["new_rows"] or 0)
            routed_qg = int(row["routed_quality_guardian"] or 0)
            receipts.append(
                IngestionReceiptDTO(
                    batch_id=row["batch_id"],
                    source_type=row["source_type"],
                    total_rows=int(row["total_rows"] or 0),
                    new_rows=new_rows,
                    skipped_duplicates=int(row["skipped_duplicates"] or 0),
                    routed_quality_guardian=routed_qg,
                    routed_clinical_valid=max(0, new_rows - routed_qg),
                    routed_express_lane=0,
                    routed_splink=int(row["routed_splink"] or 0),
                    row_errors=(
                        json.loads(row["row_errors_json"])
                        if isinstance(row["row_errors_json"], str)
                        else (row["row_errors_json"] or [])
                    ),
                    evaluations=[],
                    created_at=row["created_at"],
                )
            )
        return receipts
    return list(reversed(DEFAULT_FINGERPRINT_REGISTRY.batches))
