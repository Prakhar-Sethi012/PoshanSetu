from fastapi import APIRouter

router = APIRouter(tags=["ml"])


@router.get("/status")
async def ml_status() -> dict[str, str]:
    return {"module": "ml_ranker", "status": "stub"}
