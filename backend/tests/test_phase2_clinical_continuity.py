from __future__ import annotations

import base64
from datetime import timedelta
from uuid import uuid4

from httpx import ASGITransport, AsyncClient
import pytest
import pytest_asyncio
from sqlalchemy import select, text

from app.auth.models import AuthSession, User
from app.auth.security import hash_mpin
from app.cases.models import CaseRecord, MeasurementReadOnly
from app.core.rate_limit import reset_rate_limits
from app.main import app
from app.shared import clock
from app.shared.auth_stub import set_system_rls_context
from app.shared.db import AsyncSessionLocal, engine
from app.shared.enums import CaseStatus, CareLevel, ClinicalFlag, HBNC_VISIT_DAYS, Role


@pytest_asyncio.fixture(autouse=True)
async def _dispose_db_pool_per_test():
    yield
    await engine.dispose()


async def _create_user(
    *,
    user_id: str,
    role: Role,
    awc_id: str | None = None,
    village_lgd_code: str | None = None,
    sector_id: str | None = None,
    block_id: str | None = None,
    phc_id: str | None = None,
    district_id: str = "GDC",
) -> None:
    mpin_hash, mpin_salt = hash_mpin("1234")
    async with AsyncSessionLocal() as db:
        await set_system_rls_context(db)
        db.add(
            User(
                user_id=user_id,
                phone_or_login=user_id,
                mpin_hash=mpin_hash,
                mpin_salt=mpin_salt,
                role=role.value,
                awc_id=awc_id,
                village_lgd_code=village_lgd_code,
                sector_id=sector_id,
                block_id=block_id,
                phc_id=phc_id,
                district_id=district_id,
                preferred_locale="en",
                is_active=True,
            )
        )
        await db.commit()


async def _login(client: AsyncClient, user_id: str) -> dict[str, str]:
    resp = await client.post("/api/v1/auth/login", json={"phone_or_login": user_id, "mpin": "1234"})
    assert resp.status_code == 200, resp.text
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


