from datetime import date, datetime, timedelta, timezone
from uuid import uuid4
from httpx import ASGITransport, AsyncClient
import pytest
from sqlalchemy import delete, select

from app.auth.models import AuthSession, User
from app.auth.security import hash_mpin
from app.cases.intake import CaseIntakeService
from app.cases.models import (
    BlockTriageState,
    CaseEvent,
    CaseRecord,
    MeasurementReadOnly,
    PostDischargeTask,
    ShadowAlertLog,
)
from app.cases.tasks import run_sla_watchdog
from app.cases.triage_controls import check_or_trigger_batch_triage, reset_local_mo_caps
from app.core.celery_app import celery_app
from app.identity.crypto import encrypt_pii
from app.identity.models import Beneficiary, BeneficiaryPii, ConsentGrant
from app.main import app
from app.shared import clock
from app.shared.auth_stub import set_system_rls_context
from app.shared.clinical_dto import EvaluatedMeasurementDTO
from app.shared.db import AsyncSessionLocal
from app.shared.enums import (
    CareLevel,
    CaseStatus,
    ClinicalFlag,
    POST_DISCHARGE_VISIT_DAYS,
    QualityStatus,
    Role,
    UrgencyTier,
)
from app.shared.notification_dto import NotificationRequestDTO


class RecordingNotifier:
    def __init__(self) -> None:
        self.sent: list[NotificationRequestDTO] = []

    async def dispatch(self, db, dto: NotificationRequestDTO) -> str:
        self.sent.append(dto)
        return f"rec-notif-{len(self.sent)}"


async def _seed_express_users(prefix: str, block_id: str, phc_id: str) -> dict[str, str]:
    specs = [
        ("sup", Role.SUPERVISOR, None, "GDC-SEC-01", None, None),
        ("phc", Role.PHC_MO, None, None, None, phc_id),
        ("cdpo", Role.CDPO, None, None, block_id, None),
        ("aww", Role.AWW, "AWC-GDC-001", None, None, None),
    ]
    ids: dict[str, str] = {}
    mpin_hash, mpin_salt = hash_mpin("5678")
    async with AsyncSessionLocal() as db:
        await set_system_rls_context(db)
        for key, role, awc, sector, block, phc in specs:
            uid = f"{prefix}-{key}"
            db.add(
                User(
                    user_id=uid,
                    phone_or_login=uid,
                    mpin_hash=mpin_hash,
                    mpin_salt=mpin_salt,
                    role=role.value,
                    awc_id=awc,
                    sector_id=sector,
                    block_id=block,
                    phc_id=phc,
                    is_active=True,
                )
            )
            ids[key] = uid
        await db.commit()
    return ids


async def _seed_beneficiaries(prefix: str, count: int, block_id: str) -> list[str]:
    pids: list[str] = []
    async with AsyncSessionLocal() as db:
        await set_system_rls_context(db)
        for i in range(count):
            pid = f"PS-GDC-{uuid4().hex[:6].upper()}"
            db.add(
                Beneficiary(
                    pseudonym_id=pid,
                    source_child_ref=f"{prefix}-{i}",
                    awc_id="AWC-GDC-001",
                    village_lgd_code="538401",
                    sector_id="GDC-SEC-01",
                    block_id=block_id,
                    district_id="GDC",
                    sex="F",
                    dob=date(2025, 1, 10),
                )
            )
            pids.append(pid)
        await db.commit()
    return pids


async def _cleanup_express(
    user_ids: list[str], pids: list[str], block_id: str
) -> None:
    reset_local_mo_caps()
    async with AsyncSessionLocal() as db:
        await set_system_rls_context(db)
        if pids:
            case_ids = (
                await db.scalars(
                    select(CaseRecord.case_id).where(CaseRecord.pseudonym_id.in_(pids))
                )
            ).all()
            if case_ids:
                await db.execute(
                    delete(ShadowAlertLog).where(ShadowAlertLog.case_id.in_(case_ids))
                )
                await db.execute(
                    delete(PostDischargeTask).where(PostDischargeTask.case_id.in_(case_ids))
                )
                await db.execute(
                    delete(CaseEvent).where(CaseEvent.case_id.in_(case_ids))
                )
                await db.execute(
                    delete(CaseRecord).where(CaseRecord.case_id.in_(case_ids))
                )
            await db.execute(
                delete(ConsentGrant).where(ConsentGrant.pseudonym_id.in_(pids))
            )
            await db.execute(
                delete(BeneficiaryPii).where(BeneficiaryPii.pseudonym_id.in_(pids))
            )
            await db.execute(
                delete(MeasurementReadOnly).where(MeasurementReadOnly.pseudonym_id.in_(pids))
            )
            await db.execute(
                delete(Beneficiary).where(Beneficiary.pseudonym_id.in_(pids))
            )
        await db.execute(
            delete(BlockTriageState).where(BlockTriageState.block_id == block_id)
        )
        if user_ids:
            await db.execute(delete(AuthSession).where(AuthSession.user_id.in_(user_ids)))
            await db.execute(delete(User).where(User.user_id.in_(user_ids)))
        await db.commit()


