from __future__ import annotations

from datetime import timedelta
from uuid import uuid4

from httpx import ASGITransport, AsyncClient
import pytest
import pytest_asyncio
from sqlalchemy import select, text

from app.auth.models import User
from app.auth.security import hash_mpin
from app.cases.models import CaseEvent, CaseRecord
from app.cases.tasks import run_sla_watchdog
from app.clinical.engine import ClinicalEvaluateApiRequest
from app.clinical.models import MaternalProfile
from app.clinical.protocol_2023 import (
    evaluate_appetite_test,
    evaluate_child_protocol_2023,
    get_appetite_test_thresholds,
    normalize_oedema_grade,
)
from app.core.rate_limit import reset_rate_limits
from app.identity.models import Beneficiary
from app.main import app
from app.shared import clock
from app.shared.auth_stub import set_system_rls_context
from app.shared.db import AsyncSessionLocal, engine
from app.shared.enums import CareLevel, CaseStatus, ClinicalFlag, Role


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
    block_id: str = "GDC-BLK-01",
    phc_id: str | None = "PHC-GDC-01",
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
                district_id="GDC",
                preferred_locale="en",
                is_active=True,
            )
        )
        await db.commit()


async def _login(client: AsyncClient, user_id: str) -> dict[str, str]:
    resp = await client.post("/api/v1/auth/login", json={"phone_or_login": user_id, "mpin": "1234"})
    assert resp.status_code == 200, resp.text
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


async def _cleanup(*, user_ids: list[str], pids: list[str], cids: list[str]) -> None:
    async with AsyncSessionLocal() as db:
        await set_system_rls_context(db)
        if cids:
            await db.execute(
                text("DELETE FROM clinical_core.post_discharge_tasks WHERE case_id = ANY(:cids)"),
                {"cids": cids},
            )
            await db.execute(
                text("DELETE FROM clinical_core.case_events WHERE case_id = ANY(:cids)"),
                {"cids": cids},
            )
            await db.execute(
                text("DELETE FROM clinical_core.cases WHERE case_id = ANY(:cids)"),
                {"cids": cids},
            )
        if pids:
            await db.execute(
                text(
                    "DELETE FROM clinical_core.notification_logs "
                    "WHERE beneficiary_pseudonym_id = ANY(:pids)"
                ),
                {"pids": pids},
            )
            await db.execute(
                text(
                    "DELETE FROM clinical_core.case_events "
                    "WHERE case_id IN (SELECT case_id FROM clinical_core.cases WHERE pseudonym_id = ANY(:pids))"
                ),
                {"pids": pids},
            )
            await db.execute(
                text("DELETE FROM clinical_core.cases WHERE pseudonym_id = ANY(:pids)"),
                {"pids": pids},
            )
            await db.execute(
                text("DELETE FROM clinical_core.anc_interventions WHERE mother_pseudonym_id = ANY(:pids)"),
                {"pids": pids},
            )
            await db.execute(
                text("DELETE FROM clinical_core.maternal_anc_visits WHERE mother_pseudonym_id = ANY(:pids)"),
                {"pids": pids},
            )
            await db.execute(
                text("DELETE FROM clinical_core.maternal_profiles WHERE mother_pseudonym_id = ANY(:pids)"),
                {"pids": pids},
            )
            await db.execute(
                text("DELETE FROM pii_vault.beneficiary_pii WHERE pseudonym_id = ANY(:pids)"),
                {"pids": pids},
            )
            await db.execute(
                text("DELETE FROM clinical_core.beneficiaries WHERE pseudonym_id = ANY(:pids)"),
                {"pids": pids},
            )
        if user_ids:
            await db.execute(
                text("DELETE FROM clinical_core.auth_sessions WHERE user_id = ANY(:uids)"),
                {"uids": user_ids},
            )
            await db.execute(
                text("DELETE FROM clinical_core.users WHERE user_id = ANY(:uids)"),
                {"uids": user_ids},
            )
        await db.commit()


