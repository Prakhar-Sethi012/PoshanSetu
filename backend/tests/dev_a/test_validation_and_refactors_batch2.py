from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from pathlib import Path
import inspect
import re
import shutil
from uuid import uuid4

from cryptography.fernet import Fernet
from httpx import ASGITransport, AsyncClient
import pytest
from sqlalchemy import delete, text

from app.analytics import router as analytics_router
from app.auth.models import AuthSession, User
from app.auth.security import hash_mpin
from app.cases.discharge import CaseDischargeService, spawn_post_discharge_tasks_for_case
from app.cases.queries import CaseQueryService
from app.cases.service import CaseService
from app.cases.transitions import CaseTransitionService
from app.core.rate_limit import reset_rate_limits
from app.handovers.ack_service import HandoverAckService
from app.handovers.ledger import HandoverLedgerService
from app.handovers.qr_service import QrService
from app.handovers.service import HandoverService
from app.ingestion import router as ingestion_router
from app.main import app, create_app
from app.ml_ranker.trainer import MODEL_ARTIFACT_PATH, load_or_train_tier2_bundle
from app.notifications import router as notifications_router
from app.quality import router as quality_router
from app.shared.auth_stub import ROUTE_ROLE_POLICY, set_system_rls_context
from app.shared.db import AsyncSessionLocal
from app.shared.enums import Role

_BACKEND_ROOT = Path(__file__).resolve().parents[2]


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


async def _cleanup(
    *,
    user_ids: list[str] | None = None,
    pseudonym_ids: list[str] | None = None,
    batch_ids: list[str] | None = None,
) -> None:
    await reset_rate_limits()
    async with AsyncSessionLocal() as db:
        await set_system_rls_context(db)
        if pseudonym_ids:
            for tbl in (
                "clinical_core.clinical_evaluations",
                "clinical_core.ml_risk_scores",
                "clinical_core.post_discharge_tasks",
                "clinical_core.notification_logs",
            ):
                col = "beneficiary_pseudonym_id" if "notification_logs" in tbl else "pseudonym_id"
                await db.execute(
                    text(f"DELETE FROM {tbl} WHERE {col} = ANY(:pids)"),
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
                text(
                    "DELETE FROM clinical_core.case_events WHERE case_id IN "
                    "(SELECT case_id FROM clinical_core.cases WHERE pseudonym_id = ANY(:pids))"
                ),
                {"pids": pseudonym_ids},
            )
            await db.execute(
                text("DELETE FROM clinical_core.cases WHERE pseudonym_id = ANY(:pids)"),
                {"pids": pseudonym_ids},
            )
            await db.execute(
                text("DELETE FROM clinical_core.measurements WHERE pseudonym_id = ANY(:pids)"),
                {"pids": pseudonym_ids},
            )
            for tbl in (
                "pii_vault.consent_grants",
                "pii_vault.abha_tokens",
                "pii_vault.guardian_contacts",
                "pii_vault.beneficiary_pii",
                "clinical_core.beneficiaries",
            ):
                await db.execute(
                    text(f"DELETE FROM {tbl} WHERE pseudonym_id = ANY(:pids)"),
                    {"pids": pseudonym_ids},
                )
        if batch_ids:
            await db.execute(
                text(
                    "DELETE FROM clinical_core.ingestion_fingerprints WHERE batch_id = ANY(:bids)"
                ),
                {"bids": batch_ids},
            )
            await db.execute(
                text("DELETE FROM clinical_core.ingestion_batches WHERE batch_id = ANY(:bids)"),
                {"bids": batch_ids},
            )
        if user_ids:
            await db.execute(delete(AuthSession).where(AuthSession.user_id.in_(user_ids)))
            await db.execute(delete(User).where(User.user_id.in_(user_ids)))
        await db.commit()


