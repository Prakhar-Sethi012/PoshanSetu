from __future__ import annotations

from datetime import date, timedelta
from typing import Any
from uuid import uuid4

from cryptography.fernet import Fernet
from fastapi.routing import APIRoute
from httpx import ASGITransport, AsyncClient
import pytest
import pytest_asyncio
from sqlalchemy import delete, text

from app.auth.models import AuthSession, User
from app.auth.security import hash_mpin
from app.core.rate_limit import reset_rate_limits
from app.handovers.models import HandoverEvent, QrBatch
from app.identity.models import Beneficiary, BeneficiaryPii, ConsentGrant, GuardianContact
from app.main import app, create_app
from app.shared.auth_stub import ROUTE_ROLE_POLICY, set_system_rls_context
from app.shared.db import AsyncSessionLocal, engine
from app.shared.enums import Role


@pytest_asyncio.fixture(autouse=True)
async def _dispose_db_pool():
    """Dispose pooled asyncpg connections around loop-scoped tests."""
    await engine.dispose()
    yield
    await engine.dispose()


def _walk_api_routes(routes: Any, prefix: str = "", parent_deps: tuple[Any, ...] = ()):
    for route in routes:
        if isinstance(route, APIRoute):
            yield prefix + route.path, route, list(parent_deps) + list(route.dependant.dependencies)
        elif hasattr(route, "original_router"):
            ctx = getattr(route, "include_context", None)
            sub_prefix = prefix + (getattr(ctx, "prefix", "") or "")
            sub_deps = list(parent_deps) + list(getattr(ctx, "dependencies", ()) or ())
            yield from _walk_api_routes(route.original_router.routes, sub_prefix, tuple(sub_deps))
        elif hasattr(route, "routes"):
            yield from _walk_api_routes(route.routes, prefix, parent_deps)


def _extract_expected_roles(deps: list[Any]) -> tuple[set[Role] | None, bool]:
    """Return (allowed_roles_or_None_if_public, is_demo_only)."""
    stack = list(deps)
    seen: set[int] = set()
    allowed: set[Role] | None = None
    has_auth = False
    is_demo = False

    while stack:
        dep = stack.pop(0)
        if id(dep) in seen:
            continue
        seen.add(id(dep))
        fn = getattr(dep, "call", getattr(dep, "dependency", None))
        qual = getattr(fn, "__qualname__", str(fn))
        closure_vars: dict[str, Any] = {}
        if getattr(fn, "__closure__", None) and getattr(fn, "__code__", None):
            for name, cell in zip(fn.__code__.co_freevars, fn.__closure__):
                closure_vars[name] = cell.cell_contents
        if "allowed_roles" in closure_vars:
            has_auth = True
            roles_tuple = closure_vars["allowed_roles"]
            roles_set = set(roles_tuple) if roles_tuple else set(Role)
            allowed = roles_set if allowed is None else (allowed & roles_set)
        elif "require_demo_mode" in qual:
            is_demo = True
        stack.extend(getattr(dep, "dependencies", ()) or ())

    return (allowed if has_auth else None), is_demo