def test_appetite_test_brackets_and_4_level_oedema_pure() -> None:
    # Bracket 1: < 5.0 kg -> 15g offered, 11.25g minimum
    assert get_appetite_test_thresholds(4.2) == (15.0, 11.25)
    assert evaluate_appetite_test(4.2, 8.0, 11.2) == (11.25, False)
    assert evaluate_appetite_test(4.2, 8.0, 11.25) == (11.25, True)

    # Bracket 2: 5.0 - 9.9 kg -> 30g offered, 22.5g minimum
    assert get_appetite_test_thresholds(6.2) == (30.0, 22.5)
    assert evaluate_appetite_test(6.2, 12.0, 22.4) == (22.5, False)
    assert evaluate_appetite_test(6.2, 12.0, 13.0) == (22.5, False)
    assert evaluate_appetite_test(6.2, 12.0, 22.5) == (22.5, True)

    # Bracket 3: >= 10.0 kg -> 45g offered, 33.75g minimum
    assert get_appetite_test_thresholds(11.0) == (45.0, 33.75)
    assert evaluate_appetite_test(11.0, 24.0, 33.7) == (33.75, False)
    assert evaluate_appetite_test(11.0, 24.0, 33.75) == (33.75, True)

    # Protocol 2023 overrides forced appetite_test_passed=True when consumed_g < 75%
    proto = evaluate_child_protocol_2023(
        age_months=12.0,
        weight_kg=6.2,
        whz=-3.5,
        waz=-3.2,
        haz=-2.1,
        oedema_grade="MODERATE",
        appetite_consumed_g=13.0,
        appetite_test_passed=True,
    )
    assert proto.appetite_test_dose_g == 22.5
    assert proto.appetite_test_passed is False
    assert proto.requires_express_lane is True
    assert ClinicalFlag.SAM_COMPLICATED in proto.tier1_flags
    assert "BILATERAL_OEDEMA_SEVERE" in proto.danger_signs

    # 4 standard pedal oedema terms map cleanly
    assert normalize_oedema_grade("NONE") == "NONE"
    assert normalize_oedema_grade("No") == "NONE"
    assert normalize_oedema_grade("SLIGHT") == "+"
    assert normalize_oedema_grade("MODERATE") == "++"
    assert normalize_oedema_grade("SEVERE") == "+++"

    req = ClinicalEvaluateApiRequest(
        pseudonym_id="PS-GDC-OED01",
        awc_id="AWC-GDC-001",
        village_lgd_code="538401",
        measurement_id="MEAS-OED-01",
        sex="M",
        dob=clock.get_now().date() - timedelta(days=365),
        measurement_date=clock.get_now().date(),
        weight_kg=6.5,
        height_cm=74.0,
        posture="RECUMBENT",
        oedema_grade="SEVERE",
    )
    assert req.oedema_grade == "+++"


