from datetime import date, datetime, timedelta, timezone
from uuid import uuid4
from httpx import ASGITransport, AsyncClient
import pytest
from sqlalchemy import delete, select, text

from app.auth.models import AuthSession, SyncProcessedEvent, User
from app.auth.security import hash_mpin
from app.cases.models import CaseEvent, CaseRecord, MeasurementReadOnly
from app.identity.models import Beneficiary, BeneficiaryPii, ConsentGrant
from app.main import app
from app.shared.auth_stub import set_system_rls_context
from app.shared.clock import get_now
from app.shared.db import AsyncSessionLocal
from app.shared.enums import CaseStatus, CareLevel, ClinicalFlag, Role


async def _seed_test_users(prefix: str) -> dict[str, dict[str, str]]:
    specs = [
        ("aww1", Role.AWW, "AWC-GDC-001", None, None, None, None, None),
        ("aww2", Role.AWW, "AWC-GDC-002", None, None, None, None, None),
        ("asha", Role.ASHA, None, "538401", None, None, None, None),
        ("sup", Role.SUPERVISOR, None, None, "GDC-SEC-01", None, None, None),
        ("cdpo", Role.CDPO, None, None, None, "GDC-BLK-01", None, None),
        ("phc", Role.PHC_MO, None, None, None, None, "PHC-GDC-01", None),
        ("dpo", Role.DPO, None, None, None, None, None, "GDC"),
    ]
    created: dict[str, dict[str, str]] = {}
    async with AsyncSessionLocal() as db:
        await set_system_rls_context(db)
        for key, role, awc, village, sector, block, phc, district in specs:
            uid = f"{prefix}-user-{key}"
            login = f"{prefix}-{key}"
            mpin = "2468"
            mpin_hash, mpin_salt = hash_mpin(mpin)
            db.add(
                User(
                    user_id=uid,
                    phone_or_login=login,
                    mpin_hash=mpin_hash,
                    mpin_salt=mpin_salt,
                    role=role.value,
                    awc_id=awc,
                    village_lgd_code=village,
                    sector_id=sector,
                    block_id=block,
                    phc_id=phc,
                    district_id=district,
                    preferred_locale="mr",
                    is_active=True,
                )
            )
            created[key] = {"user_id": uid, "login": login, "mpin": mpin, "role": role.value}
        await db.commit()
    return created


async def _cleanup_test_data(
    user_ids: list[str],
    pseudonym_ids: list[str],
    case_ids: list[str],
    event_ids: list,
) -> None:
    async with AsyncSessionLocal() as db:
        await set_system_rls_context(db)
        if event_ids:
            await db.execute(
                delete(SyncProcessedEvent).where(SyncProcessedEvent.client_event_id.in_(event_ids))
            )
        if case_ids:
            await db.execute(delete(CaseRecord).where(CaseRecord.case_id.in_(case_ids)))
        if pseudonym_ids:
            await db.execute(
                delete(CaseEvent).where(
                    CaseEvent.case_id.in_(
                        select(CaseRecord.case_id).where(CaseRecord.pseudonym_id.in_(pseudonym_ids))
                    )
                )
            )
            await db.execute(
                delete(CaseRecord).where(CaseRecord.pseudonym_id.in_(pseudonym_ids))
            )
            await db.execute(
                delete(MeasurementReadOnly).where(
                    MeasurementReadOnly.pseudonym_id.in_(pseudonym_ids)
                )
            )
            await db.execute(
                delete(ConsentGrant).where(ConsentGrant.pseudonym_id.in_(pseudonym_ids))
            )
            await db.execute(
                delete(BeneficiaryPii).where(BeneficiaryPii.pseudonym_id.in_(pseudonym_ids))
            )
            await db.execute(
                delete(Beneficiary).where(Beneficiary.pseudonym_id.in_(pseudonym_ids))
            )
        if user_ids:
            await db.execute(delete(AuthSession).where(AuthSession.user_id.in_(user_ids)))
            await db.execute(delete(User).where(User.user_id.in_(user_ids)))
        await db.commit()


