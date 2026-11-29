from datetime import datetime, timedelta, timezone
from uuid import uuid4
from httpx import ASGITransport, AsyncClient
import pytest
from sqlalchemy import delete, select, text

from app.auth.models import AuthSession, User
from app.auth.security import hash_mpin
from app.identity.models import Beneficiary, BeneficiaryPii, CaseRecord, ConsentGrant
from app.main import app
from app.shared.auth_stub import set_system_rls_context
from app.shared.clock import get_now
from app.shared.db import AsyncSessionLocal
from app.shared.enums import CareLevel, CaseStatus, ClinicalFlag, Role


async def _seed_consent_users(prefix: str) -> dict[str, dict[str, str]]:
    specs = [
        ("aww", Role.AWW, "AWC-GDC-001", None),
        ("phc", Role.PHC_MO, None, "PHC-GDC-01"),
    ]
    created: dict[str, dict[str, str]] = {}
    async with AsyncSessionLocal() as db:
        await set_system_rls_context(db)
        for key, role, awc, phc in specs:
            uid = f"{prefix}-user-{key}"
            login = f"{prefix}-{key}"
            mpin = "1357"
            mpin_hash, mpin_salt = hash_mpin(mpin)
            db.add(
                User(
                    user_id=uid,
                    phone_or_login=login,
                    mpin_hash=mpin_hash,
                    mpin_salt=mpin_salt,
                    role=role.value,
                    awc_id=awc,
                    phc_id=phc,
                    preferred_locale="mr",
                    is_active=True,
                )
            )
            created[key] = {"user_id": uid, "login": login, "mpin": mpin}
        await db.commit()
    return created


async def _cleanup_consent_data(
    user_ids: list[str],
    pseudonym_ids: list[str],
    case_ids: list[str],
) -> None:
    async with AsyncSessionLocal() as db:
        await set_system_rls_context(db)
        if case_ids:
            await db.execute(delete(CaseRecord).where(CaseRecord.case_id.in_(case_ids)))
        if pseudonym_ids:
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
async def test_identity_mint_abha_optional_dedup_and_pii_encryption_at_rest() -> None:
    prefix = f"mint-{uuid4().hex[:6]}"
    users = await _seed_consent_users(prefix)
    user_ids = [u["user_id"] for u in users.values()]
    pseudonym_ids: list[str] = []

    try:
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://testserver"
        ) as client:
            login_resp = await client.post(
                "/api/v1/auth/login",
                json={"phone_or_login": users["aww"]["login"], "mpin": users["aww"]["mpin"]},
            )
            headers = {"Authorization": f"Bearer {login_resp.json()['access_token']}"}

            # 1. Mint WITHOUT abha_raw must succeed
            no_abha = await client.post(
                "/api/v1/identity/mint",
                headers=headers,
                json={
                    "source_child_ref": f"{prefix}-NO-ABHA",
                    "awc_id": "AWC-GDC-001",
                    "village_lgd_code": "538401",
                    "sector_id": "GDC-SEC-01",
                    "block_id": "GDC-BLK-01",
                    "district_id": "GDC",
                    "sex": "F",
                    "dob": "2025-01-20",
                    "child_name": "Aarohi Plaintext Check",
                    "mother_name": "Savita Koram",
                    "guardian_phone": "+919800112233",
                },
            )
            assert no_abha.status_code == 200
            assert no_abha.json()["created_new"] is True
            pid_no_abha = no_abha.json()["pseudonym_id"]
            pseudonym_ids.append(pid_no_abha)

            # Assert child_name_enc in raw PostgreSQL does not contain plaintext
            async with AsyncSessionLocal() as db:
                await set_system_rls_context(db)
                raw_row = (
                    await db.execute(
                        text(
                            "SELECT child_name_enc, mother_name_enc, phonetic_surname "
                            "FROM pii_vault.beneficiary_pii WHERE pseudonym_id = :pid"
                        ),
                        {"pid": pid_no_abha},
                    )
                ).one()
                assert b"Aarohi" not in bytes(raw_row.child_name_enc)
                assert b"Savita" not in bytes(raw_row.mother_name_enc)
                assert raw_row.phonetic_surname == "K650"

            # 2. Mint WITH abha_raw must deduplicate across formatted variants via abha_hmac_token
            abha_digits = f"91{int(uuid4().hex[:12], 16) % 10**12:012d}"
            abha_hyphenated = f"{abha_digits[:2]}-{abha_digits[2:6]}-{abha_digits[6:10]}-{abha_digits[10:]}"
            abha_spaced = f"{abha_digits[:2]} {abha_digits[2:6]} {abha_digits[6:10]} {abha_digits[10:]}"

            abha_first = await client.post(
                "/api/v1/identity/mint",
                headers=headers,
                json={
                    "source_child_ref": f"{prefix}-ABHA-1",
                    "awc_id": "AWC-GDC-001",
                    "village_lgd_code": "538401",
                    "sector_id": "GDC-SEC-01",
                    "block_id": "GDC-BLK-01",
                    "district_id": "GDC",
                    "sex": "M",
                    "dob": "2025-03-15",
                    "child_name": "Arjun Kumre",
                    "mother_name": "Manda Kumre",
                    "abha_raw": abha_hyphenated,
                },
            )
            assert abha_first.status_code == 200
            assert abha_first.json()["created_new"] is True
            pid_abha = abha_first.json()["pseudonym_id"]
            pseudonym_ids.append(pid_abha)

            abha_dup = await client.post(
                "/api/v1/identity/mint",
                headers=headers,
                json={
                    "source_child_ref": f"{prefix}-ABHA-DIFFERENT-REF",
                    "awc_id": "AWC-GDC-001",
                    "village_lgd_code": "538401",
                    "sector_id": "GDC-SEC-01",
                    "block_id": "GDC-BLK-01",
                    "district_id": "GDC",
                    "sex": "M",
                    "dob": "2025-03-15",
                    "child_name": "Arjun Kumre",
                    "mother_name": "Manda Kumre",
                    "abha_raw": abha_spaced,
                },
            )
            assert abha_dup.status_code == 200
            assert abha_dup.json()["created_new"] is False
            assert abha_dup.json()["pseudonym_id"] == pid_abha
    finally:
        await _cleanup_consent_data(user_ids, pseudonym_ids, [])


