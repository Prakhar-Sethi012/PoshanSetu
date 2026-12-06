from __future__ import annotations

from datetime import date, timedelta
from uuid import uuid4

from httpx import ASGITransport, AsyncClient
import pytest
import pytest_asyncio
from sqlalchemy import select, text, update

from app.auth.models import AuthSession, User
from app.auth.security import hash_mpin
from app.cases.models import CaseRecord
from app.consent import otp_store as consent_otp_store
from app.core.rate_limit import reset_rate_limits
from app.handovers.models import ChildQrCard, HandoverAnticollusionAlert, HandoverEvent
from app.identity.models import Beneficiary, BeneficiaryPii, ConsentGrant, DpdpErasureRequest
from app.main import app
from app.ml_ranker.scorer import get_tier2_mode, set_tier2_mode
from app.shared import clock
from app.shared.auth_stub import set_system_rls_context
from app.shared.db import AsyncSessionLocal, engine
from app.shared.enums import CaseStatus, CareLevel, ClinicalFlag, HandoverStatus, Role


@pytest_asyncio.fixture(autouse=True)
async def _dispose_db_pool_per_test():
    yield
    await engine.dispose()


async def _create_test_user(
    *,
    user_id: str,
    role: Role,
    mpin: str = "1234",
    mobile_phone: str | None = None,
    awc_id: str | None = None,
    village_lgd_code: str | None = None,
    sector_id: str | None = None,
    block_id: str | None = None,
    phc_id: str | None = None,
    district_id: str | None = None,
) -> None:
    mpin_hash, mpin_salt = hash_mpin(mpin)
    async with AsyncSessionLocal() as db:
        await set_system_rls_context(db)
        db.add(
            User(
                user_id=user_id,
                phone_or_login=user_id,
                mpin_hash=mpin_hash,
                mpin_salt=mpin_salt,
                role=role.value,
                mobile_phone=mobile_phone,
                awc_id=awc_id,
                village_lgd_code=village_lgd_code,
                sector_id=sector_id,
                block_id=block_id,
                phc_id=phc_id,
                district_id=district_id,
                is_active=True,
                designation_status="ACTIVE",
            )
        )
        await db.commit()


async def _cleanup_phase1(
    *,
    user_ids: list[str] | None = None,
    pseudonym_ids: list[str] | None = None,
    batch_ids: list[str] | None = None,
    case_ids: list[str] | None = None,
) -> None:
    async with AsyncSessionLocal() as db:
        await set_system_rls_context(db)
        if batch_ids:
            await db.execute(
                text("DELETE FROM clinical_core.ingestion_fingerprints WHERE batch_id = ANY(:bids)"),
                {"bids": batch_ids},
            )
            await db.execute(
                text("DELETE FROM clinical_core.ingestion_batches WHERE batch_id = ANY(:bids)"),
                {"bids": batch_ids},
            )
        if case_ids:
            await db.execute(
                text("DELETE FROM clinical_core.case_events WHERE case_id = ANY(:cids)"),
                {"cids": case_ids},
            )
            await db.execute(
                text("DELETE FROM clinical_core.cases WHERE case_id = ANY(:cids)"),
                {"cids": case_ids},
            )
        if pseudonym_ids:
            await db.execute(
                text(
                    "DELETE FROM clinical_core.case_events WHERE case_id IN (SELECT case_id FROM clinical_core.cases WHERE pseudonym_id = ANY(:pids))"
                ),
                {"pids": pseudonym_ids},
            )
            await db.execute(
                text("DELETE FROM clinical_core.cases WHERE pseudonym_id = ANY(:pids)"),
                {"pids": pseudonym_ids},
            )
            await db.execute(
                text("DELETE FROM clinical_core.dpdp_erasure_requests WHERE pseudonym_id = ANY(:pids)"),
                {"pids": pseudonym_ids},
            )
            await db.execute(
                text("DELETE FROM clinical_core.handover_anticollusion_alerts WHERE pseudonym_id = ANY(:pids)"),
                {"pids": pseudonym_ids},
            )
            await db.execute(
                text("DELETE FROM clinical_core.handover_events WHERE pseudonym_id = ANY(:pids)"),
                {"pids": pseudonym_ids},
            )
            await db.execute(
                text("DELETE FROM clinical_core.child_qr_cards WHERE pseudonym_id = ANY(:pids)"),
                {"pids": pseudonym_ids},
            )
            await db.execute(
                text("DELETE FROM clinical_core.quality_flags WHERE measurement_id IN (SELECT measurement_id FROM clinical_core.measurements WHERE pseudonym_id = ANY(:pids))"),
                {"pids": pseudonym_ids},
            )
            await db.execute(
                text("DELETE FROM clinical_core.clinical_evaluations WHERE pseudonym_id = ANY(:pids)"),
                {"pids": pseudonym_ids},
            )
            await db.execute(
                text("DELETE FROM clinical_core.ml_risk_scores WHERE pseudonym_id = ANY(:pids)"),
                {"pids": pseudonym_ids},
            )
            await db.execute(
                text("DELETE FROM clinical_core.measurements WHERE pseudonym_id = ANY(:pids)"),
                {"pids": pseudonym_ids},
            )
            await db.execute(
                text("DELETE FROM pii_vault.abha_tokens WHERE pseudonym_id = ANY(:pids)"),
                {"pids": pseudonym_ids},
            )
            await db.execute(
                text("DELETE FROM pii_vault.consent_grants WHERE pseudonym_id = ANY(:pids)"),
                {"pids": pseudonym_ids},
            )
            await db.execute(
                text("DELETE FROM pii_vault.guardian_contacts WHERE pseudonym_id = ANY(:pids)"),
                {"pids": pseudonym_ids},
            )
            await db.execute(
                text("DELETE FROM pii_vault.beneficiary_pii WHERE pseudonym_id = ANY(:pids)"),
                {"pids": pseudonym_ids},
            )
            await db.execute(
                text("DELETE FROM clinical_core.beneficiaries WHERE pseudonym_id = ANY(:pids)"),
                {"pids": pseudonym_ids},
            )
        if user_ids:
            await db.execute(
                text("DELETE FROM clinical_core.sync_processed_events WHERE user_id = ANY(:uids)"),
                {"uids": user_ids},
            )
            await db.execute(
                text("DELETE FROM clinical_core.auth_sessions WHERE user_id = ANY(:uids)"),
                {"uids": user_ids},
            )
            await db.execute(
                text("DELETE FROM clinical_core.users WHERE user_id = ANY(:uids)"),
                {"uids": user_ids},
            )
        await db.commit()


