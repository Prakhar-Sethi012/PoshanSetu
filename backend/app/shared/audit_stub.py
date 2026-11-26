import json
import logging
from typing import Any
from sqlalchemy.ext.asyncio import AsyncSession
from app.shared.clock import get_now

logger = logging.getLogger("poshan_setu.audit")


async def log_audit_event(
    db: AsyncSession | None,
    actor_id: str,
    action: str,
    target_id: str,
    payload: dict[str, Any],
) -> None:
    """Frozen signature. Dev A replaces body with locked SHA-256 hash-chain insert."""
    logger.info(
        json.dumps(
            {
                "audit_stub": True,
                "ts": get_now().isoformat(),
                "actor_id": actor_id,
                "action": action,
                "target_id": target_id,
                "payload": payload,
            }
        )
    )