@pytest.mark.asyncio
async def test_otp_offline_witness_and_immediate_revocation() -> None:
    prefix = f"cns-{uuid4().hex[:6]}"
    users = await _seed_consent_users(prefix)
    user_ids = [u["user_id"] for u in users.values()]
    pseudonym_ids: list[str] = []
    case_ids: list[str] = []

    try:
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://testserver"
        ) as client:
            aww_login = await client.post(
                "/api/v1/auth/login",
                json={"phone_or_login": users["aww"]["login"], "mpin": users["aww"]["mpin"]},
            )
            aww_headers = {"Authorization": f"Bearer {aww_login.json()['access_token']}"}

            phc_login = await client.post(
                "/api/v1/auth/login",
                json={"phone_or_login": users["phc"]["login"], "mpin": users["phc"]["mpin"]},
            )
            phc_headers = {"Authorization": f"Bearer {phc_login.json()['access_token']}"}

            mint_resp = await client.post(
                "/api/v1/identity/mint",
                headers=aww_headers,
                json={
                    "source_child_ref": f"{prefix}-CHILD",
                    "awc_id": "AWC-GDC-001",
                    "village_lgd_code": "538401",
                    "sector_id": "GDC-SEC-01",
                    "block_id": "GDC-BLK-01",
                    "district_id": "GDC",
                    "sex": "F",
                    "dob": "2025-02-02",
                    "child_name": "Pranali Tekam",
                    "mother_name": "Gita Tekam",
                    "guardian_phone": "+919811223344",
                },
            )
            pid = mint_resp.json()["pseudonym_id"]
            pseudonym_ids.append(pid)

            case_id = f"CASE-{prefix}-PHC"
            case_ids.append(case_id)
            async with AsyncSessionLocal() as db:
                await set_system_rls_context(db)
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
                        owner_user_id=users["phc"]["user_id"],
                        owner_role=Role.PHC_MO.value,
                        sla_due_at=get_now() + timedelta(hours=12),
                        admission_weight_kg=6.1,
                        target_weight_kg=7.3,
                    )
                )
                await db.commit()

            # Channel A: OTP consent flow (wrong OTP -> 400, valid OTP -> 200 ACTIVE)
            init_resp = await client.post(
                "/api/v1/consent/initiate-otp",
                headers=aww_headers,
                json={
                    "pseudonym_id": pid,
                    "phc_referral_sharing": True,
                    "abdm_record_sync": False,
                    "sms_notifications": True,
                    "locale": "mr",
                    "notice_version": "DPDP-2025-v1",
                },
            )
            assert init_resp.status_code == 200
            otp = init_resp.json()["debug_otp"]
            assert otp is not None and len(otp) == 6
            wrong_otp = "000000" if otp != "000000" else "111111"

            bad_verify = await client.post(
                "/api/v1/consent/verify",
                headers=aww_headers,
                json={"pseudonym_id": pid, "otp": wrong_otp},
            )
            assert bad_verify.status_code == 400

            good_verify = await client.post(
                "/api/v1/consent/verify",
                headers=aww_headers,
                json={"pseudonym_id": pid, "otp": otp},
            )
            assert good_verify.status_code == 200
            otp_grant = good_verify.json()
            assert otp_grant["status"] == "ACTIVE"
            assert otp_grant["channel"] == "MOTHER_OTP"
            assert otp_grant["phc_referral_sharing"] is True

            # Channel B: Offline AWW Witnessed consent flow (supersedes previous ACTIVE)
            witness_resp = await client.post(
                "/api/v1/consent/offline-witness",
                headers=aww_headers,
                json={
                    "pseudonym_id": pid,
                    "phc_referral_sharing": True,
                    "abdm_record_sync": True,
                    "sms_notifications": True,
                    "locale": "mr",
                    "notice_version": "DPDP-2025-v1",
                    "verbal_affirmation": True,
                    "signature_payload_b64": "d2l0bmVzcy1zaWduYXR1cmU=",
                    "witness_name": "ASHA Kamal",
                    "captured_at_device_utc": datetime.now(timezone.utc).isoformat(),
                },
            )
            assert witness_resp.status_code == 200
            active_grant = witness_resp.json()
            assert active_grant["status"] == "ACTIVE"
            assert active_grant["channel"] == "AWW_WITNESSED_OFFLINE"
            consent_id = active_grant["consent_id"]

            # PHC_MO fetches child & case -> consented clinical/PII fields visible
            phc_ben_before = await client.get(
                f"/api/v1/identity/beneficiaries/{pid}", headers=phc_headers
            )
            assert phc_ben_before.status_code == 200
            assert phc_ben_before.json()["consent_active"] is True
            assert phc_ben_before.json()["child_name"] == "Pranali Tekam"

            phc_case_before = await client.get(
                f"/api/v1/cases/{case_id}", headers=phc_headers
            )
            assert phc_case_before.status_code == 200
            assert phc_case_before.json()["consent_active"] is True
            assert phc_case_before.json()["tier1_primary_flag"] == "SAM_COMPLICATED"
            assert phc_case_before.json()["child_name"] == "Pranali Tekam"

            # Revoke consent -> immediate zero-cache redaction on next PHC_MO GET
            revoke_resp = await client.post(
                f"/api/v1/consent/{consent_id}/revoke", headers=aww_headers
            )
            assert revoke_resp.status_code == 200
            assert revoke_resp.json()["status"] == "REVOKED"
            assert revoke_resp.json()["revoked_at"] is not None

            phc_ben_after = await client.get(
                f"/api/v1/identity/beneficiaries/{pid}", headers=phc_headers
            )
            assert phc_ben_after.status_code == 200
            ben_after_json = phc_ben_after.json()
            assert ben_after_json["consent_active"] is False
            assert ben_after_json["child_name"] is None
            assert ben_after_json["mother_name"] is None
            assert ben_after_json["guardian_phone"] is None
            assert ben_after_json["clinical_summary"] == "REDACTED"

            phc_case_after = await client.get(
                f"/api/v1/cases/{case_id}", headers=phc_headers
            )
            assert phc_case_after.status_code == 200
            case_after_json = phc_case_after.json()
            assert case_after_json["consent_active"] is False
            assert case_after_json["child_name"] is None
            assert case_after_json["mother_name"] is None
            assert case_after_json["tier1_primary_flag"] == "REDACTED"
            assert case_after_json["care_level"] == "REDACTED"
            assert case_after_json["admission_weight_kg"] is None

            # Verify consent history endpoint & audit_log trail remain intact
            hist_resp = await client.get(
                f"/api/v1/consent/{pid}", headers=aww_headers
            )
            assert hist_resp.status_code == 200
            assert hist_resp.json()["active_consent"] is None
            assert len(hist_resp.json()["history"]) == 2

            async with AsyncSessionLocal() as db:
                await set_system_rls_context(db)
                audit_actions = (
                    await db.execute(
                        text(
                            "SELECT action FROM clinical_core.audit_log "
                            "WHERE target_id = :cid ORDER BY seq_id ASC"
                        ),
                        {"cid": consent_id},
                    )
                ).scalars().all()
                assert "CONSENT_GRANTED" in audit_actions
                assert "CONSENT_REVOKED" in audit_actions
    finally:
        await _cleanup_consent_data(user_ids, pseudonym_ids, case_ids)
