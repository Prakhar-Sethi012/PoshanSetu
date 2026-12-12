from __future__ import annotations

from datetime import date, timedelta
from uuid import uuid4

from httpx import ASGITransport, AsyncClient
import pytest
from sqlalchemy import delete, text

from app.auth.models import AuthSession, OtpChallenge, User
from app.auth.security import hash_mpin
from app.aww.models import HomeVisit
from app.beneficiary.models import BeneficiaryAuthAccount, GrievanceTicket, HouseholdMember
from app.beneficiary.service import _hmac_phone
from app.cases.models import CaseRecord
from app.cdpo.models import AwcDirectory, CdpoWatchAction, IncentiveApproval
from app.core.config import get_settings
from app.handovers.models import HandoverAnticollusionAlert, HandoverEvent
from app.identity.crypto import encrypt_pii
from app.identity.models import (
    Beneficiary,
    BeneficiaryPii,
    ConsentGrant,
    GuardianContact,
    SplinkReviewQueue,
)
from app.main import app
from app.oversight.models import SupervisionVisit
from app.shared.auth_stub import set_system_rls_context
from app.shared.clock import get_now
from app.shared.db import AsyncSessionLocal, engine
from app.shared.enums import Role
from app.stock.models import StockLedgerEntry
from scripts.seed_sandboxes import build_sandbox_credentials, format_credentials_table


def test_seed_sandboxes_imports_and_credentials_matrix() -> None:
    creds = build_sandbox_credentials()
    assert len(creds) == 28

    sandboxes = {c.sandbox for c in creds}
    assert sandboxes == {"SB1", "SB2", "SB3", "SB4"}
    assert len({c.district_id for c in creds}) == 4
    assert len({c.block_id for c in creds}) == 4
    assert len({c.phc_id for c in creds}) == 4
    assert len({c.sector_id for c in creds}) == 4
    assert len({c.username for c in creds}) == 28
    assert len({c.mobile for c in creds}) == 28

    expected_roles = {"AWW", "ASHA", "SUPERVISOR", "PHC_MO", "CDPO", "DPO", "BENEFICIARY"}
    for idx in range(1, 5):
        sb = f"SB{idx}"
        sb_creds = [c for c in creds if c.sandbox == sb]
        assert {c.role for c in sb_creds} == expected_roles
        assert {c.mpin for c in sb_creds} == {str(idx) * 4}

    table_text = format_credentials_table(creds)
    for idx in range(1, 5):
        assert f"aww{idx}" in table_text
        assert f"fam{idx}" in table_text
        assert str(idx) * 4 in table_text


