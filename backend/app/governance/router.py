import json
from pathlib import Path
from typing import Literal
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.governance.audit import verify_audit_chain
from app.governance.models import SecurityIncident
from app.governance.ndgfp import build_ndgfp_export
from app.governance.schemas import (
    AuditVerifyResponse,
    SecurityIncidentCreate,
    SecurityIncidentUpdate,
)
from app.governance.service import assert_exports_not_frozen
from app.shared.auth_stub import (
    DistrictExecutivePrincipal,
    DistrictQualityAlertsPrincipal,
    Principal,
    RequireAnyAuthenticated,
    apply_rls_context,
    require_role,
)
from app.shared.audit_stub import log_audit_event
from app.shared.db import get_db
from app.shared.enums import Role
from app.cdpo.models import AwcDirectory
from app.shared.clock import get_now

router = APIRouter(tags=["governance"])
audit_router = APIRouter(tags=["audit"])


@router.get("/ndgfp-export")
async def ndgfp_export(
    principal: DistrictExecutivePrincipal,
    format: Literal["json", "csv"] = Query(default="json"),
    block_id: str | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
):
    await apply_rls_context(db, principal)
    await assert_exports_not_frozen(db, principal)
    return await build_ndgfp_export(
        db,
        principal,
        export_format=format,
        block_id=block_id,
    )


def _incident_district_filter(principal: Principal):
    if principal.district_id:
        return SecurityIncident.district_id == principal.district_id
    if principal.role == Role.CDPO and principal.block_id:
        return SecurityIncident.district_id.in_(
            select(AwcDirectory.district_id).where(
                AwcDirectory.block_id == principal.block_id
            )
        )
    raise HTTPException(status_code=403, detail="District incident scope is required")


def _incident_response(incident: SecurityIncident) -> dict:
    return {
        "incident_id": incident.incident_id,
        "district_id": incident.district_id,
        "incident_type": incident.incident_type,
        "audit_seq_id": incident.audit_seq_id,
        "expected_hash": incident.expected_hash,
        "actual_hash": incident.actual_hash,
        "severity": incident.severity,
        "status": incident.status,
        "exports_frozen": incident.exports_frozen,
        "reported_by": incident.reported_by,
        "notes": incident.notes,
        "resolution_notes": incident.resolution_notes,
        "resolved_by": incident.resolved_by,
        "created_at": incident.created_at,
        "resolved_at": incident.resolved_at,
    }


@router.get("/incidents")
async def list_incidents(
    status: Literal["OPEN", "INVESTIGATING", "RESOLVED"] | None = None,
    principal: Principal = Depends(require_role(Role.DPO, Role.CDPO)),
    db: AsyncSession = Depends(get_db),
) -> dict:
    await apply_rls_context(db, principal)
    district_filter = _incident_district_filter(principal)
    stmt = select(SecurityIncident).where(district_filter)
    if status:
        stmt = stmt.where(SecurityIncident.status == status)
    incidents = list(
        (
            await db.execute(
                stmt.order_by(SecurityIncident.created_at.desc()).limit(500)
            )
        )
        .scalars()
        .all()
    )
    frozen = await db.scalar(
        select(SecurityIncident.incident_id)
        .where(
            district_filter,
            SecurityIncident.status != "RESOLVED",
            SecurityIncident.exports_frozen.is_(True),
        )
        .limit(1)
    )
    return {
        "incidents": [_incident_response(incident) for incident in incidents],
        "exports_frozen": frozen is not None,
    }


@router.post("/incidents", status_code=201)
async def create_incident(
    request: SecurityIncidentCreate,
    principal: Principal = Depends(require_role(Role.DPO)),
    db: AsyncSession = Depends(get_db),
) -> dict:
    if not principal.district_id:
        raise HTTPException(status_code=403, detail="DPO district scope is required")
    await apply_rls_context(db, principal)
    incident = SecurityIncident(
        incident_id=uuid4().hex,
        district_id=principal.district_id,
        incident_type=request.incident_type,
        audit_seq_id=request.audit_seq_id,
        expected_hash=request.expected_hash,
        actual_hash=request.actual_hash,
        severity=request.severity,
        status="OPEN",
        exports_frozen=request.exports_frozen,
        reported_by=principal.user_id,
        notes=request.notes,
    )
    db.add(incident)
    await log_audit_event(
        db,
        principal.user_id,
        "SECURITY_INCIDENT_CREATED",
        incident.incident_id,
        {
            "district_id": incident.district_id,
            "incident_type": incident.incident_type,
            "status": incident.status,
            "exports_frozen": incident.exports_frozen,
        },
    )
    await db.commit()
    await db.refresh(incident)
    return _incident_response(incident)


