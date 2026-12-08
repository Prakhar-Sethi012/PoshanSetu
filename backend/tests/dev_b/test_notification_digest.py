from __future__ import annotations

from datetime import date, datetime, timezone
from uuid import uuid4

from httpx import ASGITransport, AsyncClient
import pytest
import pytest_asyncio
from sqlalchemy import delete, select, text

from app.auth.models import AuthSession, User
from app.auth.security import hash_mpin
from app.cases.intake import CaseIntakeService
from app.cases.models import (
    BlockTriageState,
    CaseEvent,
    CaseRecord,
    PostDischargeTask,
    ShadowAlertLog,
)
from app.cases.triage_controls import reset_local_mo_caps
from app.core.celery_app import celery_app
from app.core.config import Settings
from app.identity.models import Beneficiary, BeneficiaryPii, ConsentGrant
from app.main import app
from app.notifications.digest import (
    is_life_threatening_emergency,
    render_digest_summary,
)
from app.notifications.dispatcher import (
    _DEMO_OUTBOX,
    _LOCAL_ROUTINE_DAILY_COUNTS,
    LiveNotificationDispatcher,
    SafeNotificationPayload,
    render_and_dispatch_notification,
)
from app.notifications.tasks import run_flush_notification_digests
from app.shared import clock
from app.shared.auth_stub import set_system_rls_context
from app.shared.clinical_dto import EvaluatedMeasurementDTO
from app.shared.db import AsyncSessionLocal, engine
from app.shared.enums import (
    CareLevel,
    CaseStatus,
    ClinicalFlag,
    QualityStatus,
    Role,
    UrgencyTier,
)
from app.shared.notification_dto import NotificationRequestDTO, SafeTemplateVars


@pytest_asyncio.fixture(autouse=True)
async def _dispose_db_pool():
    """Dispose pooled asyncpg connections around function-scoped event loop tests."""
    await engine.dispose()
    yield
    await engine.dispose()


async def _seed_users(prefix: str) -> dict[str, str]:
    specs = [
        ("phc", Role.PHC_MO, None, None, None, "PHC-GDC-01"),
        ("aww", Role.AWW, "AWC-GDC-001", None, None, None),
        ("asha", Role.ASHA, None, None, None, None),
        ("sup", Role.SUPERVISOR, None, "GDC-SEC-01", None, None),
        ("dpo", Role.DPO, None, None, None, None),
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
                    district_id="GDC",
                    village_lgd_code="538401" if role == Role.ASHA else None,
                    preferred_locale="mr",
                    is_active=True,
                )
            )
            ids[key] = uid
        await db.commit()
    return ids


async def _seed_children(prefix: str, count: int, block_id: str = "GDC-BLK-01") -> list[str]:
    pids: list[str] = []
    async with AsyncSessionLocal() as db:
        await set_system_rls_context(db)
        for idx in range(count):
            pid = f"PS-GDC-{uuid4().hex[:6].upper()}"
            db.add(
                Beneficiary(
                    pseudonym_id=pid,
                    source_child_ref=f"{prefix}-{idx}",
                    awc_id="AWC-GDC-001",
                    village_lgd_code="538401",
                    sector_id="GDC-SEC-01",
                    block_id=block_id,
                    district_id="GDC",
                    sex="F",
                    dob=date(2025, 1, 15),
                )
            )
            pids.append(pid)
        await db.commit()
    return pids


async def _cleanup_test_artifacts(
    *,
    user_ids: list[str],
    pids: list[str],
    extra_notif_ids: list[str] | None = None,
) -> None:
    reset_local_mo_caps()
    _LOCAL_ROUTINE_DAILY_COUNTS.clear()
    _DEMO_OUTBOX.clear()
    async with AsyncSessionLocal() as db:
        await set_system_rls_context(db)
        if extra_notif_ids:
            await db.execute(
                text(
                    "DELETE FROM clinical_core.notification_logs WHERE notif_id = ANY(:nids)"
                ),
                {"nids": extra_notif_ids},
            )
        if pids:
            await db.execute(
                text(
                    "DELETE FROM clinical_core.notification_logs WHERE beneficiary_pseudonym_id = ANY(:pids)"
                ),
                {"pids": pids},
            )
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
                delete(Beneficiary).where(Beneficiary.pseudonym_id.in_(pids))
            )
        if user_ids:
            await db.execute(
                text(
                    "DELETE FROM clinical_core.notification_logs WHERE recipient_user_id = ANY(:uids)"
                ),
                {"uids": user_ids},
            )
            await db.execute(delete(AuthSession).where(AuthSession.user_id.in_(user_ids)))
            await db.execute(delete(User).where(User.user_id.in_(user_ids)))
        await db.execute(
            delete(BlockTriageState).where(BlockTriageState.block_id == "GDC-BLK-01")
        )
        await db.commit()