@pytest.mark.asyncio
async def test_geographic_tenant_isolation_across_endpoints() -> None:
    tag = uuid4().hex[:6]
    mpin = "2468"
    mpin_hash, mpin_salt = hash_mpin(mpin)

    tenants = {
        "A": {
            "district_id": f"DIST-ISOA-{tag}",
            "block_id": f"BLK-ISOA-{tag}",
            "phc_id": f"PHC-ISOA-{tag}",
            "sector_id": f"SEC-ISOA-{tag}",
            "awc_id": f"AWC-ISOA-{tag}",
            "village": f"59901{tag[:1]}",
        },
        "B": {
            "district_id": f"DIST-ISOB-{tag}",
            "block_id": f"BLK-ISOB-{tag}",
            "phc_id": f"PHC-ISOB-{tag}",
            "sector_id": f"SEC-ISOB-{tag}",
            "awc_id": f"AWC-ISOB-{tag}",
            "village": f"59902{tag[:1]}",
        },
    }

    user_ids: list[str] = []
    awc_ids: list[str] = []
    pids: list[str] = []
    pair_ids: list[str] = []
    ledger_ids: list[str] = []
    visit_ids: list[str] = []
    logins: dict[str, dict[str, str]] = {}

    now = get_now()
    current_month = now.strftime("%Y-%m")

    try:
        async with AsyncSessionLocal() as db:
            await set_system_rls_context(db)
            for key, geo in tenants.items():
                awc_ids.append(geo["awc_id"])
                db.add(
                    AwcDirectory(
                        awc_id=geo["awc_id"],
                        awc_name=f"Isolated Centre {key}",
                        village_lgd_code=geo["village"],
                        sector_id=geo["sector_id"],
                        block_id=geo["block_id"],
                        phc_id=geo["phc_id"],
                        district_id=geo["district_id"],
                        is_active=True,
                        created_by="test-iso",
                    )
                )

                role_specs = [
                    ("dpo", Role.DPO, None, None, None),
                    ("cdpo", Role.CDPO, None, None, None),
                    ("sup", Role.SUPERVISOR, None, geo["sector_id"], None),
                    ("aww", Role.AWW, geo["awc_id"], geo["sector_id"], None),
                ]
                for short, role, awc_id, sector_id, phc_id in role_specs:
                    uid = f"iso-{tag}-{key}-{short}"
                    login = f"iso_{tag}_{key}_{short}"
                    user_ids.append(uid)
                    logins[f"{key}_{short}"] = {"user_id": uid, "login": login}
                    db.add(
                        User(
                            user_id=uid,
                            phone_or_login=login,
                            mpin_hash=mpin_hash,
                            mpin_salt=mpin_salt,
                            role=role.value,
                            awc_id=awc_id,
                            village_lgd_code=geo["village"] if awc_id else None,
                            sector_id=sector_id,
                            phc_id=phc_id,
                            block_id=geo["block_id"] if role != Role.DPO else None,
                            district_id=geo["district_id"],
                            full_name=f"Officer {key} {short.upper()}",
                            preferred_locale="en",
                            is_active=True,
                        )
                    )

                p_left = f"PS-ISO-{tag}-{key}-L"
                p_right = f"PS-ISO-{tag}-{key}-R"
                pids.extend([p_left, p_right])
                dob_val = date(2024, 5, 10)
                for pid, label in [(p_left, "Left Child"), (p_right, "Right Child")]:
                    db.add(
                        Beneficiary(
                            pseudonym_id=pid,
                            source_child_ref=f"REF-{pid}",
                            awc_id=geo["awc_id"],
                            village_lgd_code=geo["village"],
                            sector_id=geo["sector_id"],
                            block_id=geo["block_id"],
                            district_id=geo["district_id"],
                            dob=dob_val,
                            sex="F",
                            beneficiary_type="CHILD",
                            status="ACTIVE",
                        )
                    )
                    db.add(
                        BeneficiaryPii(
                            pseudonym_id=pid,
                            child_name_enc=encrypt_pii(f"{label} {key}").encode("utf-8"),
                            mother_name_enc=encrypt_pii(f"Mother {key}").encode("utf-8"),
                            dob_enc=encrypt_pii(dob_val.isoformat()).encode("utf-8"),
                            village_lgd_code=geo["village"],
                            dob_year=dob_val.year,
                        )
                    )

                pair_id = f"SPL-ISO-{tag}-{key}"
                pair_ids.append(pair_id)
                db.add(
                    SplinkReviewQueue(
                        review_id=pair_id,
                        left_pseudonym_id=p_left,
                        right_pseudonym_id=p_right,
                        match_probability=0.94 if key == "A" else 0.91,
                        comparison_payload_json={
                            "mother_name_similarity": 0.93,
                            "same_sector": True,
                        },
                        status="PENDING",
                    )
                )

                ledger_id = f"STK-ISO-{tag}-{key}"
                ledger_ids.append(ledger_id)
                db.add(
                    StockLedgerEntry(
                        entry_id=ledger_id,
                        scope_type="AWC",
                        scope_id=geo["awc_id"],
                        item_type="RUTF",
                        txn_type="OPENING_BALANCE",
                        delta_units=25 if key == "A" else 42,
                        balance_after=25 if key == "A" else 42,
                        recorded_by=f"iso-{tag}-{key}-aww",
                        recorded_at=now,
                        notes=f"Isolated opening stock {key}",
                    )
                )

                visit_id = f"VIS-ISO-{tag}-{key}"
                visit_ids.append(visit_id)
                db.add(
                    SupervisionVisit(
                        visit_id=visit_id,
                        awc_id=geo["awc_id"],
                        sector_id=geo["sector_id"],
                        block_id=geo["block_id"],
                        inspector_user_id=f"iso-{tag}-{key}-sup",
                        inspector_role="SUPERVISOR",
                        visited_at=now,
                        checklist_json={"growth_register_ok": True},
                        score_pct=88,
                        notes=f"Visit for {key}",
                        created_at=now,
                    )
                )
            await db.commit()

        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://testserver"
        ) as client:
            tokens: dict[str, str] = {}
            for k, creds in logins.items():
                resp = await client.post(
                    "/api/v1/auth/login",
                    json={"phone_or_login": creds["login"], "mpin": mpin},
                )
                assert resp.status_code == 200, resp.text
                tokens[k] = resp.json()["access_token"]

            def hdr(key: str) -> dict[str, str]:
                return {"Authorization": f"Bearer {tokens[key]}"}

            # 1. Stock scope isolation: own AWC succeeds, cross-tenant AWC raises 403
            stk_a = await client.get(
                f"/api/v1/stock/summary?awc_id={tenants['A']['awc_id']}",
                headers=hdr("A_cdpo"),
            )
            assert stk_a.status_code == 200, stk_a.text
            assert stk_a.json()["scope_id"] == tenants["A"]["awc_id"]

            stk_cross = await client.get(
                f"/api/v1/stock/summary?awc_id={tenants['B']['awc_id']}",
                headers=hdr("A_cdpo"),
            )
            assert stk_cross.status_code == 403

            # 2. Oversight centre visits strictly scoped per tenant
            vis_a = await client.get("/api/v1/oversight/centre-visits", headers=hdr("A_sup"))
            assert vis_a.status_code == 200, vis_a.text
            vis_a_awcs = {row["awc_id"] for row in vis_a.json()}
            assert tenants["A"]["awc_id"] in vis_a_awcs
            assert tenants["B"]["awc_id"] not in vis_a_awcs

            # 3. Splink duplicate queue strictly scoped per block (CDPO) and sector (SUPERVISOR)
            spl_a = await client.get("/api/v1/splink/queue", headers=hdr("A_cdpo"))
            assert spl_a.status_code == 200, spl_a.text
            assert {item["review_id"] for item in spl_a.json()["items"]} == {pair_ids[0]}

            spl_b = await client.get("/api/v1/splink/queue", headers=hdr("B_sup"))
            assert spl_b.status_code == 200, spl_b.text
            assert {item["review_id"] for item in spl_b.json()["items"]} == {pair_ids[1]}

            # 4. Analytics district summary & supply forecast scoped strictly
            dpo_a = await client.get("/api/v1/analytics/district-summary", headers=hdr("A_dpo"))
            assert dpo_a.status_code == 200, dpo_a.text
            assert dpo_a.json()["district_id"] == tenants["A"]["district_id"]

            sup_a = await client.get("/api/v1/analytics/supply-forecast", headers=hdr("A_cdpo"))
            assert sup_a.status_code == 200, sup_a.text
            assert {b["block_id"] for b in sup_a.json()} == {tenants["A"]["block_id"]}

            # 5. CDPO block summary & AWC directory scoped strictly
            blk_a = await client.get(
                f"/api/v1/cdpo/block-summary?month={current_month}",
                headers=hdr("A_cdpo"),
            )
            assert blk_a.status_code == 200, blk_a.text
            assert blk_a.json()["total_awcs"] == 1
            assert blk_a.json()["active_supervisors"] == 1

            awcs_a = await client.get("/api/v1/cdpo/awcs", headers=hdr("A_cdpo"))
            assert awcs_a.status_code == 200, awcs_a.text
            assert {a["awc_id"] for a in awcs_a.json()} == {tenants["A"]["awc_id"]}

            awcs_dpo_a = await client.get("/api/v1/cdpo/awcs", headers=hdr("A_dpo"))
            assert awcs_dpo_a.status_code == 200, awcs_dpo_a.text
            assert {a["awc_id"] for a in awcs_dpo_a.json()} == {tenants["A"]["awc_id"]}
    finally:
        async with AsyncSessionLocal() as db:
            await set_system_rls_context(db)
            if visit_ids:
                await db.execute(delete(SupervisionVisit).where(SupervisionVisit.visit_id.in_(visit_ids)))
            if ledger_ids:
                await db.execute(delete(StockLedgerEntry).where(StockLedgerEntry.entry_id.in_(ledger_ids)))
            if pair_ids:
                await db.execute(delete(SplinkReviewQueue).where(SplinkReviewQueue.review_id.in_(pair_ids)))
            if pids:
                await db.execute(delete(BeneficiaryPii).where(BeneficiaryPii.pseudonym_id.in_(pids)))
                await db.execute(delete(Beneficiary).where(Beneficiary.pseudonym_id.in_(pids)))
            if awc_ids:
                await db.execute(delete(AwcDirectory).where(AwcDirectory.awc_id.in_(awc_ids)))
            if user_ids:
                await db.execute(delete(AuthSession).where(AuthSession.user_id.in_(user_ids)))
                await db.execute(delete(User).where(User.user_id.in_(user_ids)))
            await db.commit()
        await engine.dispose()


