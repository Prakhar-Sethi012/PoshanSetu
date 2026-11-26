from fastapi import APIRouter

router = APIRouter(tags=["governance"])
audit_router = APIRouter(tags=["audit"])


@router.get("/ndgfp-export")
async def ndgfp_export_stub() -> dict[str, object]:
    return {
        "standard": "NDGFP-v1",
        "anonymized": True,
        "status": "stub",
        "records": [],
    }


@audit_router.get("/status")
async def audit_status() -> dict[str, str]:
    return {"module": "audit", "status": "stub"}