async def _cleanup_phase2(
    *,
    user_ids: list[str],
    pseudonym_ids: list[str],
    case_ids: list[str],
    media_ids: list[str] | None = None,
) -> None:
    async with AsyncSessionLocal() as db:
        await set_system_rls_context(db)
        if media_ids:
            await db.execute(
                text("DELETE FROM clinical_core.media_objects WHERE media_id = ANY(:mids)"),
                {"mids": media_ids},
            )
        if case_ids:
            await db.execute(
                text("DELETE FROM clinical_core.asha_visits WHERE case_id = ANY(:cids)"),
                {"cids": case_ids},
            )
            await db.execute(
                text("DELETE FROM clinical_core.post_discharge_tasks WHERE case_id = ANY(:cids)"),
                {"cids": case_ids},
            )
            await db.execute(
                text("DELETE FROM clinical_core.case_events WHERE case_id = ANY(:cids)"),
                {"cids": case_ids},
            )
            await db.execute(
                text("DELETE FROM clinical_core.shadow_alert_logs WHERE case_id = ANY(:cids)"),
                {"cids": case_ids},
            )
            await db.execute(
                text("DELETE FROM clinical_core.cases WHERE case_id = ANY(:cids)"),
                {"cids": case_ids},
            )
        if pseudonym_ids:
            await db.execute(
                text("DELETE FROM clinical_core.community_muac_screenings WHERE pseudonym_id = ANY(:pids)"),
                {"pids": pseudonym_ids},
            )
            await db.execute(
                text("DELETE FROM clinical_core.frontline_flags WHERE pseudonym_id = ANY(:pids)"),
                {"pids": pseudonym_ids},
            )
            await db.execute(
                text("DELETE FROM clinical_core.vhsnd_mobilizations WHERE pseudonym_id = ANY(:pids)"),
                {"pids": pseudonym_ids},
            )
            await db.execute(
                text("DELETE FROM clinical_core.asha_visits WHERE pseudonym_id = ANY(:pids)"),
                {"pids": pseudonym_ids},
            )
            await db.execute(
                text("DELETE FROM clinical_core.anc_interventions WHERE mother_pseudonym_id = ANY(:pids)"),
                {"pids": pseudonym_ids},
            )
            await db.execute(
                text("DELETE FROM clinical_core.maternal_anc_visits WHERE mother_pseudonym_id = ANY(:pids)"),
                {"pids": pseudonym_ids},
            )
            await db.execute(
                text("DELETE FROM clinical_core.maternal_profiles WHERE mother_pseudonym_id = ANY(:pids)"),
                {"pids": pseudonym_ids},
            )
            await db.execute(
                text("DELETE FROM clinical_core.birth_records WHERE child_pseudonym_id = ANY(:pids) OR mother_pseudonym_id = ANY(:pids)"),
                {"pids": pseudonym_ids},
            )
            await db.execute(
                text("DELETE FROM clinical_core.case_events WHERE case_id IN (SELECT case_id FROM clinical_core.cases WHERE pseudonym_id = ANY(:pids))"),
                {"pids": pseudonym_ids},
            )
            await db.execute(
                text("DELETE FROM clinical_core.cases WHERE pseudonym_id = ANY(:pids)"),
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
                text("DELETE FROM clinical_core.measurements WHERE pseudonym_id = ANY(:pids)"),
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
                text("DELETE FROM clinical_core.frontline_flags WHERE flagged_by = ANY(:uids)"),
                {"uids": user_ids},
            )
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
async def test_phase2_media_upload_validation_and_rbac_scope() -> None:
    await reset_rate_limits()
    tag = uuid4().hex[:6]
    aww_id = f"p2-aww-{tag}"
    dpo_id = f"p2-dpo-{tag}"
    user_ids = [aww_id, dpo_id]
    media_ids: list[str] = []
    await _create_user(
        user_id=aww_id,
        role=Role.AWW,
        awc_id="AWC-GDC-001",
        village_lgd_code="538401",
        sector_id="GDC-SEC-01",
        block_id="GDC-BLK-01",
    )
    await _create_user(user_id=dpo_id, role=Role.DPO)

    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as client:
            aww_hdr = await _login(client, aww_id)
            dpo_hdr = await _login(client, dpo_id)

            # Reject unsupported MIME
            bad_mime = await client.post(
                "/api/v1/media/upload",
                headers=aww_hdr,
                json={
                    "purpose": "VISIT",
                    "entity_type": "VISIT",
                    "entity_id": f"V-{tag}",
                    "content_type": "application/pdf",
                    "data_base64": base64.b64encode(b"%PDF-1.4").decode(),
                },
            )
            assert bad_mime.status_code == 422

            # Reject >5MB payload
            too_big = await client.post(
                "/api/v1/media/upload",
                headers=aww_hdr,
                json={
                    "purpose": "MEASURE",
                    "entity_type": "MEASUREMENT",
                    "entity_id": f"M-{tag}",
                    "content_type": "image/jpeg",
                    "data_base64": base64.b64encode(b"x" * (5 * 1024 * 1024 + 10)).decode(),
                },
            )
            assert too_big.status_code == 413

            # Valid multipart upload (VISIT photo -> DPO denied)
            png_bytes = b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR"
            ok_visit = await client.post(
                "/api/v1/media/upload",
                headers=aww_hdr,
                files={"file": ("visit.png", png_bytes, "image/png")},
                data={
                    "purpose": "VISIT",
                    "entity_type": "ASHA_VISIT",
                    "entity_id": f"V-{tag}",
                    "gps_lat": "20.18",
                    "gps_lon": "80.01",
                },
            )
            assert ok_visit.status_code == 200, ok_visit.text
            visit_media_id = ok_visit.json()["media_id"]
            media_ids.append(visit_media_id)

            # Valid CENTRE_OPEN upload -> DPO allowed
            ok_open = await client.post(
                "/api/v1/media/upload",
                headers=aww_hdr,
                json={
                    "purpose": "CENTRE_OPEN",
                    "entity_type": "AWC",
                    "entity_id": "AWC-GDC-001",
                    "content_type": "image/jpeg",
                    "data_base64": base64.b64encode(b"\xff\xd8\xff\xe0test").decode(),
                },
            )
            assert ok_open.status_code == 200, ok_open.text
            open_media_id = ok_open.json()["media_id"]
            media_ids.append(open_media_id)

            assert (await client.get(f"/api/v1/media/{visit_media_id}", headers=aww_hdr)).status_code == 200
            assert (await client.get(f"/api/v1/media/{visit_media_id}/metadata", headers=dpo_hdr)).status_code in {403, 404}
            assert (await client.get(f"/api/v1/media/{open_media_id}", headers=dpo_hdr)).status_code == 200
    finally:
        await _cleanup_phase2(user_ids=user_ids, pseudonym_ids=[], case_ids=[], media_ids=media_ids)


