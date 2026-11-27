from uuid import uuid4
from httpx import ASGITransport, AsyncClient
import pytest
from sqlalchemy import delete, text

from app.auth.models import AuthSession, User
from app.auth.security import hash_mpin
from app.main import app
from app.shared.audit_stub import log_audit_event
from app.shared.auth_stub import set_system_rls_context
from app.shared.db import AsyncSessionLocal
from app.shared.enums import Role


@pytest.mark.asyncio
async def test_audit_chain_append_verify_and_tamper_pinpoint(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("AUTH_STUB_MODE", "false")
    monkeypatch.setenv("DEMO_TIME_WARP", "false")
    prefix = f"aud-{uuid4().hex[:6]}"
    dpo_uid = f"{prefix}-dpo"
    mpin_hash, mpin_salt = hash_mpin("2468")
    target_seq: int | None = None
    orig_action: str | None = None
    trigger_disabled = False

    try:
        async with AsyncSessionLocal() as db:
            await set_system_rls_context(db)
            db.add(
                User(
                    user_id=dpo_uid,
                    phone_or_login=dpo_uid,
                    mpin_hash=mpin_hash,
                    mpin_salt=mpin_salt,
                    role=Role.DPO.value,
                    district_id="GDC",
                    preferred_locale="mr",
                    is_active=True,
                )
            )
            await db.flush()

            for i in range(10):
                await log_audit_event(
                    db,
                    actor_id=dpo_uid,
                    action=f"AUDIT_CHAIN_STEP_{i}",
                    target_id=f"{prefix}-T-{i}",
                    payload={"step": i, "prefix": prefix},
                )
            await db.commit()

            appended_seqs = (
                await db.execute(
                    text(
                        "SELECT seq_id, action FROM clinical_core.audit_log "
                        "WHERE actor_id = :actor ORDER BY seq_id ASC"
                    ),
                    {"actor": dpo_uid},
                )
            ).all()
            assert len(appended_seqs) == 10
            target_seq = int(appended_seqs[4].seq_id)
            orig_action = str(appended_seqs[4].action)

        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://testserver"
        ) as client:
            tok = (
                await client.post(
                    "/api/v1/auth/login",
                    json={"phone_or_login": dpo_uid, "mpin": "2468"},
                )
            ).json()["access_token"]
            dpo_hdr = {"Authorization": f"Bearer {tok}"}

            ok_resp = await client.get("/api/v1/audit/verify", headers=dpo_hdr)
            assert ok_resp.status_code == 200
            ok_data = ok_resp.json()
            assert ok_data["verified"] is True
            assert ok_data["records_checked"] >= 10
            assert ok_data["latest_seq_id"] >= target_seq

            # Simulate deliberate DB tampering on the 5th appended row
            async with AsyncSessionLocal() as db:
                await db.execute(
                    text("ALTER TABLE clinical_core.audit_log DISABLE TRIGGER trg_audit_log_append_only")
                )
                trigger_disabled = True
                tampered_action = orig_action[:-1] + ("X" if not orig_action.endswith("X") else "Y")
                await db.execute(
                    text("UPDATE clinical_core.audit_log SET action = :act WHERE seq_id = :seq"),
                    {"act": tampered_action, "seq": target_seq},
                )
                await db.execute(
                    text("ALTER TABLE clinical_core.audit_log ENABLE TRIGGER trg_audit_log_append_only")
                )
                trigger_disabled = False
                await db.commit()

            tamper_resp = await client.get("/api/v1/audit/verify", headers=dpo_hdr)
            assert tamper_resp.status_code == 200
            tamper_data = tamper_resp.json()
            assert tamper_data["verified"] is False
            assert tamper_data["tampered_at_seq"] == target_seq
            assert tamper_data["expected_hash"] != tamper_data["actual_hash"]

            # Restore mutated row so DB chain remains intact for all subsequent tests
            async with AsyncSessionLocal() as db:
                await db.execute(
                    text("ALTER TABLE clinical_core.audit_log DISABLE TRIGGER trg_audit_log_append_only")
                )
                trigger_disabled = True
                await db.execute(
                    text("UPDATE clinical_core.audit_log SET action = :act WHERE seq_id = :seq"),
                    {"act": orig_action, "seq": target_seq},
                )
                await db.execute(
                    text("ALTER TABLE clinical_core.audit_log ENABLE TRIGGER trg_audit_log_append_only")
                )
                trigger_disabled = False
                await db.commit()

            restored_resp = await client.get("/api/v1/audit/verify", headers=dpo_hdr)
            assert restored_resp.status_code == 200
            assert restored_resp.json()["verified"] is True
    finally:
        async with AsyncSessionLocal() as db:
            if trigger_disabled or (target_seq is not None and orig_action is not None):
                try:
                    await db.execute(
                        text("ALTER TABLE clinical_core.audit_log DISABLE TRIGGER trg_audit_log_append_only")
                    )
                    if target_seq is not None and orig_action is not None:
                        await db.execute(
                            text("UPDATE clinical_core.audit_log SET action = :act WHERE seq_id = :seq"),
                            {"act": orig_action, "seq": target_seq},
                        )
                finally:
                    await db.execute(
                        text("ALTER TABLE clinical_core.audit_log ENABLE TRIGGER trg_audit_log_append_only")
                    )
            await set_system_rls_context(db)
            await db.execute(delete(AuthSession).where(AuthSession.user_id == dpo_uid))
            await db.execute(delete(User).where(User.user_id == dpo_uid))
            await db.commit()
