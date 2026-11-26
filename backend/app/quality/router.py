from fastapi import APIRouter

router = APIRouter(tags=["quality"])


@router.get("/status")
async def quality_status() -> dict[str, str]:
    return {"module": "quality", "status": "stub"}
