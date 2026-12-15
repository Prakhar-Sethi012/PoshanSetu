from __future__ import annotations

from datetime import date, timedelta
from uuid import uuid4

from httpx import ASGITransport, AsyncClient
import pytest
import pytest_asyncio
from sqlalchemy import delete, text

from app.asha.models import VhsndMobilization
from app.auth.models import AuthSession, OtpChallenge, SyncProcessedEvent, User
from app.auth.security import hash_mpin
from app.beneficiary.models import BeneficiaryAuthAccount, HouseholdMember
from app.beneficiary.service import _hmac_phone
from app.cases.models import CaseEvent, CaseRecord, MeasurementReadOnly
from app.cdpo.models import AwcDirectory
from app.core.rate_limit import reset_rate_limits
from app.handovers.models import HandoverEvent
from app.identity.crypto import encrypt_pii
from app.identity.models import Beneficiary, BeneficiaryPii, ConsentGrant, GuardianContact
from app.main import app
from app.oversight.models import SupervisionVisit
from app.shared.auth_stub import set_system_rls_context
from app.shared.clock import get_now
from app.shared.db import AsyncSessionLocal, engine
from app.shared.enums import CareLevel, CaseStatus, ClinicalFlag, Role


@pytest_asyncio.fixture(autouse=True)
async def _dispose_pool():
    await engine.dispose()
    yield
    await engine.dispose()


async def _cleanup_bugfix_fixtures(
    *,
    tag: str,
    user_ids: list[str],
    account_ids: list[str],
    pids: list[str],
    awc_ids: list[str],
    case_ids: list[str],
    mobilization_ids: list[str],
) -> None:
    await reset_rate_limits()
    async with AsyncSessionLocal() as db:
        await set_system_rls_context(db)
        if mobilization_ids:
            await db.execute(
                delete(VhsndMobilization).where(
                    VhsndMobilization.mobilization_id.in_(mobilization_ids)
                )
            )
        if pids:
            await db.execute(
                delete(OtpChallenge).where(OtpChallenge.beneficiary_id.in_(pids))
            )
            await db.execute(
                delete(ConsentGrant).where(ConsentGrant.pseudonym_id.in_(pids))
            )
            await db.execute(
                delete(HandoverEvent).where(HandoverEvent.pseudonym_id.in_(pids))
            )
            await db.execute(
                text(
                    "DELETE FROM clinical_core.clinical_evaluations WHERE pseudonym_id = ANY(:pids)"
                ),
                {"pids": pids},
            )
            await db.execute(
                text(
                    "DELETE FROM clinical_core.ml_risk_scores WHERE pseudonym_id = ANY(:pids)"
                ),
                {"pids": pids},
            )
            await db.execute(
                text(
                    "DELETE FROM clinical_core.quality_flags qf USING clinical_core.measurements m "
                    "WHERE qf.measurement_id = m.measurement_id AND m.pseudonym_id = ANY(:pids)"
                ),
                {"pids": pids},
            )
            await db.execute(
                delete(CaseEvent).where(
                    CaseEvent.case_id.in_(
                        text("SELECT case_id FROM clinical_core.cases WHERE pseudonym_id = ANY(:pids)")
                    )
                )
                if False
                else text(
                    "DELETE FROM clinical_core.case_events ce USING clinical_core.cases c "
                    "WHERE ce.case_id = c.case_id AND c.pseudonym_id = ANY(:pids)"
                ),
                {"pids": pids},
            )
            await db.execute(
                delete(CaseRecord).where(CaseRecord.pseudonym_id.in_(pids))
            )
            await db.execute(
                delete(MeasurementReadOnly).where(
                    MeasurementReadOnly.pseudonym_id.in_(pids)
                )
            )
            await db.execute(
                delete(HouseholdMember).where(HouseholdMember.pseudonym_id.in_(pids))
            )
            await db.execute(
                delete(GuardianContact).where(GuardianContact.pseudonym_id.in_(pids))
            )
            await db.execute(
                delete(BeneficiaryPii).where(BeneficiaryPii.pseudonym_id.in_(pids))
            )
            await db.execute(
                delete(Beneficiary).where(Beneficiary.pseudonym_id.in_(pids))
            )
        if case_ids:
            await db.execute(delete(CaseRecord).where(CaseRecord.case_id.in_(case_ids)))
        if awc_ids:
            await db.execute(
                delete(SupervisionVisit).where(SupervisionVisit.awc_id.in_(awc_ids))
            )
            await db.execute(
                delete(AwcDirectory).where(AwcDirectory.awc_id.in_(awc_ids))
            )
        if account_ids:
            await db.execute(
                delete(BeneficiaryAuthAccount).where(
                    BeneficiaryAuthAccount.account_id.in_(account_ids)
                )
            )
        if user_ids:
            await db.execute(
                delete(SyncProcessedEvent).where(SyncProcessedEvent.user_id.in_(user_ids))
            )
            await db.execute(
                delete(AuthSession).where(AuthSession.user_id.in_(user_ids))
            )
            await db.execute(
                delete(OtpChallenge).where(OtpChallenge.ref_id.in_(user_ids))
            )
            await db.execute(delete(User).where(User.user_id.in_(user_ids)))
        await db.execute(
            delete(OtpChallenge).where(OtpChallenge.ref_id.like(f"%{tag}%"))
        )
        await db.commit()


