from __future__ import annotations

import base64
import binascii
from datetime import datetime
import hashlib
from pathlib import Path
from typing import Any
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.identity.models import Beneficiary
from app.media.models import MediaObject
from app.shared.audit_stub import log_audit_event
from app.shared.auth_stub import (
    AnyAuthenticatedPrincipal,
    apply_principal_rls_context,
)
from app.shared.clock import get_now
from app.shared.db import get_db
from app.shared.enums import Role

router = APIRouter(tags=["media"])

_ALLOWED_MIME_TYPES: dict[str, str] = {
    "image/jpeg": ".jpg",
    "image/png": ".png",
    "image/webp": ".webp",
}
_ALLOWED_PURPOSES = frozenset(
    {"CENTRE_OPEN", "MEASURE", "VISIT", "VERIFY", "FRS", "GRIEVANCE", "HB_REPORT"}
)
_NON_PII_OVERSIGHT_PURPOSES = frozenset({"CENTRE_OPEN", "GRIEVANCE"})
_MAX_MEDIA_BYTES = 5 * 1024 * 1024


class MediaMetadataResponse(BaseModel):
    media_id: str
    owner_user_id: str
    pseudonym_id: str | None = None
    entity_type: str
    entity_id: str
    purpose: str
    content_type: str
    byte_size: int
    sha256: str
    gps_lat: float | None = None
    gps_lon: float | None = None
    captured_at: str | None = None
    created_at: str


def _parse_optional_float(val: Any) -> float | None:
    if val is None or val == "":
        return None
    try:
        return float(val)
    except (TypeError, ValueError) as exc:
        raise HTTPException(status_code=422, detail="Invalid GPS coordinate") from exc


def _parse_optional_dt(val: Any) -> datetime | None:
    if val is None or val == "":
        return None
    if isinstance(val, datetime):
        return val
    try:
        return datetime.fromisoformat(str(val).replace("Z", "+00:00"))
    except ValueError as exc:
        raise HTTPException(status_code=422, detail="Invalid captured_at timestamp") from exc


def _decode_base64_payload(raw_b64: str, declared_mime: str | None) -> tuple[bytes, str]:
    text_val = (raw_b64 or "").strip()
    inferred_mime = declared_mime
    if text_val.startswith("data:") and ";base64," in text_val:
        header, b64_part = text_val.split(";base64,", 1)
        mime_part = header[5:].strip().lower()
        if mime_part:
            inferred_mime = mime_part
        text_val = b64_part
    try:
        raw_bytes = base64.b64decode(text_val, validate=True)
    except (binascii.Error, ValueError) as exc:
        raise HTTPException(status_code=422, detail="Invalid base64 media payload") from exc
    return raw_bytes, (inferred_mime or "").strip().lower()


def _storage_root() -> Path:
    root = Path(get_settings().media_storage_dir)
    root.mkdir(parents=True, exist_ok=True)
    return root


async def _load_authorized_media(
    db: AsyncSession,
    principal: AnyAuthenticatedPrincipal,
    media_id: str,
) -> MediaObject:
    await apply_principal_rls_context(db, principal)
    obj = await db.scalar(select(MediaObject).where(MediaObject.media_id == media_id))
    if obj is None:
        # Check whether the row exists at all to distinguish 403 vs 404 for DPO/CDPO PII purposes
        raise HTTPException(status_code=404, detail="Media object not found")
    if principal.role in {Role.DPO, Role.CDPO} and obj.purpose not in _NON_PII_OVERSIGHT_PURPOSES:
        raise HTTPException(
            status_code=403,
            detail="Role is not permitted to access child or beneficiary photo media",
        )
    return obj


@router.get("/status")
async def media_status(principal: AnyAuthenticatedPrincipal) -> dict[str, str]:
    del principal
    return {"status": "ok", "module": "media"}