@pytest.mark.asyncio
async def test_auth_login_refresh_rotation_and_reuse_detection(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    prefix = f"rbac-{uuid4().hex[:6]}"
    users = await _seed_test_users(prefix)
    user_ids = [u["user_id"] for u in users.values()]

    try:
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://testserver"
        ) as client:
            monkeypatch.setenv("AUTH_STUB_MODE", "false")
            unauth_resp = await client.get("/api/v1/auth/me")
            assert unauth_resp.status_code == 401

            bad_login = await client.post(
                "/api/v1/auth/login",
                json={"phone_or_login": users["aww1"]["login"], "mpin": "9999"},
            )
            assert bad_login.status_code == 401

            login_resp = await client.post(
                "/api/v1/auth/login",
                json={"phone_or_login": users["aww1"]["login"], "mpin": users["aww1"]["mpin"]},
            )
            assert login_resp.status_code == 200
            body = login_resp.json()
            assert body["token_type"] == "bearer"
            assert body["expires_in"] == 900
            assert body["principal"]["role"] == "AWW"
            assert body["principal"]["awc_id"] == "AWC-GDC-001"
            assert body["offline_verifier"]["algorithm"] == "PBKDF2-HMAC-SHA256"
            assert len(body["offline_verifier"]["mpin_salt"]) == 32

            set_cookie = login_resp.headers.get("set-cookie", "")
            assert "poshan_refresh_token=" in set_cookie
            assert "httponly" in set_cookie.lower()
            assert "samesite=lax" in set_cookie.lower()

            me_resp = await client.get(
                "/api/v1/auth/me",
                headers={"Authorization": f"Bearer {body['access_token']}"},
            )
            assert me_resp.status_code == 200
            assert me_resp.json()["user_id"] == users["aww1"]["user_id"]

            r1 = body["refresh_token"]
            refresh_resp = await client.post(
                "/api/v1/auth/refresh", json={"refresh_token": r1}
            )
            assert refresh_resp.status_code == 200
            r2 = refresh_resp.json()["refresh_token"]
            assert r2 != r1

            # Replay old rotated refresh token R1 -> triggers family revocation
            reuse_resp = await client.post(
                "/api/v1/auth/refresh", json={"refresh_token": r1}
            )
            assert reuse_resp.status_code == 401
            assert "reuse" in reuse_resp.json()["detail"].lower()

            # R2 from the same family must now also be revoked
            r2_after_reuse = await client.post(
                "/api/v1/auth/refresh", json={"refresh_token": r2}
            )
            assert r2_after_reuse.status_code == 401

            async with AsyncSessionLocal() as db:
                await set_system_rls_context(db)
                sessions = (
                    await db.scalars(
                        select(AuthSession).where(AuthSession.user_id == users["aww1"]["user_id"])
                    )
                ).all()
                assert len(sessions) == 2
                assert all(s.revoked is True for s in sessions)
    finally:
        await _cleanup_test_data(user_ids, [], [], [])