@pytest.mark.asyncio
async def test_phase2_doctor_triage_cmam_exit_discharge_consent_and_followup_measurement() -> None:
    await reset_rate_limits()
    tag = uuid4().hex[:6]
    aww_id = f"p2-aww2-{tag}"
    mo_id = f"p2-mo2-{tag}"
    user_ids = [aww_id, mo_id]
    pids: list[str] = []
    case_ids: list[str] = []

    await _create_user(
        user_id=aww_id,
        role=Role.AWW,
        awc_id="AWC-GDC-001",
        village_lgd_code="538401",
        sector_id="GDC-SEC-01",
        block_id="GDC-BLK-01",
        phc_id="PHC-GDC-01",
    )
    await _create_user(
        user_id=mo_id,
        role=Role.PHC_MO,
        block_id="GDC-BLK-01",
        phc_id="PHC-GDC-01",
    )

    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as client:
            aww_hdr = await _login(client, aww_id)
            mo_hdr = await _login(client, mo_id)

            now = clock.get_now()
            infant_dob = (now.date() - timedelta(days=90)).isoformat()
            child_dob = (now.date() - timedelta(days=540)).isoformat()

            # Mint infant (<6m) and older child (18m) with PHC consent
            r_inf = await client.post(
                "/api/v1/identity/mint",
                headers=aww_hdr,
                json={
                    "source_child_ref": f"SRC-INF-{tag}",
                    "child_name": "Baby Infant",
                    "mother_name": "Meena",
                    "dob": infant_dob,
                    "sex": "F",
                    "awc_id": "AWC-GDC-001",
                    "village_lgd_code": "538401",
                    "sector_id": "GDC-SEC-01",
                    "block_id": "GDC-BLK-01",
                    "district_id": "GDC",
                    "guardian_phone": f"98{uuid4().int % 10**8:08d}",
                },
            )
            assert r_inf.status_code == 200, r_inf.text
            inf_pid = r_inf.json()["pseudonym_id"]
            pids.append(inf_pid)

            r_ch = await client.post(
                "/api/v1/identity/mint",
                headers=aww_hdr,
                json={
                    "source_child_ref": f"SRC-CH-{tag}",
                    "child_name": "Rohan",
                    "mother_name": "Sunita",
                    "dob": child_dob,
                    "sex": "M",
                    "awc_id": "AWC-GDC-001",
                    "village_lgd_code": "538401",
                    "sector_id": "GDC-SEC-01",
                    "block_id": "GDC-BLK-01",
                    "district_id": "GDC",
                    "guardian_phone": f"97{uuid4().int % 10**8:08d}",
                },
            )
            assert r_ch.status_code == 200, r_ch.text
            ch_pid = r_ch.json()["pseudonym_id"]
            pids.append(ch_pid)

            # Grant PHC referral consent for both
            consent_ids: dict[str, str] = {}
            for pid in (inf_pid, ch_pid):
                c_res = await client.post(
                    "/api/v1/consent/offline-witness",
                    headers=aww_hdr,
                    json={
                        "pseudonym_id": pid,
                        "phc_referral_sharing": True,
                        "abdm_record_sync": False,
                        "sms_notifications": True,
                        "verbal_affirmation": True,
                        "signature_hash": f"witness-sig-{tag}",
                        "witness_name": "AWW Witness",
                        "captured_at_device_utc": now.isoformat(),
                    },
                )
                assert c_res.status_code == 200, c_res.text
                consent_ids[pid] = c_res.json()["consent_id"]

            # 1. Appetite test DOB guard rejects infant < 6 months
            app_inf = await client.post(
                "/api/v1/clinical/appetite-test",
                headers=mo_hdr,
                json={"weight_kg": 4.2, "consumed_g": 20.0, "pseudonym_id": inf_pid},
            )
            assert app_inf.status_code == 422

            # Seed two cases (1 for CMAM exit, 1 for NRC discharge without prior admission_weight_kg)
            cmam_cid = f"CASE-CMAM-{tag}"
            nrc_cid = f"CASE-NRC-{tag}"
            case_ids.extend([cmam_cid, nrc_cid])
            async with AsyncSessionLocal() as db:
                await set_system_rls_context(db)
                db.add_all(
                    [
                        CaseRecord(
                            case_id=cmam_cid,
                            pseudonym_id=ch_pid,
                            awc_id="AWC-GDC-001",
                            village_lgd_code="538401",
                            sector_id="GDC-SEC-01",
                            block_id="GDC-BLK-01",
                            phc_id="PHC-GDC-01",
                            status=CaseStatus.ARRIVED_VERIFIED.value,
                            tier1_primary_flag=ClinicalFlag.SAM_UNCOMPLICATED.value,
                            care_level=CareLevel.SAM_UNCOMPLICATED_AWC_PHC.value,
                            owner_user_id=mo_id,
                            owner_role=Role.PHC_MO.value,
                            sla_due_at=now + timedelta(hours=24),
                        ),
                        CaseRecord(
                            case_id=nrc_cid,
                            pseudonym_id=ch_pid,
                            awc_id="AWC-GDC-001",
                            village_lgd_code="538401",
                            sector_id="GDC-SEC-01",
                            block_id="GDC-BLK-01",
                            phc_id="PHC-GDC-01",
                            status=CaseStatus.IN_NRC_CARE.value,
                            tier1_primary_flag=ClinicalFlag.SAM_COMPLICATED.value,
                            care_level=CareLevel.EXPRESS_LANE_NRC.value,
                            owner_user_id=mo_id,
                            owner_role=Role.PHC_MO.value,
                            sla_due_at=now + timedelta(days=7),
                            admission_weight_kg=None,
                        ),
                    ]
                )
                await db.commit()

            # 2. Triage CMAM + CMAM exit CURED
            tri = await client.post(
                f"/api/v1/cases/{cmam_cid}/triage",
                headers=mo_hdr,
                json={
                    "disposition": "OUTPATIENT_CMAM",
                    "arrival_weight_kg": 6.8,
                    "oedema_grade": "NONE",
                    "appetite_consumed_g": 35.0,
                    "cmam_regimen": {"dosage": "2 sachets/day"},
                    "transition_key": f"tri-{tag}",
                },
            )
            assert tri.status_code == 200, tri.text
            assert tri.json()["status"] == "IN_FOLLOWUP"
            assert tri.json()["triage_appetite_passed"] is True

            cmam_exit = await client.post(
                f"/api/v1/cases/{cmam_cid}/cmam-exit",
                headers=mo_hdr,
                json={"final_weight_kg": 8.1, "final_muac_cm": 12.8, "outcome": "CURED"},
            )
            assert cmam_exit.status_code == 200, cmam_exit.text
            assert cmam_exit.json()["status"] == "CLOSED_RECOVERED"
            assert cmam_exit.json()["closure_outcome"] == "PHC_OUTPATIENT_TREATED"

            # 3. Discharge NRC case without prior admission_weight_kg + counter-referral note
            disch = await client.post(
                f"/api/v1/cases/{nrc_cid}/discharge",
                headers=mo_hdr,
                json={
                    "admission_weight_kg": 6.0,
                    "discharge_weight_kg": 7.1,
                    "target_weight_kg": 7.8,
                    "counter_referral_note": "Monitor appetite daily; return if fever.",
                    "counter_referral_feeding_plan": "5x energy-dense local meals",
                    "transition_key": f"disch-{tag}",
                },
            )
            assert disch.status_code == 200, disch.text
            assert disch.json()["status"] == "POST_DISCHARGE_FOLLOWUP"
            assert disch.json()["counter_referral_note"] == "Monitor appetite daily; return if fever."

            # 4. Post-discharge follow-up inserts a real measurement row
            pdf = await client.post(
                f"/api/v1/cases/{nrc_cid}/post-discharge-followup",
                headers=aww_hdr,
                json={"day_offset": 15, "weight_kg": 7.3, "oedema_grade": "NONE"},
            )
            assert pdf.status_code == 200, pdf.text
            meas_id = pdf.json()["task"]["completed_measurement_id"]
            assert meas_id is not None

            async with AsyncSessionLocal() as db:
                await set_system_rls_context(db)
                meas_row = await db.scalar(
                    select(MeasurementReadOnly).where(MeasurementReadOnly.measurement_id == meas_id)
                )
                assert meas_row is not None
                assert meas_row.source == "POST_DISCHARGE_FOLLOWUP"

            # 5. Revoke consent -> counter_referral_note & feeding_plan redacted
            rev = await client.post(
                f"/api/v1/consent/{consent_ids[ch_pid]}/revoke",
                headers=aww_hdr,
                json={"reason": "Guardian revoked"},
            )
            assert rev.status_code == 200, rev.text
            tl_after = await client.get(f"/api/v1/cases/{nrc_cid}/post-discharge-timeline", headers=aww_hdr)
            assert tl_after.status_code == 200
            assert tl_after.json()["counter_referral_note"] is None
            assert tl_after.json()["counter_referral_feeding_plan"] is None
    finally:
        await _cleanup_phase2(user_ids=user_ids, pseudonym_ids=pids, case_ids=case_ids)