@pytest.mark.asyncio
async def test_batch2_appetite_endpoint_triage_oedema_and_discharge_weight_gates() -> None:
    await reset_rate_limits()
    tag = uuid4().hex[:6]
    mo_id = f"b2-mo-{tag}"
    user_ids = [mo_id]
    pid = f"PS-B2-{tag}"
    cid_tri = f"CASE-B2-TRI-{tag}"
    cid_dis = f"CASE-B2-DIS-{tag}"
    pids = [pid]
    cids = [cid_tri, cid_dis]

    await _create_user(user_id=mo_id, role=Role.PHC_MO, phc_id="PHC-GDC-01")
    now = clock.get_now()
    async with AsyncSessionLocal() as db:
        await set_system_rls_context(db)
        db.add(
            Beneficiary(
                pseudonym_id=pid,
                source_child_ref=f"SRC-B2-{tag}",
                awc_id="AWC-GDC-001",
                village_lgd_code="538401",
                sector_id="GDC-SEC-01",
                block_id="GDC-BLK-01",
                district_id="GDC",
                dob=now.date() - timedelta(days=540),
                sex="M",
            )
        )
        await db.flush()
        db.add_all(
            [
                CaseRecord(
                    case_id=cid_tri,
                    pseudonym_id=pid,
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
                    case_id=cid_dis,
                    pseudonym_id=pid,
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
                    admission_weight_kg=6.2,
                ),
            ]
        )
        await db.commit()

    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as client:
            mo_hdr = await _login(client, mo_id)

            # 1. Appetite test HTTP boundary checks across all 3 brackets
            cases_expected = [
                (4.2, 11.2, False, 15.0, 11.25),
                (4.2, 11.25, True, 15.0, 11.25),
                (6.2, 22.4, False, 30.0, 22.5),
                (6.2, 13.0, False, 30.0, 22.5),
                (6.2, 22.5, True, 30.0, 22.5),
                (11.0, 33.7, False, 45.0, 33.75),
                (11.0, 33.75, True, 45.0, 33.75),
            ]
            for weight_kg, consumed_g, passed, offered, min_req in cases_expected:
                r = await client.post(
                    "/api/v1/clinical/appetite-test",
                    headers=mo_hdr,
                    json={
                        "weight_kg": weight_kg,
                        "age_months": 14.0,
                        "consumed_g": consumed_g,
                        "passed": True,
                        "appetite_passed": True,
                    },
                )
                assert r.status_code == 200, r.text
                body = r.json()
                assert body["offered_feed_g"] == offered
                assert body["minimum_required_g"] == min_req
                assert body["passed"] is passed
                assert body["result"] == ("PASS" if passed else "FAIL")

            # 2. Case triage: 4-level oedema acceptance + forced appetite_passed override -> FAIL
            for oedema_term in ("NONE", "SLIGHT", "MODERATE", "SEVERE"):
                tri_oed = await client.post(
                    f"/api/v1/cases/{cid_tri}/triage",
                    headers=mo_hdr,
                    json={
                        "disposition": "INPATIENT_NRC",
                        "arrival_weight_kg": 6.2,
                        "oedema_grade": oedema_term,
                        "appetite_consumed_g": 13.0,
                        "appetite_passed": True,
                    },
                )
                assert tri_oed.status_code == 200, tri_oed.text

            async with AsyncSessionLocal() as db:
                await set_system_rls_context(db)
                tri_case = await db.scalar(select(CaseRecord).where(CaseRecord.case_id == cid_tri))
                assert tri_case is not None
                assert tri_case.triage_oedema_grade == "+++"
                assert tri_case.triage_appetite_passed is False

            # 3. Discharge plausibility check runs FIRST: 75 kg rejected with ERR_IMPLAUSIBLE_WEIGHT_FOR_AGE
            bad_dis = await client.post(
                f"/api/v1/cases/{cid_dis}/discharge",
                headers=mo_hdr,
                json={"discharge_weight_kg": 75.0},
            )
            assert bad_dis.status_code == 422, bad_dis.text
            assert bad_dis.json()["code"] == "ERR_IMPLAUSIBLE_WEIGHT_FOR_AGE"
            assert "Implausible weight for age" in bad_dis.json()["detail"]

            # Plausible weight drop (< 6.2 kg) without override/counter-referral note -> 422
            drop_no_note = await client.post(
                f"/api/v1/cases/{cid_dis}/discharge",
                headers=mo_hdr,
                json={"discharge_weight_kg": 5.9},
            )
            assert drop_no_note.status_code == 422

            # Plausible weight drop WITH clinical_override_note -> 200 + structured clinical warning flag
            drop_with_note = await client.post(
                f"/api/v1/cases/{cid_dis}/discharge",
                headers=mo_hdr,
                json={
                    "discharge_weight_kg": 5.9,
                    "clinical_override_note": "Oedema resolved after diuresis; dry weight documented.",
                },
            )
            assert drop_with_note.status_code == 200, drop_with_note.text
            dis_body = drop_with_note.json()
            assert dis_body["clinical_warning_flag"] == "DISCHARGE_WEIGHT_BELOW_ADMISSION"
            assert "DISCHARGE_WEIGHT_BELOW_ADMISSION" in dis_body["clinical_warnings"]
    finally:
        await _cleanup(user_ids=user_ids, pids=pids, cids=cids)