@pytest.mark.asyncio
async def test_cors_device_id_demo_aliases_and_auth_recovery_profile(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("AUTH_STUB_MODE", "false")
    monkeypatch.setenv("ENV", "demo")
    monkeypatch.setenv("DEMO_TIME_WARP", "true")
    monkeypatch.setenv("MOCK_SMS", "true")
    clock.reset_time_offset()
    await reset_rate_limits()

    uid = f"p1-auth-{uuid4().hex[:6]}"
    init_mobile = f"98{int(uuid4().hex[:8], 16) % 100000000:08d}"
    new_mobile = f"97{int(uuid4().hex[:8], 16) % 100000000:08d}"
    await _create_test_user(
        user_id=uid,
        role=Role.AWW,
        mpin="1234",
        mobile_phone=init_mobile,
        awc_id="AWC-GDC-001",
    )

    try:
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://testserver"
        ) as client:
            # 1. CORS allows X-Device-Id
            preflight = await client.options(
                "/api/v1/handovers/asha-cosign",
                headers={
                    "Origin": "http://localhost:5173",
                    "Access-Control-Request-Method": "POST",
                    "Access-Control-Request-Headers": "Authorization,Content-Type,X-Device-Id",
                },
            )
            assert preflight.status_code == 200
            allow_hdrs = preflight.headers.get("access-control-allow-headers", "").lower()
            assert "x-device-id" in allow_hdrs

            # 2. Demo switch-role supports both default PHC_MO and demo-mo-01 alias + login
            sw_mo = await client.post(
                "/api/v1/demo/switch-role",
                json={"role": "PHC_MO", "persona_id": "demo-mo-01"},
            )
            assert sw_mo.status_code == 200
            assert sw_mo.json()["principal"]["user_id"] == "demo-mo-01"

            mo_login = await client.post(
                "/api/v1/auth/login",
                json={"phone_or_login": "demo-mo-01", "mpin": "1234"},
            )
            assert mo_login.status_code == 200
            assert mo_login.json()["principal"]["phc_id"] == "PHC-GDC-01"

            # 3. Login + capture refresh token, then forgot-mpin + resend cooldown + reset-mpin
            login_res = await client.post(
                "/api/v1/auth/login",
                json={"phone_or_login": init_mobile, "mpin": "1234"},
            )
            assert login_res.status_code == 200
            old_refresh = login_res.json()["refresh_token"]

            forgot = await client.post(
                "/api/v1/auth/forgot-mpin/initiate",
                json={"phone_or_login": uid, "locale": "mr"},
            )
            assert forgot.status_code == 200
            otp = forgot.json()["debug_otp"]
            assert otp and len(otp) == 6

            resend_fast = await client.post(
                "/api/v1/auth/resend-otp",
                json={"purpose": "reset_mpin", "phone_or_login": uid},
            )
            assert resend_fast.status_code == 429
            assert "Retry-After" in resend_fast.headers

            reset_res = await client.post(
                "/api/v1/auth/reset-mpin",
                json={"phone_or_login": uid, "otp": otp, "new_mpin": "4321"},
            )
            assert reset_res.status_code == 200
            assert reset_res.json()["sessions_revoked"] >= 1

            # Old refresh & old MPIN rejected; new MPIN succeeds
            old_ref_res = await client.post(
                "/api/v1/auth/refresh", json={"refresh_token": old_refresh}
            )
            assert old_ref_res.status_code == 401
            assert (
                await client.post(
                    "/api/v1/auth/login",
                    json={"phone_or_login": uid, "mpin": "1234"},
                )
            ).status_code == 401

            new_login = await client.post(
                "/api/v1/auth/login",
                json={"phone_or_login": uid, "mpin": "4321"},
            )
            assert new_login.status_code == 200
            hdr = {"Authorization": f"Bearer {new_login.json()['access_token']}"}

            # 4. PATCH /auth/me & mobile update flow
            patch_me = await client.patch(
                "/api/v1/auth/me",
                headers=hdr,
                json={
                    "full_name": "Sunita Updated",
                    "preferred_locale": "hi",
                    "address": "Ward 4 Gadchiroli",
                    "pin_code": "442605",
                    "abha_id": "14123456789012",
                },
            )
            assert patch_me.status_code == 200
            me_data = patch_me.json()
            assert me_data["full_name"] == "Sunita Updated"
            assert me_data["preferred_locale"] == "hi"
            assert me_data["address"] == "Ward 4 Gadchiroli"
            assert me_data["pin_code"] == "442605"
            assert me_data["abha_masked"] == "XX-XXXX-XXXX-9012"

            mob_init = await client.post(
                "/api/v1/auth/me/mobile/initiate",
                headers=hdr,
                json={"new_mobile_phone": new_mobile, "locale": "mr"},
            )
            assert mob_init.status_code == 200
            mob_otp = mob_init.json()["debug_otp"]
            assert mob_otp

            mob_verify = await client.post(
                "/api/v1/auth/me/mobile/verify",
                headers=hdr,
                json={"otp": mob_otp, "new_mobile_phone": new_mobile},
            )
            assert mob_verify.status_code == 200
            assert mob_verify.json()["mobile_phone"] == new_mobile
    finally:
        clock.reset_time_offset()
        await _cleanup_phase1(user_ids=[uid])


