from typing import Literal

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.governance.audit import verify_audit_chain
from app.governance.ndgfp import build_ndgfp_export
from app.governance.schemas import AuditVerifyResponse
from app.shared.auth_stub import Principal, require_role
from app.shared.db import get_db
from app.shared.enums import Role

router = APIRouter(tags=["governance"])
audit_router = APIRouter(tags=["audit"])


@router.get("/ndgfp-export")
async def ndgfp_export(
    format: Literal["json", "csv"] = Query(default="json"),
    block_id: str | None = Query(default=None),
    principal: Principal = Depends(require_role(Role.CDPO, Role.DPO)),
    db: AsyncSession = Depends(get_db),
):
    return await build_ndgfp_export(
        db,
        principal,
        export_format=format,
        block_id=block_id,
    )


@audit_router.get("/status", dependencies=[Depends(require_role())])
async def audit_status() -> dict[str, str]:
    return {"module": "audit", "status": "ready"}


@audit_router.get("/verify", response_model=AuditVerifyResponse)
async def audit_verify(
    principal: Principal = Depends(
        require_role(Role.DPO, Role.CDPO, Role.SUPERVISOR)
    ),
    db: AsyncSession = Depends(get_db),
) -> AuditVerifyResponse:
    del principal
    return await verify_audit_chain(db)
