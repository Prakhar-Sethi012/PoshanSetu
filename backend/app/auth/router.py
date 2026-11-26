from fastapi import APIRouter

router = APIRouter(tags=["auth"])
sync_router = APIRouter(tags=["sync"])


@router.get("/status")
async def auth_status() -> dict[str, str]:
    return {"module": "auth", "status": "stub"}


@sync_router.get("/status")
async def sync_status() -> dict[str, str]:
    return {"module": "sync", "status": "stub"}