@pytest.mark.asyncio
async def test_beneficiary_active_otp_endpoint_and_staging_master_otp(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    tag = uuid4().hex[:6]
    awc_id = f"AWC-OTP-{tag}"
    sector_id = f"SEC-OTP-{tag}"
    block_id = f"BLK-OTP-{tag}"
    district_id = f"DIST-OTP-{tag}"
    village = "599199"

    aww_uid = f"otp-aww-{tag}"
    aww_login = f"otp_aww_{tag}"
    aww_phone = f"98111{int(tag, 16) % 100000:05d}"
    aww_mpin = "2580"
    aww_hash, aww_salt = hash_mpin(aww_mpin)

    fam_phone = f"97222{int(tag, 16) % 100000:05d}"
    fam_mpin = "1234"
    fam_hash, fam_salt = hash_mpin(fam_mpin)
    fam_acc_id = f"ACC-OTP-{tag}"
    child_pid = f"PS-OTP-{tag}"
    dob_val = date(2024, 3, 15)
    handover_ids: list[str] = []

    try:
        async with AsyncSessionLocal() as db:
            await set_system_rls_context(db)
            db.add(
                AwcDirectory(
                    awc_id=awc_id,
                    awc_name="OTP Test Anganwadi",
                    village_lgd_code=village,
                    sector_id=sector_id,
                    block_id=block_id,
                    phc_id=f"PHC-OTP-{tag}",
                    district_id=district_id,
                    is_active=True,
                    created_by="test-otp",
                )
            )
            db.add(
                User(
                    user_id=aww_uid,
                    phone_or_login=aww_login,
                    mobile_phone=aww_phone,
                    mpin_hash=aww_hash,
                    mpin_salt=aww_salt,
                    role=Role.AWW.value,
                    awc_id=awc_id,
                    village_lgd_code=village,
                    sector_id=sector_id,
                    block_id=block_id,
                    district_id=district_id,
                    full_name="OTP Test AWW",
                    preferred_locale="en",
                    is_active=True,
                )
            )
            db.add(
                Beneficiary(
                    pseudonym_id=child_pid,
                    source_child_ref=f"REF-{child_pid}",
                    awc_id=awc_id,
                    village_lgd_code=village,
                    sector_id=sector_id,
                    block_id=block_id,
                    district_id=district_id,
                    dob=dob_val,
                    sex="M",
                    beneficiary_type="CHILD",
                    status="ACTIVE",
                )
            )
            db.add(
                BeneficiaryPii(
                    pseudonym_id=child_pid,
                    child_name_enc=encrypt_pii("Aarav Test Child").encode("utf-8"),
                    mother_name_enc=encrypt_pii("Meera Test Mother").encode("utf-8"),
                    dob_enc=encrypt_pii(dob_val.isoformat()).encode("utf-8"),
                    village_lgd_code=village,
                    dob_year=dob_val.year,
                )
            )
            db.add(
                GuardianContact(
                    contact_id=f"GC-OTP-{tag}",
                    pseudonym_id=child_pid,
                    phone_enc=encrypt_pii(fam_phone).encode("utf-8"),
                    phone_last4=fam_phone[-4:],
                    preferred_locale="en",
                )
            )
            db.add(
                BeneficiaryAuthAccount(
                    account_id=fam_acc_id,
                    phone_hmac=_hmac_phone(fam_phone),
                    phone_enc=encrypt_pii(fam_phone),
                    phone_last4=fam_phone[-4:],
                    mpin_hash=fam_hash,
                    mpin_salt=fam_salt,
                    preferred_locale="en",
                    is_active=True,
                )
            )
            await db.flush()
            db.add(
                HouseholdMember(
                    link_id=f"LNK-OTP-{tag}",
                    account_id=fam_acc_id,
                    pseudonym_id=child_pid,
                    relation="CHILD",
                    category="CHILD",
                )
            )
            await db.commit()

        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://testserver"
        ) as client:
            aww_login_resp = await client.post(
                "/api/v1/auth/login",
                json={"phone_or_login": aww_login, "mpin": aww_mpin},
            )
            assert aww_login_resp.status_code == 200, aww_login_resp.text
            aww_headers = {"Authorization": f"Bearer {aww_login_resp.json()['access_token']}"}

            fam_login_resp = await client.post(
                "/api/v1/beneficiary/auth/login",
                json={"phone": fam_phone, "mpin": fam_mpin},
            )
            assert fam_login_resp.status_code == 200, fam_login_resp.text
            fam_headers = {"Authorization": f"Bearer {fam_login_resp.json()['access_token']}"}

            # 1. AWW and other staff roles must get HTTP 403 on /beneficiary/active-otp
            forbidden_resp = await client.get(
                "/api/v1/beneficiary/active-otp", headers=aww_headers
            )
            assert forbidden_resp.status_code == 403

            # 2. Empty initially for beneficiary
            empty_resp = await client.get(
                "/api/v1/beneficiary/active-otp", headers=fam_headers
            )
            assert empty_resp.status_code == 200
            assert empty_resp.json() == []

            # 3. AWW initiates DPDP Consent OTP -> Beneficiary immediately retrieves code via /active-otp
            init_resp = await client.post(
                "/api/v1/consent/initiate-otp",
                headers=aww_headers,
                json={
                    "pseudonym_id": child_pid,
                    "phc_referral_sharing": True,
                    "abdm_record_sync": False,
                    "sms_notifications": True,
                    "locale": "en",
                    "guardian_phone": fam_phone,
                },
            )
            assert init_resp.status_code == 200, init_resp.text

            active_resp = await client.get(
                "/api/v1/beneficiary/active-otp", headers=fam_headers
            )
            assert active_resp.status_code == 200, active_resp.text
            otps = active_resp.json()
            assert len(otps) == 1
            assert otps[0]["purpose"] == "DPDP_CONSENT"
            assert awc_id in otps[0]["requested_by"]
            assert len(otps[0]["code"]) == 6 and otps[0]["code"].isdigit()
            consent_code = otps[0]["code"]

            # 4. STAGING_MASTER_OTP never bypasses DPDP Consent verification
            monkeypatch.setattr(get_settings(), "staging_master_otp", "999999")
            bad_consent = await client.post(
                "/api/v1/consent/verify",
                headers=aww_headers,
                json={"pseudonym_id": child_pid, "otp": "999999"},
            )
            assert bad_consent.status_code == 400

            # 5. Valid OTP verifies DPDP consent and immediately clears /active-otp
            verify_resp = await client.post(
                "/api/v1/consent/verify",
                headers=aww_headers,
                json={"pseudonym_id": child_pid, "otp": consent_code},
            )
            assert verify_resp.status_code == 200, verify_resp.text
            assert verify_resp.json()["status"] == "ACTIVE"

            after_consent = await client.get(
                "/api/v1/beneficiary/active-otp", headers=fam_headers
            )
            assert after_consent.status_code == 200
            assert after_consent.json() == []

            # 6. AWW initiates Handover OTP -> Beneficiary retrieves 4-digit HANDOVER_CONFIRM OTP -> clears on verify
            ho_init = await client.post(
                "/api/v1/handovers/initiate",
                headers=aww_headers,
                json={
                    "pseudonym_id": child_pid,
                    "awc_id": awc_id,
                    "item_type": "RUTF",
                    "child_qr_present": False,
                    "no_qr_reason": "CARD_FORGOTTEN",
                    "audio_played_flag": True,
                },
            )
            assert ho_init.status_code == 200, ho_init.text
            handover_id = ho_init.json()["handover_id"]
            handover_ids.append(handover_id)

            active_ho = await client.get(
                "/api/v1/beneficiary/active-otp", headers=fam_headers
            )
            assert active_ho.status_code == 200, active_ho.text
            ho_otps = active_ho.json()
            assert len(ho_otps) == 1
            assert ho_otps[0]["purpose"] == "HANDOVER_CONFIRM"
            assert len(ho_otps[0]["code"]) == 4 and ho_otps[0]["code"].isdigit()
            ho_code = ho_otps[0]["code"]

            ho_confirm = await client.post(
                f"/api/v1/handovers/{handover_id}/confirm-otp",
                headers=aww_headers,
                json={"otp": ho_code},
            )
            assert ho_confirm.status_code == 200, ho_confirm.text

            after_ho = await client.get(
                "/api/v1/beneficiary/active-otp", headers=fam_headers
            )
            assert after_ho.status_code == 200
            assert after_ho.json() == []

            # 7. STAGING_MASTER_OTP works cleanly on logged-out forgot-mpin/reset flow when set
            forgot_resp = await client.post(
                "/api/v1/auth/forgot-mpin/initiate",
                json={"phone_or_login": aww_login, "locale": "en"},
            )
            assert forgot_resp.status_code == 200, forgot_resp.text

            reset_resp = await client.post(
                "/api/v1/auth/reset-mpin",
                json={"phone_or_login": aww_login, "otp": "999999", "new_mpin": "4321"},
            )
            assert reset_resp.status_code == 200, reset_resp.text
            assert reset_resp.json()["status"] == "mpin_reset"
    finally:
        async with AsyncSessionLocal() as db:
            await set_system_rls_context(db)
            await db.execute(
                delete(OtpChallenge).where(
                    (OtpChallenge.beneficiary_id == child_pid)
                    | (OtpChallenge.target_phone == _hmac_phone(fam_phone))
                    | (OtpChallenge.ref_id.in_([aww_login, aww_uid]))
                )
            )
            if handover_ids:
                await db.execute(
                    delete(HandoverEvent).where(HandoverEvent.handover_id.in_(handover_ids))
                )
            await db.execute(delete(ConsentGrant).where(ConsentGrant.pseudonym_id == child_pid))
            await db.execute(delete(HouseholdMember).where(HouseholdMember.account_id == fam_acc_id))
            await db.execute(
                delete(BeneficiaryAuthAccount).where(
                    BeneficiaryAuthAccount.account_id == fam_acc_id
                )
            )
            await db.execute(
                delete(GuardianContact).where(GuardianContact.pseudonym_id == child_pid)
            )
            await db.execute(delete(BeneficiaryPii).where(BeneficiaryPii.pseudonym_id == child_pid))
            await db.execute(delete(Beneficiary).where(Beneficiary.pseudonym_id == child_pid))
            await db.execute(delete(AwcDirectory).where(AwcDirectory.awc_id == awc_id))
            await db.execute(delete(AuthSession).where(AuthSession.user_id == aww_uid))
            await db.execute(delete(User).where(User.user_id == aww_uid))
            await db.commit()
        await engine.dispose()