@pytest.mark.asyncio
async def test_six_role_rbac_and_postgres_force_rls() -> None:
    prefix = f"rls-{uuid4().hex[:6]}"
    users = await _seed_test_users(prefix)
    user_ids = [u["user_id"] for u in users.values()]
    pseudonym_ids: list[str] = []
    case_ids: list[str] = []

    try:
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://testserver"
        ) as client:
            tokens: dict[str, str] = {}
            for key, info in users.items():
                resp = await client.post(
                    "/api/v1/auth/login",
                    json={"phone_or_login": info["login"], "mpin": info["mpin"]},
                )
                assert resp.status_code == 200
                tokens[key] = resp.json()["access_token"]

            # Mint child in AWC-GDC-001 (village 538401, sector GDC-SEC-01, block GDC-BLK-01)
            mint_1 = await client.post(
                "/api/v1/identity/mint",
                headers={"Authorization": f"Bearer {tokens['aww1']}"},
                json={
                    "source_child_ref": f"{prefix}-C1",
                    "awc_id": "AWC-GDC-001",
                    "village_lgd_code": "538401",
                    "sector_id": "GDC-SEC-01",
                    "block_id": "GDC-BLK-01",
                    "district_id": "GDC",
                    "sex": "F",
                    "dob": "2025-02-10",
                    "child_name": "Kavya Madavi",
                    "mother_name": "Sunita Madavi",
                    "guardian_phone": "+919822001122",
                },
            )
            assert mint_1.status_code == 200
            pid1 = mint_1.json()["pseudonym_id"]
            pseudonym_ids.append(pid1)

            # Mint child in AWC-GDC-002 (village 538402, sector GDC-SEC-01, block GDC-BLK-01)
            mint_2 = await client.post(
                "/api/v1/identity/mint",
                headers={"Authorization": f"Bearer {tokens['aww2']}"},
                json={
                    "source_child_ref": f"{prefix}-C2",
                    "awc_id": "AWC-GDC-002",
                    "village_lgd_code": "538402",
                    "sector_id": "GDC-SEC-01",
                    "block_id": "GDC-BLK-01",
                    "district_id": "GDC",
                    "sex": "M",
                    "dob": "2025-04-01",
                    "child_name": "Rohan Gedam",
                    "mother_name": "Rekha Gedam",
                    "guardian_phone": "+919822003344",
                },
            )
            assert mint_2.status_code == 200
            pid2 = mint_2.json()["pseudonym_id"]
            pseudonym_ids.append(pid2)

            # Create cases for both children
            case1_id = f"CASE-{prefix}-1"
            case2_id = f"CASE-{prefix}-2"
            case_ids.extend([case1_id, case2_id])
            async with AsyncSessionLocal() as db:
                await set_system_rls_context(db)
                now = get_now()
                db.add_all(
                    [
                        CaseRecord(
                            case_id=case1_id,
                            pseudonym_id=pid1,
                            awc_id="AWC-GDC-001",
                            village_lgd_code="538401",
                            sector_id="GDC-SEC-01",
                            block_id="GDC-BLK-01",
                            phc_id="PHC-GDC-01",
                            status=CaseStatus.REFERRED.value,
                            tier1_primary_flag=ClinicalFlag.SAM_COMPLICATED.value,
                            care_level=CareLevel.EXPRESS_LANE_NRC.value,
                            is_express_lane=True,
                            owner_user_id=users["phc"]["user_id"],
                            owner_role=Role.PHC_MO.value,
                            sla_due_at=now + timedelta(hours=12),
                        ),
                        CaseRecord(
                            case_id=case2_id,
                            pseudonym_id=pid2,
                            awc_id="AWC-GDC-002",
                            village_lgd_code="538402",
                            sector_id="GDC-SEC-01",
                            block_id="GDC-BLK-01",
                            phc_id="PHC-GDC-02",
                            status=CaseStatus.FLAGGED.value,
                            tier1_primary_flag=ClinicalFlag.MAM.value,
                            care_level=CareLevel.MAM_SUW_MONITORING.value,
                            is_express_lane=False,
                            owner_user_id=users["aww2"]["user_id"],
                            owner_role=Role.AWW.value,
                            sla_due_at=now + timedelta(hours=48),
                        ),
                    ]
                )
                await db.commit()

            # AWW1 querying own child -> 200 with PII; querying AWC-GDC-002 child/case -> 404 (RLS)
            aww1_own = await client.get(
                f"/api/v1/identity/beneficiaries/{pid1}",
                headers={"Authorization": f"Bearer {tokens['aww1']}"},
            )
            assert aww1_own.status_code == 200
            assert aww1_own.json()["child_name"] == "Kavya Madavi"

            aww1_other_ben = await client.get(
                f"/api/v1/identity/beneficiaries/{pid2}",
                headers={"Authorization": f"Bearer {tokens['aww1']}"},
            )
            assert aww1_other_ben.status_code == 404

            aww1_other_case = await client.get(
                f"/api/v1/cases/{case2_id}",
                headers={"Authorization": f"Bearer {tokens['aww1']}"},
            )
            assert aww1_other_case.status_code == 404

            # ASHA (538401) & SUPERVISOR (GDC-SEC-01)
            asha_own = await client.get(
                f"/api/v1/identity/beneficiaries/{pid1}",
                headers={"Authorization": f"Bearer {tokens['asha']}"},
            )
            assert asha_own.status_code == 200
            assert asha_own.json()["mother_name"] == "Sunita Madavi"

            sup_sec = await client.get(
                f"/api/v1/identity/beneficiaries/{pid2}",
                headers={"Authorization": f"Bearer {tokens['sup']}"},
            )
            assert sup_sec.status_code == 200
            assert sup_sec.json()["child_name"] == "Rohan Gedam"

            # CDPO -> pseudonymised response with zero PII keys
            cdpo_ben = await client.get(
                f"/api/v1/identity/beneficiaries/{pid1}",
                headers={"Authorization": f"Bearer {tokens['cdpo']}"},
            )
            assert cdpo_ben.status_code == 200
            cdpo_ben_json = cdpo_ben.json()
            assert "child_name" not in cdpo_ben_json
            assert "mother_name" not in cdpo_ben_json
            assert "phone" not in cdpo_ben_json
            assert "guardian_phone" not in cdpo_ben_json

            cdpo_case = await client.get(
                f"/api/v1/cases/{case1_id}",
                headers={"Authorization": f"Bearer {tokens['cdpo']}"},
            )
            assert cdpo_case.status_code == 200
            cdpo_case_json = cdpo_case.json()
            assert "child_name" not in cdpo_case_json
            assert "mother_name" not in cdpo_case_json
            assert "phone" not in cdpo_case_json

            # DPO -> strictly HTTP 403 on individual endpoints
            dpo_ben = await client.get(
                f"/api/v1/identity/beneficiaries/{pid1}",
                headers={"Authorization": f"Bearer {tokens['dpo']}"},
            )
            assert dpo_ben.status_code == 403

            dpo_case = await client.get(
                f"/api/v1/cases/{case1_id}",
                headers={"Authorization": f"Bearer {tokens['dpo']}"},
            )
            assert dpo_case.status_code == 403

            # Direct raw PostgreSQL FORCE RLS verification as table owner role 'poshan'
            async with AsyncSessionLocal() as db:
                await db.execute(
                    text("SELECT set_config('app.role', 'CDPO', true), set_config('app.scope_id', 'GDC-BLK-01', true)")
                )
                cdpo_pii_count = await db.scalar(
                    text("SELECT count(*) FROM pii_vault.beneficiary_pii WHERE pseudonym_id = :pid"),
                    {"pid": pid1},
                )
                assert cdpo_pii_count == 0
                await db.rollback()

                await db.execute(
                    text("SELECT set_config('app.role', 'DPO', true), set_config('app.scope_id', 'GDC', true)")
                )
                dpo_ben_count = await db.scalar(
                    text("SELECT count(*) FROM clinical_core.beneficiaries WHERE pseudonym_id = :pid"),
                    {"pid": pid1},
                )
                dpo_case_count = await db.scalar(
                    text("SELECT count(*) FROM clinical_core.cases WHERE case_id = :cid"),
                    {"cid": case1_id},
                )
                assert dpo_ben_count == 0
                assert dpo_case_count == 0
                await db.rollback()
    finally:
        await _cleanup_test_data(user_ids, pseudonym_ids, case_ids, [])


