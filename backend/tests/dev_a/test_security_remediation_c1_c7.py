from __future__ import annotations

from datetime import date, timedelta
from pathlib import Path
import re
import time
from uuid import uuid4

from cryptography.fernet import Fernet
from fastapi import HTTPException
from fastapi.middleware.cors import CORSMiddleware
from httpx import ASGITransport, AsyncClient
import pytest
from sqlalchemy import delete, select, text

from app.auth.models import AuthSession, User
from app.auth.security import hash_mpin
from app.consent.otp_store import hash_consent_otp
from app.core.config import Settings, require_demo_mode, validate_runtime_security
from app.core.rate_limit import reset_rate_limits
from app.handovers.models import HandoverEvent, QrBatch
from app.handovers.otp_store import hash_handover_otp
from app.identity.models import Beneficiary, BeneficiaryPii, ConsentGrant, GuardianContact
from app.main import app, create_app
from app.shared import clock
from app.shared.auth_stub import set_system_rls_context
from app.shared.db import AsyncSessionLocal, engine
from app.shared.enums import CareLevel, ClinicalFlag, QualityStatus, Role


def _set_valid_prod_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ENV", "production")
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


async def _seed_user(
    *,
    user_id: str,
    login: str,
    role: Role,
    mpin: str = "2468",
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
                phone_or_login=login,
                mpin_hash=mpin_hash,
                mpin_salt=mpin_salt,
                role=role.value,
                awc_id=awc_id,
                village_lgd_code=village_lgd_code,
                sector_id=sector_id,
                block_id=block_id,
                phc_id=phc_id,
                district_id=district_id,
                preferred_locale="mr",
                is_active=True,
            )
        )
        await db.commit()


async def _cleanup_users_and_data(
    *,
    user_ids: list[str] | None = None,
    pseudonym_ids: list[str] | None = None,
    batch_ids: list[str] | None = None,
) -> None:
    await reset_rate_limits()
    async with AsyncSessionLocal() as db:
        await set_system_rls_context(db)
        if pseudonym_ids:
            await db.execute(
                text(
                    "DELETE FROM clinical_core.clinical_evaluations WHERE pseudonym_id = ANY(:pids)"
                ),
                {"pids": pseudonym_ids},
            )
            await db.execute(
                text(
                    "DELETE FROM clinical_core.quality_flags qf USING clinical_core.measurements m "
                    "WHERE qf.measurement_id = m.measurement_id AND m.pseudonym_id = ANY(:pids)"
                ),
                {"pids": pseudonym_ids},
            )
            await db.execute(
                text("DELETE FROM clinical_core.measurements WHERE pseudonym_id = ANY(:pids)"),
                {"pids": pseudonym_ids},
            )
            await db.execute(
                delete(HandoverEvent).where(HandoverEvent.pseudonym_id.in_(pseudonym_ids))
            )
            await db.execute(
                delete(ConsentGrant).where(ConsentGrant.pseudonym_id.in_(pseudonym_ids))
            )
            await db.execute(
                delete(GuardianContact).where(GuardianContact.pseudonym_id.in_(pseudonym_ids))
            )
            await db.execute(
                delete(BeneficiaryPii).where(BeneficiaryPii.pseudonym_id.in_(pseudonym_ids))
            )
            await db.execute(
                delete(Beneficiary).where(Beneficiary.pseudonym_id.in_(pseudonym_ids))
            )
        if batch_ids:
            await db.execute(delete(QrBatch).where(QrBatch.batch_id.in_(batch_ids)))
        if user_ids:
            await db.execute(delete(AuthSession).where(AuthSession.user_id.in_(user_ids)))
            await db.execute(delete(User).where(User.user_id.in_(user_ids)))
        await db.commit()
    await engine.dispose()


def test_main_py_portability_no_private_fastapi_internals() -> None:
    main_path = Path(__file__).resolve().parents[2] / "app" / "main.py"
    src = main_path.read_text(encoding="utf-8")
    for private_sym in (
        "_IncludedRouter",
        "_EffectiveRouteContext",
        "_flatten_included_routers",
        "_unwrap_router_branch",
        "max_body_size",
    ):
        assert private_sym not in src

    openapi_paths = set(app.openapi()["paths"].keys())
    assert "/api/v1/auth/login" in openapi_paths
    assert "/api/v1/quality/evaluate" in openapi_paths
    assert "/api/v1/analytics/district-summary" in openapi_paths


