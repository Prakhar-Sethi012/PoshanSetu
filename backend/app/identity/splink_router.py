from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.identity.schemas import (
    SplinkQueueResponse,
    SplinkResolveRequest,
    SplinkResolveResponse,
    SplinkRunRequest,
    SplinkRunResponse,
)
from app.identity.splink_engine import SplinkService
from app.shared.auth_stub import Principal, require_role
from app.shared.db import get_db
from app.shared.enums import Role

splink_router = APIRouter(tags=["splink"])

_splink_service = SplinkService()


@splink_router.get("/status", dependencies=[Depends(require_role())])
async def splink_status() -> dict[str, str]:
    return {"module": "splink", "status": "ready"}


@splink_router.post("/run", response_model=SplinkRunResponse)
async def run_splink(
    payload: SplinkRunRequest = SplinkRunRequest(),
    principal: Principal = Depends(require_role(Role.SUPERVISOR, Role.CDPO)),
    db: AsyncSession = Depends(get_db),
) -> SplinkRunResponse:
    return await _splink_service.run_linkage(db, principal, payload)


@splink_router.get("/queue", response_model=SplinkQueueResponse)
async def get_splink_queue(
    status: str | None = Query(default=None),
    principal: Principal = Depends(require_role(Role.SUPERVISOR, Role.CDPO)),
    db: AsyncSession = Depends(get_db),
) -> SplinkQueueResponse:
    return await _splink_service.get_queue(db, principal, status_filter=status)


@splink_router.post("/{review_id}/resolve", response_model=SplinkResolveResponse)
async def resolve_splink_review(
    review_id: str,
    payload: SplinkResolveRequest,
    principal: Principal = Depends(require_role(Role.SUPERVISOR, Role.CDPO)),
    db: AsyncSession = Depends(get_db),
) -> SplinkResolveResponse:
    return await _splink_service.resolve_review(db, principal, review_id, payload)
