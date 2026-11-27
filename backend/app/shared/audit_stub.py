from datetime import datetime, timezone
import hashlib
import json
import logging
from typing import Any
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession
from app.shared.clock import get_now

logger = logging.getLogger("poshan_setu.audit")


def canonical_audit_payload(payload: dict[str, Any]) -> str:
    return json.dumps(
        payload,
        sort_keys=True,
        default=str,
        separators=(",", ":"),
    )


def compute_audit_payload_hash(payload: dict[str, Any]) -> str:
    return hashlib.sha256(canonical_audit_payload(payload).encode("utf-8")).hexdigest()


def compute_audit_row_hash(
    *,
    timestamp_utc: datetime,
    actor_id: str,
    action: str,
    target_id: str,
    payload_hash: str,
    prev_hash: str,
) -> str:
    ts_iso = timestamp_utc.astimezone(timezone.utc).isoformat()
    chain_input = f"{ts_iso}|{actor_id}|{action}|{target_id}|{payload_hash}|{prev_hash}"
    return hashlib.sha256(chain_input.encode("utf-8")).hexdigest()


async def log_audit_event(
    db: AsyncSession | None,
    actor_id: str,
    action: str,
    target_id: str,
    payload: dict[str, Any],
) -> None:
    """Frozen signature. Appends SHA-256 hash-chained row into clinical_core.audit_log when db is provided."""
    now = get_now()
    payload_hash = compute_audit_payload_hash(payload)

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

    await db.execute(text("SELECT pg_advisory_xact_lock(hashtext('clinical_core.audit_log'))"))
    prev_hash_row = await db.scalar(
        text("SELECT row_hash FROM clinical_core.audit_log ORDER BY seq_id DESC LIMIT 1")
    )
    prev_hash = prev_hash_row if prev_hash_row else ("0" * 64)
    row_hash = compute_audit_row_hash(
        timestamp_utc=now,
        actor_id=actor_id,
        action=action,
        target_id=target_id,
        payload_hash=payload_hash,
        prev_hash=prev_hash,
    )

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