@pytest.mark.asyncio
async def test_live_bugfixes_end_to_end(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("AUTH_STUB_MODE", "false")
    monkeypatch.setenv("ENV", "demo")
    monkeypatch.setenv("MOCK_SMS", "true")
    monkeypatch.setenv("STAGING_MASTER_OTP", "654321")
    await reset_rate_limits()

    tag = uuid4().hex[:6]
    dist_id = f"DIST-BF-{tag}"
    blk_id = f"BLK-BF-{tag}"
    phc_id = f"PHC-BF-{tag}"
    sec_id = f"SEC-BF-{tag}"
    awc1 = f"AWC-BF1-{tag}"
    awc2 = f"AWC-BF2-{tag}"
    lgd1 = f"598{tag[:3]}"

    aww_id = f"bf-aww-{tag}"
    asha_id = f"bf-asha-{tag}"
    sup_id = f"bf-sup-{tag}"
    doc_id = f"bf-doc-{tag}"
    cdpo_id = f"bf-cdpo-{tag}"
    aww_phone = f"98111{int(tag, 16) % 100000:05d}"
    fam_a_phone = f"98222{int(tag, 16) % 100000:05d}"
    fam_b_phone = f"98333{int(tag, 16) % 100000:05d}"
    fam_a_acc = f"ACC-BFA-{tag}"
    fam_b_acc = f"ACC-BFB-{tag}"

    pid_a = f"PS-BFA-{tag}".upper()
    pid_b = f"PS-BFB-{tag}".upper()
    pid_nrc = f"PS-BFN-{tag}".upper()
    case_rem = f"CASE-BFREM-{tag}".upper()
    case_ewarn = f"CASE-BFEW-{tag}".upper()
    case_nrc = f"CASE-BFNRC-{tag}".upper()
    mob_id = f"VHSND-BF-{tag}".upper()
    consent_id = f"CNS-BF-{tag}".upper()

    mpin_hash, mpin_salt = hash_mpin("1111")
    now = get_now()
    today = now.date()

    user_ids = [aww_id, asha_id, sup_id, doc_id, cdpo_id]
    account_ids = [fam_a_acc, fam_b_acc]
    pids = [pid_a, pid_b, pid_nrc]
    awc_ids = [awc1, awc2]
    case_ids = [case_rem, case_ewarn, case_nrc]
    mobilization_ids = [mob_id]

    try:
        async with AsyncSessionLocal() as db:
            await set_system_rls_context(db)
            for awc_code, name in ((awc1, "BF Centre 1"), (awc2, "BF Centre 2")):
                db.add(
                    AwcDirectory(
                        awc_id=awc_code,
                        awc_name=name,
                        village_lgd_code=lgd1,
                        sector_id=sec_id,
                        block_id=blk_id,
                        phc_id=phc_id,
                        district_id=dist_id,
                        is_active=True,
                        created_by=cdpo_id,
                    )
                )
            for uid, role, login, u_awc, u_lgd, u_sec, u_phc, mobile in (
                (aww_id, Role.AWW, f"aww_{tag}", awc1, lgd1, sec_id, None, aww_phone),
                (asha_id, Role.ASHA, f"asha_{tag}", awc1, lgd1, sec_id, None, f"98444{int(tag, 16) % 100000:05d}"),
                (sup_id, Role.SUPERVISOR, f"sup_{tag}", None, None, sec_id, None, f"98555{int(tag, 16) % 100000:05d}"),
                (doc_id, Role.PHC_MO, f"doc_{tag}", None, None, None, phc_id, f"98666{int(tag, 16) % 100000:05d}"),
                (cdpo_id, Role.CDPO, f"cdpo_{tag}", None, None, None, None, f"98777{int(tag, 16) % 100000:05d}"),
            ):
                db.add(
                    User(
                        user_id=uid,
                        phone_or_login=login,
                        mpin_hash=mpin_hash,
                        mpin_salt=mpin_salt,
                        role=role.value,
                        awc_id=u_awc,
                        village_lgd_code=u_lgd,
                        sector_id=u_sec,
                        block_id=blk_id,
                        phc_id=u_phc,
                        district_id=dist_id,
                        preferred_locale="en",
                        is_active=True,
                        full_name=f"Officer {uid}",
                        mobile_phone=mobile,
                    )
                )

            for acc_id, phone in ((fam_a_acc, fam_a_phone), (fam_b_acc, fam_b_phone)):
                db.add(
                    BeneficiaryAuthAccount(
                        account_id=acc_id,
                        phone_hmac=_hmac_phone(phone),
                        phone_enc=encrypt_pii(phone),
                        phone_last4=phone[-4:],
                        mpin_hash=mpin_hash,
                        mpin_salt=mpin_salt,
                        preferred_locale="en",
                        sms_prefs_json={"ration_reminders": True},
                    )
                )
            await db.flush()

            for pid, child_name, phone in (
                (pid_a, "Child Alpha", fam_a_phone),
                (pid_b, "Child Beta", fam_b_phone),
                (pid_nrc, "Child Gamma", fam_b_phone),
            ):
                db.add(
                    Beneficiary(
                        pseudonym_id=pid,
                        source_child_ref=f"SRC-{pid}",
                        awc_id=awc1,
                        village_lgd_code=lgd1,
                        sector_id=sec_id,
                        block_id=blk_id,
                        district_id=dist_id,
                        sex="F",
                        dob=today - timedelta(days=720),
                        beneficiary_type="CHILD",
                    )
                )
                db.add(
                    BeneficiaryPii(
                        pseudonym_id=pid,
                        child_name_enc=encrypt_pii(child_name).encode("utf-8"),
                        mother_name_enc=encrypt_pii("Mother Name").encode("utf-8"),
                        dob_enc=encrypt_pii((today - timedelta(days=720)).isoformat()).encode("utf-8"),
                        village_lgd_code=lgd1,
                        dob_year=(today - timedelta(days=720)).year,
                    )
                )
                db.add(
                    GuardianContact(
                        contact_id=f"GC-{pid}",
                        pseudonym_id=pid,
                        phone_enc=encrypt_pii(phone).encode("utf-8"),
                        phone_last4=phone[-4:],
                        preferred_locale="en",
                    )
                )
            await db.flush()

            db.add(
                HouseholdMember(
                    link_id=f"HM-A-{tag}",
                    account_id=fam_a_acc,
                    pseudonym_id=pid_a,
                    relation="CHILD",
                    category="CHILD",
                )
            )
            db.add(
                HouseholdMember(
                    link_id=f"HM-B-{tag}",
                    account_id=fam_b_acc,
                    pseudonym_id=pid_b,
                    relation="CHILD",
                    category="CHILD",
                )
            )

            # Valid recovery measurement for pid_b
            meas_id = f"MEAS-BF-{tag}"
            db.add(
                MeasurementReadOnly(
                    measurement_id=meas_id,
                    pseudonym_id=pid_b,
                    awc_id=awc1,
                    measurement_date=today - timedelta(days=1),
                    ingested_at=now - timedelta(days=1),
                    weight_kg=11.0,
                    height_cm=84.0,
                    posture="STANDING",
                    muac_cm=13.5,
                    whz=-0.5,
                    quality_status="VALID",
                    source="AWW_APP",
                    recorded_by_user_id=aww_id,
                    recorded_by_role="AWW",
                )
            )

            # Cases: PENDING_REMEASURE (pid_a), IN_FOLLOWUP MAM (pid_b), IN_NRC_CARE (pid_nrc)
            db.add(
                CaseRecord(
                    case_id=case_rem,
                    pseudonym_id=pid_a,
                    awc_id=awc1,
                    village_lgd_code=lgd1,
                    sector_id=sec_id,
                    block_id=blk_id,
                    phc_id=phc_id,
                    status=CaseStatus.PENDING_REMEASURE.value,
                    tier1_primary_flag=ClinicalFlag.NORMAL.value,
                    care_level=CareLevel.ROUTINE_AWC.value,
                    owner_user_id=aww_id,
                    owner_role=Role.AWW.value,
                    sla_due_at=now + timedelta(days=5),
                    escalation_level=0,
                )
            )
            db.add(
                CaseRecord(
                    case_id=case_ewarn,
                    pseudonym_id=pid_b,
                    awc_id=awc1,
                    village_lgd_code=lgd1,
                    sector_id=sec_id,
                    block_id=blk_id,
                    phc_id=phc_id,
                    status=CaseStatus.IN_FOLLOWUP.value,
                    tier1_primary_flag=ClinicalFlag.MAM.value,
                    care_level=CareLevel.ROUTINE_AWC.value,
                    owner_user_id=asha_id,
                    owner_role=Role.ASHA.value,
                    sla_due_at=now + timedelta(days=3),
                    escalation_level=0,
                    admission_weight_kg=8.0,
                )
            )
            db.add(
                CaseRecord(
                    case_id=case_nrc,
                    pseudonym_id=pid_nrc,
                    awc_id=awc1,
                    village_lgd_code=lgd1,
                    sector_id=sec_id,
                    block_id=blk_id,
                    phc_id=phc_id,
                    status=CaseStatus.IN_NRC_CARE.value,
                    tier1_primary_flag=ClinicalFlag.SAM_COMPLICATED.value,
                    care_level=CareLevel.EXPRESS_LANE_NRC.value,
                    is_express_lane=True,
                    owner_user_id=doc_id,
                    owner_role=Role.PHC_MO.value,
                    sla_due_at=now + timedelta(days=5),
                    escalation_level=0,
                )
            )

            db.add(
                ConsentGrant(
                    consent_id=consent_id,
                    pseudonym_id=pid_a,
                    phc_referral_sharing=True,
                    abdm_record_sync=False,
                    sms_notifications=True,
                    channel="DIGITAL_OTP",
                    notice_version="DPDP-2025-v1",
                    locale="en",
                    status="ACTIVE",
                    granted_at=now - timedelta(days=1),
                    retention_expires_at=now + timedelta(days=365),
                    aww_user_id=aww_id,
                )
            )

            db.add(
                VhsndMobilization(
                    mobilization_id=mob_id,
                    session_month=today.strftime("%Y-%m"),
                    awc_id=awc1,
                    village_lgd_code=lgd1,
                    pseudonym_id=pid_a,
                    due_category="IMMUNIZATION_DUE",
                    due_detail="MR-1 due",
                    mobilized=False,
                )
            )
            await db.commit()

        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://testserver"
        ) as client:
            # --- 1. Forgot MPIN -> Reset MPIN -> Next Login (Staff + Beneficiary) ---
            init_staff = await client.post(
                "/api/v1/auth/forgot-mpin/initiate",
                json={"phone_or_login": f"+91 {aww_phone}"},
            )
            assert init_staff.status_code == 200
            staff_otp = init_staff.json()["debug_otp"]
            reset_staff = await client.post(
                "/api/v1/auth/reset-mpin",
                json={"phone_or_login": aww_phone, "otp": staff_otp, "new_mpin": "2580"},
            )
            assert reset_staff.status_code == 200
            old_login = await client.post(
                "/api/v1/auth/login",
                json={"phone_or_login": f"aww_{tag}", "mpin": "1111"},
            )
            assert old_login.status_code == 401
            new_login = await client.post(
                "/api/v1/auth/login",
                json={"phone_or_login": f"+91 {aww_phone}", "mpin": "2580"},
            )
            assert new_login.status_code == 200
            aww_hdr = {"Authorization": f"Bearer {new_login.json()['access_token']}"}

            # Beneficiary forgot/reset MPIN
            init_fam = await client.post(
                "/api/v1/beneficiary/auth/forgot-mpin/initiate",
                json={"phone": fam_a_phone},
            )
            assert init_fam.status_code == 200
            fam_otp = init_fam.json()["debug_otp"]
            reset_fam = await client.post(
                "/api/v1/beneficiary/auth/reset-mpin",
                json={"phone": fam_a_phone, "otp": fam_otp, "new_mpin": "3690"},
            )
            assert reset_fam.status_code == 200
            assert (
                await client.post(
                    "/api/v1/beneficiary/auth/login",
                    json={"phone": fam_a_phone, "mpin": "1111"},
                )
            ).status_code == 401
            fam_a_login = await client.post(
                "/api/v1/beneficiary/auth/login",
                json={"phone": fam_a_phone, "mpin": "3690"},
            )
            assert fam_a_login.status_code == 200
            fam_a_hdr = {"Authorization": f"Bearer {fam_a_login.json()['access_token']}"}

            # --- 2. Profile Mobile Number Accuracy ---
            me_staff = await client.get("/api/v1/auth/me", headers=aww_hdr)
            assert me_staff.status_code == 200
            assert me_staff.json()["mobile_phone"] == aww_phone

            me_fam = await client.get("/api/v1/beneficiary/me", headers=fam_a_hdr)
            assert me_fam.status_code == 200
            assert me_fam.json()["mobile_phone"] == fam_a_phone
            assert me_fam.json()["primary_awc_id"] == awc1
            assert me_fam.json()["primary_awc_name"] == "BF Centre 1"
            assert me_fam.json()["primary_worker_name"] == f"Officer {aww_id}"
            assert me_fam.json()["members"][0]["pseudonym_id"] == pid_a

            dash_fam = await client.get("/api/v1/beneficiary/dashboard", headers=fam_a_hdr)
            assert dash_fam.status_code == 200
            assert len(dash_fam.json()["members"]) == 1
            assert dash_fam.json()["members"][0]["pseudonym_id"] == pid_a
            assert dash_fam.json()["members"][0]["awc_id"] == awc1
            assert dash_fam.json()["members"][0]["awc_name"] == "BF Centre 1"
            assert dash_fam.json()["members"][0]["worker_name"] == f"Officer {aww_id}"

            # Login other roles for remaining tests
            role_headers: dict[str, dict[str, str]] = {"AWW": aww_hdr}
            for r_key, login_id in (
                ("ASHA", f"asha_{tag}"),
                ("SUPERVISOR", f"sup_{tag}"),
                ("PHC_MO", f"doc_{tag}"),
                ("CDPO", f"cdpo_{tag}"),
            ):
                r_res = await client.post(
                    "/api/v1/auth/login", json={"phone_or_login": login_id, "mpin": "1111"}
                )
                assert r_res.status_code == 200
                role_headers[r_key] = {"Authorization": f"Bearer {r_res.json()['access_token']}"}

            # --- 3. Strict Family Ownership on active-otp & 6. No-QR Ration Flow ---
            # Initiate no-QR ration handover for Family B's child (same AWC as Family A)
            ho_b = await client.post(
                "/api/v1/handovers/initiate",
                headers=aww_hdr,
                json={
                    "pseudonym_id": pid_b,
                    "awc_id": awc1,
                    "item_type": "THR_ENERGIZED_MIX",
                    "child_qr_present": False,
                    "no_qr_reason": "CARD_FORGOTTEN",
                },
            )
            assert ho_b.status_code == 200
            ho_b_id = ho_b.json()["handover_id"]
            ho_b_otp = ho_b.json()["debug_otp"]

            # Family A MUST NOT see Family B's OTP even though both share AWC-BF1
            fam_a_otps = await client.get("/api/v1/beneficiary/active-otp", headers=fam_a_hdr)
            assert fam_a_otps.status_code == 200
            assert fam_a_otps.json() == []

            # Confirm no-QR handover via OTP (without any QR!)
            confirm_b = await client.post(
                f"/api/v1/handovers/{ho_b_id}/confirm-otp",
                headers=aww_hdr,
                json={"otp": ho_b_otp},
            )
            assert confirm_b.status_code == 200
            assert confirm_b.json()["status"] == "VERIFIED_COMPLETED"

            # Initiate another no-QR handover for pid_b and verify ASHA Co-Sign succeeds
            ho_b2 = await client.post(
                "/api/v1/handovers/initiate",
                headers=aww_hdr,
                json={
                    "pseudonym_id": pid_b,
                    "awc_id": awc1,
                    "item_type": "THR_ENERGIZED_MIX",
                    "child_qr_present": False,
                    "no_qr_reason": "NOT_ISSUED_YET",
                },
            )
            assert ho_b2.status_code == 200
            cosign_b2 = await client.post(
                "/api/v1/handovers/asha-cosign",
                headers=role_headers["ASHA"],
                json={
                    "handover_id": ho_b2.json()["handover_id"],
                    "child_qr_present": False,
                    "no_qr_reason": "NOT_ISSUED_YET",
                    "notes": "Confirmed without QR at home",
                },
            )
            assert cosign_b2.status_code == 200
            assert cosign_b2.json()["status"] == "VERIFIED_BY_ASHA_COSIGN"

            # --- 4. UIP Immunization 404 fix across ALL authorized roles ---
            for role_name, hdr in (
                *role_headers.items(),
                ("BENEFICIARY_A", fam_a_hdr),
            ):
                imm_res = await client.get(
                    f"/api/v1/immunizations/beneficiaries/{pid_a}", headers=hdr
                )
                assert imm_res.status_code == 200, f"{role_name} got {imm_res.status_code}: {imm_res.text}"
                assert imm_res.json()["pseudonym_id"] == pid_a
                assert imm_res.json()["records"] == []

            # Family A must still get 404 on unrelated pid_b
            assert (
                await client.get(
                    f"/api/v1/immunizations/beneficiaries/{pid_b}", headers=fam_a_hdr
                )
            ).status_code == 404

            # --- 5. AWW Measurement submission resolves PENDING_REMEASURE ---
            sync_meas = await client.post(
                "/api/v1/sync/outbox",
                headers=aww_hdr,
                json={
                    "events": [
                        {
                            "client_event_id": str(uuid4()),
                            "event_type": "MEASUREMENT_REMEASURE",
                            "captured_at_device_utc": now.isoformat(),
                            "payload": {
                                "pseudonym_id": pid_a,
                                "measurement_date": today.isoformat(),
                                "weight_kg": 11.4,
                                "height_cm": 85.0,
                                "posture": "STANDING",
                                "muac_cm": 14.0,
                                "oedema_grade": "NONE",
                                "feeding_difficulty_flag": False,
                                "danger_signs": [],
                                "appetite_test_passed": True,
                            },
                        }
                    ]
                },
            )
            assert sync_meas.status_code == 200
            assert sync_meas.json()["results"][0]["status"] == "APPLIED"
            rem_case_after = await client.get(f"/api/v1/cases/{case_rem}", headers=aww_hdr)
            assert rem_case_after.status_code == 200
            assert rem_case_after.json()["status"] == "CLOSED_FALSE_POSITIVE"

            # Also verify POST /api/v1/measurements direct endpoint returns 201
            direct_meas = await client.post(
                "/api/v1/measurements",
                headers=aww_hdr,
                json={
                    "pseudonym_id": pid_a,
                    "measurement_date": today.isoformat(),
                    "weight_kg": 11.5,
                    "height_cm": 85.5,
                    "posture": "STANDING",
                    "muac_cm": 14.1,
                    "oedema_grade": "NONE",
                    "feeding_difficulty_flag": False,
                },
            )
            assert direct_meas.status_code == 201

            # --- 7. Supervisor Workers fallback + Centre Visit Persistence ---
            workers_awc2 = await client.get(
                f"/api/v1/oversight/centre-workers?awc_id={awc2}",
                headers=role_headers["SUPERVISOR"],
            )
            assert workers_awc2.status_code == 200
            worker_ids = {w["user_id"] for w in workers_awc2.json()}
            assert aww_id in worker_ids
            assert asha_id in worker_ids

            visit_post = await client.post(
                "/api/v1/oversight/centre-visits",
                headers=role_headers["SUPERVISOR"],
                json={
                    "awc_id": awc2,
                    "checklist_json": {"scale_calibrated": True, "rutf_register": True},
                    "notes": "All checks passed",
                },
            )
            assert visit_post.status_code == 200
            visits_get = await client.get(
                f"/api/v1/oversight/centre-visits?awc_id={awc2}",
                headers=role_headers["SUPERVISOR"],
            )
            assert visits_get.status_code == 200
            assert len(visits_get.json()) >= 1
            assert visits_get.json()[0]["score_pct"] == 100

            # --- 8. ASHA Case Close & Live VHSND Mobilization ---
            # ASHA blocked on IN_NRC_CARE SAM closure (403)
            asha_nrc_close = await client.post(
                f"/api/v1/cases/{case_nrc}/close",
                headers=role_headers["ASHA"],
                json={
                    "closure_outcome": "NRC_DISCHARGED_RECOVERED",
                    "closure_proof": {"measurement_id": meas_id},
                },
            )
            assert asha_nrc_close.status_code == 403

            # ASHA succeeds on eligible routine follow-up closure
            asha_ew_close = await client.post(
                f"/api/v1/cases/{case_ewarn}/close",
                headers=role_headers["ASHA"],
                json={
                    "closure_outcome": "RECOVERED_AT_AWC",
                    "closure_proof": {"measurement_id": meas_id},
                },
            )
            assert asha_ew_close.status_code == 200
            assert asha_ew_close.json()["status"] == "CLOSED_RECOVERED"

            vhsnd_list = await client.get("/api/v1/asha/vhsnd", headers=role_headers["ASHA"])
            assert vhsnd_list.status_code == 200
            assert any(item["mobilization_id"] == mob_id for item in vhsnd_list.json())
            toggle_res = await client.post(
                f"/api/v1/asha/vhsnd/{mob_id}/toggle", headers=role_headers["ASHA"]
            )
            assert toggle_res.status_code == 200
            assert toggle_res.json()["mobilized"] is True

            # --- 9. Consent Withdrawal Verification Guard ---
            rev_init = await client.post(
                f"/api/v1/consent/{consent_id}/revoke/initiate-otp", headers=aww_hdr
            )
            assert rev_init.status_code == 200
            rev_otp = rev_init.json()["debug_otp"]

            # Family A sees DPDP_REVOKE OTP in active-otp
            fam_a_rev_otps = await client.get("/api/v1/beneficiary/active-otp", headers=fam_a_hdr)
            assert fam_a_rev_otps.status_code == 200
            assert any(
                o["purpose"] == "DPDP_REVOKE" and o["code"] == rev_otp
                for o in fam_a_rev_otps.json()
            )

            # Wrong OTP rejected (400), guardian_present=False rejected (422)
            assert (
                await client.post(
                    f"/api/v1/consent/{consent_id}/revoke",
                    headers=aww_hdr,
                    json={"guardian_present": False},
                )
            ).status_code == 422
            assert (
                await client.post(
                    f"/api/v1/consent/{consent_id}/revoke",
                    headers=aww_hdr,
                    json={"guardian_present": True, "verification_mode": "OTP", "otp": "000000"},
                )
            ).status_code == 400

            # Correct OTP succeeds and consumes OTP from active-otp
            rev_ok = await client.post(
                f"/api/v1/consent/{consent_id}/revoke",
                headers=aww_hdr,
                json={"guardian_present": True, "verification_mode": "OTP", "otp": rev_otp},
            )
            assert rev_ok.status_code == 200
            assert rev_ok.json()["status"] == "REVOKED"
            fam_a_after_rev = await client.get("/api/v1/beneficiary/active-otp", headers=fam_a_hdr)
            assert fam_a_after_rev.status_code == 200
            assert not any(o["purpose"] == "DPDP_REVOKE" for o in fam_a_after_rev.json())
    finally:
        await _cleanup_bugfix_fixtures(
            tag=tag,
            user_ids=user_ids,
            account_ids=account_ids,
            pids=pids,
            awc_ids=awc_ids,
            case_ids=case_ids,
            mobilization_ids=mobilization_ids,
        )