@pytest.mark.asyncio
async def test_section4_former_500_paths_and_input_validation_bounds(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("AUTH_STUB_MODE", "true")
    monkeypatch.setenv("ENV", "demo")
    monkeypatch.setenv("DEMO_TIME_WARP", "true")

    aww_hdr = {"X-Dev-Role": "AWW", "X-Dev-Scope-Id": "AWC-GDC-001"}
    sup_hdr = {"X-Dev-Role": "SUPERVISOR", "X-Dev-Scope-Id": "GDC-SEC-01"}
    today = date.today()

    async with AsyncClient(
        transport=ASGITransport(app=app, raise_app_exceptions=False),
        base_url="http://testserver",
    ) as client:
        # 1. Former 500 path #1: /register-bulk missing "rows", empty, or invalid client_event_id -> 422
        assert (
            await client.post("/api/v1/ingest/register-bulk", headers=aww_hdr, json={"bad": []})
        ).status_code == 422
        assert (
            await client.post("/api/v1/ingest/register-bulk", headers=aww_hdr, json={"rows": []})
        ).status_code == 422
        assert (
            await client.post(
                "/api/v1/ingest/register-bulk",
                headers=aww_hdr,
                json={"rows": [{"client_event_id": "not-a-uuid"}]},
            )
        ).status_code == 422

        # 2. Former 500 path #2: /poshan-csv malformed binary, corrupt xlsx, non-utf8, empty, oversized -> 400 / 413
        r_bin = await client.post(
            "/api/v1/ingest/poshan-csv",
            headers=aww_hdr,
            files={"file": ("bad.bin", b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR", "application/octet-stream")},
        )
        assert r_bin.status_code == 400

        r_fake_xlsx = await client.post(
            "/api/v1/ingest/poshan-csv",
            headers=aww_hdr,
            files={"file": ("fake.xlsx", b"not-a-zip-file,1,2", "application/octet-stream")},
        )
        assert r_fake_xlsx.status_code == 400

        r_corrupt_zip = await client.post(
            "/api/v1/ingest/poshan-csv",
            headers=aww_hdr,
            files={"file": ("broken.xlsx", b"PK\x03\x04corrupt-zip-body", "application/octet-stream")},
        )
        assert r_corrupt_zip.status_code == 400

        r_non_utf8 = await client.post(
            "/api/v1/ingest/poshan-csv",
            headers=aww_hdr,
            files={"file": ("bad.csv", b"awc_id,child_name\nAWC-GDC-001,\xff\xfe\n", "text/csv")},
        )
        assert r_non_utf8.status_code == 400

        r_empty = await client.post(
            "/api/v1/ingest/poshan-csv",
            headers=aww_hdr,
            files={"file": ("empty.csv", b"", "text/csv")},
        )
        assert r_empty.status_code == 400

        oversized = b"a" * (10 * 1024 * 1024 + 64)
        r_big = await client.post(
            "/api/v1/ingest/poshan-csv",
            headers=aww_hdr,
            files={"file": ("big.csv", oversized, "text/csv")},
        )
        assert r_big.status_code == 413

        too_many_rows_csv = ("col\n" + ("val\n" * 5001)).encode("utf-8")
        r_many = await client.post(
            "/api/v1/ingest/poshan-csv",
            headers=aww_hdr,
            files={"file": ("many.csv", too_many_rows_csv, "text/csv")},
        )
        assert r_many.status_code == 400

        # 3. Former 500 path #3: /rch-uwin non-Bundle JSON -> 400
        r_non_bundle = await client.post(
            "/api/v1/ingest/rch-uwin",
            headers=aww_hdr,
            json={"resourceType": "Patient", "id": "p1"},
        )
        assert r_non_bundle.status_code == 400

        # 4. Former 500 path #4: /quality/evaluate malformed prior -> 422, dirty unit-trap weight -> 200 FLAGGED_STRUCTURAL
        r_q_bad_prior = await client.post(
            "/api/v1/quality/evaluate",
            headers=aww_hdr,
            json={
                "sex": "F",
                "dob": (today - timedelta(days=365)).isoformat(),
                "measurement_date": today.isoformat(),
                "weight_kg": 8.5,
                "height_cm": 73.0,
                "prior_valid_measurements": [{"measurement_date": today.isoformat(), "weight_kg": -3.0}],
            },
        )
        assert r_q_bad_prior.status_code == 422

        r_q_dirty = await client.post(
            "/api/v1/quality/evaluate",
            headers=aww_hdr,
            json={
                "sex": "F",
                "dob": (today - timedelta(days=365)).isoformat(),
                "measurement_date": today.isoformat(),
                "weight_kg": 7800.0,
                "height_cm": 73.0,
            },
        )
        assert r_q_dirty.status_code == 200
        assert r_q_dirty.json()["quality_status"] == "FLAGGED_STRUCTURAL"

        # 5. Clinical evaluation bounds -> 422
        assert (
            await client.post(
                "/api/v1/clinical/evaluate",
                headers=aww_hdr,
                json={
                    "pseudonym_id": "PS-GDC-TEST1",
                    "awc_id": "AWC-GDC-001",
                    "village_lgd_code": "538401",
                    "sex": "X",
                    "age_months": 12.0,
                    "measurement_date": today.isoformat(),
                    "weight_kg": -1.0,
                },
            )
        ).status_code == 422
        assert (
            await client.post(
                "/api/v1/clinical/evaluate-maternal",
                headers=aww_hdr,
                json={
                    "mother_pseudonym_id": "PS-M-1",
                    "awc_id": "AWC-GDC-001",
                    "village_lgd_code": "538401",
                    "anc_visit_date": today.isoformat(),
                    "gestational_week": 60,
                    "hb_g_dl": 35.0,
                },
            )
        ).status_code == 422
        assert (
            await client.post(
                "/api/v1/clinical/evaluate-birth",
                headers=aww_hdr,
                json={
                    "child_pseudonym_id": "PS-C-1",
                    "awc_id": "AWC-GDC-001",
                    "village_lgd_code": "538401",
                    "delivery_date": today.isoformat(),
                    "birth_weight_kg": 12.0,
                    "gestational_age_weeks": 10,
                },
            )
        ).status_code == 422
        assert (
            await client.post(
                "/api/v1/clinical/appetite-test",
                headers=aww_hdr,
                json={"weight_kg": -1.0, "age_months": 12.0, "consumed_g": 20.0},
            )
        ).status_code == 422

        # 6. ML validation -> 422
        assert (
            await client.post(
                "/api/v1/ml/score",
                headers=aww_hdr,
                json={
                    "pseudonym_id": "bad id!",
                    "whz": 25.0,
                    "waz": 0.0,
                    "haz": 0.0,
                    "age_months": 12.0,
                    "sex_binary": 7,
                    "whz_velocity_30d": 0.0,
                    "weight_velocity_30d": 0.0,
                    "consecutive_faltering_months": 0,
                    "prior_missed_followups": 0,
                    "prior_nrc_discharge_flag": 0,
                    "birth_lbw_flag": 0,
                    "maternal_anaemia_flag": 0,
                    "is_migrant_flag": 0,
                    "awc_quality_score": 80.0,
                    "distance_to_phc_km": 5.0,
                    "monsoon_season_flag": 0,
                },
            )
        ).status_code == 422
        assert (
            await client.post("/api/v1/ml/batch-score", headers=aww_hdr, json=[])
        ).status_code == 422

        # 7. Voice validation -> 422
        assert (
            await client.post(
                "/api/v1/voice/triage",
                headers=aww_hdr,
                json={"pseudonym_id": "PS-GDC-1", "language": "mr", "transcript_text": "   "},
            )
        ).status_code == 422
        assert (
            await client.post(
                "/api/v1/voice/triage",
                headers=aww_hdr,
                json={
                    "pseudonym_id": "PS-GDC-1",
                    "language": "mr",
                    "transcript_text": "x" * 4001,
                },
            )
        ).status_code == 422

        # 8. Identity mint validation -> 422
        assert (
            await client.post(
                "/api/v1/identity/mint",
                headers=aww_hdr,
                json={
                    "source_child_ref": "REF-1",
                    "awc_id": "AWC-GDC-001",
                    "village_lgd_code": "538401",
                    "sector_id": "GDC-SEC-01",
                    "block_id": "GDC-BLK-01",
                    "district_id": "GDC",
                    "sex": "M",
                    "dob": (today + timedelta(days=5)).isoformat(),
                    "child_name": "Child",
                    "mother_name": "Mother",
                    "guardian_phone": "not-a-phone",
                    "abha_raw": "abc",
                },
            )
        ).status_code == 422
        assert (
            await client.post(
                "/api/v1/identity/mint",
                headers=aww_hdr,
                json={
                    "source_child_ref": "REF-2",
                    "awc_id": "AWC-GDC-001",
                    "village_lgd_code": "538401",
                    "sector_id": "GDC-SEC-01",
                    "block_id": "GDC-BLK-01",
                    "district_id": "GDC",
                    "sex": "M",
                    "dob": (today - timedelta(days=3000)).isoformat(),
                    "child_name": "Too Old",
                    "mother_name": "Mother",
                },
            )
        ).status_code == 422

        # 9. Consent future device timestamp -> 422
        future_ts = (datetime.now(timezone.utc) + timedelta(hours=2)).isoformat()
        assert (
            await client.post(
                "/api/v1/consent/offline-witness",
                headers=aww_hdr,
                json={
                    "pseudonym_id": "PS-GDC-TEST01",
                    "purposes": ["phc_referral_sharing"],
                    "witness_name": "ASHA Didi",
                    "witness_role": "ASHA",
                    "captured_at_device_utc": future_ts,
                },
            )
        ).status_code == 422

        # 10. Cases discharge / followup bounds -> 422
        assert (
            await client.post(
                "/api/v1/cases/CASE-DOESNOTMATTER/discharge",
                headers=sup_hdr,
                json={
                    "admission_weight_kg": 8.0,
                    "discharge_weight_kg": 7.0,
                },
            )
        ).status_code == 422
        assert (
            await client.post(
                "/api/v1/cases/CASE-DOESNOTMATTER/post-discharge-followup",
                headers=aww_hdr,
                json={
                    "day_offset": 15,
                    "weight_kg": 90.0,
                    "oedema_grade": "banana",
                },
            )
        ).status_code == 422

        # 11. Demo time warp, sync outbox, auth login bounds -> 422
        assert (
            await client.post("/api/v1/demo/time-warp", json={"delta_hours": 9999})
        ).status_code == 422
        assert (
            await client.post("/api/v1/sync/outbox", headers=aww_hdr, json={"events": []})
        ).status_code == 422
        assert (
            await client.post("/api/v1/auth/login", json={"phone_or_login": "", "mpin": "2468"})
        ).status_code == 422

        # 12. FHIR parse: malformed -> 400, unexpected RuntimeError -> 500 JSON (not masked as 400)
        assert (
            await client.post(
                "/api/v1/fhir/parse-rch-bundle",
                headers=aww_hdr,
                json={"resourceType": "Patient"},
            )
        ).status_code == 400

        def _boom(_bundle):
            raise RuntimeError("Unexpected parser failure")

        monkeypatch.setattr("app.fhir.router._rch_parser.parse_rch_bundle", _boom)
        r_500 = await client.post(
            "/api/v1/fhir/parse-rch-bundle",
            headers=aww_hdr,
            json={"resourceType": "Bundle"},
        )
        assert r_500.status_code == 500
        body_500 = r_500.json()
        assert body_500["code"] == "INTERNAL_SERVER_ERROR"
        assert "detail" in body_500
        assert body_500["request_id"] == r_500.headers["X-Request-ID"]


@pytest.mark.asyncio
async def test_section5_observability_health_ml_and_production_mode(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setenv("AUTH_STUB_MODE", "true")
    monkeypatch.setenv("ENV", "demo")

    aww_hdr = {"X-Dev-Role": "AWW", "X-Dev-Scope-Id": "AWC-GDC-001"}
    cdpo_hdr = {"X-Dev-Role": "CDPO", "X-Dev-Scope-Id": "GDC-BLK-01"}

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://testserver"
    ) as client:
        # 1. X-Request-ID propagation + structured error JSON preserving detail
        custom_rid = f"req-{uuid4().hex[:10]}"
        h_resp = await client.get("/health", headers={"X-Request-ID": custom_rid})
        assert h_resp.status_code == 200
        assert h_resp.headers["X-Request-ID"] == custom_rid
        h_json = h_resp.json()
        assert h_json["db"] == "ok"
        assert h_json["redis"] in {"ok", "degraded"}
        assert h_json["status"] == "ok"

        err_resp = await client.get("/api/v1/cases/CASE-NONEXISTENT-999", headers=aww_hdr)
        assert err_resp.status_code == 404
        err_json = err_resp.json()
        assert err_json["code"] == "NOT_FOUND"
        assert err_json["detail"] == "Case not found"
        assert err_json["request_id"] == err_resp.headers["X-Request-ID"]

        # 2. All 22 standardized /status probes return {"status": "ok", "module": ...}
        expected_status_paths = [
            "/api/v1/auth/status",
            "/api/v1/sync/status",
            "/api/v1/identity/status",
            "/api/v1/splink/status",
            "/api/v1/consent/status",
            "/api/v1/fhir/status",
            "/api/v1/cases/status",
            "/api/v1/handovers/status",
            "/api/v1/ack/status",
            "/api/v1/qr/status",
            "/api/v1/phc/status",
            "/api/v1/cdpo/status",
            "/api/v1/audit/status",
            "/api/v1/demo/status",
            "/api/v1/ingest/status",
            "/api/v1/measurements/status",
            "/api/v1/quality/status",
            "/api/v1/clinical/status",
            "/api/v1/ml/status",
            "/api/v1/voice/status",
            "/api/v1/webhooks/status",
            "/api/v1/analytics/status",
        ]
        for path in expected_status_paths:
            resp = await client.get(path, headers=aww_hdr)
            assert resp.status_code == 200, f"{path} failed with {resp.status_code}"
            data = resp.json()
            assert set(data.keys()) == {"status", "module"}, f"Non-standard status keys on {path}: {data}"
            assert data["status"] == "ok"

        # 3. ML model-info must NOT leak artifact_path
        info_resp = await client.get("/api/v1/ml/model-info", headers=cdpo_hdr)
        assert info_resp.status_code == 200
        assert "artifact_path" not in info_resp.json()

    # 4. ML .sha256 sidecar verification catches tampering
    load_or_train_tier2_bundle()
    tmp_model = tmp_path / "tier2_lgbm_v1.joblib"
    tmp_sha = tmp_path / "tier2_lgbm_v1.joblib.sha256"
    shutil.copy2(MODEL_ARTIFACT_PATH, tmp_model)
    shutil.copy2(MODEL_ARTIFACT_PATH.with_name(f"{MODEL_ARTIFACT_PATH.name}.sha256"), tmp_sha)
    load_or_train_tier2_bundle.cache_clear()
    loaded = load_or_train_tier2_bundle(artifact_path=tmp_model)
    assert loaded["model_version"] == "lgbm-gadchiroli-v1"
    # Tamper sidecar / artifact
    raw = bytearray(tmp_model.read_bytes())
    raw[-1] ^= 0xFF
    tmp_model.write_bytes(bytes(raw))
    load_or_train_tier2_bundle.cache_clear()
    with pytest.raises(RuntimeError, match="SHA-256 mismatch"):
        load_or_train_tier2_bundle(artifact_path=tmp_model)
    load_or_train_tier2_bundle.cache_clear()
    load_or_train_tier2_bundle()

    # 5. ENV=production disables /docs, /redoc, /openapi.json and fails closed (503) on unreachable Redis
    monkeypatch.setenv("ENV", "production")
    monkeypatch.setenv("AUTH_STUB_MODE", "false")
    monkeypatch.setenv("DEMO_TIME_WARP", "false")
    monkeypatch.setenv("MOCK_SMS", "false")
    monkeypatch.setenv("REDIS_URL", "redis://127.0.0.1:1/0")
    monkeypatch.setenv("JWT_SECRET", "prod-jwt-secret-key-at-least-32-bytes-long-001")
    monkeypatch.setenv("QR_HMAC_SECRET", "prod-qr-hmac-secret-at-least-32-bytes-long-002")
    monkeypatch.setenv("ABHA_HMAC_SALT", "prod-abha-hmac-salt-at-least-32-bytes-long-003")
    monkeypatch.setenv("OTP_HMAC_SECRET", "prod-otp-hmac-secret-at-least-32-bytes-long-004")
    monkeypatch.setenv("PSEUDONYM_HMAC_SECRET", "prod-pseudonym-hmac-secret-at-least-32-bytes-005")
    monkeypatch.setenv("PII_ENCRYPTION_KEY", Fernet.generate_key().decode("utf-8"))
    monkeypatch.setenv("CORS_ORIGINS", "https://poshansetu.maharashtra.gov.in")

    prod_app = create_app()
    async with AsyncClient(
        transport=ASGITransport(app=prod_app), base_url="http://testserver"
    ) as prod_client:
        assert (await prod_client.get("/docs")).status_code == 404
        assert (await prod_client.get("/redoc")).status_code == 404
        assert (await prod_client.get("/openapi.json")).status_code == 404
        # Auth login rate limit fails closed with 503 when Redis is unreachable in production
        login_resp = await prod_client.post(
            "/api/v1/auth/login",
            json={"phone_or_login": "nonexistent", "mpin": "2468"},
        )
        assert login_resp.status_code == 503
        assert login_resp.json()["code"] == "SERVICE_UNAVAILABLE"


@pytest.mark.asyncio
async def test_section5_cursor_pagination_role_views_splits_and_pinned_deps(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("AUTH_STUB_MODE", "false")
    monkeypatch.setenv("ENV", "demo")

    prefix = f"b2p-{uuid4().hex[:6]}"
    aww_uid = f"{prefix}-aww"
    cdpo_uid = f"{prefix}-cdpo"
    phc_uid = f"{prefix}-phc"
    pids: list[str] = []
    batch_ids: list[str] = []

    try:
        await _seed_user(
            user_id=aww_uid,
            login=aww_uid,
            role=Role.AWW,
            awc_id="AWC-GDC-001",
            village_lgd_code="538401",
            sector_id="GDC-SEC-01",
            block_id="GDC-BLK-01",
            district_id="GDC",
        )
        await _seed_user(
            user_id=cdpo_uid,
            login=cdpo_uid,
            role=Role.CDPO,
            block_id="GDC-BLK-01",
            district_id="GDC",
        )
        await _seed_user(
            user_id=phc_uid,
            login=phc_uid,
            role=Role.PHC_MO,
            phc_id="PHC-GDC-01",
            block_id="GDC-BLK-01",
            district_id="GDC",
        )

        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://testserver"
        ) as client:
            aww_tok = (
                await client.post("/api/v1/auth/login", json={"phone_or_login": aww_uid, "mpin": "2468"})
            ).json()["access_token"]
            cdpo_tok = (
                await client.post("/api/v1/auth/login", json={"phone_or_login": cdpo_uid, "mpin": "2468"})
            ).json()["access_token"]
            phc_tok = (
                await client.post("/api/v1/auth/login", json={"phone_or_login": phc_uid, "mpin": "2468"})
            ).json()["access_token"]

            aww_hdr = {"Authorization": f"Bearer {aww_tok}"}
            cdpo_hdr = {"Authorization": f"Bearer {cdpo_tok}"}
            phc_hdr = {"Authorization": f"Bearer {phc_tok}"}

            # Ingest 3 SAM children via register-bulk so we have 3 distinct measurements & cases
            today = date.today()
            dob_18m = (today - timedelta(days=545)).isoformat()
            rows = [
                {
                    "awc_id": "AWC-GDC-001",
                    "source_child_ref": f"{prefix}-C{idx}",
                    "child_name": f"Sam Child {idx}",
                    "mother_name": f"Mother {idx}",
                    "sex": "F",
                    "dob": dob_18m,
                    "measurement_date": (today - timedelta(days=idx)).isoformat(),
                    "weight_kg": 7.1,
                    "height_cm": 78.0,
                    "posture": "RECUMBENT",
                    "muac_cm": 11.1,
                    "oedema_grade": "NONE",
                    "client_event_id": str(uuid4()),
                }
                for idx in range(3)
            ]
            ing = await client.post(
                "/api/v1/ingest/register-bulk",
                headers=aww_hdr,
                json={"rows": rows},
            )
            assert ing.status_code == 200
            ing_json = ing.json()
            batch_ids.append(ing_json["batch_id"])
            for ev in ing_json["evaluations"]:
                pids.append(ev["pseudonym_id"])

            # Cursor pagination on /measurements (limit=2 -> page 1 + page 2 disjoint)
            m1 = (
                await client.get(
                    "/api/v1/measurements",
                    headers=aww_hdr,
                    params={"awc_id": "AWC-GDC-001", "limit": 2},
                )
            ).json()
            assert len(m1["items"]) == 2
            assert m1["next_cursor"]
            m2 = (
                await client.get(
                    "/api/v1/measurements",
                    headers=aww_hdr,
                    params={"awc_id": "AWC-GDC-001", "limit": 2, "cursor": m1["next_cursor"]},
                )
            ).json()
            assert m2["offset"] == 0
            ids1 = {x["measurement_id"] for x in m1["items"]}
            ids2 = {x["measurement_id"] for x in m2["items"]}
            assert ids1 and ids2 and ids1.isdisjoint(ids2)

            # Cursor pagination on /cases
            c1 = (
                await client.get(
                    "/api/v1/cases",
                    headers=aww_hdr,
                    params={"awc_id": "AWC-GDC-001", "limit": 2},
                )
            ).json()
            assert len(c1["items"]) == 2
            assert c1["next_cursor"]
            c2 = (
                await client.get(
                    "/api/v1/cases",
                    headers=aww_hdr,
                    params={"awc_id": "AWC-GDC-001", "limit": 2, "cursor": c1["next_cursor"]},
                )
            ).json()
            c_ids1 = {x["case_id"] for x in c1["items"]}
            c_ids2 = {x["case_id"] for x in c2["items"]}
            assert c_ids1 and c_ids2 and c_ids1.isdisjoint(c_ids2)

            # Discriminated view projections across AWW, CDPO, PHC_MO
            sample_pid = pids[0]
            sample_cases = (
                await client.get(
                    "/api/v1/cases",
                    headers=aww_hdr,
                    params={"awc_id": "AWC-GDC-001", "pseudonym_id": sample_pid},
                )
            ).json()["items"]
            assert sample_cases
            sample_cid = sample_cases[0]["case_id"]
            assert (await client.get(f"/api/v1/cases/{sample_cid}", headers=aww_hdr)).json()["view"] == "named"
            cdpo_case = (await client.get(f"/api/v1/cases/{sample_cid}", headers=cdpo_hdr)).json()
            assert cdpo_case["view"] == "pseudonymised"
            assert "child_name" not in cdpo_case
            phc_case = (await client.get(f"/api/v1/cases/{sample_cid}", headers=phc_hdr)).json()
            assert phc_case["view"] == "phc_consented"
            assert phc_case["consent_active"] is False

            assert (await client.get(f"/api/v1/identity/beneficiaries/{sample_pid}", headers=aww_hdr)).json()["view"] == "named"
            cdpo_ben = (await client.get(f"/api/v1/identity/beneficiaries/{sample_pid}", headers=cdpo_hdr)).json()
            assert cdpo_ben["view"] == "pseudonymised"
            assert "child_name" not in cdpo_ben
    finally:
        await _cleanup(user_ids=[aww_uid, cdpo_uid, phc_uid], pseudonym_ids=pids, batch_ids=batch_ids)

    # Static architectural checks:
    # 1) No AsyncSession | None seams left in production routers
    for mod in (quality_router, analytics_router, ingestion_router, notifications_router):
        src = inspect.getsource(mod)
        assert "AsyncSession | None" not in src
        assert "isinstance(db, AsyncSession)" not in src

    # 2) Facades & split modules exist cleanly
    assert callable(spawn_post_discharge_tasks_for_case)
    assert CaseService is not None and CaseQueryService and CaseTransitionService and CaseDischargeService
    assert HandoverService is not None and QrService and HandoverAckService and HandoverLedgerService
    assert "clinical_care" in ROUTE_ROLE_POLICY

    # 3) Every dependency line in backend/requirements.txt is pinned with ==
    req_lines = [
        line.strip()
        for line in (_BACKEND_ROOT / "requirements.txt").read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.strip().startswith("#")
    ]
    assert req_lines and all("==" in line for line in req_lines)