@pytest.mark.asyncio
async def test_daily_mo_cap_overflow_and_measurement_only_sam_isolation(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("DEMO_TIME_WARP", "false")
    monkeypatch.setenv("MO_DAILY_URGENT_CAP", "5")
    reset_local_mo_caps()

    prefix = f"cap-{uuid4().hex[:6]}"
    block_id = "GDC-BLK-01"
    phc_id = "PHC-GDC-01"
    users = await _seed_express_users(prefix, block_id, phc_id)
    pids = await _seed_beneficiaries(prefix, 7, block_id)
    notifier = RecordingNotifier()
    intake = CaseIntakeService(notifier=notifier)

    try:
        now = datetime.now(timezone.utc)
        async with AsyncSessionLocal() as db:
            # Measurement-only SAM_UNCOMPLICATED -> Supervisor 12h SLA, NEVER Express Lane
            sam_uncomp = await intake.process_evaluation(
                db,
                EvaluatedMeasurementDTO(
                    pseudonym_id=pids[0],
                    awc_id="AWC-GDC-001",
                    village_lgd_code="538401",
                    measurement_id=f"MEAS-{prefix}-0",
                    measurement_date=now.date(),
                    ingested_at=now,
                    quality_status=QualityStatus.VALID,
                    tier1_flags=[ClinicalFlag.SAM_UNCOMPLICATED],
                    care_level=CareLevel.SAM_UNCOMPLICATED_AWC_PHC,
                    oedema_grade="NONE",
                    danger_signs=[],
                    appetite_test_passed=True,
                    requires_express_lane=True,  # even if flagged, whitelist blocks bypass
                ),
            )
            assert sam_uncomp.resulting_status == CaseStatus.FLAGGED
            assert sam_uncomp.routed_to_express_lane is False
            sam_case = await db.scalar(
                select(CaseRecord).where(CaseRecord.case_id == sam_uncomp.case_id)
            )
            assert sam_case is not None
            assert sam_case.owner_role == Role.SUPERVISOR.value

            # Fire 6 Express Lane evaluations -> 5 express_lane + 1 same_day_overflow
            for idx in range(1, 7):
                res = await intake.process_evaluation(
                    db,
                    EvaluatedMeasurementDTO(
                        pseudonym_id=pids[idx],
                        awc_id="AWC-GDC-001",
                        village_lgd_code="538401",
                        measurement_id=f"MEAS-{prefix}-{idx}",
                        measurement_date=now.date(),
                        ingested_at=now,
                        quality_status=QualityStatus.VALID,
                        tier1_flags=[ClinicalFlag.SAM_COMPLICATED],
                        care_level=CareLevel.EXPRESS_LANE_NRC,
                        oedema_grade="+",
                        danger_signs=[],
                        requires_express_lane=True,
                    ),
                )
                assert res.routed_to_express_lane is True
                assert res.resulting_status == CaseStatus.REFERRED

        # 5 * 2 EXPRESS alerts + 1 ROUTINE PHC_OVERFLOW_DIGEST = 11 notifications
        assert len(notifier.sent) == 11
        assert notifier.sent[-1].template_key == "PHC_OVERFLOW_DIGEST"
        assert notifier.sent[-1].urgency == UrgencyTier.ROUTINE

        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://testserver"
        ) as client:
            phc_login = await client.post(
                "/api/v1/auth/login",
                json={"phone_or_login": users["phc"], "mpin": "5678"},
            )
            phc_headers = {"Authorization": f"Bearer {phc_login.json()['access_token']}"}
            inbox_resp = await client.get("/api/v1/phc/inbox", headers=phc_headers)
            assert inbox_resp.status_code == 200
            inbox = inbox_resp.json()
            assert len(inbox["express_lane"]) == 5
            assert len(inbox["same_day_overflow"]) == 1
            assert inbox["daily_cap_used"] == 6
            assert inbox["daily_cap_limit"] == 5
    finally:
        await _cleanup_express(list(users.values()), pids, block_id)


