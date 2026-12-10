from __future__ import annotations

from datetime import date, datetime
import json
from typing import Any

from fastapi import APIRouter, Depends, File, HTTPException, Query, Request, UploadFile
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.schemas import MeasurementRemeasurePayload
from app.auth.service import SyncOutboxService
from app.consent.service import get_active_phc_consent_map
from app.ingestion.fingerprints import DEFAULT_FINGERPRINT_REGISTRY
from app.ingestion.parsers import (
    MAX_UPLOAD_BYTES,
    UploadFormatError,
    UploadTooLargeError,
)
from app.ingestion.pipeline import (
    ingest_poshan_file,
    ingest_rch_csv,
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
    FieldAndPhcMoPrincipal,
    IngestReadPrincipal,
    IngestWritePrincipal,
    LinkageOversightPrincipal,
    RequireAnyAuthenticated,
    apply_rls_context,
    set_system_rls_context,
)
from app.shared.clinical_dto import EvaluatedMeasurementDTO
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


@measurements_router.post("", status_code=201, response_model=EvaluatedMeasurementDTO)
async def record_measurement(
    payload: MeasurementRemeasurePayload,
    principal: FieldAndPhcMoPrincipal,
    db: AsyncSession = Depends(get_db),
) -> EvaluatedMeasurementDTO:
    await apply_rls_context(db, principal)
    try:
        dto, _ = await SyncOutboxService().record_remeasure_measurement_dto(
            db, principal, payload
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    await db.commit()
    return dto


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
    base_clauses: list[str] = ["b.deleted_at IS NULL"]
    params: dict[str, Any] = {"fetch_limit": limit + 1}
    if principal.role == Role.AWW:
        base_clauses.append("m.awc_id = :scope_awc")
        params["scope_awc"] = principal.awc_id or ""
    elif principal.role == Role.ASHA:
        if principal.village_lgd_code:
            base_clauses.append("b.village_lgd_code = :scope_lgd")
            params["scope_lgd"] = principal.village_lgd_code
        else:
            base_clauses.append("m.awc_id = :scope_awc")
            params["scope_awc"] = principal.awc_id or ""
    elif principal.role == Role.SUPERVISOR:
        base_clauses.append("b.sector_id = :scope_sector")
        params["scope_sector"] = principal.sector_id or ""
    elif principal.role == Role.CDPO:
        base_clauses.append("b.block_id = :scope_block")
        params["scope_block"] = principal.block_id or ""
    elif principal.role == Role.PHC_MO:
        base_clauses.append(
            "EXISTS (SELECT 1 FROM clinical_core.cases c WHERE c.pseudonym_id = b.pseudonym_id AND c.phc_id = :scope_phc)"
        )
        params["scope_phc"] = principal.phc_id or ""
    elif principal.role == Role.DPO and principal.district_id:
        base_clauses.append("b.district_id = :scope_district")
        params["scope_district"] = principal.district_id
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
                       m.temperature_c,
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
                temperature_c=None if is_masked else r["temperature_c"],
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
            caller_awc_id=principal.awc_id,
            caller_sector_id=principal.sector_id,
            caller_block_id=principal.block_id,
            recorded_by_role=principal.role.value,
        )
    except UploadTooLargeError as exc:
        raise HTTPException(status_code=413, detail=str(exc)) from exc
    except (UploadFormatError, ValueError, KeyError, UnicodeDecodeError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post(
    "/rch-uwin",
    response_model=IngestionReceiptDTO,
    openapi_extra={
        "requestBody": {
            "required": True,
            "content": {
                "application/json": {"schema": {"type": "object"}},
                "text/csv": {"schema": {"type": "string", "format": "binary"}},
                "multipart/form-data": {
                    "schema": {
                        "type": "object",
                        "properties": {"file": {"type": "string", "format": "binary"}},
                    }
                },
            },
        }
    },
)
async def ingest_rch_uwin(
    request: Request,
    principal: ClinicalCarePrincipal,
    db: AsyncSession = Depends(get_db),
) -> IngestionReceiptDTO:
    content_type = (request.headers.get("content-type") or "").split(";", 1)[0].strip().lower()

    if content_type == "multipart/form-data":
        form = await request.form()
        uploaded = form.get("file") or next(
            (v for v in form.values() if isinstance(v, UploadFile)), None
        )
        if not isinstance(uploaded, UploadFile):
            raise HTTPException(status_code=400, detail="Missing CSV file field in multipart RCH upload")
        raw_bytes = await uploaded.read()
        if len(raw_bytes) > MAX_UPLOAD_BYTES:
            raise HTTPException(
                status_code=413,
                detail=f"Uploaded file exceeds maximum allowed size ({MAX_UPLOAD_BYTES} bytes)",
            )
        if not raw_bytes:
            raise HTTPException(status_code=400, detail="Uploaded RCH CSV file is empty")
        try:
            return await ingest_rch_csv(
                raw_bytes=raw_bytes,
                db=db,
                uploaded_by=principal.user_id,
                caller_awc_id=principal.awc_id,
                caller_sector_id=principal.sector_id,
                caller_block_id=principal.block_id,
            )
        except (UploadFormatError, ValueError, KeyError, UnicodeDecodeError) as exc:
            raise HTTPException(status_code=400, detail=f"Invalid RCH CSV payload: {exc}") from exc

    if content_type in {"text/csv", "application/csv", "text/plain"}:
        raw_bytes = await request.body()
        if len(raw_bytes) > MAX_UPLOAD_BYTES:
            raise HTTPException(
                status_code=413,
                detail=f"Uploaded payload exceeds maximum allowed size ({MAX_UPLOAD_BYTES} bytes)",
            )
        if not raw_bytes:
            raise HTTPException(status_code=400, detail="RCH CSV body is empty")
        try:
            return await ingest_rch_csv(
                raw_bytes=raw_bytes,
                db=db,
                uploaded_by=principal.user_id,
                caller_awc_id=principal.awc_id,
                caller_sector_id=principal.sector_id,
                caller_block_id=principal.block_id,
            )
        except (UploadFormatError, ValueError, KeyError, UnicodeDecodeError) as exc:
            raise HTTPException(status_code=400, detail=f"Invalid RCH CSV payload: {exc}") from exc

    try:
        raw_body = await request.body()
        bundle_json = json.loads(raw_body.decode("utf-8")) if raw_body else {}
    except (ValueError, UnicodeDecodeError) as exc:
        raise HTTPException(status_code=400, detail=f"Invalid JSON payload: {exc}") from exc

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
            caller_awc_id=principal.awc_id,
            caller_sector_id=principal.sector_id,
            caller_block_id=principal.block_id,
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
        caller_awc_id=principal.awc_id,
        caller_sector_id=principal.sector_id,
        caller_block_id=principal.block_id,
        recorded_by_role=principal.role.value,
    )