def test_is_life_threatening_emergency_classifier() -> None:
    assert is_life_threatening_emergency(clinical_flag=ClinicalFlag.PW_SEVERE_ANAEMIA.value) is True
    assert is_life_threatening_emergency(clinical_flag=ClinicalFlag.DAY1_VLBW_URGENT.value) is True
    assert is_life_threatening_emergency(clinical_flag=ClinicalFlag.POST_DISCHARGE_RELAPSE.value) is True

    assert is_life_threatening_emergency(oedema_grade="++") is True
    assert is_life_threatening_emergency(oedema_grade="+++") is True
    assert is_life_threatening_emergency(oedema_grade="+", danger_signs=[]) is False
    assert is_life_threatening_emergency(oedema_grade="+", danger_signs=["FEEDING_DIFFICULTY"]) is True

    assert is_life_threatening_emergency(appetite_test_passed=False) is True
    assert is_life_threatening_emergency(appetite_test_passed=True) is False

    for sign in (
        "convulsions",
        "LETHARGY",
        "UNCONSCIOUS",
        "FAST_BREATHING",
        "HYPOTHERMIA",
        "PERSISTENT_VOMITING",
        "SEVERE_DEHYDRATION",
        "SHOCK",
        "NOT_ABLE_TO_DRINK",
    ):
        assert is_life_threatening_emergency(danger_signs=[sign]) is True

    assert (
        is_life_threatening_emergency(
            clinical_flag=ClinicalFlag.SAM_COMPLICATED.value,
            oedema_grade="+",
            danger_signs=[],
            appetite_test_passed=True,
        )
        is False
    )


def test_render_digest_summary_zero_pii_guard() -> None:
    msg = render_digest_summary(
        locale="mr",
        overflow_count=2,
        routine_count=1,
        pseudonym_ids=["PS-GDC-111AAA", "PS-GDC-222BBB"],
    )
    assert "PS-GDC-111AAA" in msg
    assert "PoshanSetu" in msg

    with pytest.raises(ValueError, match="PII_LEAK_BLOCKED"):
        render_digest_summary(
            locale="en",
            overflow_count=1,
            routine_count=0,
            pseudonym_ids=["9876543210"],
        )