@pytest.mark.asyncio
async def test_handover_same_device_collusion_and_qr_card_versioning(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("AUTH_STUB_MODE", "false")
    monkeypatch.setenv("ENV", "demo")
    monkeypatch.setenv("MOCK_SMS", "true")
    await reset_rate_limits()

    pfx = uuid4().hex[:6]
    aww_uid = f"p1-aww-{pfx}"
    asha_uid = f"p1-asha-{pfx}"
    pids: list[str] = []
    await _create_test_user(
        user_id=aww_uid,
        role=Role.AWW,
        awc_id="AWC-GDC-001",
        village_lgd_code="538401",
        sector_id="GDC-SEC-01",
        block_id="GDC-BLK-01",
        district_id="GDC",
    )
    await _create_test_user(
        user_id=asha_uid,
        role=Role.ASHA,
        village_lgd_code="538401",
        sector_id="GDC-SEC-01",
        block_id="GDC-BLK-01",
        district_id="GDC",
    )

    try:
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://testserver"
        ) as client:
            aww_tok = (
                await client.post(
                    "/api/v1/auth/login", json={"phone_or_login": aww_uid, "mpin": "1234"}
                )
            ).json()["access_token"]
            asha_tok = (
                await client.post(
                    "/api/v1/auth/login", json={"phone_or_login": asha_uid, "mpin": "1234"}
                )
            ).json()["access_token"]
            aww_hdr = {"Authorization": f"Bearer {aww_tok}", "X-Device-Id": "DEV-SHARED-99"}
            asha_same_hdr = {"Authorization": f"Bearer {asha_tok}", "X-Device-Id": "DEV-SHARED-99"}
            asha_diff_hdr = {"Authorization": f"Bearer {asha_tok}", "X-Device-Id": "DEV-ASHA-202"}

            mint = await client.post(
                "/api/v1/identity/mint",
                headers=aww_hdr,
                json={
                    "source_child_ref": f"P1-HO-{pfx}",
                    "awc_id": "AWC-GDC-001",
                    "village_lgd_code": "538401",
                    "sector_id": "GDC-SEC-01",
                    "block_id": "GDC-BLK-01",
                    "district_id": "GDC",
                    "sex": "F",
                    "dob": (date.today() - timedelta(days=400)).isoformat(),
                    "child_name": "Meera Test",
                    "mother_name": "Kavita Test",
                    "guardian_phone": "9823099111",
                },
            )
            assert mint.status_code == 200
            pid = mint.json()["pseudonym_id"]
            pids.append(pid)

            # 1. Versioned child QR v1 -> initiate handover
            c1 = await client.post(
                "/api/v1/qr/sign-child-card",
                headers=aww_hdr,
                json={"pseudonym_id": pid},
            )
            assert c1.status_code == 200
            qr_v1 = c1.json()["qr_payload"]
            assert f":v1:" in qr_v1
            assert c1.json()["card_version"] == 1

            init = await client.post(
                "/api/v1/handovers/initiate",
                headers=aww_hdr,
                json={
                    "pseudonym_id": pid,
                    "awc_id": "AWC-GDC-001",
                    "item_type": "THR_ENERGIZED_MIX",
                    "child_qr_present": True,
                    "child_qr_payload": qr_v1,
                    "audio_played_flag": True,
                },
            )
            assert init.status_code == 200
            hdata = init.json()
            hid = hdata["handover_id"]
            assert hdata["aww_device_id"] == "DEV-SHARED-99"
            assert hdata["stock_movement_record"]["event_type"] == "INVENTORY_STOCK_DEDUCTED"
            assert hdata["beneficiary_ack_record"]["acknowledgement_method"] == "PENDING"

            # 2. Same device ASHA co-sign -> 409 SAME_DEVICE_COLLUSION + KPI alert
            bad_cosign = await client.post(
                "/api/v1/handovers/asha-cosign",
                headers=asha_same_hdr,
                json={
                    "handover_id": hid,
                    "child_qr_present": True,
                    "child_qr_payload": qr_v1,
                },
            )
            assert bad_cosign.status_code == 409
            assert bad_cosign.json()["code"] == "SAME_DEVICE_COLLUSION"

            kpi = await client.get("/api/v1/handovers/kpi", headers=aww_hdr)
            assert kpi.status_code == 200
            assert kpi.json()["flagged_for_review_count"] >= 1
            assert any(
                ind["indicator"] == "SAME_DEVICE_FALLBACK_CONCENTRATION"
                for ind in kpi.json()["anti_collusion_indicators"]
            )

            # 3. Different ASHA device succeeds
            ok_cosign = await client.post(
                "/api/v1/handovers/asha-cosign",
                headers=asha_diff_hdr,
                json={
                    "handover_id": hid,
                    "child_qr_present": True,
                    "child_qr_payload": qr_v1,
                },
            )
            assert ok_cosign.status_code == 200
            assert ok_cosign.json()["status"] == HandoverStatus.VERIFIED_BY_ASHA_COSIGN.value
            assert ok_cosign.json()["asha_device_id"] == "DEV-ASHA-202"
            assert ok_cosign.json()["acknowledgement_method"] == "INDEPENDENT_ASHA_CORROBORATION"

            # 4. Reissue card v2 revokes v1; revoked v1 returns 409 QR_CARD_REVOKED on initiate
            c2 = await client.post(
                "/api/v1/qr/sign-child-card",
                headers=aww_hdr,
                json={"pseudonym_id": pid, "reissue": True, "reason": "CARD_LOST"},
            )
            assert c2.status_code == 200
            qr_v2 = c2.json()["qr_payload"]
            assert ":v2:" in qr_v2
            assert c2.json()["card_version"] == 2

            revoked_try = await client.post(
                "/api/v1/handovers/initiate",
                headers=aww_hdr,
                json={
                    "pseudonym_id": pid,
                    "awc_id": "AWC-GDC-001",
                    "item_type": "THR_ENERGIZED_MIX",
                    "child_qr_present": True,
                    "child_qr_payload": qr_v1,
                },
            )
            assert revoked_try.status_code == 409
            assert revoked_try.json()["code"] == "QR_CARD_REVOKED"

            active_try = await client.post(
                "/api/v1/handovers/initiate",
                headers=aww_hdr,
                json={
                    "pseudonym_id": pid,
                    "awc_id": "AWC-GDC-001",
                    "item_type": "THR_ENERGIZED_MIX",
                    "child_qr_present": True,
                    "child_qr_payload": qr_v2,
                },
            )
            assert active_try.status_code == 200
    finally:
        await _cleanup_phase1(user_ids=[aww_uid, asha_uid], pseudonym_ids=pids)