_BATCH_RECEIPT_SELECT_SQL = """
SELECT b.batch_id, b.source_type, b.total_rows, b.new_rows,
       b.skipped_duplicates, b.routed_quality_guardian,
       b.routed_splink, b.row_errors_json, b.created_at,
       COALESCE((
           SELECT COUNT(*)
           FROM clinical_core.ingestion_fingerprints inf
           JOIN clinical_core.clinical_evaluations ce ON ce.measurement_id = inf.measurement_id
           WHERE inf.batch_id = b.batch_id
             AND ce.requires_express_lane = TRUE
       ), 0) AS routed_express_lane
FROM clinical_core.ingestion_batches b
"""


def _receipt_from_batch_row(row: Any) -> IngestionReceiptDTO:
    new_rows = int(row["new_rows"] or 0)
    routed_qg = int(row["routed_quality_guardian"] or 0)
    return IngestionReceiptDTO(
        batch_id=row["batch_id"],
        source_type=row["source_type"],
        total_rows=int(row["total_rows"] or 0),
        new_rows=new_rows,
        skipped_duplicates=int(row["skipped_duplicates"] or 0),
        routed_quality_guardian=routed_qg,
        routed_clinical_valid=max(0, new_rows - routed_qg),
        routed_express_lane=int(row["routed_express_lane"] or 0),
        routed_splink=int(row["routed_splink"] or 0),
        row_errors=(
            json.loads(row["row_errors_json"])
            if isinstance(row["row_errors_json"], str)
            else (row["row_errors_json"] or [])
        ),
        evaluations=[],
        created_at=row["created_at"],
    )


