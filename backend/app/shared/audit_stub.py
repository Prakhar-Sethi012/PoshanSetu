import hashlib
import json
import logging
from typing import Any
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession
from app.shared.clock import get_now

logger = logging.getLogger("poshan_setu.audit")

_AUDIT_LOCK_ID = 7042001


async def log_audit_event(
    db: AsyncSession | None,
    actor_id: str,
    action: str,
    target_id: str,
    payload: dict[str, Any],
) -> None:
    """Frozen signature. Appends SHA-256 hash-chained row into clinical_core.audit_log when db is provided."""
    now = get_now()
    canonical_payload = json.dumps(
        payload,
        sort_keys=True,
        default=str,
        separators=(",", ":"),
    )
    payload_hash = hashlib.sha256(canonical_payload.encode("utf-8")).hexdigest()

    logger.info(
        json.dumps(
            {
                "audit_stub": db is None,
                "ts": now.isoformat(),
                "actor_id": actor_id,
                "action": action,
                "target_id": target_id,
                "payload_hash": payload_hash,
                "payload": payload,
            },
            default=str,
        )
    )

    if db is None:
        return

    await db.execute(text("SELECT pg_advisory_xact_lock(:lock_id)"), {"lock_id": _AUDIT_LOCK_ID})
    prev_hash_row = await db.scalar(
        text("SELECT row_hash FROM clinical_core.audit_log ORDER BY seq_id DESC LIMIT 1")
    )
    prev_hash = prev_hash_row if prev_hash_row else ("0" * 64)
    chain_input = f"{now.isoformat()}|{actor_id}|{action}|{target_id}|{payload_hash}|{prev_hash}"
    row_hash = hashlib.sha256(chain_input.encode("utf-8")).hexdigest()

    await db.execute(
        text(
            """
            INSERT INTO clinical_core.audit_log
            (timestamp_utc, actor_id, action, target_id, payload_hash, prev_hash, row_hash)
            VALUES (:ts, :actor_id, :action, :target_id, :payload_hash, :prev_hash, :row_hash)
            """
        ),
        {
            "ts": now,
            "actor_id": actor_id,
            "action": action,
            "target_id": target_id,
            "payload_hash": payload_hash,
            "prev_hash": prev_hash,
            "row_hash": row_hash,
        },
    )