@pytest.mark.asyncio
async def test_outbox_retry_temperature_and_ingest_batches_jurisdiction(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("AUTH_STUB_MODE", "false")
    monkeypatch.setenv("ENV", "demo")
    await reset_rate_limits()

    pfx = uuid4().hex[:6]
    aww_uid = f"p1-ob-aww-{pfx}"
    cdpo1_uid = f"p1-ob-cdpo1-{pfx}"
    cdpo2_uid = f"p1-ob-cdpo2-{pfx}"
    pids: list[str] = []
    batch_ids: list[str] = []
    await _create_test_user(
        user_id=aww_uid,
        role=Role.AWW,
        awc_id="AWC-GDC-001",
        village_lgd_code="538401",
        sector_id="GDC-SEC-01",
        block_id="GDC-BLK-01",
        district_id="GDC",
    )
    await _create_test_user(
        user_id=cdpo1_uid,
        role=Role.CDPO,
        block_id="GDC-BLK-01",
        district_id="GDC",
    )
    await _create_test_user(
        user_id=cdpo2_uid,
        role=Role.CDPO,
        block_id="GDC-BLK-02",
        district_id="GDC",
    )

    try:
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://testserver"
        ) as client:
            aww_tok = (
                await client.post(
                    "/api/v1/auth/login", json={"phone_or_login": aww_uid, "mpin": "1234"}
                )
            ).json()["access_token"]
            c1_tok = (
                await client.post(
                    "/api/v1/auth/login", json={"phone_or_login": cdpo1_uid, "mpin": "1234"}
                )
            ).json()["access_token"]
            c2_tok = (
                await client.post(
                    "/api/v1/auth/login", json={"phone_or_login": cdpo2_uid, "mpin": "1234"}
                )
            ).json()["access_token"]

            aww_hdr = {"Authorization": f"Bearer {aww_tok}"}
            c1_hdr = {"Authorization": f"Bearer {c1_tok}"}
            c2_hdr = {"Authorization": f"Bearer {c2_tok}"}

            # 1. Retryable CONFLICT outbox event -> resolve -> APPLIED with attempt_count=2 + temperature_c
            eid = str(uuid4())
            missing_pid = f"PS-GDC-MISSING-{pfx.upper()}"
            now_iso = clock.get_now().isoformat()
            r1 = await client.post(
                "/api/v1/sync/outbox",
                headers=aww_hdr,
                json={
                    "events": [
                        {
                            "client_event_id": eid,
                            "event_type": "MEASUREMENT_REMEASURE",
                            "captured_at_device_utc": now_iso,
                            "payload": {
                                "pseudonym_id": missing_pid,
                                "weight_kg": 7.6,
                                "height_cm": 74.0,
                                "muac_cm": 12.1,
                                "posture": "RECUMBENT",
                                "temperature_c": 38.9,
                            },
                        }
                    ]
                },
            )
            assert r1.status_code == 200
            res1 = r1.json()["results"][0]
            assert res1["status"] == "CONFLICT"
            assert res1["retryable"] is True
            assert res1["attempt_count"] == 1

            # Mint real beneficiary & upload valid register row
            mint = await client.post(
                "/api/v1/identity/mint",
                headers=aww_hdr,
                json={
                    "source_child_ref": f"P1-OB-{pfx}",
                    "awc_id": "AWC-GDC-001",
                    "village_lgd_code": "538401",
                    "sector_id": "GDC-SEC-01",
                    "block_id": "GDC-BLK-01",
                    "district_id": "GDC",
                    "sex": "M",
                    "dob": (clock.get_now().date() - timedelta(days=450)).isoformat(),
                    "child_name": "Rohan Outbox",
                    "mother_name": "Seema Outbox",
                    "guardian_phone": "9823012345",
                },
            )
            assert mint.status_code == 200
            pid = mint.json()["pseudonym_id"]
            pids.append(pid)

            r2 = await client.post(
                "/api/v1/sync/outbox",
                headers=aww_hdr,
                json={
                    "events": [
                        {
                            "client_event_id": eid,
                            "event_type": "MEASUREMENT_REMEASURE",
                            "captured_at_device_utc": now_iso,
                            "payload": {
                                "pseudonym_id": pid,
                                "weight_kg": 7.6,
                                "height_cm": 74.0,
                                "muac_cm": 12.1,
                                "posture": "RECUMBENT",
                                "temperature_c": 38.9,
                            },
                        }
                    ]
                },
            )
            assert r2.status_code == 200
            res2 = r2.json()["results"][0]
            assert res2["status"] == "APPLIED"
            assert res2["attempt_count"] == 2
            assert res2["retryable"] is False

            # Duplicate re-submission after APPLIED -> DUPLICATE_SKIPPED
            r3 = await client.post(
                "/api/v1/sync/outbox",
                headers=aww_hdr,
                json={
                    "events": [
                        {
                            "client_event_id": eid,
                            "event_type": "MEASUREMENT_REMEASURE",
                            "captured_at_device_utc": now_iso,
                            "payload": {
                                "pseudonym_id": pid,
                                "weight_kg": 7.6,
                            },
                        }
                    ]
                },
            )
            assert r3.status_code == 200
            assert r3.json()["results"][0]["status"] == "DUPLICATE_SKIPPED"

            # GET /measurements reflects persisted temperature_c
            meas_res = await client.get(
                f"/api/v1/measurements?pseudonym_id={pid}",
                headers=aww_hdr,
            )
            assert meas_res.status_code == 200
            assert meas_res.json()["items"][0]["temperature_c"] == 38.9

            # 2. Batch ingestion jurisdiction isolation on GET /ingest/batches & /receipt
            bulk_res = await client.post(
                "/api/v1/ingest/register-bulk",
                headers=aww_hdr,
                json={
                    "rows": [
                        {
                            "awc_id": "AWC-GDC-001",
                            "source_child_ref": f"P1-BLK-{pfx}",
                            "child_name": "Ananya Batch",
                            "mother_name": "Lata Batch",
                            "sex": "F",
                            "dob": (clock.get_now().date() - timedelta(days=365)).isoformat(),
                            "measurement_date": clock.get_now().date().isoformat(),
                            "weight_kg": 8.2,
                            "height_cm": 72.0,
                            "posture": "RECUMBENT",
                            "temperature_c": 37.2,
                        }
                    ]
                },
            )
            assert bulk_res.status_code == 200
            bid = bulk_res.json()["batch_id"]
            batch_ids.append(bid)

            c1_batches = await client.get("/api/v1/ingest/batches", headers=c1_hdr)
            assert c1_batches.status_code == 200
            assert any(b["batch_id"] == bid for b in c1_batches.json())

            c2_batches = await client.get("/api/v1/ingest/batches", headers=c2_hdr)
            assert c2_batches.status_code == 200
            assert not any(b["batch_id"] == bid for b in c2_batches.json())

            c2_rcpt = await client.get(
                f"/api/v1/ingest/batches/{bid}/receipt", headers=c2_hdr
            )
            assert c2_rcpt.status_code == 404
    finally:
        # Clean up any child minted via register-bulk
        if batch_ids:
            async with AsyncSessionLocal() as db:
                await set_system_rls_context(db)
                extra_pids = (
                    await db.scalars(
                        text(
                            """
                            SELECT DISTINCT m.pseudonym_id
                            FROM clinical_core.ingestion_fingerprints inf
                            JOIN clinical_core.measurements m ON m.measurement_id = inf.measurement_id
                            WHERE inf.batch_id = ANY(:bids)
                            """
                        ),
                        {"bids": batch_ids},
                    )
                ).all()
                pids.extend(list(extra_pids))
        await _cleanup_phase1(
            user_ids=[aww_uid, cdpo1_uid, cdpo2_uid],
            pseudonym_ids=list(set(pids)),
            batch_ids=batch_ids,
        )