@pytest.mark.asyncio
async def test_batch2_anc_clinical_gates_and_audit_log() -> None:
    await reset_rate_limits()
    tag = uuid4().hex[:6]
    mo_id = f"b2-anc-mo-{tag}"
    mother_pid = f"PS-M-B2-{tag}"
    user_ids = [mo_id]
    pids = [mother_pid]

    await _create_user(user_id=mo_id, role=Role.PHC_MO, phc_id="PHC-GDC-01")
    async with AsyncSessionLocal() as db:
        await set_system_rls_context(db)
        db.add(
            Beneficiary(
                pseudonym_id=mother_pid,
                source_child_ref=f"SRC-M-B2-{tag}",
                awc_id="AWC-GDC-001",
                village_lgd_code="538401",
                sector_id="GDC-SEC-01",
                block_id="GDC-BLK-01",
                district_id="GDC",
                dob=clock.get_now().date() - timedelta(days=9000),
                sex="F",
            )
        )
        await db.flush()
        db.add(
            MaternalProfile(
                mother_pseudonym_id=mother_pid,
                awc_id="AWC-GDC-001",
                village_lgd_code="538401",
                gestational_week=28,
                hb_g_dl=6.2,
                last_bp_mmhg="154/98",
                hypertension_flag=True,
                status="PREGNANT",
            )
        )
        await db.commit()

    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as client:
            mo_hdr = await _login(client, mo_id)

            # 1. Default status when an action is first logged -> UNDER_STABILISATION
            start = await client.post(
                "/api/v1/clinical/anc-interventions",
                headers=mo_hdr,
                json={
                    "mother_pseudonym_id": mother_pid,
                    "action": "IV_IRON_SUCROSE",
                    "clinical_notes": "Started IV iron sucrose infusion.",
                },
            )
            assert start.status_code == 200, start.text
            int_id = start.json()["intervention_id"]
            assert start.json()["clearance_status"] == "UNDER_STABILISATION"

            # 2. STABILIZED rejects missing notes / vitals, accepts improving borderline vitals
            stab_missing_vitals = await client.post(
                "/api/v1/clinical/anc-interventions",
                headers=mo_hdr,
                json={
                    "mother_pseudonym_id": mother_pid,
                    "intervention_id": int_id,
                    "action": "IV_IRON_SUCROSE",
                    "clearance_status": "STABILIZED",
                    "clinical_notes": "Vitals improving",
                },
            )
            assert stab_missing_vitals.status_code == 422

            stab_ok = await client.post(
                "/api/v1/clinical/anc-interventions",
                headers=mo_hdr,
                json={
                    "mother_pseudonym_id": mother_pid,
                    "intervention_id": int_id,
                    "action": "IV_IRON_SUCROSE",
                    "clearance_status": "STABILIZED",
                    "clinical_notes": "Improving after dose 1; continue monitoring.",
                    "hb_g_dl": 7.5,
                    "bp_mmhg": "138/88",
                },
            )
            assert stab_ok.status_code == 200, stab_ok.text
            assert stab_ok.json()["clearance_status"] == "STABILIZED"

            # 3. FRU_REFERRAL rejects empty notes or missing referral_reason
            fru_no_notes = await client.post(
                "/api/v1/clinical/anc-interventions",
                headers=mo_hdr,
                json={
                    "mother_pseudonym_id": mother_pid,
                    "intervention_id": int_id,
                    "action": "FRU_REFERRAL",
                    "clearance_status": "FRU_REFERRAL",
                    "clinical_notes": "   ",
                    "referral_reason": "Persistent severe hypertension",
                },
            )
            assert fru_no_notes.status_code == 422

            fru_no_reason = await client.post(
                "/api/v1/clinical/anc-interventions",
                headers=mo_hdr,
                json={
                    "mother_pseudonym_id": mother_pid,
                    "intervention_id": int_id,
                    "action": "FRU_REFERRAL",
                    "clearance_status": "FRU_REFERRAL",
                    "clinical_notes": "Referred to district FRU for specialist obs care.",
                },
            )
            assert fru_no_reason.status_code == 422

            fru_ok = await client.post(
                "/api/v1/clinical/anc-interventions",
                headers=mo_hdr,
                json={
                    "mother_pseudonym_id": mother_pid,
                    "intervention_id": int_id,
                    "action": "FRU_REFERRAL",
                    "clearance_status": "FRU_REFERRAL",
                    "clinical_notes": "Ambulance arranged to Gadchiroli DH FRU.",
                    "referral_reason": "Suspected pre-eclampsia escalation",
                },
            )
            assert fru_ok.status_code == 200, fru_ok.text
            assert fru_ok.json()["clearance_status"] == "FRU_REFERRAL"

            # 4. CLEARED gates: reject empty notes, Hb 6.2, BP 154/98, missing confirmation, critical flags
            bad_clear_payloads = [
                {
                    "clinical_notes": "  ",
                    "hb_g_dl": 8.0,
                    "bp_mmhg": "124/80",
                    "doctor_confirmed": True,
                },
                {
                    "clinical_notes": "Attempt clear",
                    "hb_g_dl": 6.2,
                    "bp_mmhg": "124/80",
                    "doctor_confirmed": True,
                },
                {
                    "clinical_notes": "Attempt clear",
                    "hb_g_dl": 8.0,
                    "bp_mmhg": "154/98",
                    "doctor_confirmed": True,
                },
                {
                    "clinical_notes": "Attempt clear",
                    "hb_g_dl": 8.0,
                    "bp_mmhg": "124/80",
                    "doctor_confirmed": False,
                },
                {
                    "clinical_notes": "Attempt clear",
                    "hb_g_dl": 8.0,
                    "bp_mmhg": "124/80",
                    "doctor_confirmed": True,
                    "unresolved_critical_flags": ["ECLAMPSIA"],
                },
            ]
            for extra in bad_clear_payloads:
                bad_clear = await client.post(
                    "/api/v1/clinical/anc-interventions",
                    headers=mo_hdr,
                    json={
                        "mother_pseudonym_id": mother_pid,
                        "intervention_id": int_id,
                        "action": "CLINICAL_CLEARANCE",
                        "clearance_status": "CLEARED",
                        **extra,
                    },
                )
                assert bad_clear.status_code == 422, f"Expected 422 for {extra}"

            cleared_ok = await client.post(
                "/api/v1/clinical/anc-interventions",
                headers=mo_hdr,
                json={
                    "mother_pseudonym_id": mother_pid,
                    "intervention_id": int_id,
                    "action": "CLINICAL_CLEARANCE",
                    "clearance_status": "CLEARED",
                    "clinical_notes": "Hb recovered and BP normotensive on follow-up.",
                    "hb_g_dl": 8.2,
                    "bp_mmhg": "126/80",
                    "doctor_confirmed": True,
                },
            )
            assert cleared_ok.status_code == 200, cleared_ok.text
            assert cleared_ok.json()["clearance_status"] == "CLEARED"

            # Verify every transition is logged to clinical_core.audit_log
            async with AsyncSessionLocal() as db:
                await set_system_rls_context(db)
                logs = (
                    await db.execute(
                        text(
                            "SELECT action, target_id, payload_hash FROM clinical_core.audit_log "
                            "WHERE actor_id = :aid AND action = 'ANC_INTERVENTION_LOGGED' "
                            "ORDER BY seq_id ASC"
                        ),
                        {"aid": mo_id},
                    )
                ).all()
                assert len(logs) == 4
                assert all(row[1] == int_id for row in logs)
    finally:
        await _cleanup(user_ids=user_ids, pids=pids, cids=[])


