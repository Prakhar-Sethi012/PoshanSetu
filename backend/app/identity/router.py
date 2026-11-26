from fastapi import APIRouter

router = APIRouter(tags=["identity"])
splink_router = APIRouter(tags=["splink"])


@router.get("/status")
async def identity_status() -> dict[str, str]:
    return {"module": "identity", "status": "stub"}


@splink_router.get("/status")
async def splink_status() -> dict[str, str]:
    return {"module": "splink", "status": "stub"}
