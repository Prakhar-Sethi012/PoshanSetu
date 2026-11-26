from fastapi import APIRouter

router = APIRouter(tags=["demo"])


@router.get("/status")
async def demo_status() -> dict[str, str]:
    return {"module": "demo", "status": "stub"}