@pytest.mark.asyncio
async def test_overflow_digest_queue_and_life_threatening_bypass(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fixed_now = datetime(2026, 11, 28, 9, 30, 0, tzinfo=timezone.utc)
    monkeypatch.setenv("ENV", "demo")
    monkeypatch.setenv("MOCK_SMS", "true")
    monkeypatch.setenv("DEMO_TIME_WARP", "false")
    monkeypatch.setenv("MO_DAILY_URGENT_CAP", "5")
    monkeypatch.setattr(clock, "get_now", lambda: fixed_now)
    reset_local_mo_caps()
    _LOCAL_ROUTINE_DAILY_COUNTS.clear()
    _DEMO_OUTBOX.clear()

    prefix = f"dig-bypass-{uuid4().hex[:6]}"
    block_id = f"BLK-{prefix}"
    users = await _seed_users(prefix)
    pids = await _seed_children(prefix, 8, block_id=block_id)
    intake = CaseIntakeService(notifier=LiveNotificationDispatcher())

    try:
        async with AsyncSessionLocal() as db:
            # 1..5 reach MO_DAILY_URGENT_CAP with non-critical Express Lane criteria
            for idx in range(5):
                res = await intake.process_evaluation(
                    db,
                    EvaluatedMeasurementDTO(
                        pseudonym_id=pids[idx],
                        awc_id="AWC-GDC-001",
                        village_lgd_code="538401",
                        measurement_id=f"MEAS-{prefix}-{idx}",
                        measurement_date=fixed_now.date(),
                        ingested_at=fixed_now,
                        quality_status=QualityStatus.VALID,
                        tier1_flags=[ClinicalFlag.SAM_COMPLICATED],
                        care_level=CareLevel.EXPRESS_LANE_NRC,
                        oedema_grade="+",
                        danger_signs=[],
                        appetite_test_passed=True,
                        requires_express_lane=True,
                    ),
                )
                assert res.routed_to_express_lane is True
                assert res.resulting_status == CaseStatus.REFERRED

            # Case #6: Non-critical overflow -> DIGEST_QUEUED (OVERFLOW_DIGEST), visible in same_day_overflow[]
            overflow_res = await intake.process_evaluation(
                db,
                EvaluatedMeasurementDTO(
                    pseudonym_id=pids[5],
                    awc_id="AWC-GDC-001",
                    village_lgd_code="538401",
                    measurement_id=f"MEAS-{prefix}-5",
                    measurement_date=fixed_now.date(),
                    ingested_at=fixed_now,
                    quality_status=QualityStatus.VALID,
                    tier1_flags=[ClinicalFlag.SAM_COMPLICATED],
                    care_level=CareLevel.EXPRESS_LANE_NRC,
                    oedema_grade="+",
                    danger_signs=[],
                    appetite_test_passed=True,
                    requires_express_lane=True,
                ),
            )
            assert overflow_res.routed_to_express_lane is True
            assert overflow_res.case_id is not None

            case6 = await db.scalar(
                select(CaseRecord).where(CaseRecord.case_id == overflow_res.case_id)
            )
            assert case6 is not None
            assert case6.is_overflow_queue is True

            notif6 = (
                await db.execute(
                    text(
                        """
                        SELECT notif_id, urgency, delivery_status, sent_at
                        FROM clinical_core.notification_logs
                        WHERE beneficiary_pseudonym_id = :pid
                        ORDER BY created_at DESC
                        LIMIT 1
                        """
                    ),
                    {"pid": pids[5]},
                )
            ).mappings().first()
            assert notif6 is not None
            assert notif6["urgency"] == "OVERFLOW_DIGEST"
            assert notif6["delivery_status"] == "DIGEST_QUEUED"
            assert notif6["sent_at"] is None
            assert all(item["notif_id"] != notif6["notif_id"] for item in _DEMO_OUTBOX)

            overflow_audit = await db.scalar(
                text(
                    """
                    SELECT action FROM clinical_core.audit_log
                    WHERE target_id = :cid
                    ORDER BY seq_id DESC
                    LIMIT 1
                    """
                ),
                {"cid": overflow_res.case_id},
            )
            assert overflow_audit == "EXPRESS_LANE_OVERFLOW_QUEUED"

            # Case #7: Life-threatening emergency (oedema="++", CONVULSIONS) -> BYPASSES MO CAP!
            bypass_res = await intake.process_evaluation(
                db,
                EvaluatedMeasurementDTO(
                    pseudonym_id=pids[6],
                    awc_id="AWC-GDC-001",
                    village_lgd_code="538401",
                    measurement_id=f"MEAS-{prefix}-6",
                    measurement_date=fixed_now.date(),
                    ingested_at=fixed_now,
                    quality_status=QualityStatus.VALID,
                    tier1_flags=[ClinicalFlag.SAM_COMPLICATED],
                    care_level=CareLevel.EXPRESS_LANE_NRC,
                    oedema_grade="++",
                    danger_signs=["CONVULSIONS"],
                    requires_express_lane=True,
                ),
            )
            assert bypass_res.routed_to_express_lane is True
            assert bypass_res.case_id is not None

            case7 = await db.scalar(
                select(CaseRecord).where(CaseRecord.case_id == bypass_res.case_id)
            )
            assert case7 is not None
            assert case7.is_overflow_queue is False

            notif7_rows = (
                await db.execute(
                    text(
                        """
                        SELECT urgency, delivery_status, sent_at
                        FROM clinical_core.notification_logs
                        WHERE beneficiary_pseudonym_id = :pid
                        """
                    ),
                    {"pid": pids[6]},
                )
            ).mappings().all()
            assert len(notif7_rows) == 2
            assert all(r["urgency"] == UrgencyTier.EXPRESS.value for r in notif7_rows)
            assert all(r["delivery_status"] == "MOCK_SENT" for r in notif7_rows)
            assert all(r["sent_at"] is not None for r in notif7_rows)

            bypass_audit = await db.scalar(
                text(
                    """
                    SELECT action FROM clinical_core.audit_log
                    WHERE target_id = :cid
                    ORDER BY seq_id DESC
                    LIMIT 1
                    """
                ),
                {"cid": bypass_res.case_id},
            )
            assert bypass_audit == "EXPRESS_LANE_CAP_BYPASSED"

            # Case #8: Maternal critical emergency (PW_SEVERE_ANAEMIA) -> also BYPASSES MO CAP!
            pw_bypass_res = await intake.process_evaluation(
                db,
                EvaluatedMeasurementDTO(
                    pseudonym_id=pids[7],
                    awc_id="AWC-GDC-001",
                    village_lgd_code="538401",
                    measurement_id=f"MEAS-{prefix}-7",
                    measurement_date=fixed_now.date(),
                    ingested_at=fixed_now,
                    quality_status=QualityStatus.VALID,
                    tier1_flags=[ClinicalFlag.PW_SEVERE_ANAEMIA],
                    care_level=CareLevel.PW_EXPRESS_PHC,
                    requires_express_lane=True,
                ),
            )
            assert pw_bypass_res.case_id is not None
            case8 = await db.scalar(
                select(CaseRecord).where(CaseRecord.case_id == pw_bypass_res.case_id)
            )
            assert case8 is not None
            assert case8.is_overflow_queue is False

        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://testserver"
        ) as client:
            phc_login = await client.post(
                "/api/v1/auth/login",
                json={"phone_or_login": users["phc"], "mpin": "5678"},
            )
            assert phc_login.status_code == 200
            phc_headers = {"Authorization": f"Bearer {phc_login.json()['access_token']}"}

            inbox_resp = await client.get("/api/v1/phc/inbox", headers=phc_headers)
            assert inbox_resp.status_code == 200
            inbox = inbox_resp.json()
            overflow_ids = {item["case_id"] for item in inbox["same_day_overflow"]}
            express_ids = {item["case_id"] for item in inbox["express_lane"]}
            assert overflow_res.case_id in overflow_ids
            assert bypass_res.case_id in express_ids
            assert pw_bypass_res.case_id in express_ids
            assert inbox["daily_cap_used"] >= 8
    finally:
        await _cleanup_test_artifacts(user_ids=list(users.values()), pids=pids)


