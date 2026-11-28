from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import require_demo_mode
from app.demo.schemas import (
    DemoResetResponse,
    DemoSwitchRoleRequest,
    DemoSwitchRoleResponse,
    DemoTimeWarpRequest,
    DemoTimeWarpResponse,
)
from app.demo.service import DemoService
from app.shared.db import get_db

router = APIRouter(tags=["demo"], dependencies=[Depends(require_demo_mode)])

_demo_service = DemoService()


@router.get("/status")
async def demo_status() -> dict[str, str]:
    return {"module": "demo", "status": "ready"}


@router.post("/switch-role", response_model=DemoSwitchRoleResponse)
async def switch_role(
    payload: DemoSwitchRoleRequest,
    db: AsyncSession = Depends(get_db),
) -> DemoSwitchRoleResponse:
    return await _demo_service.switch_role(db, payload)


@router.post("/time-warp", response_model=DemoTimeWarpResponse)
async def time_warp(
    payload: DemoTimeWarpRequest,
    db: AsyncSession = Depends(get_db),
) -> DemoTimeWarpResponse:
    return await _demo_service.time_warp(db, payload)


@router.post("/reset", response_model=DemoResetResponse)
async def reset_demo(
    db: AsyncSession = Depends(get_db),
) -> DemoResetResponse:
    return await _demo_service.reset_demo(db)