@router.post("/upload", response_model=MediaMetadataResponse)
async def upload_media(
    request: Request,
    principal: AnyAuthenticatedPrincipal,
    db: AsyncSession = Depends(get_db),
) -> MediaMetadataResponse:
    if principal.role not in {
        Role.AWW,
        Role.ASHA,
        Role.SUPERVISOR,
        Role.PHC_MO,
        Role.CDPO,
        Role.DPO,
        Role.BENEFICIARY,
    }:
        raise HTTPException(status_code=403, detail="Role cannot upload media")

    await apply_principal_rls_context(db, principal)
    ctype = (request.headers.get("content-type") or "").lower()

    if "multipart/form-data" in ctype:
        form = await request.form()
        upload = form.get("file")
        if upload is None or not hasattr(upload, "read"):
            raise HTTPException(status_code=422, detail="Multipart 'file' field is required")
        raw_bytes = await upload.read()
        mime_type = (getattr(upload, "content_type", None) or "").strip().lower()
        purpose = str(form.get("purpose") or "").strip().upper()
        entity_type = str(form.get("entity_type") or "").strip()
        entity_id = str(form.get("entity_id") or "").strip()
        pseudonym_id = str(form.get("pseudonym_id") or "").strip() or None
        gps_lat = _parse_optional_float(form.get("gps_lat"))
        gps_lon = _parse_optional_float(form.get("gps_lon"))
        captured_at = _parse_optional_dt(form.get("captured_at"))
    else:
        try:
            body = await request.json()
        except Exception as exc:
            raise HTTPException(status_code=422, detail="Invalid JSON payload") from exc
        if not isinstance(body, dict):
            raise HTTPException(status_code=422, detail="JSON object required")
        raw_bytes, mime_type = _decode_base64_payload(
            str(body.get("data_base64") or ""),
            body.get("content_type"),
        )
        purpose = str(body.get("purpose") or "").strip().upper()
        entity_type = str(body.get("entity_type") or "").strip()
        entity_id = str(body.get("entity_id") or "").strip()
        raw_pid = body.get("pseudonym_id")
        pseudonym_id = str(raw_pid).strip() if raw_pid else None
        gps_lat = _parse_optional_float(body.get("gps_lat"))
        gps_lon = _parse_optional_float(body.get("gps_lon"))
        captured_at = _parse_optional_dt(body.get("captured_at"))

    if purpose not in _ALLOWED_PURPOSES:
        raise HTTPException(
            status_code=422,
            detail=f"Invalid purpose; allowed: {sorted(_ALLOWED_PURPOSES)}",
        )
    if not entity_type or not entity_id:
        raise HTTPException(status_code=422, detail="entity_type and entity_id are required")
    if mime_type not in _ALLOWED_MIME_TYPES:
        raise HTTPException(
            status_code=422,
            detail=f"Unsupported content_type '{mime_type}'. Allowed: {sorted(_ALLOWED_MIME_TYPES)}",
        )
    if not raw_bytes:
        raise HTTPException(status_code=422, detail="Empty media payload is not allowed")
    if len(raw_bytes) > _MAX_MEDIA_BYTES:
        raise HTTPException(
            status_code=413,
            detail=f"Media file exceeds max size of {_MAX_MEDIA_BYTES} bytes (5 MB)",
        )

    if pseudonym_id:
        ben = await db.scalar(
            select(Beneficiary.pseudonym_id).where(Beneficiary.pseudonym_id == pseudonym_id)
        )
        if ben is None:
            raise HTTPException(status_code=404, detail="Beneficiary not found in jurisdiction")

    digest = hashlib.sha256(raw_bytes).hexdigest()
    media_id = f"MED-{uuid4().hex[:12].upper()}"
    ext = _ALLOWED_MIME_TYPES[mime_type]
    dest_path = _storage_root() / f"{media_id}{ext}"
    dest_path.write_bytes(raw_bytes)

    now_utc = get_now()
    row = MediaObject(
        media_id=media_id,
        owner_user_id=principal.user_id,
        pseudonym_id=pseudonym_id,
        entity_type=entity_type,
        entity_id=entity_id,
        purpose=purpose,
        storage_uri=str(dest_path),
        content_type=mime_type,
        byte_size=len(raw_bytes),
        sha256=digest,
        gps_lat=gps_lat,
        gps_lon=gps_lon,
        captured_at=captured_at,
        created_at=now_utc,
    )
    db.add(row)
    await log_audit_event(
        db,
        actor_id=principal.user_id,
        action="MEDIA_UPLOAD",
        target_id=media_id,
        payload={
            "purpose": purpose,
            "entity_type": entity_type,
            "entity_id": entity_id,
            "pseudonym_id": pseudonym_id,
            "content_type": mime_type,
            "byte_size": len(raw_bytes),
            "sha256": digest,
        },
    )
    await db.commit()
    return MediaMetadataResponse(
        media_id=row.media_id,
        owner_user_id=row.owner_user_id,
        pseudonym_id=row.pseudonym_id,
        entity_type=row.entity_type,
        entity_id=row.entity_id,
        purpose=row.purpose,
        content_type=row.content_type,
        byte_size=row.byte_size,
        sha256=row.sha256,
        gps_lat=row.gps_lat,
        gps_lon=row.gps_lon,
        captured_at=row.captured_at.isoformat() if row.captured_at else None,
        created_at=row.created_at.isoformat(),
    )


@router.get("/{media_id}/metadata", response_model=MediaMetadataResponse)
async def get_media_metadata(
    media_id: str,
    principal: AnyAuthenticatedPrincipal,
    db: AsyncSession = Depends(get_db),
) -> MediaMetadataResponse:
    row = await _load_authorized_media(db, principal, media_id)
    return MediaMetadataResponse(
        media_id=row.media_id,
        owner_user_id=row.owner_user_id,
        pseudonym_id=row.pseudonym_id,
        entity_type=row.entity_type,
        entity_id=row.entity_id,
        purpose=row.purpose,
        content_type=row.content_type,
        byte_size=row.byte_size,
        sha256=row.sha256,
        gps_lat=row.gps_lat,
        gps_lon=row.gps_lon,
        captured_at=row.captured_at.isoformat() if row.captured_at else None,
        created_at=row.created_at.isoformat(),
    )


@router.get("/{media_id}")
async def get_media_bytes(
    media_id: str,
    principal: AnyAuthenticatedPrincipal,
    db: AsyncSession = Depends(get_db),
) -> Response:
    row = await _load_authorized_media(db, principal, media_id)
    path = Path(row.storage_uri)
    if not path.exists():
        raise HTTPException(status_code=404, detail="Media file not found on storage")
    return Response(
        content=path.read_bytes(),
        media_type=row.content_type,
        headers={
            "X-Media-SHA256": row.sha256,
            "Cache-Control": "private, max-age=300",
        },
    )
