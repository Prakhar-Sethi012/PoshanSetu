from fastapi import APIRouter

router = APIRouter(tags=["cases"])
phc_router = APIRouter(tags=["phc"])
cdpo_router = APIRouter(tags=["cdpo"])


@router.get("/status")
async def cases_status() -> dict[str, str]:
    return {"module": "cases", "status": "stub"}


@phc_router.get("/status")
async def phc_status() -> dict[str, str]:
    return {"module": "phc", "status": "stub"}


@cdpo_router.get("/status")
async def cdpo_status() -> dict[str, str]:
    return {"module": "cdpo", "status": "stub"}
