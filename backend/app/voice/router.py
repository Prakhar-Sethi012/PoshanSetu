from fastapi import APIRouter

router = APIRouter(tags=["voice"])


@router.get("/status")
async def voice_status() -> dict[str, str]:
    return {"module": "voice", "status": "stub"}
