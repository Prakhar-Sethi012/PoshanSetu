from fastapi import APIRouter

router = APIRouter(tags=["clinical"])


@router.get("/status")
async def clinical_status() -> dict[str, str]:
    return {"module": "clinical", "status": "stub"}
