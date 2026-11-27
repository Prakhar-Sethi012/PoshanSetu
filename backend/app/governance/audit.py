from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.governance.schemas import AuditVerifyResponse
from app.shared.audit_stub import compute_audit_row_hash
from app.shared.auth_stub import set_system_rls_context


async def verify_audit_chain(db: AsyncSession) -> AuditVerifyResponse:
    """Stream clinical_core.audit_log ordered by seq_id ASC and verify full hash linkage."""
    await set_system_rls_context(db)
    rows = (
        await db.execute(
            text(
                """
                SELECT seq_id, timestamp_utc, actor_id, action, target_id, payload_hash, prev_hash, row_hash
                FROM clinical_core.audit_log
                ORDER BY seq_id ASC
                """
            )
        )
    ).all()

    expected_prev_hash = "0" * 64
    checked = 0
    latest_seq: int | None = None

    for row in rows:
        seq_id = int(row.seq_id)
        if row.prev_hash != expected_prev_hash:
            return AuditVerifyResponse(
                verified=False,
                records_checked=checked,
                tampered_at_seq=seq_id,
                expected_hash=expected_prev_hash,
                actual_hash=row.prev_hash,
            )

        recomputed_row_hash = compute_audit_row_hash(
            timestamp_utc=row.timestamp_utc,
            actor_id=row.actor_id,
            action=row.action,
            target_id=row.target_id,
            payload_hash=row.payload_hash,
            prev_hash=row.prev_hash,
        )
        if row.row_hash != recomputed_row_hash:
            return AuditVerifyResponse(
                verified=False,
                records_checked=checked,
                tampered_at_seq=seq_id,
                expected_hash=recomputed_row_hash,
                actual_hash=row.row_hash,
            )

        expected_prev_hash = row.row_hash
        latest_seq = seq_id
        checked += 1

    return AuditVerifyResponse(
        verified=True,
        records_checked=checked,
        latest_seq_id=latest_seq,
        head_hash=expected_prev_hash,
    )
