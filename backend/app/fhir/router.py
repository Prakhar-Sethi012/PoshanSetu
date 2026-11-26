from fastapi import APIRouter

router = APIRouter(tags=["fhir"])


@router.get("/status")
async def fhir_status() -> dict[str, str]:
    return {"module": "fhir", "status": "stub"}
