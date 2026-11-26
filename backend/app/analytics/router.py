from fastapi import APIRouter

router = APIRouter(tags=["analytics"])


@router.get("/status")
async def analytics_status() -> dict[str, str]:
    return {"module": "analytics", "status": "stub"}
