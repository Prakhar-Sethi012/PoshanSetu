import logging
from typing import Protocol
from uuid import uuid4
from sqlalchemy.ext.asyncio import AsyncSession
from app.shared.notification_dto import NotificationRequestDTO

logger = logging.getLogger("poshan_setu.notify_stub")


class NotificationDispatcherProtocol(Protocol):
    async def dispatch(self, db: AsyncSession | None, dto: NotificationRequestDTO) -> str: ...


class StubNotificationDispatcher:
    """Unblocks Dev A consent OTP, handover OTP, and Express Lane alerts until Dev B wires notifications/."""
    async def dispatch(self, db: AsyncSession | None, dto: NotificationRequestDTO) -> str:
        notif_id = f"stub-notif-{uuid4().hex[:8]}"
        logger.info("NOTIFY_STUB %s %s", notif_id, dto.model_dump_json())
        return notif_id
