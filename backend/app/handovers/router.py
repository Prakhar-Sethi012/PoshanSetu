from fastapi import APIRouter

router = APIRouter(tags=["handovers"])
ack_router = APIRouter(tags=["ack"])
qr_router = APIRouter(tags=["qr"])


@router.get("/status")
async def handovers_status() -> dict[str, str]:
    return {"module": "handovers", "status": "stub"}


@ack_router.get("/status")
async def ack_status() -> dict[str, str]:
    return {"module": "ack", "status": "stub"}


@qr_router.get("/status")
async def qr_status() -> dict[str, str]:
    return {"module": "qr", "status": "stub"}