@router.patch("/incidents/{incident_id}")
async def update_incident(
    incident_id: str,
    request: SecurityIncidentUpdate,
    principal: Principal = Depends(require_role(Role.DPO)),
    db: AsyncSession = Depends(get_db),
) -> dict:
    if not principal.district_id:
        raise HTTPException(status_code=403, detail="DPO district scope is required")
    await apply_rls_context(db, principal)
    changes = request.model_dump(exclude_unset=True)
    if not changes:
        raise HTTPException(status_code=422, detail="At least one incident field is required")
    if any(changes.get(field) is None for field in ("status", "exports_frozen") if field in changes):
        raise HTTPException(status_code=422, detail="status and exports_frozen cannot be null")
    incident = await db.scalar(
        select(SecurityIncident)
        .where(
            SecurityIncident.incident_id == incident_id,
            SecurityIncident.district_id == principal.district_id,
        )
        .with_for_update()
    )
    if incident is None:
        raise HTTPException(status_code=404, detail="SECURITY_INCIDENT_NOT_FOUND")
    for field in ("status", "exports_frozen", "notes", "resolution_notes"):
        if field in changes:
            setattr(incident, field, changes[field])
    if incident.status == "RESOLVED":
        incident.resolved_by = principal.user_id
        incident.resolved_at = get_now()
        if "exports_frozen" not in changes:
            incident.exports_frozen = False
    await log_audit_event(
        db,
        principal.user_id,
        "SECURITY_INCIDENT_UPDATED",
        incident.incident_id,
        {"changed_fields": sorted(changes), "status": incident.status},
    )
    await db.commit()
    await db.refresh(incident)
    return _incident_response(incident)


@audit_router.get("/status", dependencies=[RequireAnyAuthenticated])
async def audit_status() -> dict[str, str]:
    return {"status": "ok", "module": "audit"}


@audit_router.get("/verify", response_model=AuditVerifyResponse)
async def audit_verify(
    principal: DistrictQualityAlertsPrincipal,
    db: AsyncSession = Depends(get_db),
) -> AuditVerifyResponse:
    result = await verify_audit_chain(db)
    if result.verified or result.tampered_at_seq is None:
        return result
    if principal.district_id:
        district_id = principal.district_id
    else:
        directory_stmt = select(AwcDirectory.district_id).distinct()
        if principal.block_id:
            directory_stmt = directory_stmt.where(AwcDirectory.block_id == principal.block_id)
        elif principal.sector_id:
            directory_stmt = directory_stmt.where(AwcDirectory.sector_id == principal.sector_id)
        else:
            raise HTTPException(status_code=403, detail="District scope is required to record tampering")
        district_id = await db.scalar(directory_stmt.limit(1))
    if not district_id:
        raise HTTPException(status_code=403, detail="District scope is required to record tampering")

    await db.execute(text("SELECT pg_advisory_xact_lock(hashtext('security_incident_audit_tamper'))"))
    incident = await db.scalar(
        select(SecurityIncident)
        .where(
            SecurityIncident.district_id == district_id,
            SecurityIncident.incident_type == "AUDIT_HASH_TAMPER",
            SecurityIncident.audit_seq_id == result.tampered_at_seq,
            SecurityIncident.status.in_(("OPEN", "INVESTIGATING")),
        )
        .limit(1)
    )
    if incident is None:
        incident = SecurityIncident(
            incident_id=uuid4().hex,
            district_id=district_id,
            incident_type="AUDIT_HASH_TAMPER",
            audit_seq_id=result.tampered_at_seq,
            expected_hash=result.expected_hash,
            actual_hash=result.actual_hash,
            severity="CRITICAL",
            status="OPEN",
            exports_frozen=True,
            reported_by=principal.user_id,
            notes="Audit hash-chain verification detected tampering.",
        )
        db.add(incident)
        await log_audit_event(
            db,
            principal.user_id,
            "AUDIT_HASH_TAMPER_DETECTED",
            incident.incident_id,
            {
                "district_id": district_id,
                "audit_seq_id": result.tampered_at_seq,
            },
        )
        await db.commit()
    elif not incident.exports_frozen:
        incident.exports_frozen = True
        await log_audit_event(
            db,
            principal.user_id,
            "AUDIT_HASH_TAMPER_FREEZE_REASSERTED",
            incident.incident_id,
            {
                "district_id": district_id,
                "audit_seq_id": result.tampered_at_seq,
            },
        )
        await db.commit()
    return result.model_copy(update={"incident_id": incident.incident_id})


_BENCHMARK_REPORT_PATH = Path(__file__).resolve().parents[2] / "benchmark_report.json"


@router.get("/validation-report")
async def get_validation_report(
    principal: Principal = Depends(require_role(Role.DPO, Role.CDPO)),
) -> dict:
    del principal
    if not _BENCHMARK_REPORT_PATH.exists():
        return {
            "available": False,
            "detail": "Benchmark report not generated yet. Run python -m scripts.run_benchmark",
        }
    return json.loads(_BENCHMARK_REPORT_PATH.read_text(encoding="utf-8"))