@pytest.mark.asyncio
async def test_two_hour_ack_escalation_shadow_mode_and_batch_triage(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("DEMO_TIME_WARP", "false")
    reset_local_mo_caps()

    prefix = f"triage-{uuid4().hex[:6]}"
    block_id = "GDC-BLK-01"
    phc_id = "PHC-GDC-01"
    users = await _seed_express_users(prefix, block_id, phc_id)
    pids = await _seed_beneficiaries(prefix, 3, block_id)
    notifier = RecordingNotifier()
    intake = CaseIntakeService(notifier=notifier)

    try:
        base_now = datetime(2026, 11, 27, 10, 0, 0, tzinfo=timezone.utc)
        monkeypatch.setattr(clock, "get_now", lambda: base_now)

        # 1. Fire an Express Lane evaluation -> unacknowledged
        async with AsyncSessionLocal() as db:
            express_res = await intake.process_evaluation(
                db,
                EvaluatedMeasurementDTO(
                    pseudonym_id=pids[0],
                    awc_id="AWC-GDC-001",
                    village_lgd_code="538401",
                    measurement_id=f"MEAS-{prefix}-ACK",
                    measurement_date=base_now.date(),
                    ingested_at=base_now,
                    quality_status=QualityStatus.VALID,
                    tier1_flags=[ClinicalFlag.SAM_COMPLICATED],
                    care_level=CareLevel.EXPRESS_LANE_NRC,
                    oedema_grade="+++",
                    requires_express_lane=True,
                ),
            )
        assert express_res.case_id is not None

        # Advance virtual clock +2h 05m and run SLA watchdog
        warped_now = base_now + timedelta(hours=2, minutes=5)
        monkeypatch.setattr(clock, "get_now", lambda: warped_now)
        watchdog_notifier = RecordingNotifier()
        async with AsyncSessionLocal() as db:
            first_run = await run_sla_watchdog(db, notifier=watchdog_notifier)
            assert any(c["case_id"] == express_res.case_id for c in first_run["escalated_cases"])

            escalated_case = await db.scalar(
                select(CaseRecord).where(CaseRecord.case_id == express_res.case_id)
            )
            assert escalated_case is not None
            assert escalated_case.escalation_level == 2
            assert escalated_case.owner_role == Role.CDPO.value

            # Second watchdog run must be idempotent
            second_run = await run_sla_watchdog(db, notifier=watchdog_notifier)
            assert not any(
                c["case_id"] == express_res.case_id for c in second_run["escalated_cases"]
            )
        assert len(watchdog_notifier.sent) == 1
        assert watchdog_notifier.sent[0].urgency == UrgencyTier.EXPRESS

        # 2. Enable Pilot Shadow Mode via CDPO endpoint
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://testserver"
        ) as client:
            cdpo_login = await client.post(
                "/api/v1/auth/login",
                json={"phone_or_login": users["cdpo"], "mpin": "5678"},
            )
            cdpo_headers = {"Authorization": f"Bearer {cdpo_login.json()['access_token']}"}
            shadow_toggle = await client.post(
                "/api/v1/cdpo/shadow-mode",
                headers=cdpo_headers,
                json={
                    "enabled": True,
                    "duration_days": 14,
                    "reason": "Pilot onboarding calibration window",
                },
            )
            assert shadow_toggle.status_code == 200
            assert shadow_toggle.json()["shadow_mode_until"] is not None

            shadow_notifier = RecordingNotifier()
            shadow_intake = CaseIntakeService(notifier=shadow_notifier)
            async with AsyncSessionLocal() as db:
                shadow_res = await shadow_intake.process_evaluation(
                    db,
                    EvaluatedMeasurementDTO(
                        pseudonym_id=pids[1],
                        awc_id="AWC-GDC-001",
                        village_lgd_code="538401",
                        measurement_id=f"MEAS-{prefix}-SHD",
                        measurement_date=warped_now.date(),
                        ingested_at=warped_now,
                        quality_status=QualityStatus.VALID,
                        tier1_flags=[ClinicalFlag.PW_SEVERE_ANAEMIA],
                        care_level=CareLevel.PW_EXPRESS_PHC,
                        requires_express_lane=True,
                    ),
                )
                shadow_row = await db.scalar(
                    select(ShadowAlertLog).where(
                        ShadowAlertLog.case_id == shadow_res.case_id
                    )
                )
                assert shadow_row is not None
            assert len(shadow_notifier.sent) == 0

            # Disable shadow mode, enable Surge/Batch-Triage -> routes to Supervisor batch queue
            await client.post(
                "/api/v1/cdpo/shadow-mode",
                headers=cdpo_headers,
                json={"enabled": False},
            )
            batch_toggle = await client.post(
                "/api/v1/cdpo/batch-triage",
                headers=cdpo_headers,
                json={
                    "active": True,
                    "duration_hours": 24,
                    "reason": "Monsoon referral surge triage",
                },
            )
            assert batch_toggle.status_code == 200
            assert batch_toggle.json()["batch_triage_active"] is True

            batch_notifier = RecordingNotifier()
            batch_intake = CaseIntakeService(notifier=batch_notifier)
            async with AsyncSessionLocal() as db:
                batch_res = await batch_intake.process_evaluation(
                    db,
                    EvaluatedMeasurementDTO(
                        pseudonym_id=pids[2],
                        awc_id="AWC-GDC-001",
                        village_lgd_code="538401",
                        measurement_id=f"MEAS-{prefix}-BAT",
                        measurement_date=warped_now.date(),
                        ingested_at=warped_now,
                        quality_status=QualityStatus.VALID,
                        tier1_flags=[ClinicalFlag.SAM_COMPLICATED],
                        care_level=CareLevel.EXPRESS_LANE_NRC,
                        oedema_grade="++",
                        requires_express_lane=True,
                    ),
                )
                batch_case = await db.scalar(
                    select(CaseRecord).where(CaseRecord.case_id == batch_res.case_id)
                )
                assert batch_case is not None
                assert batch_case.owner_role == Role.SUPERVISOR.value
                assert batch_case.is_overflow_queue is True
            assert len(batch_notifier.sent) == 1
            assert batch_notifier.sent[0].recipient_user_id == batch_case.owner_user_id
            assert batch_case.owner_user_id != ""

        # Verify Celery Beat schedule & surge auto-trigger helper
        assert "build-nightly-worklists" in celery_app.conf.beat_schedule
        assert "sla-watchdog-15m" in celery_app.conf.beat_schedule
        async with AsyncSessionLocal() as db:
            await set_system_rls_context(db)
            state_row = await db.scalar(
                select(BlockTriageState).where(BlockTriageState.block_id == block_id)
            )
            if state_row is not None:
                state_row.batch_triage_active = False
                state_row.batch_triage_expires_at = None
                await db.commit()
            auto_tripped = await check_or_trigger_batch_triage(
                db,
                block_id,
                warped_now,
                surge_min_alerts_24h=2,
                surge_multiplier=1.0,
            )
            assert auto_tripped is True
            await db.commit()
    finally:
        await _cleanup_express(list(users.values()), pids, block_id)