def _batch_scope_predicate(principal: Any) -> tuple[str, dict[str, Any]]:
    if principal.role == Role.AWW and principal.awc_id:
        return (
            """(
                b.awc_id = :scope_id
                OR EXISTS (
                    SELECT 1
                    FROM clinical_core.ingestion_fingerprints inf
                    JOIN clinical_core.measurements m ON m.measurement_id = inf.measurement_id
                    WHERE inf.batch_id = b.batch_id
                      AND m.awc_id = :scope_id
                )
            )""",
            {"scope_id": principal.awc_id},
        )
    if principal.role == Role.SUPERVISOR and principal.sector_id:
        return (
            """(
                b.sector_id = :scope_id
                OR EXISTS (
                    SELECT 1
                    FROM clinical_core.ingestion_fingerprints inf
                    JOIN clinical_core.measurements m ON m.measurement_id = inf.measurement_id
                    JOIN clinical_core.beneficiaries ben ON ben.pseudonym_id = m.pseudonym_id
                    WHERE inf.batch_id = b.batch_id
                      AND ben.sector_id = :scope_id
                )
            )""",
            {"scope_id": principal.sector_id},
        )
    if principal.role == Role.CDPO and principal.block_id:
        return (
            """(
                b.block_id = :scope_id
                OR EXISTS (
                    SELECT 1
                    FROM clinical_core.ingestion_fingerprints inf
                    JOIN clinical_core.measurements m ON m.measurement_id = inf.measurement_id
                    JOIN clinical_core.beneficiaries ben ON ben.pseudonym_id = m.pseudonym_id
                    WHERE inf.batch_id = b.batch_id
                      AND ben.block_id = :scope_id
                )
            )""",
            {"scope_id": principal.block_id},
        )
    if principal.role == Role.DPO and principal.district_id:
        return (
            """(
                b.block_id LIKE :scope_prefix
                OR b.sector_id LIKE :scope_prefix
                OR EXISTS (
                    SELECT 1
                    FROM clinical_core.ingestion_fingerprints inf
                    JOIN clinical_core.measurements m ON m.measurement_id = inf.measurement_id
                    JOIN clinical_core.beneficiaries ben ON ben.pseudonym_id = m.pseudonym_id
                    WHERE inf.batch_id = b.batch_id
                      AND ben.district_id = :scope_id
                )
            )""",
            {"scope_id": principal.district_id, "scope_prefix": f"{principal.district_id}-%"},
        )
    return "1=0", {}


@router.get("/batches", response_model=list[IngestionReceiptDTO])
async def list_ingestion_batches(
    principal: IngestReadPrincipal,
    db: AsyncSession = Depends(get_db),
) -> list[IngestionReceiptDTO]:
    await apply_rls_context(db, principal)
    scope_sql, params = _batch_scope_predicate(principal)
    rows = (
        await db.execute(
            text(
                f"""
                {_BATCH_RECEIPT_SELECT_SQL}
                WHERE {scope_sql}
                ORDER BY b.created_at DESC
                LIMIT 50
                """
            ),
            params,
        )
    ).mappings().all()
    return [_receipt_from_batch_row(row) for row in rows]


@router.get("/batches/{batch_id}/receipt", response_model=IngestionReceiptDTO)
async def get_ingestion_batch_receipt(
    batch_id: str,
    principal: LinkageOversightPrincipal,
    db: AsyncSession = Depends(get_db),
) -> IngestionReceiptDTO:
    await apply_rls_context(db, principal)
    scope_sql, params = _batch_scope_predicate(principal)
    params["batch_id"] = batch_id
    row = (
        await db.execute(
            text(
                f"""
                {_BATCH_RECEIPT_SELECT_SQL}
                WHERE b.batch_id = :batch_id
                  AND {scope_sql}
                """
            ),
            params,
        )
    ).mappings().first()
    if row:
        return _receipt_from_batch_row(row)
    raise HTTPException(status_code=404, detail="Ingestion batch not found")