def test_c2_c3_fail_closed_production_config_and_explicit_cors(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Unset ENV/flags must default fail-closed (env='production', auth_stub_mode=False)
    for k in (
        "ENV",
        "AUTH_STUB_MODE",
        "DEMO_TIME_WARP",
        "MOCK_SMS",
        "JWT_SECRET",
        "QR_HMAC_SECRET",
        "ABHA_HMAC_SALT",
        "OTP_HMAC_SECRET",
        "PSEUDONYM_HMAC_SECRET",
        "PII_ENCRYPTION_KEY",
        "CORS_ORIGINS",
    ):
        monkeypatch.delenv(k, raising=False)

    bare = Settings()
    assert bare.env == "production"
    assert bare.auth_stub_mode is False
    assert bare.demo_time_warp is False
    assert bare.mock_sms is False
    with pytest.raises(RuntimeError):
        validate_runtime_security(bare)

    # .env.example dev Fernet key must be rejected in production
    _set_valid_prod_env(monkeypatch)
    monkeypatch.setenv("PII_ENCRYPTION_KEY", "K2i6yRAoH60UzGgcDCOn3LHIs63jiLYuljoyaf4IijQ=")
    with pytest.raises(RuntimeError, match="PII_ENCRYPTION_KEY"):
        create_app()

    # Wildcard CORS must be rejected in production
    _set_valid_prod_env(monkeypatch)
    monkeypatch.setenv("CORS_ORIGINS", "*")
    with pytest.raises(RuntimeError, match="CORS_ORIGINS"):
        create_app()

    # AUTH_STUB_MODE=true / MOCK_SMS=true / DEMO_TIME_WARP=true rejected in staging/prod
    for flag in ("AUTH_STUB_MODE", "DEMO_TIME_WARP", "MOCK_SMS"):
        _set_valid_prod_env(monkeypatch)
        monkeypatch.setenv("ENV", "staging")
        monkeypatch.setenv(flag, "true")
        with pytest.raises(RuntimeError, match=flag):
            create_app()

    # Valid production config builds app with explicit CORS and demo guard
    _set_valid_prod_env(monkeypatch)
    prod_app = create_app()
    cors_mw = next(m for m in prod_app.user_middleware if m.cls is CORSMiddleware)
    assert cors_mw.kwargs["allow_origins"] == ["https://poshansetu.maharashtra.gov.in"]
    assert "*" not in cors_mw.kwargs["allow_origins"]
    assert "X-Dev-Role" not in cors_mw.kwargs["allow_headers"]

    with pytest.raises(HTTPException) as exc_info:
        require_demo_mode()
    assert exc_info.value.status_code == 404


@pytest.mark.asyncio
async def test_c1_dev_b_and_status_endpoints_require_jwt_and_rbac(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("AUTH_STUB_MODE", "false")
    monkeypatch.setenv("ENV", "demo")
    prefix = f"c1-{uuid4().hex[:6]}"
    aww_uid = f"{prefix}-aww"
    dpo_uid = f"{prefix}-dpo"

    try:
        await _seed_user(
            user_id=aww_uid,
            login=aww_uid,
            role=Role.AWW,
            awc_id="AWC-GDC-001",
            sector_id="GDC-SEC-01",
            block_id="GDC-BLK-01",
            district_id="GDC",
        )
        await _seed_user(
            user_id=dpo_uid,
            login=dpo_uid,
            role=Role.DPO,
            district_id="GDC",
        )

        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://testserver"
        ) as client:
            # Public root health probe remains accessible
            health = await client.get("/health")
            assert health.status_code == 200

            # Module /status probes and Dev B endpoints fail with 401 when unauthenticated
            unauth_gets = (
                "/api/v1/auth/status",
                "/api/v1/cases/status",
                "/api/v1/quality/status",
                "/api/v1/clinical/status",
                "/api/v1/ml/status",
                "/api/v1/voice/status",
                "/api/v1/webhooks/status",
                "/api/v1/analytics/status",
                "/api/v1/ingest/status",
                "/api/v1/quality/awc-scores",
                "/api/v1/quality/scale-drift-alerts",
                "/api/v1/quality/who-lms-bundle",
                "/api/v1/analytics/district-summary",
                "/api/v1/analytics/supply-forecast",
                "/api/v1/ingest/batches",
            )
            for path in unauth_gets:
                r = await client.get(path)
                assert r.status_code == 401, f"Expected 401 for unauthenticated GET {path}, got {r.status_code}"

            for path in (
                "/api/v1/quality/evaluate",
                "/api/v1/clinical/evaluate",
                "/api/v1/ml/score",
                "/api/v1/voice/triage",
                "/api/v1/webhooks/dispatch-safe",
            ):
                r = await client.post(path, json={})
                assert r.status_code == 401, f"Expected 401 for unauthenticated POST {path}, got {r.status_code}"

            aww_tok = (
                await client.post("/api/v1/auth/login", json={"phone_or_login": aww_uid, "mpin": "2468"})
            ).json()["access_token"]
            dpo_tok = (
                await client.post("/api/v1/auth/login", json={"phone_or_login": dpo_uid, "mpin": "2468"})
            ).json()["access_token"]
            aww_hdr = {"Authorization": f"Bearer {aww_tok}"}
            dpo_hdr = {"Authorization": f"Bearer {dpo_tok}"}

            # Authenticated /status probes succeed
            assert (await client.get("/api/v1/quality/status", headers=aww_hdr)).status_code == 200
            assert (await client.get("/api/v1/analytics/status", headers=dpo_hdr)).status_code == 200

            # Role-specific RBAC enforcement (403 on unauthorized roles)
            assert (await client.get("/api/v1/analytics/district-summary", headers=aww_hdr)).status_code == 403
            assert (await client.get("/api/v1/quality/scale-drift-alerts", headers=aww_hdr)).status_code == 403
            assert (await client.get("/api/v1/ml/model-info", headers=aww_hdr)).status_code == 403
            assert (await client.post("/api/v1/ml/score", headers=dpo_hdr, json={})).status_code == 403
            assert (await client.post("/api/v1/clinical/evaluate", headers=dpo_hdr, json={})).status_code == 403
            assert (await client.post("/api/v1/ingest/rch-uwin", headers=dpo_hdr, json={})).status_code == 403
    finally:
        await _cleanup_users_and_data(user_ids=[aww_uid, dpo_uid])


@pytest.mark.asyncio
async def test_c4_login_rate_limit_constant_time_and_reset(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("AUTH_STUB_MODE", "false")
    await reset_rate_limits()
    prefix = f"c4login-{uuid4().hex[:6]}"
    uid = f"{prefix}-u"

    try:
        await _seed_user(
            user_id=uid,
            login=uid,
            role=Role.AWW,
            mpin="2468",
            awc_id="AWC-GDC-001",
            block_id="GDC-BLK-01",
        )

        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://testserver"
        ) as client:
            # 5 failed logins return 401; 6th attempt returns 429 + Retry-After
            for idx in range(5):
                resp = await client.post(
                    "/api/v1/auth/login",
                    headers={"X-Forwarded-For": "10.0.0.10"},
                    json={"phone_or_login": uid, "mpin": "9999"},
                )
                assert resp.status_code == 401, f"Attempt {idx + 1} expected 401, got {resp.status_code}"

            locked = await client.post(
                "/api/v1/auth/login",
                headers={"X-Forwarded-For": "10.0.0.10"},
                json={"phone_or_login": uid, "mpin": "2468"},
            )
            assert locked.status_code == 429
            assert int(locked.headers["Retry-After"]) >= 1

            # Distinct IP still succeeds and clears rate counter for its own key
            other_ip = await client.post(
                "/api/v1/auth/login",
                headers={"X-Forwarded-For": "10.0.0.11"},
                json={"phone_or_login": uid, "mpin": "2468"},
            )
            assert other_ip.status_code == 200

            # Timing parity between missing user and existing user with wrong MPIN (both execute 100k PBKDF2)
            t0 = time.perf_counter()
            miss = await client.post(
                "/api/v1/auth/login",
                headers={"X-Forwarded-For": "10.0.0.12"},
                json={"phone_or_login": f"{prefix}-does-not-exist", "mpin": "9999"},
            )
            miss_elapsed = time.perf_counter() - t0
            t1 = time.perf_counter()
            bad_mpin = await client.post(
                "/api/v1/auth/login",
                headers={"X-Forwarded-For": "10.0.0.13"},
                json={"phone_or_login": uid, "mpin": "9999"},
            )
            bad_elapsed = time.perf_counter() - t1
            assert miss.status_code == 401 and bad_mpin.status_code == 401
            assert abs(miss_elapsed - bad_elapsed) < 0.25
    finally:
        await _cleanup_users_and_data(user_ids=[uid])


@pytest.mark.asyncio
async def test_c4_consent_and_handover_otp_lockout_salted_hmac_and_ack_rate_limit(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("AUTH_STUB_MODE", "false")
    monkeypatch.setenv("ENV", "demo")
    monkeypatch.setenv("MOCK_SMS", "true")
    await reset_rate_limits()

    # Dedicated OTP_HMAC_SECRET drives both consent and handover OTP digests
    monkeypatch.setenv("OTP_HMAC_SECRET", "otp-secret-alpha-0123456789abcdef0123")
    d1 = hash_handover_otp("HO-TEST-1", "1234")
    c1 = hash_consent_otp("PS-GDC-TEST", "123456")
    monkeypatch.setenv("OTP_HMAC_SECRET", "otp-secret-beta-0123456789abcdef01234")
    assert hash_handover_otp("HO-TEST-1", "1234") != d1
    assert hash_consent_otp("PS-GDC-TEST", "123456") != c1

    prefix = f"c4otp-{uuid4().hex[:6]}"
    aww_uid = f"{prefix}-aww"
    pids: list[str] = []
    batch_ids: list[str] = []

    try:
        await _seed_user(
            user_id=aww_uid,
            login=aww_uid,
            role=Role.AWW,
            awc_id="AWC-GDC-001",
            sector_id="GDC-SEC-01",
            block_id="GDC-BLK-01",
            district_id="GDC",
        )

        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://testserver"
        ) as client:
            tok = (
                await client.post("/api/v1/auth/login", json={"phone_or_login": aww_uid, "mpin": "2468"})
            ).json()["access_token"]
            hdr = {"Authorization": f"Bearer {tok}"}

            pid = (
                await client.post(
                    "/api/v1/identity/mint",
                    headers=hdr,
                    json={
                        "source_child_ref": f"{prefix}-C1",
                        "awc_id": "AWC-GDC-001",
                        "village_lgd_code": "538401",
                        "sector_id": "GDC-SEC-01",
                        "block_id": "GDC-BLK-01",
                        "district_id": "GDC",
                        "sex": "F",
                        "dob": "2024-06-15",
                        "child_name": "Kiran Madavi",
                        "mother_name": "Asha Madavi",
                        "guardian_phone": "+919800112299",
                    },
                )
            ).json()["pseudonym_id"]
            pids.append(pid)

            # Consent OTP: 4 bad attempts -> 400; 5th bad attempt deletes OTP and returns 429
            init_c = await client.post(
                "/api/v1/consent/initiate-otp",
                headers=hdr,
                json={"pseudonym_id": pid, "phc_referral_sharing": True},
            )
            real_c_otp = init_c.json()["debug_otp"]
            bad_c_otp = "000000" if real_c_otp != "000000" else "999999"
            for _ in range(4):
                r = await client.post(
                    "/api/v1/consent/verify",
                    headers=hdr,
                    json={"pseudonym_id": pid, "otp": bad_c_otp},
                )
                assert r.status_code == 400
            lock_c = await client.post(
                "/api/v1/consent/verify",
                headers=hdr,
                json={"pseudonym_id": pid, "otp": bad_c_otp},
            )
            assert lock_c.status_code == 429

            # Valid OTP now fails because 5th failure invalidated & deleted OTP
            after_c = await client.post(
                "/api/v1/consent/verify",
                headers=hdr,
                json={"pseudonym_id": pid, "otp": real_c_otp},
            )
            assert after_c.status_code == 400

            # Re-initiate and succeed -> ConsentGrant.otp_hash is NOT persisted in DB
            init_c2 = await client.post(
                "/api/v1/consent/initiate-otp",
                headers=hdr,
                json={"pseudonym_id": pid, "phc_referral_sharing": True},
            )
            ok_c = await client.post(
                "/api/v1/consent/verify",
                headers=hdr,
                json={"pseudonym_id": pid, "otp": init_c2.json()["debug_otp"]},
            )
            assert ok_c.status_code == 200
            async with AsyncSessionLocal() as db:
                await set_system_rls_context(db)
                grant = await db.scalar(
                    select(ConsentGrant).where(ConsentGrant.consent_id == ok_c.json()["consent_id"])
                )
                assert grant is not None
                assert grant.otp_hash is None

            # Handover OTP strict ^\d{4}$ validation & 5-failure lockout + public /ack IP cap
            child_qr = (
                await client.post(
                    "/api/v1/qr/sign-child-card", headers=hdr, json={"pseudonym_id": pid}
                )
            ).json()["qr_payload"]
            batch_id = f"BTH-{prefix.upper()}"
            batch_ids.append(batch_id)
            batch_qr = (
                await client.post(
                    "/api/v1/qr/sign-batch",
                    headers=hdr,
                    json={"batch_id": batch_id, "item_type": "THR_MIX", "exp_yymm": "2912"},
                )
            ).json()["qr_payload"]
            ho = (
                await client.post(
                    "/api/v1/handovers/initiate",
                    headers=hdr,
                    json={"child_qr": child_qr, "batch_qr": batch_qr},
                )
            ).json()

            # 6-digit or alpha handover OTP rejected by strict schema -> 422
            for bad_fmt in ("123456", "abcd"):
                r422 = await client.post(
                    f"/api/v1/handovers/{ho['handover_id']}/confirm-otp",
                    headers=hdr,
                    json={"otp": bad_fmt},
                )
                assert r422.status_code == 422

            bad_h_otp = "0000" if ho["debug_otp"] != "0000" else "9999"
            for _ in range(4):
                assert (
                    await client.post(
                        f"/api/v1/handovers/{ho['handover_id']}/confirm-otp",
                        headers=hdr,
                        json={"otp": bad_h_otp},
                    )
                ).status_code == 400
            assert (
                await client.post(
                    f"/api/v1/handovers/{ho['handover_id']}/confirm-otp",
                    headers=hdr,
                    json={"otp": bad_h_otp},
                )
            ).status_code == 429

            # Public /api/v1/ack/{token} rate-limited at 20 requests / 15m per IP
            tok = ho["debug_ack_token"]
            for _ in range(20):
                r_ok = await client.get(
                    f"/api/v1/ack/{tok}", headers={"X-Forwarded-For": "203.0.113.50"}
                )
                assert r_ok.status_code == 200
            r_429 = await client.get(
                f"/api/v1/ack/{tok}", headers={"X-Forwarded-For": "203.0.113.50"}
            )
            assert r_429.status_code == 429
            assert int(r_429.headers["Retry-After"]) >= 1
    finally:
        await _cleanup_users_and_data(user_ids=[aww_uid], pseudonym_ids=pids, batch_ids=batch_ids)


@pytest.mark.asyncio
async def test_c5_qr_batch_ownership_and_resign_conflict(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("AUTH_STUB_MODE", "false")
    prefix = f"c5-{uuid4().hex[:6]}"
    aww_uid = f"{prefix}-aww"
    sup_uid = f"{prefix}-sup"
    cdpo_uid = f"{prefix}-cdpo"
    batch_ids: list[str] = []

    try:
        await _seed_user(
            user_id=aww_uid,
            login=aww_uid,
            role=Role.AWW,
            awc_id="AWC-GDC-001",
            sector_id="GDC-SEC-01",
            block_id="GDC-BLK-01",
        )
        await _seed_user(
            user_id=sup_uid,
            login=sup_uid,
            role=Role.SUPERVISOR,
            sector_id="GDC-SEC-01",
            block_id="GDC-BLK-01",
        )
        await _seed_user(
            user_id=cdpo_uid,
            login=cdpo_uid,
            role=Role.CDPO,
            block_id="GDC-BLK-01",
        )

        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://testserver"
        ) as client:
            aww_hdr = {
                "Authorization": f"Bearer {(await client.post('/api/v1/auth/login', json={'phone_or_login': aww_uid, 'mpin': '2468'})).json()['access_token']}"
            }
            sup_hdr = {
                "Authorization": f"Bearer {(await client.post('/api/v1/auth/login', json={'phone_or_login': sup_uid, 'mpin': '2468'})).json()['access_token']}"
            }
            cdpo_hdr = {
                "Authorization": f"Bearer {(await client.post('/api/v1/auth/login', json={'phone_or_login': cdpo_uid, 'mpin': '2468'})).json()['access_token']}"
            }

            # Cross-AWC (AWW), cross-sector (Supervisor), cross-block (CDPO) denied with 403
            assert (
                await client.post(
                    "/api/v1/qr/sign-batch",
                    headers=aww_hdr,
                    json={"awc_id": "AWC-GDC-002", "item_type": "THR_MIX", "exp_yymm": "2912"},
                )
            ).status_code == 403
            assert (
                await client.post(
                    "/api/v1/qr/sign-batch",
                    headers=sup_hdr,
                    json={"awc_id": "AWC-GDC-008", "item_type": "THR_MIX", "exp_yymm": "2912"},
                )
            ).status_code == 403
            assert (
                await client.post(
                    "/api/v1/qr/sign-batch",
                    headers=cdpo_hdr,
                    json={"awc_id": "AWC-GDC-014", "item_type": "THR_MIX", "exp_yymm": "2912"},
                )
            ).status_code == 403

            # Unknown AWC rejected with 400
            assert (
                await client.post(
                    "/api/v1/qr/sign-batch",
                    headers=cdpo_hdr,
                    json={"awc_id": "AWC-FAKE-999", "item_type": "THR_MIX", "exp_yymm": "2912"},
                )
            ).status_code == 400

            # In-scope batch succeeds; re-signing same batch_id returns 409 Conflict
            bid = f"BTH-{prefix.upper()}"
            batch_ids.append(bid)
            ok = await client.post(
                "/api/v1/qr/sign-batch",
                headers=sup_hdr,
                json={"batch_id": bid, "awc_id": "AWC-GDC-002", "item_type": "THR_MIX", "exp_yymm": "2912"},
            )
            assert ok.status_code == 200
            conflict = await client.post(
                "/api/v1/qr/sign-batch",
                headers=cdpo_hdr,
                json={"batch_id": bid, "awc_id": "AWC-GDC-001", "item_type": "THR_MIX", "exp_yymm": "2912"},
            )
            assert conflict.status_code == 409
    finally:
        await _cleanup_users_and_data(
            user_ids=[aww_uid, sup_uid, cdpo_uid],
            batch_ids=batch_ids,
        )


@pytest.mark.asyncio
async def test_c7_lgd_hierarchy_validation_and_12char_keyed_pseudonyms(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("AUTH_STUB_MODE", "false")
    prefix = f"c7-{uuid4().hex[:6]}"
    aww_uid = f"{prefix}-aww"
    pids: list[str] = []

    try:
        await _seed_user(
            user_id=aww_uid,
            login=aww_uid,
            role=Role.AWW,
            awc_id="AWC-GDC-001",
            sector_id="GDC-SEC-01",
            block_id="GDC-BLK-01",
            district_id="GDC",
        )
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://testserver"
        ) as client:
            tok = (
                await client.post("/api/v1/auth/login", json={"phone_or_login": aww_uid, "mpin": "2468"})
            ).json()["access_token"]
            hdr = {"Authorization": f"Bearer {tok}"}

            # Mismatched LGD block/sector/village rejected -> 400
            bad_lgd = await client.post(
                "/api/v1/identity/mint",
                headers=hdr,
                json={
                    "source_child_ref": f"{prefix}-BAD1",
                    "awc_id": "AWC-GDC-001",
                    "village_lgd_code": "538402",  # Wrong village for AWC-GDC-001
                    "sector_id": "GDC-SEC-01",
                    "block_id": "GDC-BLK-01",
                    "district_id": "GDC",
                    "sex": "F",
                    "dob": "2025-01-01",
                    "child_name": "Bad Lgd",
                    "mother_name": "Mother Lgd",
                },
            )
            assert bad_lgd.status_code == 400

            bad_awc = await client.post(
                "/api/v1/identity/mint",
                headers=hdr,
                json={
                    "source_child_ref": f"{prefix}-BAD2",
                    "awc_id": "AWC-UNKNOWN-999",
                    "village_lgd_code": "538401",
                    "sector_id": "GDC-SEC-01",
                    "block_id": "GDC-BLK-01",
                    "district_id": "GDC",
                    "sex": "F",
                    "dob": "2025-01-01",
                    "child_name": "Unknown Awc",
                    "mother_name": "Mother Awc",
                },
            )
            assert bad_awc.status_code == 400

            # Valid LGD yields PS-GDC- + 12 uppercase hex chars and depends on PSEUDONYM_HMAC_SECRET
            monkeypatch.setenv("PSEUDONYM_HMAC_SECRET", "keyed-pseudo-secret-111111111111111111")
            ok1 = await client.post(
                "/api/v1/identity/mint",
                headers=hdr,
                json={
                    "source_child_ref": f"{prefix}-OK1",
                    "awc_id": "AWC-GDC-001",
                    "village_lgd_code": "538401",
                    "sector_id": "GDC-SEC-01",
                    "block_id": "GDC-BLK-01",
                    "district_id": "GDC",
                    "sex": "F",
                    "dob": "2025-01-01",
                    "child_name": "Sana Atram",
                    "mother_name": "Mina Atram",
                },
            )
            assert ok1.status_code == 200
            pid1 = ok1.json()["pseudonym_id"]
            pids.append(pid1)
            assert re.fullmatch(r"PS-GDC-[0-9A-F]{12}", pid1)

            monkeypatch.setenv("PSEUDONYM_HMAC_SECRET", "keyed-pseudo-secret-222222222222222222")
            monkeypatch.setenv("PSEUDONYM_PREFIX", "PS-TST-")
            ok2 = await client.post(
                "/api/v1/identity/mint",
                headers=hdr,
                json={
                    "source_child_ref": f"{prefix}-OK2",
                    "awc_id": "AWC-GDC-001",
                    "village_lgd_code": "538401",
                    "sector_id": "GDC-SEC-01",
                    "block_id": "GDC-BLK-01",
                    "district_id": "GDC",
                    "sex": "M",
                    "dob": "2025-02-01",
                    "child_name": "Raju Atram",
                    "mother_name": "Mina Atram",
                },
            )
            assert ok2.status_code == 200
            pid2 = ok2.json()["pseudonym_id"]
            pids.append(pid2)
            assert re.fullmatch(r"PS-TST-[0-9A-F]{12}", pid2)
    finally:
        await _cleanup_users_and_data(user_ids=[aww_uid], pseudonym_ids=pids)


@pytest.mark.asyncio
async def test_c6_live_analytics_and_quality_rls_and_zero_pii_vault(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("AUTH_STUB_MODE", "false")
    monkeypatch.setenv("ENV", "demo")

    # Verify 0 occurrences of 'pii_vault' across all Dev B modules
    app_dir = Path(__file__).resolve().parents[2] / "app"
    for mod in (
        "ingestion",
        "quality",
        "clinical",
        "ml_ranker",
        "voice",
        "notifications",
        "analytics",
    ):
        for py_file in (app_dir / mod).glob("*.py"):
            assert "pii_vault" not in py_file.read_text(encoding="utf-8").lower()

    prefix = f"c6-{uuid4().hex[:6]}"
    cdpo1_uid = f"{prefix}-cdpo1"
    cdpo2_uid = f"{prefix}-cdpo2"
    dpo_uid = f"{prefix}-dpo"
    pids: list[str] = []

    try:
        await _seed_user(
            user_id=cdpo1_uid,
            login=cdpo1_uid,
            role=Role.CDPO,
            block_id="GDC-BLK-01",
            district_id="GDC",
        )
        await _seed_user(
            user_id=cdpo2_uid,
            login=cdpo2_uid,
            role=Role.CDPO,
            block_id="GDC-BLK-02",
            district_id="GDC",
        )
        await _seed_user(
            user_id=dpo_uid,
            login=dpo_uid,
            role=Role.DPO,
            district_id="GDC",
        )

        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://testserver"
        ) as client:
            cdpo1_hdr = {
                "Authorization": f"Bearer {(await client.post('/api/v1/auth/login', json={'phone_or_login': cdpo1_uid, 'mpin': '2468'})).json()['access_token']}"
            }
            cdpo2_hdr = {
                "Authorization": f"Bearer {(await client.post('/api/v1/auth/login', json={'phone_or_login': cdpo2_uid, 'mpin': '2468'})).json()['access_token']}"
            }
            dpo_hdr = {
                "Authorization": f"Bearer {(await client.post('/api/v1/auth/login', json={'phone_or_login': dpo_uid, 'mpin': '2468'})).json()['access_token']}"
            }

            base_b1 = (await client.get("/api/v1/analytics/district-summary", headers=cdpo1_hdr)).json()
            base_b2 = (await client.get("/api/v1/analytics/district-summary", headers=cdpo2_hdr)).json()
            base_dpo = (await client.get("/api/v1/analytics/district-summary", headers=dpo_hdr)).json()

            # Insert real DB rows into AWC-GDC-001 (GDC-BLK-01) and AWC-GDC-014 (GDC-BLK-02)
            pid_b1 = f"PS-GDC-{uuid4().hex[:12].upper()}"
            pid_b2 = f"PS-GDC-{uuid4().hex[:12].upper()}"
            pids.extend([pid_b1, pid_b2])
            today = date.today()
            now_utc = clock.get_now()

            async with AsyncSessionLocal() as db:
                await set_system_rls_context(db)
                db.add_all(
                    [
                        Beneficiary(
                            pseudonym_id=pid_b1,
                            source_child_ref=f"{prefix}-B1",
                            awc_id="AWC-GDC-001",
                            village_lgd_code="538401",
                            sector_id="GDC-SEC-01",
                            block_id="GDC-BLK-01",
                            district_id="GDC",
                            sex="F",
                            dob=today - timedelta(days=365),
                        ),
                        Beneficiary(
                            pseudonym_id=pid_b2,
                            source_child_ref=f"{prefix}-B2",
                            awc_id="AWC-GDC-014",
                            village_lgd_code="538501",
                            sector_id="GDC-SEC-03",
                            block_id="GDC-BLK-02",
                            district_id="GDC",
                            sex="M",
                            dob=today - timedelta(days=365),
                        ),
                    ]
                )
                await db.flush()
                for mid, pid, awc in (
                    (f"M-{prefix}-1", pid_b1, "AWC-GDC-001"),
                    (f"M-{prefix}-2", pid_b2, "AWC-GDC-014"),
                ):
                    await db.execute(
                        text(
                            """
                            INSERT INTO clinical_core.measurements (
                                measurement_id, pseudonym_id, awc_id, measurement_date,
                                ingested_at, weight_kg, height_cm, posture,
                                quality_status, whz, source
                            ) VALUES (
                                :mid, :pid, :awc, :dt, :ts, 6.2, 74.0, 'RECUMBENT',
                                'VALID', -3.2, 'POSHAN_EXPORT'
                            )
                            """
                        ),
                        {"mid": mid, "pid": pid, "awc": awc, "dt": today, "ts": now_utc},
                    )
                    await db.execute(
                        text(
                            """
                            INSERT INTO clinical_core.clinical_evaluations (
                                eval_id, measurement_id, pseudonym_id, tier1_flags_json,
                                care_level, danger_signs_json, requires_express_lane, evaluated_at
                            ) VALUES (
                                :eid, :mid, :pid, '["SAM_COMPLICATED"]'::jsonb,
                                'EXPRESS_LANE_NRC', '[]'::jsonb, true, :ts
                            )
                            """
                        ),
                        {"eid": f"EV-{mid}", "mid": mid, "pid": pid, "ts": now_utc},
                    )
                await db.commit()

            after_b1 = (await client.get("/api/v1/analytics/district-summary", headers=cdpo1_hdr)).json()
            after_b2 = (await client.get("/api/v1/analytics/district-summary", headers=cdpo2_hdr)).json()
            after_dpo = (await client.get("/api/v1/analytics/district-summary", headers=dpo_hdr)).json()

            assert after_b1["total_children"] == base_b1["total_children"] + 1
            assert after_b2["total_children"] == base_b2["total_children"] + 1
            assert after_dpo["total_children"] == base_dpo["total_children"] + 2

            scores_b1 = (await client.get("/api/v1/quality/awc-scores", headers=cdpo1_hdr)).json()
            assert "AWC-GDC-001" in {s["awc_id"] for s in scores_b1}
            assert "AWC-GDC-014" not in {s["awc_id"] for s in scores_b1}
    finally:
        await _cleanup_users_and_data(user_ids=[cdpo1_uid, cdpo2_uid, dpo_uid], pseudonym_ids=pids)
