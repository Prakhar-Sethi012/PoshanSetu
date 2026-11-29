from datetime import date, datetime, timedelta, timezone
from uuid import uuid4

from httpx import ASGITransport, AsyncClient
import pytest
from sqlalchemy import delete, text

from app.auth.models import AuthSession, User
from app.auth.security import hash_mpin
from app.cases.models import CaseEvent, CaseRecord
from app.handovers.models import HandoverEvent
from app.identity.crypto import encrypt_pii
from app.identity.models import Beneficiary, BeneficiaryPii, ConsentGrant
from app.main import app
from app.shared.auth_stub import set_system_rls_context
from app.shared.db import AsyncSessionLocal
from app.shared.enums import (
    CareLevel,
    CaseStatus,
    ClinicalFlag,
    HandoverStatus,
    MeasurementSource,
    QualityStatus,
    Role,
)


async def _login_headers(client: AsyncClient, login_id: str, mpin: str = "4321") -> dict[str, str]:
    resp = await client.post("/api/v1/auth/login", json={"phone_or_login": login_id, "mpin": mpin})
    assert resp.status_code == 200, resp.text
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


@pytest.mark.asyncio
async def test_role_scoped_list_endpoints_cases_handovers_and_measurements(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("AUTH_STUB_MODE", "false")
    prefix = f"lst-{uuid4().hex[:6]}"
    now = datetime.now(timezone.utc)

    sec_id = f"SEC-{prefix}"
    blk_id = f"BLK-{prefix}"
    phc_id = f"PHC-{prefix}"
    awc_1 = f"AWC1-{prefix}"
    awc_2 = f"AWC2-{prefix}"

    user_specs = [
        ("aww1", Role.AWW, awc_1, None, None, None, None, None),
        ("sup", Role.SUPERVISOR, None, None, sec_id, None, None, None),
        ("cdpo", Role.CDPO, None, None, None, blk_id, None, None),
        ("phc", Role.PHC_MO, None, None, None, None, phc_id, None),
        ("dpo", Role.DPO, None, None, None, None, None, f"DIST-{prefix}"),
    ]
    user_ids: dict[str, str] = {}

    pid_consented = f"PS-{prefix[:4].upper()}-C1"
    pid_unconsented = f"PS-{prefix[:4].upper()}-U2"
    pid_other_awc = f"PS-{prefix[:4].upper()}-O3"
    all_pids = [pid_consented, pid_unconsented, pid_other_awc]

    case_routine_early = f"CASE-{prefix}-RTN"
    case_express_urgent = f"CASE-{prefix}-EXP"
    case_other_awc = f"CASE-{prefix}-OTH"

    ho_pending = f"HO-{prefix}-P1"
    ho_verified = f"HO-{prefix}-V2"

    meas_c1_old = f"MEAS-{prefix}-C1A"
    meas_c1_new = f"MEAS-{prefix}-C1B"
    meas_u2 = f"MEAS-{prefix}-U2A"
    meas_o3 = f"MEAS-{prefix}-O3A"

    mpin_hash, mpin_salt = hash_mpin("4321")

    try:
        async with AsyncSessionLocal() as db:
            await set_system_rls_context(db)
            for key, role, awc, vlg, sec, blk, phc, dist in user_specs:
                uid = f"{prefix}-{key}"
                user_ids[key] = uid
                db.add(
                    User(
                        user_id=uid,
                        phone_or_login=uid,
                        mpin_hash=mpin_hash,
                        mpin_salt=mpin_salt,
                        role=role.value,
                        awc_id=awc,
                        village_lgd_code=vlg,
                        sector_id=sec,
                        block_id=blk,
                        phc_id=phc,
                        district_id=dist,
                        is_active=True,
                    )
                )

            db.add_all(
                [
                    Beneficiary(
                        pseudonym_id=pid_consented,
                        source_child_ref=f"{prefix}-C1",
                        awc_id=awc_1,
                        village_lgd_code="538401",
                        sector_id=sec_id,
                        block_id=blk_id,
                        district_id="GDC",
                        sex="M",
                        dob=date(2025, 6, 1),
                    ),
                    Beneficiary(
                        pseudonym_id=pid_unconsented,
                        source_child_ref=f"{prefix}-U2",
                        awc_id=awc_1,
                        village_lgd_code="538401",
                        sector_id=sec_id,
                        block_id=blk_id,
                        district_id="GDC",
                        sex="F",
                        dob=date(2025, 7, 1),
                    ),
                    Beneficiary(
                        pseudonym_id=pid_other_awc,
                        source_child_ref=f"{prefix}-O3",
                        awc_id=awc_2,
                        village_lgd_code="538402",
                        sector_id=sec_id,
                        block_id=blk_id,
                        district_id="GDC",
                        sex="F",
                        dob=date(2025, 8, 1),
                    ),
                ]
            )
            await db.flush()

            db.add_all(
                [
                    BeneficiaryPii(
                        pseudonym_id=pid_consented,
                        child_name_enc=encrypt_pii("Consented Child").encode("utf-8"),
                        mother_name_enc=encrypt_pii("Consented Mother").encode("utf-8"),
                        dob_enc=encrypt_pii("2025-06-01").encode("utf-8"),
                        village_lgd_code="538401",
                        phonetic_surname="C100",
                        dob_year=2025,
                    ),
                    BeneficiaryPii(
                        pseudonym_id=pid_unconsented,
                        child_name_enc=encrypt_pii("Unconsented Child").encode("utf-8"),
                        mother_name_enc=encrypt_pii("Unconsented Mother").encode("utf-8"),
                        dob_enc=encrypt_pii("2025-07-01").encode("utf-8"),
                        village_lgd_code="538401",
                        phonetic_surname="U200",
                        dob_year=2025,
                    ),
                    BeneficiaryPii(
                        pseudonym_id=pid_other_awc,
                        child_name_enc=encrypt_pii("Other AWC Child").encode("utf-8"),
                        mother_name_enc=encrypt_pii("Other AWC Mother").encode("utf-8"),
                        dob_enc=encrypt_pii("2025-08-01").encode("utf-8"),
                        village_lgd_code="538402",
                        phonetic_surname="O300",
                        dob_year=2025,
                    ),
                    ConsentGrant(
                        consent_id=f"cns-{prefix}-1",
                        pseudonym_id=pid_consented,
                        phc_referral_sharing=True,
                        abdm_record_sync=False,
                        sms_notifications=True,
                        channel="MOTHER_OTP",
                        notice_version="DPDP-2025-v1",
                        locale="mr",
                        status="ACTIVE",
                        granted_at=now,
                        retention_expires_at=now + timedelta(days=365),
                    ),
                ]
            )

            db.add_all(
                [
                    CaseRecord(
                        case_id=case_routine_early,
                        pseudonym_id=pid_unconsented,
                        awc_id=awc_1,
                        village_lgd_code="538401",
                        sector_id=sec_id,
                        block_id=blk_id,
                        phc_id=phc_id,
                        status=CaseStatus.FLAGGED.value,
                        tier1_primary_flag=ClinicalFlag.SAM_UNCOMPLICATED.value,
                        care_level=CareLevel.SAM_UNCOMPLICATED_AWC_PHC.value,
                        is_express_lane=False,
                        is_overflow_queue=False,
                        owner_user_id=user_ids["sup"],
                        owner_role=Role.SUPERVISOR.value,
                        sla_due_at=now + timedelta(hours=1),
                        escalation_level=0,
                    ),
                    CaseRecord(
                        case_id=case_express_urgent,
                        pseudonym_id=pid_consented,
                        awc_id=awc_1,
                        village_lgd_code="538401",
                        sector_id=sec_id,
                        block_id=blk_id,
                        phc_id=phc_id,
                        status=CaseStatus.REFERRED.value,
                        tier1_primary_flag=ClinicalFlag.SAM_COMPLICATED.value,
                        care_level=CareLevel.EXPRESS_LANE_NRC.value,
                        is_express_lane=True,
                        is_overflow_queue=False,
                        owner_user_id=user_ids["phc"],
                        owner_role=Role.PHC_MO.value,
                        sla_due_at=now + timedelta(hours=2),
                        escalation_level=0,
                    ),
                    CaseRecord(
                        case_id=case_other_awc,
                        pseudonym_id=pid_other_awc,
                        awc_id=awc_2,
                        village_lgd_code="538402",
                        sector_id=sec_id,
                        block_id=blk_id,
                        phc_id=f"OTHER-{phc_id}",
                        status=CaseStatus.REFERRED.value,
                        tier1_primary_flag=ClinicalFlag.MAM.value,
                        care_level=CareLevel.MAM_SUW_MONITORING.value,
                        is_express_lane=False,
                        is_overflow_queue=False,
                        owner_user_id=user_ids["sup"],
                        owner_role=Role.SUPERVISOR.value,
                        sla_due_at=now + timedelta(hours=12),
                        escalation_level=0,
                    ),
                    HandoverEvent(
                        handover_id=ho_pending,
                        pseudonym_id=pid_consented,
                        awc_id=awc_1,
                        aww_user_id=user_ids["aww1"],
                        batch_id="BTH-001",
                        item_type="THR_MIX",
                        status=HandoverStatus.PENDING_BENEFICIARY_ACK.value,
                        captured_at_device_utc=now - timedelta(hours=2),
                        initiated_at=now - timedelta(hours=2),
                    ),
                    HandoverEvent(
                        handover_id=ho_verified,
                        pseudonym_id=pid_other_awc,
                        awc_id=awc_2,
                        aww_user_id="aww-other",
                        batch_id="BTH-002",
                        item_type="THR_MIX",
                        status=HandoverStatus.VERIFIED_COMPLETED.value,
                        verification_path="OTP",
                        captured_at_device_utc=now - timedelta(minutes=30),
                        initiated_at=now - timedelta(minutes=30),
                        verified_at=now - timedelta(minutes=25),
                        verified_by_user_id="aww-other",
                    ),
                ]
            )
            await db.flush()

            meas_rows = [
                (meas_c1_old, pid_consented, awc_1, now.date() - timedelta(days=30), now - timedelta(days=30), 6.5, 73.0, 11.2, -3.1, QualityStatus.VALID.value),
                (meas_c1_new, pid_consented, awc_1, now.date(), now, 6.9, 75.0, 11.1, -3.4, QualityStatus.VALID.value),
                (meas_u2, pid_unconsented, awc_1, now.date(), now, 7.3, 76.0, 11.8, -2.5, QualityStatus.VALID.value),
                (meas_o3, pid_other_awc, awc_2, now.date(), now, 8.2, 77.0, 12.6, -1.3, QualityStatus.FLAGGED_BIV.value),
            ]
            for mid, pid, awc, mdate, ing, w, h, muac, whz, qstat in meas_rows:
                await db.execute(
                    text(
                        """
                        INSERT INTO clinical_core.measurements (
                            measurement_id, pseudonym_id, awc_id, measurement_date,
                            ingested_at, weight_kg, height_cm, posture, muac_cm,
                            oedema_grade, feeding_difficulty_flag, whz, waz, haz, baz,
                            quality_status, source
                        ) VALUES (
                            :measurement_id, :pseudonym_id, :awc_id, :measurement_date,
                            :ingested_at, :weight_kg, :height_cm, 'RECUMBENT', :muac_cm,
                            'NONE', false, :whz, :whz, :whz, :whz,
                            :quality_status, :source
                        )
                        """
                    ),
                    {
                        "measurement_id": mid,
                        "pseudonym_id": pid,
                        "awc_id": awc,
                        "measurement_date": mdate,
                        "ingested_at": ing,
                        "weight_kg": w,
                        "height_cm": h,
                        "muac_cm": muac,
                        "whz": whz,
                        "quality_status": qstat,
                        "source": MeasurementSource.POSHAN_EXPORT.value,
                    },
                )
            await db.commit()

        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://testserver"
        ) as client:
            aww_h = await _login_headers(client, user_ids["aww1"])
            sup_h = await _login_headers(client, user_ids["sup"])
            cdpo_h = await _login_headers(client, user_ids["cdpo"])
            phc_h = await _login_headers(client, user_ids["phc"])
            dpo_h = await _login_headers(client, user_ids["dpo"])

            # 1. GET /api/v1/cases -> ordering, RLS, role masking, DPO 403
            c_aww = await client.get("/api/v1/cases", headers=aww_h)
            assert c_aww.status_code == 200, c_aww.text
            c_aww_data = c_aww.json()
            assert c_aww_data["total"] == 2
            # Express lane first despite later sla_due_at
            assert [x["case_id"] for x in c_aww_data["items"]] == [
                case_express_urgent,
                case_routine_early,
            ]
            assert c_aww_data["items"][0]["child_name"] == "Consented Child"

            c_cdpo = await client.get("/api/v1/cases", headers=cdpo_h)
            assert c_cdpo.status_code == 200
            c_cdpo_data = c_cdpo.json()
            assert c_cdpo_data["total"] == 3
            for item in c_cdpo_data["items"]:
                assert "child_name" not in item
                assert "mother_name" not in item
                assert "phone" not in item

            c_phc = await client.get("/api/v1/cases", headers=phc_h)
            assert c_phc.status_code == 200
            c_phc_items = {x["case_id"]: x for x in c_phc.json()["items"]}
            assert set(c_phc_items.keys()) == {case_express_urgent, case_routine_early}
            assert c_phc_items[case_express_urgent]["consent_active"] is True
            assert c_phc_items[case_express_urgent]["child_name"] == "Consented Child"
            assert c_phc_items[case_routine_early]["consent_active"] is False
            assert c_phc_items[case_routine_early]["status"] == "REDACTED"
            assert c_phc_items[case_routine_early]["tier1_primary_flag"] == "REDACTED"
            assert c_phc_items[case_routine_early]["care_level"] == "REDACTED"
            assert c_phc_items[case_routine_early]["child_name"] is None

            c_filtered = await client.get(
                "/api/v1/cases?is_express_lane=true&limit=1&offset=0", headers=cdpo_h
            )
            assert c_filtered.status_code == 200
            assert c_filtered.json()["total"] == 1
            assert c_filtered.json()["items"][0]["case_id"] == case_express_urgent
            assert c_aww_data["items"][0]["view"] == "named"
            assert c_cdpo_data["items"][0]["view"] == "pseudonymised"
            assert c_phc_items[case_express_urgent]["view"] == "phc_consented"

            # Mutually exclusive cursor + offset -> HTTP 422 on /cases
            c_both = await client.get(
                "/api/v1/cases?cursor=opaque-cursor&offset=0", headers=cdpo_h
            )
            assert c_both.status_code == 422

            assert (await client.get("/api/v1/cases", headers=dpo_h)).status_code == 403

            # 2. GET /api/v1/handovers -> RLS, status filter, ordering, PHC_MO/DPO 403
            h_aww = await client.get("/api/v1/handovers", headers=aww_h)
            assert h_aww.status_code == 200
            assert h_aww.json()["total"] == 1
            assert h_aww.json()["items"][0]["handover_id"] == ho_pending

            h_sup = await client.get("/api/v1/handovers", headers=sup_h)
            assert h_sup.status_code == 200
            assert h_sup.json()["total"] == 2
            assert [x["handover_id"] for x in h_sup.json()["items"]] == [
                ho_verified,
                ho_pending,
            ]

            h_pend = await client.get(
                "/api/v1/handovers?status=PENDING_BENEFICIARY_ACK", headers=cdpo_h
            )
            assert h_pend.status_code == 200
            assert h_pend.json()["total"] == 1
            assert h_pend.json()["items"][0]["handover_id"] == ho_pending

            assert (await client.get("/api/v1/handovers", headers=phc_h)).status_code == 403
            assert (await client.get("/api/v1/handovers", headers=dpo_h)).status_code == 403

            # 3. GET /api/v1/measurements -> RLS, pseudonym filter, PHC_MO masking, DPO 403
            m_aww = await client.get("/api/v1/measurements", headers=aww_h)
            assert m_aww.status_code == 200
            m_aww_ids = {x["measurement_id"] for x in m_aww.json()["items"]}
            assert m_aww_ids == {meas_c1_old, meas_c1_new, meas_u2}

            m_pid = await client.get(
                f"/api/v1/measurements?pseudonym_id={pid_consented}", headers=aww_h
            )
            assert m_pid.status_code == 200
            assert [x["measurement_id"] for x in m_pid.json()["items"]] == [
                meas_c1_new,
                meas_c1_old,
            ]

            m_phc = await client.get("/api/v1/measurements", headers=phc_h)
            assert m_phc.status_code == 200
            m_phc_map = {x["measurement_id"]: x for x in m_phc.json()["items"]}
            # meas_o3 belongs to another PHC -> excluded by PostgreSQL RLS
            assert set(m_phc_map.keys()) == {meas_c1_old, meas_c1_new, meas_u2}
            assert m_phc_map[meas_c1_new]["consent_active"] is True
            assert m_phc_map[meas_c1_new]["weight_kg"] == pytest.approx(6.9)
            assert m_phc_map[meas_c1_new]["whz"] == pytest.approx(-3.4)
            assert m_phc_map[meas_u2]["consent_active"] is False
            assert m_phc_map[meas_u2]["weight_kg"] is None
            assert m_phc_map[meas_u2]["height_cm"] is None
            assert m_phc_map[meas_u2]["muac_cm"] is None
            assert m_phc_map[meas_u2]["whz"] is None
            assert m_phc_map[meas_u2]["waz"] is None
            assert m_phc_map[meas_u2]["haz"] is None
            assert m_phc_map[meas_u2]["baz"] is None

            # Mutually exclusive cursor + offset -> HTTP 422 on /measurements
            m_both = await client.get(
                "/api/v1/measurements?cursor=opaque-cursor&offset=0", headers=aww_h
            )
            assert m_both.status_code == 422

            assert (await client.get("/api/v1/measurements", headers=dpo_h)).status_code == 403
    finally:
        async with AsyncSessionLocal() as db:
            await set_system_rls_context(db)
            await db.execute(
                text("DELETE FROM clinical_core.measurements WHERE pseudonym_id = ANY(:pids)"),
                {"pids": all_pids},
            )
            await db.execute(
                delete(HandoverEvent).where(HandoverEvent.pseudonym_id.in_(all_pids))
            )
            await db.execute(
                delete(CaseEvent).where(
                    CaseEvent.case_id.in_([case_routine_early, case_express_urgent, case_other_awc])
                )
            )
            await db.execute(delete(CaseRecord).where(CaseRecord.pseudonym_id.in_(all_pids)))
            await db.execute(delete(ConsentGrant).where(ConsentGrant.pseudonym_id.in_(all_pids)))
            await db.execute(delete(BeneficiaryPii).where(BeneficiaryPii.pseudonym_id.in_(all_pids)))
            await db.execute(delete(Beneficiary).where(Beneficiary.pseudonym_id.in_(all_pids)))
            uids = list(user_ids.values())
            await db.execute(delete(AuthSession).where(AuthSession.user_id.in_(uids)))
            await db.execute(delete(User).where(User.user_id.in_(uids)))
            await db.commit()