def _concrete_path(template: str) -> str:
    return (
        template.replace("{case_id}", "CASE-MATRIX-01")
        .replace("{mother_pseudonym_id}", "PS-M-MATRIX01")
        .replace("{pseudonym_id}", "PS-GDC-MATRIX01")
        .replace("{handover_id}", "HO-MATRIX-01")
        .replace("{review_id}", "SPL-MATRIX-01")
        .replace("{consent_id}", "CNS-MATRIX-01")
        .replace("{token}", "ack-token-matrix-01")
        .replace("{batch_id}", "BATCH-MATRIX-01")
        .replace("{sig8}", "DEAD1234")
    )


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
                text("DELETE FROM clinical_core.measurements WHERE pseudonym_id = ANY(:pids)"),
                {"pids": pseudonym_ids},
            )
            await db.execute(delete(HandoverEvent).where(HandoverEvent.pseudonym_id.in_(pseudonym_ids)))
            await db.execute(delete(ConsentGrant).where(ConsentGrant.pseudonym_id.in_(pseudonym_ids)))
            await db.execute(delete(GuardianContact).where(GuardianContact.pseudonym_id.in_(pseudonym_ids)))
            await db.execute(delete(BeneficiaryPii).where(BeneficiaryPii.pseudonym_id.in_(pseudonym_ids)))
            await db.execute(delete(Beneficiary).where(Beneficiary.pseudonym_id.in_(pseudonym_ids)))
        if batch_ids:
            await db.execute(delete(QrBatch).where(QrBatch.batch_id.in_(batch_ids)))
        if user_ids:
            await db.execute(delete(AuthSession).where(AuthSession.user_id.in_(user_ids)))
            await db.execute(
                text(
                    "DELETE FROM clinical_core.incentive_approvals "
                    "WHERE worker_user_id = ANY(:user_ids)"
                ),
                {"user_ids": user_ids},
            )
            await db.execute(delete(User).where(User.user_id.in_(user_ids)))
        await db.commit()


async def _send_probe(
    client: AsyncClient,
    method: str,
    path: str,
    *,
    headers: dict[str, str] | None = None,
):
    if method == "GET":
        return await client.get(path, headers=headers)
    if method == "DELETE":
        return await client.delete(path, headers=headers)
    if method == "PATCH":
        return await client.patch(path, headers=headers, json={})
    if path == "/api/v1/cdpo/incentives/compute":
        return await client.post(path, headers=headers, params={"month": "invalid"})
    if path == "/api/v1/splink/run":
        return await client.post(path, headers=headers, json={"block_id": "invalid!@#"})
    if path == "/api/v1/ingest/poshan-csv":
        return await client.post(
            path,
            headers=headers,
            files={"file": ("empty.csv", b"", "text/csv")},
        )
    return await client.post(path, headers=headers, json={})