@pytest.mark.asyncio
async def test_shared_household_phone_and_signed_member_qr(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from app.clinical.models import MaternalProfile
    from app.handovers.qr import verify_qr_payload
    from app.shared.enums import QrPayloadType

    monkeypatch.setenv("AUTH_STUB_MODE", "false")
    monkeypatch.setenv("ENV", "demo")
    monkeypatch.setenv("MOCK_SMS", "true")
    await reset_rate_limits()

    tag = uuid4().hex[:6]
    aww_id = f"hh-aww-{tag}"
    aww_login = f"hhaww_{tag}"
    aww_phone = f"98881{int(tag, 16) % 100000:05d}"
    shared_phone = f"98992{int(tag, 16) % 100000:05d}"
    mpin_hash, mpin_salt = hash_mpin("1111")
    created_pids: list[str] = []
    created_account_ids: list[str] = []

    try:
        async with AsyncSessionLocal() as db:
            await set_system_rls_context(db)
            db.add(
                User(
                    user_id=aww_id,
                    phone_or_login=aww_login,
                    mpin_hash=mpin_hash,
                    mpin_salt=mpin_salt,
                    role=Role.AWW.value,
                    awc_id="AWC-GDC-005",
                    village_lgd_code="538405",
                    sector_id="GDC-SEC-01",
                    block_id="GDC-BLK-01",
                    phc_id="PHC-GDC-01",
                    district_id="GDC",
                    preferred_locale="en",
                    full_name=f"HH AWW {tag}",
                    mobile_phone=aww_phone,
                    is_active=True,
                )
            )
            await db.commit()

        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://testserver"
        ) as client:
            aww_login_res = await client.post(
                "/api/v1/auth/login",
                json={"phone_or_login": aww_login, "mpin": "1111"},
            )
            assert aww_login_res.status_code == 200
            aww_hdr = {"Authorization": f"Bearer {aww_login_res.json()['access_token']}"}

            # Register Child 1, Child 2, and Pregnant Mother under the exact same mobile
            c1_res = await client.post(
                "/api/v1/identity/mint",
                headers=aww_hdr,
                json={
                    "source_child_ref": f"HH-C1-{tag}",
                    "awc_id": "AWC-GDC-005",
                    "village_lgd_code": "538405",
                    "sector_id": "GDC-SEC-01",
                    "block_id": "GDC-BLK-01",
                    "district_id": "GDC",
                    "sex": "F",
                    "dob": (date(2025, 1, 10)).isoformat(),
                    "child_name": f"Ananya {tag}",
                    "mother_name": f"Kavita {tag}",
                    "guardian_phone": f"+91{shared_phone}",
                },
            )
            assert c1_res.status_code == 200, c1_res.text
            pid_c1 = c1_res.json()["pseudonym_id"]
            created_pids.append(pid_c1)

            c2_res = await client.post(
                "/api/v1/identity/mint",
                headers=aww_hdr,
                json={
                    "source_child_ref": f"HH-C2-{tag}",
                    "awc_id": "AWC-GDC-005",
                    "village_lgd_code": "538405",
                    "sector_id": "GDC-SEC-01",
                    "block_id": "GDC-BLK-01",
                    "district_id": "GDC",
                    "sex": "M",
                    "dob": (date(2023, 6, 15)).isoformat(),
                    "child_name": f"Rohan {tag}",
                    "mother_name": f"Kavita {tag}",
                    "guardian_phone": shared_phone,
                },
            )
            assert c2_res.status_code == 200, c2_res.text
            pid_c2 = c2_res.json()["pseudonym_id"]
            created_pids.append(pid_c2)

            m_res = await client.post(
                "/api/v1/aww/women",
                headers=aww_hdr,
                json={
                    "full_name": f"Kavita {tag}",
                    "husband_or_guardian_name": f"Suresh {tag}",
                    "dob": "1998-04-20",
                    "category": "PREGNANT",
                    "guardian_phone": f"+91{shared_phone}",
                    "gestational_week": 20,
                    "anc_weight_kg": 54.0,
                },
            )
            assert m_res.status_code == 200, m_res.text
            pid_mother = m_res.json()["pseudonym_id"]
            created_pids.append(pid_mother)

            # Set MPIN via forgot-mpin flow on the auto-created household account and log in
            fgt = await client.post(
                "/api/v1/beneficiary/auth/forgot-mpin/initiate",
                json={"phone": shared_phone},
            )
            assert fgt.status_code == 200, fgt.text
            debug_otp = fgt.json()["debug_otp"]
            assert debug_otp

            rst = await client.post(
                "/api/v1/beneficiary/auth/reset-mpin",
                json={"phone": shared_phone, "otp": debug_otp, "new_mpin": "2580"},
            )
            assert rst.status_code == 200, rst.text

            ben_login = await client.post(
                "/api/v1/beneficiary/auth/login",
                json={"phone": shared_phone, "mpin": "2580"},
            )
            assert ben_login.status_code == 200, ben_login.text
            ben_token = ben_login.json()["access_token"]
            created_account_ids.append(ben_login.json()["account_id"])
            ben_hdr = {"Authorization": f"Bearer {ben_token}"}

            me_res = await client.get("/api/v1/beneficiary/me", headers=ben_hdr)
            assert me_res.status_code == 200, me_res.text
            me_body = me_res.json()
            assert me_body["member_count"] == 3
            me_by_pid = {m["pseudonym_id"]: m for m in me_body["members"]}
            assert set(me_by_pid.keys()) == {pid_c1, pid_c2, pid_mother}

            dash_res = await client.get("/api/v1/beneficiary/dashboard", headers=ben_hdr)
            assert dash_res.status_code == 200, dash_res.text
            dash_body = dash_res.json()
            assert dash_body["member_count"] == 3
            dash_by_pid = {m["pseudonym_id"]: m for m in dash_body["members"]}
            assert set(dash_by_pid.keys()) == {pid_c1, pid_c2, pid_mother}

            for pid in created_pids:
                for source in (me_by_pid[pid], dash_by_pid[pid]):
                    qr = source["qr_payload"]
                    assert qr and "CAFEBABE" not in qr and not qr.endswith(":LIVE")
                    assert "PS-GDC-001-8494" not in qr
                    verified = await verify_qr_payload(qr, expected_type=QrPayloadType.CHILD_CARD)
                    assert verified.pseudonym_id == pid
                    assert verified.awc_id == "AWC-GDC-005"

            # Initiate live handover scanning Child 1's signed beneficiary QR payload
            ho_res = await client.post(
                "/api/v1/handovers/initiate",
                headers=aww_hdr,
                json={
                    "pseudonym_id": pid_c1,
                    "awc_id": "AWC-GDC-005",
                    "item_type": "THR_ENERGIZED_MIX",
                    "child_qr_present": True,
                    "child_qr_payload": me_by_pid[pid_c1]["qr_payload"],
                },
            )
            assert ho_res.status_code == 200, ho_res.text
            assert ho_res.json()["status"] == "PENDING_BENEFICIARY_ACK"
    finally:
        async with AsyncSessionLocal() as db:
            await set_system_rls_context(db)
            if created_pids:
                await db.execute(
                    delete(MaternalProfile).where(
                        MaternalProfile.mother_pseudonym_id.in_(created_pids)
                    )
                )
            await db.commit()
        await _cleanup_bugfix_fixtures(
            tag=tag,
            user_ids=[aww_id],
            account_ids=created_account_ids,
            pids=created_pids,
            awc_ids=[],
            case_ids=[],
            mobilization_ids=[],
        )