@pytest.mark.asyncio
async def test_batch2_anc_critical_vitals_require_fru_and_escalate_to_asha() -> None:
    await reset_rate_limits()
    tag = uuid4().hex[:6]
    mo_id = f"b2-crit-mo-{tag}"
    asha_id = f"b2-crit-asha-{tag}"
    sup_id = f"b2-crit-sup-{tag}"
    cdpo_id = f"b2-crit-cdpo-{tag}"
    mother_pid = f"PS-M-CRIT-{tag}"
    user_ids = [mo_id, asha_id, sup_id, cdpo_id]
    pids = [mother_pid]

    await _create_user(user_id=mo_id, role=Role.PHC_MO, phc_id="PHC-GDC-01")
    await _create_user(
        user_id=asha_id,
        role=Role.ASHA,
        awc_id="AWC-GDC-001",
        village_lgd_code="538401",
        sector_id="GDC-SEC-01",
    )
    await _create_user(
        user_id=sup_id,
        role=Role.SUPERVISOR,
        sector_id="GDC-SEC-01",
    )
    await _create_user(user_id=cdpo_id, role=Role.CDPO, block_id="GDC-BLK-01")

    now = clock.get_now()
    async with AsyncSessionLocal() as db:
        await set_system_rls_context(db)
        db.add(
            Beneficiary(
                pseudonym_id=mother_pid,
                source_child_ref=f"SRC-M-CRIT-{tag}",
                awc_id="AWC-GDC-001",
                village_lgd_code="538401",
                sector_id="GDC-SEC-01",
                block_id="GDC-BLK-01",
                district_id="GDC",
                dob=now.date() - timedelta(days=9000),
                sex="F",
            )
        )
        await db.flush()
        db.add(
            MaternalProfile(
                mother_pseudonym_id=mother_pid,
                awc_id="AWC-GDC-001",
                village_lgd_code="538401",
                gestational_week=32,
                hb_g_dl=6.5,
                last_bp_mmhg="148/92",
                hypertension_flag=True,
                status="PREGNANT",
            )
        )
        await db.commit()

    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as client:
            mo_hdr = await _login(client, mo_id)

            # 1. Start treatment -> UNDER_STABILISATION
            init = await client.post(
                "/api/v1/clinical/anc-interventions",
                headers=mo_hdr,
                json={
                    "mother_pseudonym_id": mother_pid,
                    "action": "BLOOD_TRANSFUSION",
                    "clinical_notes": "Started packed red cell transfusion.",
                },
            )
            assert init.status_code == 200, init.text
            int_id = init.json()["intervention_id"]

            # 2. Hb 5.0 + BP 200/150 MUST reject STABILIZED & CLEARED with ERR_CRITICAL_VITALS_REQUIRE_FRU
            for attempted in ("STABILIZED", "CLEARED"):
                blocked = await client.post(
                    "/api/v1/clinical/anc-interventions",
                    headers=mo_hdr,
                    json={
                        "mother_pseudonym_id": mother_pid,
                        "intervention_id": int_id,
                        "action": "CLINICAL_CLEARANCE" if attempted == "CLEARED" else "BLOOD_TRANSFUSION",
                        "clearance_status": attempted,
                        "clinical_notes": "Attempt unsafe status with critical vitals",
                        "hb_g_dl": 5.0,
                        "bp_mmhg": "200/150",
                        "doctor_confirmed": True,
                    },
                )
                assert blocked.status_code == 422, blocked.text
                assert blocked.json()["code"] == "ERR_CRITICAL_VITALS_REQUIRE_FRU"

            # 3. Direct FRU_REFERRAL succeeds, logs ANC_CRITICAL_FRU_ESCALATION, and dispatches ASHA zero-PII alert
            fru = await client.post(
                "/api/v1/clinical/anc-interventions",
                headers=mo_hdr,
                json={
                    "mother_pseudonym_id": mother_pid,
                    "intervention_id": int_id,
                    "action": "FRU_REFERRAL",
                    "clearance_status": "FRU_REFERRAL",
                    "clinical_notes": "Critical anaemia & hypertensive crisis; emergency ambulance arranged.",
                    "referral_reason": "Hb 5.0 g/dL and BP 200/150 mmHg",
                    "hb_g_dl": 5.0,
                    "bp_mmhg": "200/150",
                },
            )
            assert fru.status_code == 200, fru.text
            fru_body = fru.json()
            assert fru_body["clearance_status"] == "FRU_REFERRAL"
            assert fru_body["escort_alert_dispatched"] is True
            case_id = fru_body["case_id"]
            assert case_id is not None

            async with AsyncSessionLocal() as db:
                await set_system_rls_context(db)
                case_row = await db.scalar(select(CaseRecord).where(CaseRecord.case_id == case_id))
                assert case_row is not None
                assert case_row.owner_role == Role.ASHA.value
                assert case_row.escalation_level == 0
                assert case_row.escort_status == "PENDING"

                ce = await db.scalar(
                    select(CaseEvent).where(
                        CaseEvent.case_id == case_id,
                        CaseEvent.notes.like("ANC_CRITICAL_FRU_ESCALATION:%"),
                    )
                )
                assert ce is not None

                audit_esc = await db.scalar(
                    text(
                        "SELECT target_id FROM clinical_core.audit_log "
                        "WHERE actor_id = :aid AND action = 'ANC_CRITICAL_FRU_ESCALATION' "
                        "AND target_id = :cid LIMIT 1"
                    ),
                    {"aid": mo_id, "cid": case_id},
                )
                assert audit_esc == case_id

                notif_row = (
                    await db.execute(
                        text(
                            "SELECT recipient_user_id, template_key, urgency, rendered_body "
                            "FROM clinical_core.notification_logs "
                            "WHERE beneficiary_pseudonym_id = :pid ORDER BY created_at DESC LIMIT 1"
                        ),
                        {"pid": mother_pid},
                    )
                ).first()
                assert notif_row is not None
                assert notif_row[1] == "PW_SEVERE_ANAEMIA"
                assert notif_row[2] == "EXPRESS"
                assert mother_pid in notif_row[3]

                # Simulate ASHA missing escort SLA -> L1 Supervisor -> L2 CDPO escalation
                case_row.sla_due_at = now - timedelta(minutes=5)
                await db.commit()
                res_l1 = await run_sla_watchdog(db)
                assert any(
                    e["case_id"] == case_id and e["escalation_level"] == 1 and e["owner_role"] == "SUPERVISOR"
                    for e in res_l1["escalated_cases"]
                )
                await db.refresh(case_row)
                assert case_row.escalation_level == 1
                assert case_row.owner_role == Role.SUPERVISOR.value

                case_row.sla_due_at = now - timedelta(minutes=5)
                await db.commit()
                res_l2 = await run_sla_watchdog(db)
                assert any(
                    e["case_id"] == case_id and e["escalation_level"] == 2 and e["owner_role"] == "CDPO"
                    for e in res_l2["escalated_cases"]
                )
                await db.refresh(case_row)
                assert case_row.escalation_level == 2
                assert case_row.owner_role == Role.CDPO.value
    finally:
        await _cleanup(user_ids=user_ids, pids=pids, cids=[])