@pytest.mark.asyncio
async def test_complete_route_role_matrix_and_anon_401(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("AUTH_STUB_MODE", "false")
    monkeypatch.setenv("ENV", "demo")
    monkeypatch.setenv("DEMO_TIME_WARP", "false")
    await reset_rate_limits()

    demo_app = create_app()
    walked = list(_walk_api_routes(demo_app.routes))
    openapi_paths = set(demo_app.openapi()["paths"].keys())
    walked_paths = {p for p, _, _ in walked}
    assert walked_paths == openapi_paths
    assert len(walked) == 224

    # Check central policy table includes every role set used across routers
    all_policy_sets = {frozenset(v or Role) for v in ROUTE_ROLE_POLICY.values()}
    assert frozenset(Role) in all_policy_sets

    prefix = f"mx-{uuid4().hex[:6]}"
    role_specs = [
        (Role.AWW, {"awc_id": "AWC-GDC-001", "village_lgd_code": "538401", "sector_id": "GDC-SEC-01", "block_id": "GDC-BLK-01", "district_id": "GDC"}),
        (Role.ASHA, {"village_lgd_code": "538401", "sector_id": "GDC-SEC-01", "block_id": "GDC-BLK-01", "district_id": "GDC"}),
        (Role.SUPERVISOR, {"sector_id": "GDC-SEC-01", "block_id": "GDC-BLK-01", "district_id": "GDC"}),
        (Role.CDPO, {"block_id": "GDC-BLK-01", "district_id": "GDC"}),
        (Role.PHC_MO, {"phc_id": "PHC-GDC-01", "block_id": "GDC-BLK-01", "district_id": "GDC"}),
        (Role.DPO, {"district_id": "GDC"}),
        (Role.BENEFICIARY, {"district_id": "GDC"}),
    ]
    user_ids: list[str] = []

    try:
        for role, scope in role_specs:
            uid = f"{prefix}-{role.value.lower()}"
            user_ids.append(uid)
            await _seed_user(user_id=uid, login=uid, role=role, **scope)

        async with AsyncClient(
            transport=ASGITransport(app=demo_app), base_url="http://testserver"
        ) as client:
            tokens: dict[Role, dict[str, str]] = {}
            for role, _ in role_specs:
                uid = f"{prefix}-{role.value.lower()}"
                res = await client.post(
                    "/api/v1/auth/login",
                    json={"phone_or_login": uid, "mpin": "2468"},
                )
                assert res.status_code == 200
                tokens[role] = {"Authorization": f"Bearer {res.json()['access_token']}"}

            checked_protected = 0
            for path_tmpl, route, deps in sorted(walked, key=lambda x: x[0]):
                allowed_roles, is_demo = _extract_expected_roles(deps)
                methods = sorted(route.methods - {"HEAD", "OPTIONS"})
                concrete = _concrete_path(path_tmpl)

                for method in methods:
                    if allowed_roles is None:
                        # Public or demo-only routes
                        if path_tmpl == "/api/v1/demo/reset":
                            # Avoid wiping DB via demo/reset in matrix loop; verify non-401/403 on GET demo/status
                            continue
                        if is_demo or path_tmpl == "/health" or path_tmpl.startswith("/api/v1/ack/"):
                            anon_res = await _send_probe(client, method, concrete)
                            assert anon_res.status_code not in {401, 403}, (
                                f"Public/demo route {method} {path_tmpl} returned {anon_res.status_code}"
                            )
                        continue

                    checked_protected += 1
                    # 1. Anonymous request MUST fail with 401 when AUTH_STUB_MODE=false
                    anon_res = await _send_probe(client, method, concrete)
                    assert anon_res.status_code == 401, (
                        f"Expected 401 for anon {method} {path_tmpl}, got {anon_res.status_code}"
                    )

                    # 2. Every role in Role MUST match allowed vs 403 forbidden
                    for role in Role:
                        res = await _send_probe(
                            client, method, concrete, headers=tokens[role]
                        )
                        if role in allowed_roles:
                            if (
                                role == Role.BENEFICIARY
                                and res.status_code == 403
                                and res.json().get("code") == "FORBIDDEN_HOUSEHOLD_MEMBER"
                            ):
                                continue
                            assert res.status_code not in {401, 403}, (
                                f"Allowed role {role.value} blocked ({res.status_code}) on {method} {path_tmpl}: {res.text}"
                            )
                        else:
                            assert res.status_code == 403, (
                                f"Forbidden role {role.value} allowed/wrong ({res.status_code}) on {method} {path_tmpl}"
                            )

            assert checked_protected == 205
    finally:
        await _cleanup(user_ids=user_ids)


@pytest.mark.asyncio
async def test_fail_closed_production_boot_docs_demo_and_cors(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def _set_prod_secrets() -> None:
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

    _set_prod_secrets()
    # 1. Refuses startup on dev secret / AUTH_STUB_MODE=true / wildcard CORS
    monkeypatch.setenv("JWT_SECRET", "dev-secret-too-short")
    with pytest.raises(RuntimeError, match="JWT_SECRET"):
        create_app()

    _set_prod_secrets()
    monkeypatch.setenv("AUTH_STUB_MODE", "true")
    with pytest.raises(RuntimeError, match="AUTH_STUB_MODE"):
        create_app()

    _set_prod_secrets()
    monkeypatch.setenv("CORS_ORIGINS", "*")
    with pytest.raises(RuntimeError, match="CORS_ORIGINS"):
        create_app()

    # 2. Valid production app disables docs/openapi, unmounts /demo/*, enforces explicit CORS
    _set_prod_secrets()
    prod_app = create_app()
    async with AsyncClient(
        transport=ASGITransport(app=prod_app), base_url="http://testserver"
    ) as client:
        for hidden in (
            "/docs",
            "/redoc",
            "/openapi.json",
            "/api/v1/demo/status",
            "/api/v1/demo/switch-role",
            "/api/v1/demo/time-warp",
            "/api/v1/demo/reset",
            "/api/v1/demo/mock-sms-outbox",
        ):
            fn = client.post if hidden.endswith(("switch-role", "time-warp", "reset")) else client.get
            r = await fn(hidden)
            assert r.status_code == 404, f"Expected 404 in production for {hidden}, got {r.status_code}"

        bad_cors = await client.options(
            "/health",
            headers={
                "Origin": "https://evil.example",
                "Access-Control-Request-Method": "GET",
            },
        )
        assert "access-control-allow-origin" not in bad_cors.headers

        good_cors = await client.options(
            "/health",
            headers={
                "Origin": "https://poshansetu.maharashtra.gov.in",
                "Access-Control-Request-Method": "GET",
            },
        )
        assert (
            good_cors.headers.get("access-control-allow-origin")
            == "https://poshansetu.maharashtra.gov.in"
        )


@pytest.mark.asyncio
async def test_abuse_rate_limits_qr_conflict_500_guards_and_ml_info(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("AUTH_STUB_MODE", "false")
    monkeypatch.setenv("ENV", "demo")
    monkeypatch.setenv("DEMO_TIME_WARP", "false")
    monkeypatch.setenv("MOCK_SMS", "true")
    await reset_rate_limits()

    prefix = f"ab-{uuid4().hex[:6]}"
    aww_uid = f"{prefix}-aww"
    cdpo_uid = f"{prefix}-cdpo"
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

        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://testserver"
        ) as client:
            # 1. Login 429 lockout
            for _ in range(5):
                assert (
                    await client.post(
                        "/api/v1/auth/login",
                        headers={"X-Forwarded-For": "10.9.8.7"},
                        json={"phone_or_login": aww_uid, "mpin": "9999"},
                    )
                ).status_code == 401
            r_lock = await client.post(
                "/api/v1/auth/login",
                headers={"X-Forwarded-For": "10.9.8.7"},
                json={"phone_or_login": aww_uid, "mpin": "2468"},
            )
            assert r_lock.status_code == 429
            assert int(r_lock.headers["Retry-After"]) >= 1

            # Log in from clean IP
            aww_tok = (
                await client.post(
                    "/api/v1/auth/login",
                    headers={"X-Forwarded-For": "10.9.8.8"},
                    json={"phone_or_login": aww_uid, "mpin": "2468"},
                )
            ).json()["access_token"]
            cdpo_tok = (
                await client.post(
                    "/api/v1/auth/login",
                    headers={"X-Forwarded-For": "10.9.8.9"},
                    json={"phone_or_login": cdpo_uid, "mpin": "2468"},
                )
            ).json()["access_token"]
            aww_hdr = {"Authorization": f"Bearer {aww_tok}"}
            cdpo_hdr = {"Authorization": f"Bearer {cdpo_tok}"}

            # 2. Mint child + test consent OTP 429 lockout + handover OTP 429 lockout + ack 429 rate limit
            mint = await client.post(
                "/api/v1/identity/mint",
                headers=aww_hdr,
                json={
                    "source_child_ref": f"{prefix}-C1",
                    "awc_id": "AWC-GDC-001",
                    "village_lgd_code": "538401",
                    "sector_id": "GDC-SEC-01",
                    "block_id": "GDC-BLK-01",
                    "district_id": "GDC",
                    "sex": "F",
                    "dob": "2025-04-01",
                    "child_name": "Meera",
                    "mother_name": "Kavita",
                    "guardian_phone": "+919876543210",
                },
            )
            assert mint.status_code == 200
            pid = mint.json()["pseudonym_id"]
            pids.append(pid)

            c_init = await client.post(
                "/api/v1/consent/initiate-otp",
                headers=aww_hdr,
                json={"pseudonym_id": pid, "purposes": ["phc_referral_sharing"]},
            )
            assert c_init.status_code == 200
            for idx in range(5):
                c_bad = await client.post(
                    "/api/v1/consent/verify",
                    headers=aww_hdr,
                    json={"pseudonym_id": pid, "otp": "000000"},
                )
                assert c_bad.status_code == (400 if idx < 4 else 429)

            # 3. QR batch sign + C5 409 hijack protection
            batch_id = f"BTH-{uuid4().hex[:6].upper()}"
            batch_ids.append(batch_id)
            b1 = await client.post(
                "/api/v1/qr/sign-batch",
                headers=aww_hdr,
                json={
                    "batch_id": batch_id,
                    "awc_id": "AWC-GDC-001",
                    "item_type": "THR_ENERGIZED_MIX",
                    "exp_yymm": "2712",
                },
            )
            assert b1.status_code == 200
            b_dup = await client.post(
                "/api/v1/qr/sign-batch",
                headers=cdpo_hdr,
                json={
                    "batch_id": batch_id,
                    "awc_id": "AWC-GDC-001",
                    "item_type": "THR_ENERGIZED_MIX",
                    "exp_yymm": "2712",
                },
            )
            assert b_dup.status_code == 409

            c_qr = (
                await client.post(
                    "/api/v1/qr/sign-child-card",
                    headers=aww_hdr,
                    json={"pseudonym_id": pid, "awc_id": "AWC-GDC-001"},
                )
            ).json()["qr_payload"]
            h_init = await client.post(
                "/api/v1/handovers/initiate",
                headers=aww_hdr,
                json={
                    "pseudonym_id": pid,
                    "awc_id": "AWC-GDC-001",
                    "item_type": "THR_ENERGIZED_MIX",
                    "child_qr_present": True,
                    "child_qr_payload": c_qr,
                },
            )
            assert h_init.status_code == 200
            hid = h_init.json()["handover_id"]
            for idx in range(5):
                h_bad = await client.post(
                    f"/api/v1/handovers/{hid}/confirm-otp",
                    headers=aww_hdr,
                    json={"otp": "9999"},
                )
                assert h_bad.status_code == (400 if idx < 4 else 429)

            # Public /ack/{token} 429 rate limit
            for _ in range(20):
                await client.get(
                    "/api/v1/ack/nonexistent-token-rate-check",
                    headers={"X-Forwarded-For": "10.9.8.55"},
                )
            ack_429 = await client.get(
                "/api/v1/ack/nonexistent-token-rate-check",
                headers={"X-Forwarded-For": "10.9.8.55"},
            )
            assert ack_429.status_code == 429

            # 4. Former 500 paths -> 400 / 413 / 422 + hidden artifact_path
            assert (
                await client.post("/api/v1/ingest/register-bulk", headers=aww_hdr, json={})
            ).status_code == 422
            assert (
                await client.post(
                    "/api/v1/ingest/poshan-csv",
                    headers=aww_hdr,
                    files={"file": ("bad.bin", b"\x00\xffbad", "application/octet-stream")},
                )
            ).status_code == 400
            assert (
                await client.post(
                    "/api/v1/ingest/poshan-csv",
                    headers=aww_hdr,
                    files={"file": ("big.csv", b"a" * (10 * 1024 * 1024 + 5), "text/csv")},
                )
            ).status_code == 413
            assert (
                await client.post(
                    "/api/v1/ingest/rch-uwin",
                    headers=aww_hdr,
                    json={"resourceType": "Patient"},
                )
            ).status_code == 400
            today = date.today()
            assert (
                await client.post(
                    "/api/v1/quality/evaluate",
                    headers=aww_hdr,
                    json={
                        "sex": "F",
                        "dob": (today - timedelta(days=365)).isoformat(),
                        "measurement_date": today.isoformat(),
                        "weight_kg": 8.5,
                        "prior_valid_measurements": [{"weight_kg": -1}],
                    },
                )
            ).status_code == 422

            ml_info = await client.get("/api/v1/ml/model-info", headers=cdpo_hdr)
            assert ml_info.status_code == 200
            assert "artifact_path" not in ml_info.json()
    finally:
        await _cleanup(user_ids=[aww_uid, cdpo_uid], pseudonym_ids=pids, batch_ids=batch_ids)