@pytest.mark.asyncio
async def test_identity_crud_dpdp_expiry_renewal_erasure_referral_inbox_and_ml_config(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("AUTH_STUB_MODE", "false")
    monkeypatch.setenv("ENV", "demo")
    monkeypatch.setenv("MOCK_SMS", "true")
    await reset_rate_limits()

    pfx = uuid4().hex[:6]
    aww_uid = f"p1-dp-aww-{pfx}"
    mo_uid = f"p1-dp-mo-{pfx}"
    dpo_uid = f"p1-dp-dpo-{pfx}"
    pids: list[str] = []
    cids: list[str] = []
    await _create_test_user(
        user_id=aww_uid,
        role=Role.AWW,
        awc_id="AWC-GDC-001",
        village_lgd_code="538401",
        sector_id="GDC-SEC-01",
        block_id="GDC-BLK-01",
        district_id="GDC",
    )
    await _create_test_user(
        user_id=mo_uid,
        role=Role.PHC_MO,
        phc_id="PHC-GDC-01",
        block_id="GDC-BLK-01",
        district_id="GDC",
    )
    await _create_test_user(
        user_id=dpo_uid,
        role=Role.DPO,
        district_id="GDC",
    )
    prev_ml_mode = get_tier2_mode()

    try:
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://testserver"
        ) as client:
            aww_tok = (
                await client.post(
                    "/api/v1/auth/login", json={"phone_or_login": aww_uid, "mpin": "1234"}
                )
            ).json()["access_token"]
            mo_tok = (
                await client.post(
                    "/api/v1/auth/login", json={"phone_or_login": mo_uid, "mpin": "1234"}
                )
            ).json()["access_token"]
            dpo_tok = (
                await client.post(
                    "/api/v1/auth/login", json={"phone_or_login": dpo_uid, "mpin": "1234"}
                )
            ).json()["access_token"]

            aww_hdr = {"Authorization": f"Bearer {aww_tok}"}
            mo_hdr = {"Authorization": f"Bearer {mo_tok}"}
            dpo_hdr = {"Authorization": f"Bearer {dpo_tok}"}

            mint = await client.post(
                "/api/v1/identity/mint",
                headers=aww_hdr,
                json={
                    "source_child_ref": f"P1-DPDP-{pfx}",
                    "awc_id": "AWC-GDC-001",
                    "village_lgd_code": "538401",
                    "sector_id": "GDC-SEC-01",
                    "block_id": "GDC-BLK-01",
                    "district_id": "GDC",
                    "sex": "F",
                    "dob": (clock.get_now().date() - timedelta(days=500)).isoformat(),
                    "child_name": "Kiran DPDP",
                    "mother_name": "Suman DPDP",
                    "guardian_phone": "9823011999",
                },
            )
            assert mint.status_code == 200
            pid = mint.json()["pseudonym_id"]
            pids.append(pid)

            # 1. Identity list, PATCH, bind ABHA/Aadhaar
            lst = await client.get("/api/v1/identity/beneficiaries?awc_id=AWC-GDC-001", headers=aww_hdr)
            assert lst.status_code == 200
            assert any(item["pseudonym_id"] == pid for item in lst.json()["items"])

            upd = await client.patch(
                f"/api/v1/identity/beneficiaries/{pid}",
                headers=aww_hdr,
                json={"migration_status": "SEASONAL_MIGRANT", "child_name": "Kiran Updated"},
            )
            assert upd.status_code == 200
            assert upd.json()["child_name"] == "Kiran Updated"
            assert upd.json()["migration_status"] == "SEASONAL_MIGRANT"

            bind = await client.post(
                f"/api/v1/identity/beneficiaries/{pid}/ids",
                headers=aww_hdr,
                json={"abha_id": "14987654321011", "aadhaar_number": "123456789012"},
            )
            assert bind.status_code == 200
            assert bind.json()["abha_masked"] == "XX-XXXX-XXXX-1011"
            assert bind.json()["aadhaar_last4"] == "9012"

            # 2. Consent grant -> test expiry -> renew -> FHIR & PHC_MO access
            init_c = await client.post(
                "/api/v1/consent/initiate-otp",
                headers=aww_hdr,
                json={"pseudonym_id": pid, "phc_referral_sharing": True, "sms_notifications": True},
            )
            assert init_c.status_code == 200
            cotp = init_c.json()["debug_otp"]
            ver_c = await client.post(
                "/api/v1/consent/verify",
                headers=aww_hdr,
                json={"pseudonym_id": pid, "otp": cotp},
            )
            assert ver_c.status_code == 200
            consent_id = ver_c.json()["consent_id"]

            # Seed referred case for referral lookup & FHIR test
            case_id = f"CASE-P1-{pfx.upper()}"
            cids.append(case_id)
            async with AsyncSessionLocal() as db:
                await set_system_rls_context(db)
                now = clock.get_now()
                db.add(
                    CaseRecord(
                        case_id=case_id,
                        pseudonym_id=pid,
                        awc_id="AWC-GDC-001",
                        village_lgd_code="538401",
                        sector_id="GDC-SEC-01",
                        block_id="GDC-BLK-01",
                        phc_id="PHC-GDC-01",
                        status=CaseStatus.REFERRED.value,
                        tier1_primary_flag=ClinicalFlag.SAM_COMPLICATED.value,
                        care_level=CareLevel.EXPRESS_LANE_NRC.value,
                        is_express_lane=True,
                        is_overflow_queue=False,
                        owner_user_id=mo_uid,
                        owner_role=Role.PHC_MO.value,
                        sla_due_at=now + timedelta(hours=24),
                        escalation_level=0,
                        referral_qr_sig8="AB12CD34",
                    )
                )
                # Force consent expiry in DB
                await db.execute(
                    update(ConsentGrant)
                    .where(ConsentGrant.consent_id == consent_id)
                    .values(retention_expires_at=now - timedelta(days=1))
                )
                await db.commit()

            # Expired consent hides PII from PHC_MO & blocks FHIR export
            mo_exp = await client.get(f"/api/v1/identity/beneficiaries/{pid}", headers=mo_hdr)
            assert mo_exp.status_code == 200
            assert mo_exp.json()["consent_active"] is False
            assert mo_exp.json()["child_name"] is None

            fhir_exp = await client.get(f"/api/v1/fhir/cases/{case_id}/referral-bundle", headers=mo_hdr)
            assert fhir_exp.status_code == 403

            # Renew consent -> restores PHC_MO PII & FHIR + referral-code lookup
            renew = await client.post(f"/api/v1/consent/{consent_id}/renew", headers=aww_hdr)
            assert renew.status_code == 200
            assert renew.json()["status"] == "ACTIVE"

            by_ref = await client.get("/api/v1/cases/by-referral-code/ab12cd34", headers=mo_hdr)
            assert by_ref.status_code == 200
            assert by_ref.json()["case_id"] == case_id
            assert by_ref.json()["child_name"] == "Kiran Updated"

            fhir_ok = await client.get(f"/api/v1/fhir/cases/{case_id}/referral-bundle", headers=mo_hdr)
            assert fhir_ok.status_code == 200

            inbox = await client.get("/api/v1/phc/inbox", headers=mo_hdr)
            assert inbox.status_code == 200
            assert "shadow_mode_until" in inbox.json()
            assert "shadow_mode_active" in inbox.json()

            # 3. Durable ML toggle-mode persistence
            toggle = await client.post(
                "/api/v1/ml/toggle-mode",
                headers=dpo_hdr,
                json={"mode": "active"},
            )
            assert toggle.status_code == 200
            set_tier2_mode(None)  # clear in-memory cache
            info = await client.get("/api/v1/ml/model-info", headers=dpo_hdr)
            assert info.status_code == 200
            assert info.json()["mode"] == "active"

            # 4. DPDP erasure crypto-shreds PII vault and hides beneficiary
            erase = await client.post(
                f"/api/v1/identity/beneficiaries/{pid}/erase",
                headers=aww_hdr,
                json={"reason": "Guardian requested erasure"},
            )
            assert erase.status_code == 200
            assert erase.json()["status"] == "COMPLETED"
            assert erase.json()["anonymized_vault_rows"] >= 2

            after_erase = await client.get(f"/api/v1/identity/beneficiaries/{pid}", headers=aww_hdr)
            assert after_erase.status_code == 404
    finally:
        set_tier2_mode(prev_ml_mode)
        async with AsyncSessionLocal() as db:
            await set_system_rls_context(db)
            await db.execute(
                text("DELETE FROM clinical_core.system_runtime_config WHERE config_key = 'tier2_ml_mode'")
            )
            await db.commit()
        await _cleanup_phase1(
            user_ids=[aww_uid, mo_uid, dpo_uid],
            pseudonym_ids=pids,
            case_ids=cids,
        )