@pytest.mark.asyncio
async def test_sync_outbox_replay_safety() -> None:
    prefix = f"sync-{uuid4().hex[:6]}"
    users = await _seed_test_users(prefix)
    user_ids = [u["user_id"] for u in users.values()]
    pseudonym_ids: list[str] = []
    event_ids = [uuid4(), uuid4(), uuid4()]

    try:
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://testserver"
        ) as client:
            login_resp = await client.post(
                "/api/v1/auth/login",
                json={"phone_or_login": users["aww1"]["login"], "mpin": users["aww1"]["mpin"]},
            )
            token = login_resp.json()["access_token"]
            headers = {"Authorization": f"Bearer {token}"}

            mint_resp = await client.post(
                "/api/v1/identity/mint",
                headers=headers,
                json={
                    "source_child_ref": f"{prefix}-C1",
                    "awc_id": "AWC-GDC-001",
                    "village_lgd_code": "538401",
                    "sector_id": "GDC-SEC-01",
                    "block_id": "GDC-BLK-01",
                    "district_id": "GDC",
                    "sex": "F",
                    "dob": "2025-05-01",
                    "child_name": "Neha Atram",
                    "mother_name": "Lata Atram",
                },
            )
            pid = mint_resp.json()["pseudonym_id"]
            pseudonym_ids.append(pid)

            captured_ts = datetime.now(timezone.utc).isoformat()
            batch_payload = {
                "events": [
                    {
                        "client_event_id": str(event_ids[0]),
                        "event_type": "CONSENT_OFFLINE_WITNESS",
                        "captured_at_device_utc": captured_ts,
                        "payload": {
                            "pseudonym_id": pid,
                            "phc_referral_sharing": True,
                            "abdm_record_sync": False,
                            "sms_notifications": True,
                            "locale": "mr",
                            "notice_version": "DPDP-2025-v1",
                            "verbal_affirmation": True,
                            "signature_payload_b64": "b2ZmbGluZS1zaWduYXR1cmU=",
                            "witness_name": "ASHA Sunanda",
                        },
                    },
                    {
                        "client_event_id": str(event_ids[1]),
                        "event_type": "HANDOVER_OFFLINE_CONFIRM",
                        "captured_at_device_utc": captured_ts,
                        "payload": {
                            "pseudonym_id": pid,
                            "batch_id": "THR-2611-01",
                            "item_type": "THR_ENERGIZED_MIX",
                        },
                    },
                    {
                        "client_event_id": str(event_ids[2]),
                        "event_type": "MEASUREMENT_REMEASURE",
                        "captured_at_device_utc": captured_ts,
                        "payload": {
                            "pseudonym_id": pid,
                            "weight_kg": 7.8,
                            "height_cm": 74.2,
                        },
                    },
                ]
            }

            first_resp = await client.post(
                "/api/v1/sync/outbox", headers=headers, json=batch_payload
            )
            assert first_resp.status_code == 200
            first_results = first_resp.json()["results"]
            assert [r["status"] for r in first_results] == [
                "APPLIED",
                "APPLIED",
                "APPLIED",
            ]

            # Replay exact same batch -> must skip all 3 without duplicating rows
            replay_resp = await client.post(
                "/api/v1/sync/outbox", headers=headers, json=batch_payload
            )
            assert replay_resp.status_code == 200
            replay_results = replay_resp.json()["results"]
            assert [r["status"] for r in replay_results] == [
                "DUPLICATE_SKIPPED",
                "DUPLICATE_SKIPPED",
                "DUPLICATE_SKIPPED",
            ]

            async with AsyncSessionLocal() as db:
                await set_system_rls_context(db)
                processed_rows = (
                    await db.scalars(
                        select(SyncProcessedEvent).where(
                            SyncProcessedEvent.client_event_id.in_(event_ids)
                        )
                    )
                ).all()
                assert len(processed_rows) == 3

                consent_rows = (
                    await db.scalars(
                        select(ConsentGrant).where(ConsentGrant.pseudonym_id == pid)
                    )
                ).all()
                assert len(consent_rows) == 1
                assert consent_rows[0].channel == "AWW_WITNESSED_OFFLINE"
    finally:
        await _cleanup_test_data(user_ids, pseudonym_ids, [], event_ids)
