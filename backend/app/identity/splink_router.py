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
from app.shared.auth_stub import LinkageOversightPrincipal, RequireAnyAuthenticated
from app.shared.db import get_db

splink_router = APIRouter(tags=["splink"])

_splink_service = SplinkService()


@splink_router.get("/status", dependencies=[RequireAnyAuthenticated])
async def splink_status() -> dict[str, str]:
    return {"status": "ok", "module": "splink"}


@splink_router.post("/run", response_model=SplinkRunResponse)
async def run_splink(
    principal: LinkageOversightPrincipal,
    payload: SplinkRunRequest = SplinkRunRequest(),
    db: AsyncSession = Depends(get_db),
) -> SplinkRunResponse:
    return await _splink_service.run_linkage(db, principal, payload)


@splink_router.get("/queue", response_model=SplinkQueueResponse)
async def get_splink_queue(
    principal: LinkageOversightPrincipal,
    status: str | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
) -> SplinkQueueResponse:
    return await _splink_service.get_queue(db, principal, status_filter=status)


@splink_router.post("/{review_id}/resolve", response_model=SplinkResolveResponse)
async def resolve_splink_review(
    review_id: str,
    payload: SplinkResolveRequest,
    principal: LinkageOversightPrincipal,
    db: AsyncSession = Depends(get_db),
) -> SplinkResolveResponse:
    return await _splink_service.resolve_review(db, principal, review_id, payload)