def test_neon_url_ssl_cors_and_jwt_alias_normalization(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from app.core.config import (
        Settings,
        normalize_async_database_url,
        normalize_sync_database_url,
    )

    neon_url = (
        "postgresql://neondb_owner:pass123@ep-bold-wave-1234.us-east-2.aws.neon.tech"
        "/neondb?sslmode=require&channel_binding=require"
    )
    async_url, async_args = normalize_async_database_url(neon_url)
    assert async_url.startswith("postgresql+asyncpg://")
    assert "sslmode=" not in async_url
    assert "channel_binding=" not in async_url
    assert async_args == {"ssl": True}

    sync_neon = normalize_sync_database_url(neon_url)
    assert sync_neon.startswith("postgresql+psycopg://")
    assert "sslmode=require" in sync_neon

    local_url = "postgresql+asyncpg://poshan:poshan_dev@postgres:5432/poshan_setu"
    local_async_url, local_args = normalize_async_database_url(local_url)
    assert local_async_url == local_url
    assert local_args == {}
    assert "sslmode=" not in normalize_sync_database_url(local_url)

    monkeypatch.delenv("JWT_SECRET", raising=False)
    monkeypatch.setenv("JWT_SECRET_KEY", "cloud-jwt-secret-key-at-least-32-chars")
    monkeypatch.setenv("CORS_ORIGINS", " https://app.vercel.app/ , http://localhost:3000/ ")
    cfg = Settings()
    assert cfg.jwt_secret == "cloud-jwt-secret-key-at-least-32-chars"
    assert cfg.cors_origin_list == ["https://app.vercel.app", "http://localhost:3000"]


@pytest.mark.asyncio
async def test_cdpo_block_governance_parity_and_per_awc_stock() -> None:
    tag = uuid4().hex[:6]
    district_id = f"DIST-PAR-{tag}"
    block_id = f"BLK-PAR-{tag}"
    sector_id = f"SEC-PAR-{tag}"
    phc_id = f"PHC-PAR-{tag}"
    awc1 = f"AWC-PAR1-{tag}"
    awc2 = f"AWC-PAR2-{tag}"
    awc3 = f"AWC-PAR3-{tag}"
    cdpo_uid = f"cdpo-par-{tag}"
    aww_uid = f"aww-par-{tag}"
    asha_uid = f"asha-par-{tag}"
    sup_uid = f"sup-par-{tag}"
    acc_id = f"ACC-PAR-{tag}"
    pid1 = f"PS-PAR1-{tag}"
    pid2 = f"PS-PAR2-{tag}"
    mpin = "4321"
    now = get_now()
    current_month = now.strftime("%Y-%m")

    case_ids: list[str] = []
    alert_ids: list[str] = []
    ticket_ids: list[str] = []
    approval_ids: list[str] = []
    action_ids: list[str] = []
    ledger_ids: list[str] = []

    try:
        async with AsyncSessionLocal() as db:
            await set_system_rls_context(db)
            for awc, name, lgd, active in (
                (awc1, f"Parity Centre 1 {tag}", "599201", True),
                (awc2, f"Parity Centre 2 {tag}", "599202", True),
                (awc3, f"Parity Inactive {tag}", "599203", False),
            ):
                db.add(
                    AwcDirectory(
                        awc_id=awc,
                        awc_name=name,
                        village_lgd_code=lgd,
                        sector_id=sector_id,
                        block_id=block_id,
                        phc_id=phc_id,
                        district_id=district_id,
                        is_active=active,
                        created_at=now,
                        updated_at=now,
                    )
                )

            p_hash, p_salt = hash_mpin(mpin)
            for uid, login, role, awc, lgd, active in (
                (cdpo_uid, f"cdpo_par_{tag}", Role.CDPO.value, None, None, True),
                (aww_uid, f"aww_par_{tag}", Role.AWW.value, awc1, "599201", True),
                (asha_uid, f"asha_par_{tag}", Role.ASHA.value, awc2, "599202", False),
                (sup_uid, f"sup_par_{tag}", Role.SUPERVISOR.value, None, None, True),
            ):
                db.add(
                    User(
                        user_id=uid,
                        phone_or_login=login,
                        mpin_hash=p_hash,
                        mpin_salt=p_salt,
                        role=role,
                        awc_id=awc,
                        village_lgd_code=lgd,
                        sector_id=sector_id,
                        block_id=block_id,
                        phc_id=phc_id if role == Role.SUPERVISOR else None,
                        district_id=district_id,
                        preferred_locale="en",
                        is_active=active,
                        full_name=f"User {uid}",
                        mobile_phone=f"9911{tag[:6]}".ljust(10, "0"),
                        updated_at=now,
                    )
                )

            phone = f"9988{tag[:6]}".ljust(10, "0")
            db.add(
                BeneficiaryAuthAccount(
                    account_id=acc_id,
                    phone_hmac=_hmac_phone(phone),
                    phone_enc=encrypt_pii(phone),
                    phone_last4=phone[-4:],
                    mpin_hash=p_hash,
                    mpin_salt=p_salt,
                    preferred_locale="en",
                    sms_prefs_json={},
                    is_active=True,
                    created_at=now,
                    updated_at=now,
                )
            )
            for pid, awc, lgd in ((pid1, awc1, "599201"), (pid2, awc2, "599202")):
                db.add(
                    Beneficiary(
                        pseudonym_id=pid,
                        source_child_ref=f"REF-{pid}",
                        awc_id=awc,
                        village_lgd_code=lgd,
                        sector_id=sector_id,
                        block_id=block_id,
                        district_id=district_id,
                        sex="F",
                        dob=date(2024, 6, 1),
                        beneficiary_type="CHILD",
                        status="ACTIVE",
                    )
                )
            await db.flush()

            # Cases: 2 open SAM/NRC, 1 closed SAM, 1 open MAM (must NOT count)
            for idx, (cid, pid, awc, lgd, st, flag, care) in enumerate(
                [
                    (f"C-PAR1-{tag}", pid1, awc1, "599201", "REFERRED", "SAM_COMPLICATED", "EXPRESS_LANE_NRC"),
                    (f"C-PAR2-{tag}", pid2, awc2, "599202", "FLAGGED", "SAM_UNCOMPLICATED", "SAM_UNCOMPLICATED_AWC_PHC"),
                    (f"C-PAR3-{tag}", pid1, awc1, "599201", "CLOSED_RECOVERED", "SAM_COMPLICATED", "EXPRESS_LANE_NRC"),
                    (f"C-PAR4-{tag}", pid2, awc2, "599202", "FLAGGED", "MAM", "ROUTINE_AWC"),
                ]
            ):
                case_ids.append(cid)
                db.add(
                    CaseRecord(
                        case_id=cid,
                        pseudonym_id=pid,
                        awc_id=awc,
                        village_lgd_code=lgd,
                        sector_id=sector_id,
                        block_id=block_id,
                        phc_id=phc_id,
                        status=st,
                        tier1_primary_flag=flag,
                        care_level=care,
                        is_express_lane=(flag == "SAM_COMPLICATED" and st == "REFERRED"),
                        is_overflow_queue=False,
                        owner_user_id=cdpo_uid,
                        owner_role=Role.CDPO.value,
                        sla_due_at=now + timedelta(hours=2),
                        escalation_level=0,
                        created_at=now - timedelta(hours=idx + 1),
                    )
                )

            # Fraud alerts: 1 OPEN, 1 RESOLVED
            for aid, st in ((f"FRD-PAR1-{tag}", "OPEN"), (f"FRD-PAR2-{tag}", "RESOLVED")):
                alert_ids.append(aid)
                db.add(
                    HandoverAnticollusionAlert(
                        alert_id=aid,
                        aww_user_id=aww_uid,
                        pseudonym_id=pid1,
                        awc_id=awc1,
                        indicator_code="NO_QR_DEVICE_CLUSTER",
                        severity="MEDIUM",
                        details_json={},
                        status=st,
                        created_at=now,
                    )
                )

            # Grievances: 1 OPEN, 1 IN_PROGRESS, 1 RESOLVED
            for gid, st in (
                (f"GRV-PAR1-{tag}", "OPEN"),
                (f"GRV-PAR2-{tag}", "IN_PROGRESS"),
                (f"GRV-PAR3-{tag}", "RESOLVED"),
            ):
                ticket_ids.append(gid)
                db.add(
                    GrievanceTicket(
                        ticket_id=gid,
                        account_id=acc_id,
                        pseudonym_id=pid1,
                        awc_id=awc1,
                        sector_id=sector_id,
                        category="THR_SHORTAGE",
                        description=f"Parity ticket {gid}",
                        sms_updates=False,
                        status=st,
                        timeline_json=[],
                        created_at=now,
                    )
                )

            # PLI incentives: 2 PENDING, 1 APPROVED
            for pid_app, wuid, wrole, st in (
                (f"PLI-PAR1-{tag}", aww_uid, "AWW", "PENDING"),
                (f"PLI-PAR2-{tag}", asha_uid, "ASHA", "APPROVED"),
            ):
                approval_ids.append(pid_app)
                db.add(
                    IncentiveApproval(
                        approval_id=pid_app,
                        cycle_month=current_month,
                        block_id=block_id,
                        awc_id=awc1,
                        worker_user_id=wuid,
                        worker_role=wrole,
                        growth_coverage_pct=90.0,
                        home_visit_pct=85.0,
                        eligible=True,
                        amount_inr=500,
                        status=st,
                    )
                )

            # Watch actions: 1 recent (1 day ago), 1 stale (45 days ago)
            for wid, ts in ((f"WA-PAR1-{tag}", now - timedelta(days=1)), (f"WA-PAR2-{tag}", now - timedelta(days=45))):
                action_ids.append(wid)
                db.add(
                    CdpoWatchAction(
                        action_id=wid,
                        block_id=block_id,
                        awc_id=awc2,
                        action_type="ISSUE_NOTICE",
                        reason="Parity test watch notice",
                        metadata_json={},
                        actor_user_id=cdpo_uid,
                        created_at=ts,
                    )
                )

            # Per-AWC stock ledger
            for awc_idx, (awc_target, bal_map) in enumerate(
                (
                    (awc1, {"RUTF": 45, "THR": 38, "IFA": 60, "F75_F100": 18, "ORS_ZINC": 42}),
                    (awc2, {"RUTF": 6, "THR": 8, "IFA": 14, "F75_F100": 3, "ORS_ZINC": 9}),
                ),
                start=1,
            ):
                for item_code, qty in bal_map.items():
                    eid = f"STK-PAR{awc_idx}-{item_code}-{tag}"
                    ledger_ids.append(eid)
                    db.add(
                        StockLedgerEntry(
                            entry_id=eid,
                            scope_type="AWC",
                            scope_id=awc_target,
                            item_type=item_code,
                            txn_type="COUNT",
                            delta_units=qty,
                            balance_after=qty,
                            recorded_by=cdpo_uid,
                            recorded_at=now,
                        )
                    )

            await db.commit()

        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://testserver"
        ) as client:
            login = await client.post(
                "/api/v1/auth/login",
                json={"phone_or_login": f"cdpo_par_{tag}", "mpin": mpin},
            )
            assert login.status_code == 200, login.text
            headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

            summary = (
                await client.get(f"/api/v1/cdpo/block-summary?month={current_month}", headers=headers)
            ).json()
            sam_cases = (await client.get("/api/v1/cases?sam_nrc_only=true&limit=200", headers=headers)).json()["items"]
            fraud = (await client.get("/api/v1/oversight/fraud-alerts?status=OPEN", headers=headers)).json()
            grvs = (await client.get("/api/v1/oversight/grievances?open_only=true", headers=headers)).json()
            awcs = (await client.get("/api/v1/cdpo/awcs", headers=headers)).json()
            staff = (await client.get("/api/v1/cdpo/staff?active_only=true", headers=headers)).json()
            pli = (await client.get(f"/api/v1/cdpo/incentives?month={current_month}&status=PENDING", headers=headers)).json()
            watch_recent = (await client.get("/api/v1/cdpo/watch-actions?days=30", headers=headers)).json()

            assert summary["open_sam_nrc_cases"] == len(sam_cases) == 2
            assert summary["open_fraud_alerts"] == len(fraud) == 1
            assert summary["open_grievances"] == len(grvs) == 2
            assert summary["total_awcs"] == len(awcs) == 3
            assert summary["active_awcs"] == sum(1 for a in awcs if a["is_active"]) == 2
            assert summary["active_aww"] + summary["active_asha"] + summary["active_supervisors"] == len(staff) == 2
            assert summary["pending_pli_incentives"] == len(pli) == 1
            assert summary["recent_watch_actions"] == len(watch_recent) == 1

            # Per-AWC vs block-wide stock isolation
            s1 = (await client.get(f"/api/v1/stock/summary?awc_id={awc1}", headers=headers)).json()
            assert s1["scope_type"] == "AWC"
            assert s1["scope_id"] == awc1
            assert s1["scope_name"] == f"Parity Centre 1 {tag}"
            assert s1["balances"]["RUTF"] == 45
            assert s1["low_stock_alerts"] == []

            s2 = (await client.get(f"/api/v1/stock/summary?awc_id={awc2}", headers=headers)).json()
            assert s2["scope_type"] == "AWC"
            assert s2["scope_id"] == awc2
            assert s2["balances"]["RUTF"] == 6
            assert {a["item_type"] for a in s2["low_stock_alerts"]} == {"RUTF", "THR", "IFA", "F75_F100", "ORS_ZINC"}

            s_blk = (await client.get("/api/v1/stock/summary", headers=headers)).json()
            assert s_blk["scope_type"] == "BLOCK"
            assert s_blk["scope_id"] == block_id
            assert s_blk["balances"]["RUTF"] == 51

            fc_awc2 = (
                await client.get(f"/api/v1/analytics/supply-forecast?awc_id={awc2}", headers=headers)
            ).json()
            assert len(fc_awc2) == 1
            assert fc_awc2[0]["block_id"] == awc2
            assert next(i for i in fc_awc2[0]["items"] if i["item_code"] == "RUTF")["in_stock"] == 6
    finally:
        async with AsyncSessionLocal() as db:
            await set_system_rls_context(db)
            if ledger_ids:
                await db.execute(delete(StockLedgerEntry).where(StockLedgerEntry.entry_id.in_(ledger_ids)))
            if action_ids:
                await db.execute(delete(CdpoWatchAction).where(CdpoWatchAction.action_id.in_(action_ids)))
            if approval_ids:
                await db.execute(delete(IncentiveApproval).where(IncentiveApproval.approval_id.in_(approval_ids)))
            if ticket_ids:
                await db.execute(delete(GrievanceTicket).where(GrievanceTicket.ticket_id.in_(ticket_ids)))
            if alert_ids:
                await db.execute(
                    delete(HandoverAnticollusionAlert).where(HandoverAnticollusionAlert.alert_id.in_(alert_ids))
                )
            if case_ids:
                await db.execute(delete(CaseRecord).where(CaseRecord.case_id.in_(case_ids)))
            await db.execute(delete(BeneficiaryAuthAccount).where(BeneficiaryAuthAccount.account_id == acc_id))
            await db.execute(delete(Beneficiary).where(Beneficiary.pseudonym_id.in_([pid1, pid2])))
            await db.execute(delete(AwcDirectory).where(AwcDirectory.awc_id.in_([awc1, awc2, awc3])))
            await db.execute(delete(AuthSession).where(AuthSession.user_id.in_([cdpo_uid, aww_uid, asha_uid, sup_uid])))
            await db.execute(delete(User).where(User.user_id.in_([cdpo_uid, aww_uid, asha_uid, sup_uid])))
            await db.commit()
        await engine.dispose()


