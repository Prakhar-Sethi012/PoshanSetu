import asyncio
from datetime import date, timedelta
from uuid import uuid4
from httpx import ASGITransport, AsyncClient
import pytest
from sqlalchemy import delete, select

from app.auth.models import AuthSession, User
from app.auth.security import hash_mpin
from app.cases.models import CaseEvent, CaseRecord
from app.demo.service import _DEMO_PERSONAS
from app.identity.lgd_registry import get_lgd_hierarchy_map
from app.identity.models import Beneficiary
from app.main import app, create_app
from app.shared import clock
from app.shared.auth_stub import set_system_rls_context
from app.shared.db import AsyncSessionLocal
from app.shared.enums import CareLevel, CaseStatus, ClinicalFlag, Role


@pytest.mark.asyncio
async def test_demo_switch_role_all_six_roles_time_warp_reset_and_prod_guard(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("AUTH_STUB_MODE", "false")
    monkeypatch.setenv("ENV", "demo")
    monkeypatch.setenv("DEMO_TIME_WARP", "true")
    clock.reset_time_offset()

    prefix = f"demo-{uuid4().hex[:6]}"
    pid = f"PS-GDC-{uuid4().hex[:6].upper()}"
    case_id = f"CASE-{prefix}-EXP"
    cdpo_uid = f"{prefix}-cdpo"
    phc_uid = f"{prefix}-phc"
    extra_user_ids = [cdpo_uid, phc_uid]

    try:
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://testserver"
        ) as client:
            # 1. Switch across all 6 roles, verify /auth/me authenticates each issued JWT,
            # and verify default _DEMO_PERSONAS scopes align with canonical gadchiroli_lgd_hierarchy.csv
            canonical_row0 = get_lgd_hierarchy_map()["AWC-GDC-001"]
            expected_scopes = {
                Role.AWW: ("awc_id", canonical_row0.awc_id),
                Role.ASHA: ("village_lgd_code", canonical_row0.village_lgd_code),
                Role.SUPERVISOR: ("sector_id", canonical_row0.sector_id),
                Role.CDPO: ("block_id", canonical_row0.block_id),
                Role.PHC_MO: ("phc_id", canonical_row0.phc_id),
                Role.DPO: ("district_id", canonical_row0.district_id),
            }
            for role in (
                Role.AWW,
                Role.ASHA,
                Role.SUPERVISOR,
                Role.CDPO,
                Role.PHC_MO,
                Role.DPO,
            ):
                _uid, persona_field, persona_scope = _DEMO_PERSONAS[role]
                exp_field, exp_scope = expected_scopes[role]
                assert (persona_field, persona_scope) == (exp_field, exp_scope)

                sw = await client.post(
                    "/api/v1/demo/switch-role",
                    json={"role": role.value},
                )
                assert sw.status_code == 200
                sw_data = sw.json()
                assert sw_data["principal"]["role"] == role.value
                assert sw_data["principal"][exp_field] == exp_scope

                me = await client.get(
                    "/api/v1/auth/me",
                    headers={"Authorization": f"Bearer {sw_data['access_token']}"},
                )
                assert me.status_code == 200
                assert me.json()["role"] == role.value
                assert me.json()[exp_field] == exp_scope

            # 2. Create unacknowledged Express Lane case and trigger +2h Time-Warp -> CDPO L2 escalation
            async with AsyncSessionLocal() as db:
                await set_system_rls_context(db)
                now = clock.get_now()
                mpin_hash, mpin_salt = hash_mpin("2468")
                db.add_all(
                    [
                        User(
                            user_id=cdpo_uid,
                            phone_or_login=cdpo_uid,
                            mpin_hash=mpin_hash,
                            mpin_salt=mpin_salt,
                            role=Role.CDPO.value,
                            block_id=f"BLK-{prefix}",
                            is_active=True,
                        ),
                        User(
                            user_id=phc_uid,
                            phone_or_login=phc_uid,
                            mpin_hash=mpin_hash,
                            mpin_salt=mpin_salt,
                            role=Role.PHC_MO.value,
                            phc_id=f"PHC-{prefix}",
                            is_active=True,
                        ),
                        Beneficiary(
                            pseudonym_id=pid,
                            source_child_ref=f"{prefix}-R1",
                            awc_id=f"AWC-{prefix}",
                            village_lgd_code="538401",
                            sector_id=f"SEC-{prefix}",
                            block_id=f"BLK-{prefix}",
                            district_id="GDC",
                            sex="M",
                            dob=date(2024, 8, 1),
                        ),
                    ]
                )
                await db.flush()
                db.add(
                    CaseRecord(
                        case_id=case_id,
                        pseudonym_id=pid,
                        awc_id=f"AWC-{prefix}",
                        village_lgd_code="538401",
                        sector_id=f"SEC-{prefix}",
                        block_id=f"BLK-{prefix}",
                        phc_id=f"PHC-{prefix}",
                        status=CaseStatus.REFERRED.value,
                        tier1_primary_flag=ClinicalFlag.SAM_COMPLICATED.value,
                        care_level=CareLevel.EXPRESS_LANE_NRC.value,
                        is_express_lane=True,
                        is_overflow_queue=False,
                        owner_user_id=phc_uid,
                        owner_role=Role.PHC_MO.value,
                        sla_due_at=now + timedelta(hours=2),
                        escalation_level=0,
                        acknowledged_at=None,
                    )
                )
                await db.commit()

            await asyncio.sleep(0.02)

            warp_resp = await client.post(
                "/api/v1/demo/time-warp",
                json={"preset": "+2h"},
            )
            assert warp_resp.status_code == 200
            warp_data = warp_resp.json()
            assert warp_data["offset_seconds"] >= 7200
            escalated_ids = {item["case_id"] for item in warp_data["triggered_escalations"]}
            assert case_id in escalated_ids

            async with AsyncSessionLocal() as db:
                await set_system_rls_context(db)
                case_after = await db.scalar(
                    select(CaseRecord).where(CaseRecord.case_id == case_id)
                )
                assert case_after is not None
                assert case_after.escalation_level == 2
                assert case_after.owner_role == Role.CDPO.value

            # 3. Reset clears virtual clock back to 0
            reset_resp = await client.post("/api/v1/demo/reset")
            assert reset_resp.status_code == 200
            assert reset_resp.json()["status"] == "reset_complete"
            assert reset_resp.json()["offset_seconds"] == 0
            assert clock.get_time_offset_seconds() == 0

        # 4. Hard guard: ENV=production fails closed with dev defaults & never mounts /api/v1/demo* -> HTTP 404
        monkeypatch.setenv("ENV", "production")
        with pytest.raises(RuntimeError):
            create_app()

        from cryptography.fernet import Fernet

        monkeypatch.setenv("AUTH_STUB_MODE", "false")
        monkeypatch.setenv("DEMO_TIME_WARP", "false")
        monkeypatch.setenv("MOCK_SMS", "false")
        monkeypatch.setenv("JWT_SECRET", "prod-jwt-secret-key-at-least-32-bytes-long-001")
        monkeypatch.setenv("QR_HMAC_SECRET", "prod-qr-hmac-secret-at-least-32-bytes-long-002")
        monkeypatch.setenv("ABHA_HMAC_SALT", "prod-abha-hmac-salt-at-least-32-bytes-long-003")
        monkeypatch.setenv("OTP_HMAC_SECRET", "prod-otp-hmac-secret-at-least-32-bytes-long-004")
        monkeypatch.setenv(
            "PSEUDONYM_HMAC_SECRET",
            "prod-pseudonym-hmac-secret-at-least-32-bytes-005",
        )
        monkeypatch.setenv("PII_ENCRYPTION_KEY", Fernet.generate_key().decode("utf-8"))
        monkeypatch.setenv("CORS_ORIGINS", "https://poshansetu.maharashtra.gov.in")
        prod_app = create_app()
        async with AsyncClient(
            transport=ASGITransport(app=prod_app), base_url="http://testserver"
        ) as prod_client:
            sw_404 = await prod_client.post(
                "/api/v1/demo/switch-role", json={"role": "AWW"}
            )
            warp_404 = await prod_client.post(
                "/api/v1/demo/time-warp", json={"preset": "+2h"}
            )
            outbox_404 = await prod_client.get("/api/v1/demo/mock-sms-outbox")
            assert sw_404.status_code == 404
            assert warp_404.status_code == 404
            assert outbox_404.status_code == 404
    finally:
        clock.reset_time_offset()
        cleanup_uids = list({*extra_user_ids, *(uid for uid, _, _ in _DEMO_PERSONAS.values())})
        async with AsyncSessionLocal() as db:
            await set_system_rls_context(db)
            await db.execute(delete(CaseEvent).where(CaseEvent.case_id == case_id))
            await db.execute(delete(CaseRecord).where(CaseRecord.case_id == case_id))
            await db.execute(delete(Beneficiary).where(Beneficiary.pseudonym_id == pid))
            await db.execute(delete(AuthSession).where(AuthSession.user_id.in_(cleanup_uids)))
            await db.execute(delete(User).where(User.user_id.in_(cleanup_uids)))
            await db.commit()
