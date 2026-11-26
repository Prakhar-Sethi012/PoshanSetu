from fastapi import APIRouter

router = APIRouter(tags=["ingestion"])
measurements_router = APIRouter(tags=["measurements"])


@router.get("/status")
async def ingest_status() -> dict[str, str]:
    return {"module": "ingestion", "status": "stub"}


@measurements_router.get("/status")
async def measurements_status() -> dict[str, str]:
    return {"module": "measurements", "status": "stub"}