@pytest.mark.asyncio
async def test_awc_directory_mint_all_child_years_and_lgd_guards(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from app.handovers.models import QrBatch

    monkeypatch.setenv("AUTH_STUB_MODE", "false")
    monkeypatch.setenv("ENV", "demo")
    await reset_rate_limits()

    tag = uuid4().hex[:6]
    dist_id = f"DIST-SBX-{tag}".upper()
    blk_id = f"BLK-SBX-{tag}".upper()
    phc_id = f"PHC-SBX-{tag}".upper()
    sec_id = f"SEC-SBX-{tag}".upper()
    awc_id = f"AWC-SBX-{tag}".upper()
    village_lgd = f"599{int(tag, 16) % 1000:03d}"
    aww_id = f"sbx-aww-{tag}"
    aww_login = f"sbxaww_{tag}"
    aww_phone = f"98771{int(tag, 16) % 100000:05d}"
    mpin_hash, mpin_salt = hash_mpin("1111")
    created_pids: list[str] = []
    created_batch_ids: list[str] = []
    today = get_now().date()

    try:
        async with AsyncSessionLocal() as db:
            await set_system_rls_context(db)
            db.add(
                AwcDirectory(
                    awc_id=awc_id,
                    awc_name=f"Sandbox Test AWC {tag}",
                    village_lgd_code=village_lgd,
                    sector_id=sec_id,
                    block_id=blk_id,
                    phc_id=phc_id,
                    district_id=dist_id,
                    is_active=True,
                    created_by=aww_id,
                )
            )
            db.add(
                User(
                    user_id=aww_id,
                    phone_or_login=aww_login,
                    mpin_hash=mpin_hash,
                    mpin_salt=mpin_salt,
                    role=Role.AWW.value,
                    awc_id=awc_id,
                    village_lgd_code=village_lgd,
                    sector_id=sec_id,
                    block_id=blk_id,
                    phc_id=phc_id,
                    district_id=dist_id,
                    preferred_locale="en",
                    full_name=f"SBX AWW {tag}",
                    mobile_phone=aww_phone,
                    is_active=True,
                )
            )
            await db.commit()

        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://testserver"
        ) as client:
            login_res = await client.post(
                "/api/v1/auth/login",
                json={"phone_or_login": aww_login, "mpin": "1111"},
            )
            assert login_res.status_code == 200
            hdr = {"Authorization": f"Bearer {login_res.json()['access_token']}"}

            # Register children across newborn (0m), 1y, 3y, and 5y11m in sandbox AwcDirectory AWC
            valid_dobs = [
                today,
                date(today.year - 1, today.month, min(today.day, 28)),
                date(today.year - 3, today.month, min(today.day, 28)),
                date(today.year - 5, 1, 15)
                if today.month > 1
                else date(today.year - 6, 2, 15),
            ]
            for idx, dob_val in enumerate(valid_dobs):
                mint_res = await client.post(
                    "/api/v1/identity/mint",
                    headers=hdr,
                    json={
                        "source_child_ref": f"SBX-{tag}-{idx}",
                        "awc_id": awc_id,
                        "village_lgd_code": village_lgd,
                        "sector_id": sec_id,
                        "block_id": blk_id,
                        "district_id": dist_id,
                        "sex": "F" if idx % 2 == 0 else "M",
                        "dob": dob_val.isoformat(),
                        "child_name": f"Child {idx} {tag}",
                        "mother_name": f"Mother {idx} {tag}",
                    },
                )
                assert mint_res.status_code == 200, f"DOB {dob_val}: {mint_res.text}"
                created_pids.append(mint_res.json()["pseudonym_id"])

            # Over-age child (>= 72 months) rejected -> 422
            overage_res = await client.post(
                "/api/v1/identity/mint",
                headers=hdr,
                json={
                    "source_child_ref": f"SBX-{tag}-OLD",
                    "awc_id": awc_id,
                    "village_lgd_code": village_lgd,
                    "sector_id": sec_id,
                    "block_id": blk_id,
                    "district_id": dist_id,
                    "sex": "M",
                    "dob": date(today.year - 6, today.month, min(today.day, 28)).isoformat(),
                    "child_name": f"Too Old {tag}",
                    "mother_name": f"Mother Old {tag}",
                },
            )
            assert overage_res.status_code == 422

            # Mismatched LGD code against AwcDirectory rejected -> 400
            bad_lgd = await client.post(
                "/api/v1/identity/mint",
                headers=hdr,
                json={
                    "source_child_ref": f"SBX-{tag}-BADLGD",
                    "awc_id": awc_id,
                    "village_lgd_code": "999999",
                    "sector_id": sec_id,
                    "block_id": blk_id,
                    "district_id": dist_id,
                    "sex": "F",
                    "dob": (today - timedelta(days=200)).isoformat(),
                    "child_name": "Wrong Village",
                    "mother_name": "Mother",
                },
            )
            assert bad_lgd.status_code == 400

            # Batch QR signing also resolves sandbox AwcDirectory cleanly
            future_ym = f"{(today.year + 1) % 100:02d}{today.month:02d}"
            batch_res = await client.post(
                "/api/v1/qr/sign-batch",
                headers=hdr,
                json={
                    "awc_id": awc_id,
                    "item_type": "THR_ENERGIZED_MIX",
                    "exp_yymm": future_ym,
                },
            )
            assert batch_res.status_code == 200, batch_res.text
            created_batch_ids.append(batch_res.json()["batch_id"])
    finally:
        async with AsyncSessionLocal() as db:
            await set_system_rls_context(db)
            if created_batch_ids:
                await db.execute(
                    delete(QrBatch).where(QrBatch.batch_id.in_(created_batch_ids))
                )
            await db.commit()
        await _cleanup_bugfix_fixtures(
            tag=tag,
            user_ids=[aww_id],
            account_ids=[],
            pids=created_pids,
            awc_ids=[awc_id],
            case_ids=[],
            mobilization_ids=[],
        )