@pytest.mark.asyncio
async def test_asha_home_visits_strict_centre_isolation() -> None:
    tag = uuid4().hex[:6]
    mpin_hash, mpin_salt = hash_mpin("1111")
    awc1, awc2 = f"AWC-HV1-{tag}", f"AWC-HV2-{tag}"
    lgd1, lgd2 = f"581{tag[:3]}", f"582{tag[:3]}"
    sec1, sec2 = f"SEC-HV1-{tag}", f"SEC-HV2-{tag}"
    blk1, blk2 = f"BLK-HV1-{tag}", f"BLK-HV2-{tag}"
    dist1, dist2 = f"DIST-HV1-{tag}", f"DIST-HV2-{tag}"

    asha1_uid = f"asha1-hv-{tag}"
    asha1_vlg_uid = f"asha1v-hv-{tag}"
    ch1_pid = f"PS-HV1-{tag}"
    ch2_pid = f"PS-HV2-{tag}"
    created_visit_ids: list[str] = []

    try:
        async with AsyncSessionLocal() as db:
            await set_system_rls_context(db)
            for awc_id, lgd, sec, blk, dist, label in (
                (awc1, lgd1, sec1, blk1, dist1, "HV Centre 1"),
                (awc2, lgd2, sec2, blk2, dist2, "HV Centre 2"),
            ):
                db.add(
                    AwcDirectory(
                        awc_id=awc_id,
                        awc_name=f"{label} {tag}",
                        village_lgd_code=lgd,
                        sector_id=sec,
                        block_id=blk,
                        phc_id=f"PHC-{blk}",
                        district_id=dist,
                        is_active=True,
                        created_by="test-hv-iso",
                    )
                )
            for uid, login, awc_id in (
                (asha1_uid, f"asha1_hv_{tag}", awc1),
                (asha1_vlg_uid, f"asha1v_hv_{tag}", None),
            ):
                db.add(
                    User(
                        user_id=uid,
                        phone_or_login=login,
                        mpin_hash=mpin_hash,
                        mpin_salt=mpin_salt,
                        role=Role.ASHA.value,
                        awc_id=awc_id,
                        village_lgd_code=lgd1,
                        sector_id=sec1,
                        block_id=blk1,
                        district_id=dist1,
                        full_name=f"ASHA {uid}",
                        preferred_locale="en",
                        is_active=True,
                    )
                )
            for pid, awc_id, lgd, sec, blk, dist in (
                (ch1_pid, awc1, lgd1, sec1, blk1, dist1),
                (ch2_pid, awc2, lgd2, sec2, blk2, dist2),
            ):
                db.add(
                    Beneficiary(
                        pseudonym_id=pid,
                        source_child_ref=f"REF-{pid}",
                        awc_id=awc_id,
                        village_lgd_code=lgd,
                        sector_id=sec,
                        block_id=blk,
                        district_id=dist,
                        dob=date(2024, 6, 1),
                        sex="F",
                        beneficiary_type="CHILD",
                        status="ACTIVE",
                    )
                )
            await db.commit()

        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://testserver"
        ) as client:
            tok_resp = await client.post(
                "/api/v1/auth/login",
                json={"phone_or_login": f"asha1_hv_{tag}", "mpin": "1111"},
            )
            assert tok_resp.status_code == 200, tok_resp.text
            hdr_asha1 = {"Authorization": f"Bearer {tok_resp.json()['access_token']}"}

            vlg_tok_resp = await client.post(
                "/api/v1/auth/login",
                json={"phone_or_login": f"asha1v_hv_{tag}", "mpin": "1111"},
            )
            assert vlg_tok_resp.status_code == 200, vlg_tok_resp.text
            hdr_asha1_vlg = {"Authorization": f"Bearer {vlg_tok_resp.json()['access_token']}"}

            checklist_ok = {
                "appetite_ok": True,
                "feeding_counselled": True,
                "hygiene_checked": True,
                "followup_scheduled": True,
            }

            # Own AWC write & read succeed
            create_ok = await client.post(
                "/api/v1/aww/home-visits",
                headers=hdr_asha1,
                json={
                    "pseudonym_id": ch1_pid,
                    "checklist_json": checklist_ok,
                    "notes": "SB1 ASHA visit ok",
                },
            )
            assert create_ok.status_code == 200, create_ok.text
            created_visit_ids.append(create_ok.json()["visit_id"])
            assert create_ok.json()["awc_id"] == awc1

            list_ok = await client.get("/api/v1/aww/home-visits", headers=hdr_asha1)
            assert list_ok.status_code == 200, list_ok.text
            assert {v["visit_id"] for v in list_ok.json()} == {created_visit_ids[0]}

            # Cross-AWC / cross-sandbox read & write must return 403
            list_cross = await client.get(
                f"/api/v1/aww/home-visits?awc_id={awc2}",
                headers=hdr_asha1,
            )
            assert list_cross.status_code == 403

            create_cross = await client.post(
                "/api/v1/aww/home-visits",
                headers=hdr_asha1,
                json={
                    "pseudonym_id": ch2_pid,
                    "checklist_json": checklist_ok,
                    "notes": "Cross-sandbox attempt",
                },
            )
            assert create_cross.status_code == 403

            # Village-scoped ASHA (awc_id=None) also blocked on out-of-scope AWC2
            vlg_list_ok = await client.get("/api/v1/aww/home-visits", headers=hdr_asha1_vlg)
            assert vlg_list_ok.status_code == 200, vlg_list_ok.text
            assert all(v["awc_id"] == awc1 for v in vlg_list_ok.json())

            vlg_list_cross = await client.get(
                f"/api/v1/aww/home-visits?awc_id={awc2}",
                headers=hdr_asha1_vlg,
            )
            assert vlg_list_cross.status_code == 403

            vlg_create_cross = await client.post(
                "/api/v1/aww/home-visits",
                headers=hdr_asha1_vlg,
                json={
                    "pseudonym_id": ch2_pid,
                    "checklist_json": checklist_ok,
                    "notes": "Village ASHA cross attempt",
                },
            )
            assert vlg_create_cross.status_code == 403
    finally:
        async with AsyncSessionLocal() as db:
            await set_system_rls_context(db)
            if created_visit_ids:
                await db.execute(delete(HomeVisit).where(HomeVisit.visit_id.in_(created_visit_ids)))
            await db.execute(delete(Beneficiary).where(Beneficiary.pseudonym_id.in_([ch1_pid, ch2_pid])))
            await db.execute(delete(AwcDirectory).where(AwcDirectory.awc_id.in_([awc1, awc2])))
            await db.execute(
                delete(AuthSession).where(AuthSession.user_id.in_([asha1_uid, asha1_vlg_uid]))
            )
            await db.execute(delete(User).where(User.user_id.in_([asha1_uid, asha1_vlg_uid])))
            await db.commit()
        await engine.dispose()