@pytest.mark.asyncio
async def test_flush_digest_endpoint_rbac_dry_run_and_bundling(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fixed_now = datetime(2026, 11, 28, 11, 0, 0, tzinfo=timezone.utc)
    monkeypatch.setenv("ENV", "demo")
    monkeypatch.setenv("MOCK_SMS", "true")
    monkeypatch.setenv("ROUTINE_DAILY_CAP", "1")
    monkeypatch.setattr(clock, "get_now", lambda: fixed_now)
    _LOCAL_ROUTINE_DAILY_COUNTS.clear()
    _DEMO_OUTBOX.clear()

    prefix = f"dig-flush-{uuid4().hex[:6]}"
    users = await _seed_users(prefix)
    pids = await _seed_children(prefix, 4)
    dispatcher = LiveNotificationDispatcher()
    summary_ids_to_clean: list[str] = []

    try:
        async with AsyncSessionLocal() as db:
            # 1. Queue 1 OVERFLOW_DIGEST alert for test PHC_MO
            await dispatcher.dispatch(
                db,
                NotificationRequestDTO(
                    recipient_user_id=users["phc"],
                    beneficiary_pseudonym_id=pids[0],
                    channel_preference="SMS",
                    template_key="PHC_OVERFLOW_DIGEST",
                    locale="mr",
                    urgency=UrgencyTier.ROUTINE,
                    template_vars=SafeTemplateVars(
                        pseudonym_id=pids[0],
                        urgency_tier="OVERFLOW_DIGEST",
                        deep_link="/phc/inbox",
                    ),
                ),
            )

            # 2. Send 2 ROUTINE alerts to test PHC_MO -> cap=1 means 2nd becomes DIGEST_QUEUED (ROUTINE)
            for p_idx in (1, 2):
                res = await render_and_dispatch_notification(
                    db,
                    SafeNotificationPayload(
                        pseudonym_id=pids[p_idx],
                        template_code="DAY1_LBW_HBNC",
                        language="mr",
                        urgency=UrgencyTier.ROUTINE,
                        awc_name="AWC-GDC-001",
                        village_name="Porla",
                        visit_window="Within 24h",
                        action_summary="HBNC home visit",
                        recipient_user_id=users["phc"],
                        channel_preference="SMS",
                    ),
                    dispatcher=dispatcher,
                )
                if p_idx == 2:
                    assert res["delivery_status"] == "DIGEST_QUEUED"

            # 3. Queue 1 OVERFLOW_DIGEST alert for test AWW
            await dispatcher.dispatch(
                db,
                NotificationRequestDTO(
                    recipient_user_id=users["aww"],
                    beneficiary_pseudonym_id=pids[3],
                    channel_preference="SMS",
                    template_key="PHC_OVERFLOW_DIGEST",
                    locale="mr",
                    urgency=UrgencyTier.ROUTINE,
                    template_vars=SafeTemplateVars(
                        pseudonym_id=pids[3],
                        urgency_tier="OVERFLOW_DIGEST",
                        deep_link="/cases",
                    ),
                ),
            )
            await db.commit()

        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://testserver"
        ) as client:
            async def _auth_headers(uname: str) -> dict[str, str]:
                r = await client.post(
                    "/api/v1/auth/login",
                    json={"phone_or_login": uname, "mpin": "5678"},
                )
                assert r.status_code == 200
                return {"Authorization": f"Bearer {r.json()['access_token']}"}

            phc_headers = await _auth_headers(users["phc"])
            aww_headers = await _auth_headers(users["aww"])
            sup_headers = await _auth_headers(users["sup"])
            dpo_headers = await _auth_headers(users["dpo"])

            # RBAC: PHC_MO and AWW cannot flush another user's queue -> 403
            forbidden_phc = await client.post(
                "/api/v1/notifications/flush-digest",
                headers=phc_headers,
                json={"recipient_user_id": users["aww"]},
            )
            assert forbidden_phc.status_code == 403

            forbidden_aww = await client.post(
                "/api/v1/notifications/flush-digest",
                headers=aww_headers,
                json={"recipient_user_id": users["phc"]},
            )
            assert forbidden_aww.status_code == 403

            # Dry-run preview by PHC_MO (flushes nothing in DB)
            dry_resp = await client.post(
                "/api/v1/notifications/flush-digest?dry_run=true",
                headers=phc_headers,
            )
            assert dry_resp.status_code == 200
            dry_body = dry_resp.json()
            assert dry_body["dry_run"] is True
            assert dry_body["flushed_groups"] == 1
            assert dry_body["bundled_notifications_count"] == 2
            assert dry_body["summary_messages_sent"] == 0
            assert dry_body["summaries"][0]["delivery_status"] == "DRY_RUN_PREVIEW"
            assert dry_body["summaries"][0]["overflow_count"] == 1
            assert dry_body["summaries"][0]["routine_count"] == 1

            # Live flush by PHC_MO for own queue (bundles OVERFLOW_DIGEST + ROUTINE into 1 summary)
            live_resp = await client.post(
                "/api/v1/notifications/flush-digest",
                headers=phc_headers,
            )
            assert live_resp.status_code == 200
            live_body = live_resp.json()
            assert live_body["dry_run"] is False
            assert live_body["flushed_groups"] == 1
            assert live_body["bundled_notifications_count"] == 2
            assert live_body["summary_messages_sent"] == 1
            grp = live_body["summaries"][0]
            assert grp["recipient_user_id"] == users["phc"]
            assert grp["recipient_role"] == Role.PHC_MO.value
            assert grp["delivery_status"] == "MOCK_SENT"
            assert grp["overflow_count"] == 1
            assert grp["routine_count"] == 1
            assert grp["summary_notif_id"] is not None
            summary_ids_to_clean.append(grp["summary_notif_id"])

            # Verify DB transitions for PHC_MO queued rows -> DIGEST_SENT, summary row -> DIGEST_SUMMARY
            async with AsyncSessionLocal() as db:
                await set_system_rls_context(db)
                phc_rows = (
                    await db.execute(
                        text(
                            """
                            SELECT notif_id, urgency, delivery_status, sent_at, rendered_body
                            FROM clinical_core.notification_logs
                            WHERE recipient_user_id = :uid
                            """
                        ),
                        {"uid": users["phc"]},
                    )
                ).mappings().all()
                bundled_rows = [r for r in phc_rows if r["notif_id"] != grp["summary_notif_id"]]
                summary_rows = [r for r in phc_rows if r["notif_id"] == grp["summary_notif_id"]]
                assert len(summary_rows) == 1
                assert summary_rows[0]["urgency"] == "DIGEST_SUMMARY"
                assert summary_rows[0]["delivery_status"] == "MOCK_SENT"
                assert pids[0] in summary_rows[0]["rendered_body"]
                assert pids[2] in summary_rows[0]["rendered_body"]

                queued_left = [r for r in bundled_rows if r["delivery_status"] == "DIGEST_QUEUED"]
                sent_bundles = [r for r in bundled_rows if r["delivery_status"] == "DIGEST_SENT"]
                assert len(queued_left) == 0
                assert len(sent_bundles) == 2
                assert all(r["sent_at"] is not None for r in sent_bundles)

                # AWW's queued alert must still be DIGEST_QUEUED
                aww_status = await db.scalar(
                    text(
                        """
                        SELECT delivery_status FROM clinical_core.notification_logs
                        WHERE recipient_user_id = :uid
                        """
                    ),
                    {"uid": users["aww"]},
                )
                assert aww_status == "DIGEST_QUEUED"

            # Verify summary message appears in /api/v1/demo/mock-sms-outbox
            outbox_resp = await client.get("/api/v1/demo/mock-sms-outbox")
            assert outbox_resp.status_code == 200
            outbox_ids = {m["notif_id"] for m in outbox_resp.json()["messages"]}
            assert grp["summary_notif_id"] in outbox_ids

            # DPO can target a specific recipient_user_id cross-user; SUPERVISOR can flush all
            dpo_empty = await client.post(
                "/api/v1/notifications/flush-digest",
                headers=dpo_headers,
                json={"recipient_user_id": users["phc"], "dry_run": True},
            )
            assert dpo_empty.status_code == 200
            assert dpo_empty.json()["flushed_groups"] == 0

            sup_flush = await client.post(
                "/api/v1/notifications/flush-digest",
                headers=sup_headers,
                json={"recipient_user_id": users["aww"]},
            )
            assert sup_flush.status_code == 200
            sup_body = sup_flush.json()
            assert sup_body["flushed_groups"] == 1
            assert sup_body["bundled_notifications_count"] == 1
            assert sup_body["summaries"][0]["recipient_user_id"] == users["aww"]
            if sup_body["summaries"][0]["summary_notif_id"]:
                summary_ids_to_clean.append(sup_body["summaries"][0]["summary_notif_id"])
    finally:
        await _cleanup_test_artifacts(
            user_ids=list(users.values()),
            pids=pids,
            extra_notif_ids=summary_ids_to_clean,
        )


