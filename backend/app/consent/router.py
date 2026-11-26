from fastapi import APIRouter

router = APIRouter(tags=["consent"])


@router.get("/status")
async def consent_status() -> dict[str, str]:
    return {"module": "consent", "status": "stub"}