@pytest.mark.asyncio
async def test_phase2_asha_maternal_anc_convergence_and_outbox() -> None:
    await reset_rate_limits()
    tag = uuid4().hex[:6]
    aww_id = f"p2-aww3-{tag}"
    asha_id = f"p2-asha3-{tag}"
    sup_id = f"p2-sup3-{tag}"
    mo_id = f"p2-mo3-{tag}"
    user_ids = [aww_id, asha_id, sup_id, mo_id]
    pids: list[str] = []
    case_ids: list[str] = []

    await _create_user(user_id=aww_id, role=Role.AWW, awc_id="AWC-GDC-001", village_lgd_code="538401", sector_id="GDC-SEC-01", block_id="GDC-BLK-01", phc_id="PHC-GDC-01")
    await _create_user(user_id=asha_id, role=Role.ASHA, village_lgd_code="538401", sector_id="GDC-SEC-01", block_id="GDC-BLK-01", phc_id="PHC-GDC-01")
    await _create_user(user_id=sup_id, role=Role.SUPERVISOR, sector_id="GDC-SEC-01", block_id="GDC-BLK-01")
    await _create_user(user_id=mo_id, role=Role.PHC_MO, block_id="GDC-BLK-01", phc_id="PHC-GDC-01")

    mother_pid = f"PS-M-{tag}"
    pids.append(mother_pid)

    try:
        assert HBNC_VISIT_DAYS == (1, 3, 7, 14, 21, 28, 42)
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as client:
            aww_hdr = await _login(client, aww_id)
            asha_hdr = await _login(client, asha_id)
            sup_hdr = await _login(client, sup_id)
            mo_hdr = await _login(client, mo_id)

            now = clock.get_now()
            # Mint child for MUAC + HBNC + convergence
            ch_res = await client.post(
                "/api/v1/identity/mint",
                headers=aww_hdr,
                json={
                    "source_child_ref": f"SRC-P2-{tag}",
                    "child_name": "Kiran P2",
                    "mother_name": "Laxmi P2",
                    "dob": (now.date() - timedelta(days=365)).isoformat(),
                    "sex": "F",
                    "awc_id": "AWC-GDC-001",
                    "village_lgd_code": "538401",
                    "sector_id": "GDC-SEC-01",
                    "block_id": "GDC-BLK-01",
                    "district_id": "GDC",
                    "guardian_phone": f"96{uuid4().int % 10**8:08d}",
                },
            )
            assert ch_res.status_code == 200, ch_res.text
            ch_pid = ch_res.json()["pseudonym_id"]
            pids.append(ch_pid)

            # Seed unlinked high-risk MaternalProfile (>14d old) for convergence & ANC alerts
            async with AsyncSessionLocal() as db:
                await set_system_rls_context(db)
                await db.execute(
                    text(
                        """
                        INSERT INTO clinical_core.maternal_profiles (
                            mother_pseudonym_id, awc_id, village_lgd_code, gestational_week,
                            hb_g_dl, last_bp_mmhg, hypertension_flag, updated_at
                        ) VALUES (
                            :mpid, 'AWC-GDC-001', '538401', 26, 6.2, '150/96', true, :old_ts
                        )
                        """
                    ),
                    {"mpid": mother_pid, "old_ts": now - timedelta(days=18)},
                )
                await db.commit()

            # 1. Live convergence returns DB row for mother_pid
            conv = await client.get("/api/v1/analytics/cross-portal-dropoffs?awc_id=AWC-GDC-001", headers=sup_hdr)
            assert conv.status_code == 200, conv.text
            assert any(a["pseudonym_id"] == mother_pid for a in conv.json()["alerts"])

            # 2. Maternal ANC visit + PHC anc-alerts + anc-interventions
            mv = await client.post(
                "/api/v1/clinical/maternal-visits",
                headers=asha_hdr,
                json={
                    "mother_pseudonym_id": mother_pid,
                    "gestational_week": 28,
                    "hb_g_dl": 6.4,
                    "bp_mmhg": "152/96",
                    "ifa_compliant": False,
                    "danger_signs": ["BLURRED_VISION"],
                },
            )
            assert mv.status_code == 200, mv.text
            assert mv.json()["auto_alert_created"] is True
            anc_int_id = mv.json()["intervention_id"]

            alerts = await client.get("/api/v1/phc/anc-alerts", headers=mo_hdr)
            assert alerts.status_code == 200, alerts.text
            assert any(a["mother_pseudonym_id"] == mother_pid for a in alerts.json())

            iv = await client.post(
                "/api/v1/clinical/anc-interventions",
                headers=mo_hdr,
                json={
                    "mother_pseudonym_id": mother_pid,
                    "intervention_id": anc_int_id,
                    "action": "CLINICAL_CLEARANCE",
                    "clearance_status": "CLEARED",
                    "doctor_confirmed": True,
                    "hb_g_dl": 8.4,
                    "bp_mmhg": "122/80",
                    "note": "BP controlled and Hb stabilised after IV Iron.",
                },
            )
            assert iv.status_code == 200, iv.text
            assert iv.json()["clearance_status"] == "CLEARED"

            # 3. ASHA HBNC visit with urgent_phc_referred=True creates real CaseRecord + escort barrier
            hv = await client.post(
                "/api/v1/asha/visits",
                headers=asha_hdr,
                json={
                    "pseudonym_id": ch_pid,
                    "visit_type": "HBNC",
                    "day_offset": 1,
                    "vitals": {"weight_kg": 1.9, "temperature_c": 37.9},
                    "breastfeeding_ok": False,
                    "cord_care_ok": True,
                    "danger_signs": ["LETHARGY"],
                    "urgent_phc_referred": True,
                    "notes": "Day 1 LBW lethargic newborn",
                },
            )
            assert hv.status_code == 200, hv.text
            created_cid = hv.json()["case_id"]
            assert created_cid is not None
            case_ids.append(created_cid)

            esc = await client.post(
                f"/api/v1/cases/{created_cid}/escort",
                headers=asha_hdr,
                json={
                    "escort_status": "DELAYED",
                    "escort_barrier_reason": "TRANSPORT_UNAVAILABLE",
                    "escort_notes": "No auto available till evening",
                },
            )
            assert esc.status_code == 200, esc.text
            assert esc.json()["escort_status"] == "DELAYED"

            barriers = await client.get("/api/v1/cases/escort-barriers", headers=sup_hdr)
            assert barriers.status_code == 200
            assert any(b["case_id"] == created_cid for b in barriers.json())

            # 4. Community MUAC < 11.5 auto-flags AWW without writing to measurements
            muac_res = await client.post(
                "/api/v1/asha/muac-screenings",
                headers=asha_hdr,
                json={"pseudonym_id": ch_pid, "muac_cm": 11.1},
            )
            assert muac_res.status_code == 200, muac_res.text
            assert muac_res.json()["band"] == "RED"
            flag_id = muac_res.json()["urgent_flag_id"]
            assert flag_id is not None

            ack = await client.post(f"/api/v1/asha/flags/{flag_id}/acknowledge", headers=aww_hdr)
            assert ack.status_code == 200
            assert ack.json()["status"] == "ACKNOWLEDGED"

            meas_list = await client.get(f"/api/v1/measurements?pseudonym_id={ch_pid}", headers=aww_hdr)
            assert meas_list.status_code == 200
            assert meas_list.json()["total"] == 0

            # 5. ASHA_VISIT + ASHA_COSIGN (same-device conflict) in /sync/outbox
            ho = await client.post(
                "/api/v1/handovers/initiate",
                headers={**aww_hdr, "X-Device-Id": "DEV-SAME-01"},
                json={
                    "pseudonym_id": ch_pid,
                    "awc_id": "AWC-GDC-001",
                    "item_type": "TAKE_HOME_RATION_750G",
                    "child_qr_present": False,
                    "no_qr_reason": "CARD_LOST",
                },
            )
            assert ho.status_code == 200, ho.text
            hid = ho.json()["handover_id"]

            outbox = await client.post(
                "/api/v1/sync/outbox",
                headers=asha_hdr,
                json={
                    "events": [
                        {
                            "client_event_id": str(uuid4()),
                            "event_type": "ASHA_VISIT",
                            "captured_at_device_utc": now.isoformat(),
                            "payload": {
                                "pseudonym_id": ch_pid,
                                "visit_type": "HBNC",
                                "day_offset": 7,
                                "vitals": {"weight_kg": 2.3},
                                "breastfeeding_ok": True,
                                "cord_care_ok": True,
                            },
                        },
                        {
                            "client_event_id": str(uuid4()),
                            "event_type": "ASHA_COSIGN",
                            "captured_at_device_utc": now.isoformat(),
                            "payload": {
                                "handover_id": hid,
                                "asha_device_id": "DEV-SAME-01",
                            },
                        },
                    ]
                },
            )
            assert outbox.status_code == 200, outbox.text
            res_items = outbox.json()["results"]
            assert res_items[0]["status"] == "APPLIED"
            assert res_items[1]["status"] == "CONFLICT"
    finally:
        await _cleanup_phase2(user_ids=user_ids, pseudonym_ids=pids, case_ids=case_ids)