@pytest.mark.asyncio
async def test_celery_beat_digest_task_and_config(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    assert Settings().digest_flush_interval_minutes == 240
    assert "flush-notification-digests" in celery_app.conf.beat_schedule
    entry = celery_app.conf.beat_schedule["flush-notification-digests"]
    assert entry["task"] == "app.notifications.tasks.flush_notification_digests"
    assert entry["schedule"] == 240.0 * 60.0

    fixed_now = datetime(2026, 11, 28, 12, 0, 0, tzinfo=timezone.utc)
    monkeypatch.setenv("ENV", "demo")
    monkeypatch.setenv("MOCK_SMS", "true")
    monkeypatch.setattr(clock, "get_now", lambda: fixed_now)

    prefix = f"dig-beat-{uuid4().hex[:6]}"
    users = await _seed_users(prefix)
    pids = await _seed_children(prefix, 1)
    dispatcher = LiveNotificationDispatcher()
    summary_ids: list[str] = []

    try:
        async with AsyncSessionLocal() as db:
            await dispatcher.dispatch(
                db,
                NotificationRequestDTO(
                    recipient_user_id=users["phc"],
                    beneficiary_pseudonym_id=pids[0],
                    channel_preference="PUSH",
                    template_key="PHC_OVERFLOW_DIGEST",
                    locale="en",
                    urgency=UrgencyTier.ROUTINE,
                    template_vars=SafeTemplateVars(
                        pseudonym_id=pids[0],
                        urgency_tier="OVERFLOW_DIGEST",
                        deep_link="/phc/inbox",
                    ),
                ),
            )
            await db.commit()

        async with AsyncSessionLocal() as db:
            result = await run_flush_notification_digests(
                db, recipient_user_id=users["phc"]
            )
            assert result["flushed_groups"] == 1
            assert result["summary_messages_sent"] == 1
            sid = result["summaries"][0]["summary_notif_id"]
            if sid:
                summary_ids.append(sid)
    finally:
        await _cleanup_test_artifacts(
            user_ids=list(users.values()),
            pids=pids,
            extra_notif_ids=summary_ids,
        )
