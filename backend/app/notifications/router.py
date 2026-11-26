from fastapi import APIRouter

router = APIRouter(tags=["webhooks"])
demo_outbox_router = APIRouter(tags=["demo-sms-outbox"])


@router.get("/status")
async def webhooks_status() -> dict[str, str]:
    return {"module": "webhooks", "status": "stub"}


@demo_outbox_router.get("")
async def mock_sms_outbox_stub() -> dict[str, object]:
    return {"module": "mock-sms-outbox", "status": "stub", "messages": []}