@pytest.mark.asyncio
async def test_post_discharge_loop_relapse_and_48h_overdue_escalation(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("DEMO_TIME_WARP", "false")
    reset_local_mo_caps()

    prefix = f"pdt-{uuid4().hex[:6]}"
    block_id = "GDC-BLK-01"
    phc_id = "PHC-GDC-01"
    users = await _seed_express_users(prefix, block_id, phc_id)
    pids = await _seed_beneficiaries(prefix, 2, block_id)

    try:
        base_now = datetime(2026, 11, 27, 8, 0, 0, tzinfo=timezone.utc)
        monkeypatch.setattr(clock, "get_now", lambda: base_now)

        case_relapse_id = f"CASE-{prefix}-REL"
        case_overdue_id = f"CASE-{prefix}-OVD"
        async with AsyncSessionLocal() as db:
            await set_system_rls_context(db)
            for idx, pid in enumerate(pids):
                db.add(
                    BeneficiaryPii(
                        pseudonym_id=pid,
                        child_name_enc=encrypt_pii(f"Child {idx}").encode("utf-8"),
                        mother_name_enc=encrypt_pii(f"Mother {idx}").encode("utf-8"),
                        dob_enc=encrypt_pii("2025-01-10").encode("utf-8"),
                        village_lgd_code="538401",
                        phonetic_surname="T230",
                        dob_year=2025,
                    )
                )
            await db.flush()
            for idx, pid in enumerate(pids):
                db.add(
                    ConsentGrant(
                        consent_id=f"cns-{prefix}-{idx}",
                        pseudonym_id=pid,
                        phc_referral_sharing=True,
                        abdm_record_sync=False,
                        sms_notifications=True,
                        channel="MOTHER_OTP",
                        notice_version="DPDP-2025-v1",
                        locale="mr",
                        status="ACTIVE",
                        granted_at=base_now,
                        retention_expires_at=base_now + timedelta(days=365),
                    )
                )
            db.add_all(
                [
                    CaseRecord(
                        case_id=case_relapse_id,
                        pseudonym_id=pids[0],
                        awc_id="AWC-GDC-001",
                        village_lgd_code="538401",
                        sector_id="GDC-SEC-01",
                        block_id=block_id,
                        phc_id=phc_id,
                        status=CaseStatus.IN_NRC_CARE.value,
                        tier1_primary_flag=ClinicalFlag.SAM_COMPLICATED.value,
                        care_level=CareLevel.EXPRESS_LANE_NRC.value,
                        owner_user_id=users["phc"],
                        owner_role=Role.PHC_MO.value,
                        sla_due_at=base_now + timedelta(days=7),
                    ),
                    CaseRecord(
                        case_id=case_overdue_id,
                        pseudonym_id=pids[1],
                        awc_id="AWC-GDC-001",
                        village_lgd_code="538401",
                        sector_id="GDC-SEC-01",
                        block_id=block_id,
                        phc_id=phc_id,
                        status=CaseStatus.IN_NRC_CARE.value,
                        tier1_primary_flag=ClinicalFlag.SAM_COMPLICATED.value,
                        care_level=CareLevel.EXPRESS_LANE_NRC.value,
                        owner_user_id=users["phc"],
                        owner_role=Role.PHC_MO.value,
                        sla_due_at=base_now + timedelta(days=7),
                    ),
                ]
            )
            await db.commit()

        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://testserver"
        ) as client:
            phc_login = await client.post(
                "/api/v1/auth/login",
                json={"phone_or_login": users["phc"], "mpin": "5678"},
            )
            phc_headers = {"Authorization": f"Bearer {phc_login.json()['access_token']}"}
            aww_login = await client.post(
                "/api/v1/auth/login",
                json={"phone_or_login": users["aww"], "mpin": "5678"},
            )
            aww_headers = {"Authorization": f"Bearer {aww_login.json()['access_token']}"}

            # Discharge both cases -> spawns 4 tasks at Day 15, 30, 45, 60
            for cid in (case_relapse_id, case_overdue_id):
                d_resp = await client.post(
                    f"/api/v1/cases/{cid}/discharge",
                    headers=phc_headers,
                    json={"admission_weight_kg": 6.2, "discharge_weight_kg": 7.1},
                )
                assert d_resp.status_code == 200
                assert d_resp.json()["status"] == "POST_DISCHARGE_FOLLOWUP"

            tl_resp = await client.get(
                f"/api/v1/cases/{case_relapse_id}/post-discharge-timeline",
                headers=aww_headers,
            )
            assert tl_resp.status_code == 200
            assert [t["day_offset"] for t in tl_resp.json()["tasks"]] == list(
                POST_DISCHARGE_VISIT_DAYS
            )

            # Day 15 relapse (6.8 kg < 7.1 kg) -> Express Lane REFERRED
            relapse_resp = await client.post(
                f"/api/v1/cases/{case_relapse_id}/post-discharge-followup",
                headers=aww_headers,
                json={"day_offset": 15, "weight_kg": 6.8},
            )
            assert relapse_resp.status_code == 200
            rel_body = relapse_resp.json()
            assert rel_body["relapse_detected"] is True
            assert rel_body["routed_to_express_lane"] is True
            assert rel_body["case_status"] == "REFERRED"
            assert rel_body["tier1_primary_flag"] == "POST_DISCHARGE_RELAPSE"

            # Advance clock past Day 30 + 49h -> Day 15 & Day 30 tasks on case_overdue_id become OVERDUE
            warped_day32 = base_now + timedelta(days=30, hours=49)
            monkeypatch.setattr(clock, "get_now", lambda: warped_day32)
            ovd_notifier = RecordingNotifier()
            async with AsyncSessionLocal() as db:
                wd_res = await run_sla_watchdog(db, notifier=ovd_notifier)
                assert any(
                    t["case_id"] == case_overdue_id and t["day_offset"] == 30
                    for t in wd_res["overdue_post_discharge_tasks"]
                )
                day30_task = await db.scalar(
                    select(PostDischargeTask).where(
                        PostDischargeTask.case_id == case_overdue_id,
                        PostDischargeTask.day_offset == 30,
                    )
                )
                assert day30_task is not None
                assert day30_task.status == "OVERDUE"
                assert day30_task.escalated_at is not None
            assert any(
                n.template_key == "POST_DISCHARGE_VISIT_OVERDUE" for n in ovd_notifier.sent
            )
    finally:
        await _cleanup_express(list(users.values()), pids, block_id)
