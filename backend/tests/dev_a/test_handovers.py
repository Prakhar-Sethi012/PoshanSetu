from datetime import date, datetime, timedelta, timezone
from uuid import uuid4
from httpx import ASGITransport, AsyncClient
import pytest
from sqlalchemy import delete, select, text

from app.auth.models import AuthSession, SyncProcessedEvent, User
from app.auth.security import hash_mpin
from app.cases.models import CaseEvent, CaseRecord
from app.handovers.models import HandoverEvent, QrBatch
from app.handovers.qr import sign_thr_batch_qr
from app.handovers.tasks import run_handover_anticollusion_check
from app.identity.models import Beneficiary, BeneficiaryPii, ConsentGrant, GuardianContact
from app.main import app
from app.shared import clock
from app.shared.auth_stub import set_system_rls_context
from app.shared.db import AsyncSessionLocal
from app.shared.enums import CareLevel, CaseStatus, ClinicalFlag, HandoverStatus, Role


async def _seed_handover_users(prefix: str) -> dict[str, dict[str, str]]:
    specs = [
        ("aww1", Role.AWW, "AWC-GDC-001", None, "GDC-SEC-01", None, None),
        ("aww2", Role.AWW, "AWC-GDC-002", None, "GDC-SEC-01", None, None),
        ("aww3", Role.AWW, "AWC-GDC-001", None, "GDC-SEC-01", None, None),
        ("asha", Role.ASHA, None, "538401", "GDC-SEC-01", None, None),
        ("sup", Role.SUPERVISOR, None, None, "GDC-SEC-01", "GDC-BLK-01", None),
        ("phc", Role.PHC_MO, None, None, None, None, "PHC-GDC-01"),
        ("cdpo", Role.CDPO, None, None, None, "GDC-BLK-01", None),
    ]
    created: dict[str, dict[str, str]] = {}
    async with AsyncSessionLocal() as db:
        await set_system_rls_context(db)
        for key, role, awc, village, sector, block, phc in specs:
            uid = f"{prefix}-u-{key}"
            login = f"{prefix}-{key}"
            mpin = "2468"
            mpin_hash, mpin_salt = hash_mpin(mpin)
            db.add(
                User(
                    user_id=uid,
                    phone_or_login=login,
                    mpin_hash=mpin_hash,
                    mpin_salt=mpin_salt,
                    role=role.value,
                    awc_id=awc,
                    village_lgd_code=village,
                    sector_id=sector,
                    block_id=block,
                    phc_id=phc,
                    preferred_locale="mr",
                    is_active=True,
                )
            )
            created[key] = {"user_id": uid, "login": login, "mpin": mpin}
        await db.commit()
    return created


async def _login_map(
    client: AsyncClient, users: dict[str, dict[str, str]]
) -> dict[str, str]:
    tokens: dict[str, str] = {}
    for key, u in users.items():
        resp = await client.post(
            "/api/v1/auth/login",
            json={"phone_or_login": u["login"], "mpin": u["mpin"]},
        )
        assert resp.status_code == 200
        tokens[key] = resp.json()["access_token"]
    return tokens


async def _cleanup_handover_data(
    *,
    user_ids: list[str],
    pseudonym_ids: list[str],
    batch_ids: list[str],
    case_ids: list[str],
    event_ids: list,
) -> None:
    async with AsyncSessionLocal() as db:
        await set_system_rls_context(db)
        if event_ids:
            await db.execute(
                delete(SyncProcessedEvent).where(
                    SyncProcessedEvent.client_event_id.in_(event_ids)
                )
            )
        if pseudonym_ids:
            await db.execute(
                delete(HandoverEvent).where(HandoverEvent.pseudonym_id.in_(pseudonym_ids))
            )
        if batch_ids:
            await db.execute(delete(QrBatch).where(QrBatch.batch_id.in_(batch_ids)))
        if case_ids:
            await db.execute(delete(CaseEvent).where(CaseEvent.case_id.in_(case_ids)))
            await db.execute(delete(CaseRecord).where(CaseRecord.case_id.in_(case_ids)))
        if pseudonym_ids:
            await db.execute(
                delete(ConsentGrant).where(ConsentGrant.pseudonym_id.in_(pseudonym_ids))
            )
            await db.execute(
                delete(GuardianContact).where(GuardianContact.pseudonym_id.in_(pseudonym_ids))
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
async def test_qr_hmac_signing_verification_expiry_and_tamper_audit(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("AUTH_STUB_MODE", "false")
    monkeypatch.setenv("DEMO_TIME_WARP", "false")
    prefix = f"qr-{uuid4().hex[:6]}"
    users = await _seed_handover_users(prefix)
    user_ids = [u["user_id"] for u in users.values()]
    pseudonym_ids: list[str] = []
    batch_ids: list[str] = []

    try:
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://testserver"
        ) as client:
            tokens = await _login_map(client, users)
            aww_hdr = {"Authorization": f"Bearer {tokens['aww1']}"}

            mint_resp = await client.post(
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
                    "dob": "2024-06-15",
                    "child_name": "Kaveri Madavi",
                    "mother_name": "Meena Madavi",
                    "guardian_phone": "+919822112233",
                },
            )
            assert mint_resp.status_code == 200
            pid = mint_resp.json()["pseudonym_id"]
            pseudonym_ids.append(pid)

            card_resp = await client.post(
                "/api/v1/qr/sign-child-card",
                headers=aww_hdr,
                json={"pseudonym_id": pid},
            )
            assert card_resp.status_code == 200
            child_qr = card_resp.json()["qr_payload"]
            assert child_qr.startswith(f"PS:C:{pid}:AWC-GDC-001:")

            verify_card = await client.post(
                "/api/v1/qr/verify",
                headers=aww_hdr,
                json={"qr_payload": child_qr},
            )
            assert verify_card.status_code == 200
            assert verify_card.json()["valid"] is True
            assert verify_card.json()["pseudonym_id"] == pid

            batch_id = f"BTH-{prefix.upper()}"
            batch_ids.append(batch_id)
            batch_resp = await client.post(
                "/api/v1/qr/sign-batch",
                headers=aww_hdr,
                json={
                    "batch_id": batch_id,
                    "item_type": "THR_ENERGIZED_MIX",
                    "exp_yymm": "2912",
                },
            )
            assert batch_resp.status_code == 200
            batch_qr = batch_resp.json()["qr_payload"]
            assert batch_qr.startswith(f"PS:B:{batch_id}:THR_ENERGIZED_MIX:2912:")

            # Expired batch signing rejected
            expired_sign = await client.post(
                "/api/v1/qr/sign-batch",
                headers=aww_hdr,
                json={
                    "batch_id": f"{batch_id}-EXP",
                    "item_type": "THR_ENERGIZED_MIX",
                    "exp_yymm": "2401",
                },
            )
            assert expired_sign.status_code == 400

            # Tampered signature -> 400 + QR_VERIFY_FAILED audit log
            tampered_qr = child_qr[:-4] + "0000"
            tamper_resp = await client.post(
                "/api/v1/qr/verify",
                headers=aww_hdr,
                json={"qr_payload": tampered_qr},
            )
            assert tamper_resp.status_code == 400

            # Signed but expired batch QR -> 400 + QR_VERIFY_FAILED audit log
            expired_qr, _ = sign_thr_batch_qr(batch_id, "THR_ENERGIZED_MIX", "2401")
            expired_verify = await client.post(
                "/api/v1/qr/verify",
                headers=aww_hdr,
                json={"qr_payload": expired_qr},
            )
            assert expired_verify.status_code == 400

        async with AsyncSessionLocal() as db:
            await set_system_rls_context(db)
            failed_rows = (
                await db.execute(
                    text(
                        "SELECT action, target_id FROM clinical_core.audit_log "
                        "WHERE action = 'QR_VERIFY_FAILED' AND target_id IN (:t1, :t2)"
                    ),
                    {"t1": tampered_qr[:64], "t2": expired_qr[:64]},
                )
            ).all()
            assert len(failed_rows) >= 2
    finally:
        await _cleanup_handover_data(
            user_ids=user_ids,
            pseudonym_ids=pseudonym_ids,
            batch_ids=batch_ids,
            case_ids=[],
            event_ids=[],
        )


@pytest.mark.asyncio
async def test_handover_initiate_kpi_and_three_verification_paths(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("AUTH_STUB_MODE", "false")
    monkeypatch.setenv("DEMO_TIME_WARP", "false")
    monkeypatch.setenv("ENV", "demo")
    monkeypatch.setenv("MOCK_SMS", "true")
    prefix = f"ho-{uuid4().hex[:6]}"
    users = await _seed_handover_users(prefix)
    user_ids = [u["user_id"] for u in users.values()]
    pseudonym_ids: list[str] = []
    batch_ids: list[str] = []
    event_ids = [uuid4()]

    try:
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://testserver"
        ) as client:
            tokens = await _login_map(client, users)
            aww_hdr = {"Authorization": f"Bearer {tokens['aww1']}"}
            asha_hdr = {"Authorization": f"Bearer {tokens['asha']}"}
            cdpo_hdr = {"Authorization": f"Bearer {tokens['cdpo']}"}

            mint_resp = await client.post(
                "/api/v1/identity/mint",
                headers=aww_hdr,
                json={
                    "source_child_ref": f"{prefix}-C1",
                    "awc_id": "AWC-GDC-001",
                    "village_lgd_code": "538401",
                    "sector_id": "GDC-SEC-01",
                    "block_id": "GDC-BLK-01",
                    "district_id": "GDC",
                    "sex": "M",
                    "dob": "2024-07-01",
                    "child_name": "Arav Gedam",
                    "mother_name": "Sita Gedam",
                    "guardian_phone": "+919833001122",
                },
            )
            pid = mint_resp.json()["pseudonym_id"]
            pseudonym_ids.append(pid)

            baseline_kpi = await client.get("/api/v1/handovers/kpi", headers=cdpo_hdr)
            assert baseline_kpi.status_code == 200
            b_data = baseline_kpi.json()

            child_qr = (
                await client.post(
                    "/api/v1/qr/sign-child-card",
                    headers=aww_hdr,
                    json={"pseudonym_id": pid},
                )
            ).json()["qr_payload"]
            batch_id = f"BTH-{prefix.upper()}"

            # 1. Initiate Handover #1 (Child QR present, plain-text optional lot) -> PENDING_BENEFICIARY_ACK
            init1 = await client.post(
                "/api/v1/handovers/initiate",
                headers=aww_hdr,
                json={
                    "pseudonym_id": pid,
                    "awc_id": "AWC-GDC-001",
                    "item_type": "THR_ENERGIZED_MIX",
                    "child_qr_present": True,
                    "child_qr_payload": child_qr,
                    "batch_id": batch_id,
                    "audio_played_flag": False,
                },
            )
            assert init1.status_code == 200
            h1 = init1.json()
            assert h1["status"] == HandoverStatus.PENDING_BENEFICIARY_ACK.value
            assert h1["child_qr_present"] is True
            assert h1["no_qr_reason"] is None
            assert h1["qr_reissue_recommended"] is False
            assert h1["allowed_verification_paths"] == [
                "MOTHER_OTP",
                "ONE_TAP_SMS",
                "OFFLINE_CANVAS",
                "ASHA_COSIGN",
            ]
            assert h1["debug_otp"] is not None
            assert h1["debug_ack_token"] is not None

            kpi_pending = await client.get("/api/v1/handovers/kpi", headers=cdpo_hdr)
            assert kpi_pending.json()["pending_ack"] == b_data["pending_ack"] + 1
            assert kpi_pending.json()["verified_deliveries"] == b_data["verified_deliveries"]

            # Wrong OTP rejected 400
            bad_otp = "0000" if h1["debug_otp"] != "0000" else "9999"
            wrong_otp_resp = await client.post(
                f"/api/v1/handovers/{h1['handover_id']}/confirm-otp",
                headers=aww_hdr,
                json={"otp": bad_otp},
            )
            assert wrong_otp_resp.status_code == 400

            # Path 1a: Correct OTP confirms -> VERIFIED_COMPLETED
            ok_otp_resp = await client.post(
                f"/api/v1/handovers/{h1['handover_id']}/confirm-otp",
                headers=aww_hdr,
                json={"otp": h1["debug_otp"]},
            )
            assert ok_otp_resp.status_code == 200
            assert ok_otp_resp.json()["status"] == HandoverStatus.VERIFIED_COMPLETED.value
            assert ok_otp_resp.json()["verification_path"] == "OTP"

            # Re-confirm terminal handover -> 409 Conflict
            replay_h1 = await client.post(
                f"/api/v1/handovers/{h1['handover_id']}/confirm-otp",
                headers=aww_hdr,
                json={"otp": h1["debug_otp"]},
            )
            assert replay_h1.status_code == 409

            # 2. Path 1b: Public 1-tap zero-PII ack CONFIRMED
            init2 = (
                await client.post(
                    "/api/v1/handovers/initiate",
                    headers=aww_hdr,
                    json={
                        "pseudonym_id": pid,
                        "awc_id": "AWC-GDC-001",
                        "item_type": "THR_ENERGIZED_MIX",
                        "child_qr_present": True,
                        "child_qr_payload": child_qr,
                        "batch_id": batch_id,
                    },
                )
            ).json()
            tok2 = init2["debug_ack_token"]
            ack_view = await client.get(f"/api/v1/ack/{tok2}")
            assert ack_view.status_code == 200
            view_json = ack_view.json()
            for pii_key in ("child_name", "mother_name", "guardian_phone", "phone", "pseudonym_id"):
                assert pii_key not in view_json

            ack_confirm = await client.post(
                f"/api/v1/ack/{tok2}",
                json={"choice": "CONFIRMED"},
            )
            assert ack_confirm.status_code == 200
            assert ack_confirm.json()["status"] == HandoverStatus.VERIFIED_COMPLETED.value
            assert ack_confirm.json()["verification_path"] == "ONE_TAP_ACK"

            # 3. Path 1b: Public 1-tap DISPUTED
            init3 = (
                await client.post(
                    "/api/v1/handovers/initiate",
                    headers=aww_hdr,
                    json={
                        "pseudonym_id": pid,
                        "awc_id": "AWC-GDC-001",
                        "item_type": "THR_ENERGIZED_MIX",
                        "child_qr_present": True,
                        "child_qr_payload": child_qr,
                        "batch_id": batch_id,
                    },
                )
            ).json()
            ack_dispute = await client.post(
                f"/api/v1/ack/{init3['debug_ack_token']}",
                json={"choice": "DISPUTED"},
            )
            assert ack_dispute.status_code == 200
            assert ack_dispute.json()["status"] == HandoverStatus.DISPUTED.value

            # 4. Path 2: Offline Canvas confirm via /sync/outbox (and reject without audio flag)
            no_audio = await client.post(
                "/api/v1/handovers/offline-confirm",
                headers=aww_hdr,
                json={
                    "child_qr_present": True,
                    "child_qr_payload": child_qr,
                    "batch_id": batch_id,
                    "signature_hash": "sigcanvas012345",
                    "audio_played_flag": False,
                },
            )
            assert no_audio.status_code == 422

            sync_resp = await client.post(
                "/api/v1/sync/outbox",
                headers=aww_hdr,
                json={
                    "events": [
                        {
                            "client_event_id": str(event_ids[0]),
                            "event_type": "HANDOVER_OFFLINE_CONFIRM",
                            "captured_at_device_utc": datetime.now(timezone.utc).isoformat(),
                            "payload": {
                                "child_qr_present": True,
                                "child_qr_payload": child_qr,
                                "batch_id": batch_id,
                                "signature_hash": "sigcanvasabcdef12",
                                "audio_played_flag": True,
                            },
                        }
                    ]
                },
            )
            assert sync_resp.status_code == 200
            assert sync_resp.json()["results"][0]["status"] == "APPLIED"

            # 5. Path 3: ASHA Co-Sign (single Child QR only, zero batch QR)
            init4 = (
                await client.post(
                    "/api/v1/handovers/initiate",
                    headers=aww_hdr,
                    json={
                        "pseudonym_id": pid,
                        "awc_id": "AWC-GDC-001",
                        "item_type": "THR_ENERGIZED_MIX",
                        "child_qr_present": True,
                        "child_qr_payload": child_qr,
                        "batch_id": batch_id,
                    },
                )
            ).json()
            cosign_resp = await client.post(
                "/api/v1/handovers/asha-cosign",
                headers=asha_hdr,
                json={
                    "handover_id": init4["handover_id"],
                    "child_qr_present": True,
                    "child_qr_payload": child_qr,
                    "notes": "Visited beneficiary home with AWW",
                },
            )
            assert cosign_resp.status_code == 200
            assert cosign_resp.json()["status"] == HandoverStatus.VERIFIED_BY_ASHA_COSIGN.value
            assert cosign_resp.json()["verification_path"] == "ASHA_COSIGN"

            final_kpi = (await client.get("/api/v1/handovers/kpi", headers=aww_hdr)).json()
            assert final_kpi["verified_deliveries"] >= 4
            assert final_kpi["disputed"] >= 1
    finally:
        await _cleanup_handover_data(
            user_ids=user_ids,
            pseudonym_ids=pseudonym_ids,
            batch_ids=batch_ids,
            case_ids=[],
            event_ids=event_ids,
        )


@pytest.mark.asyncio
async def test_phc_referral_qr_and_arrival_handshake(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("AUTH_STUB_MODE", "false")
    monkeypatch.setenv("DEMO_TIME_WARP", "false")
    prefix = f"phcarr-{uuid4().hex[:6]}"
    users = await _seed_handover_users(prefix)
    user_ids = [u["user_id"] for u in users.values()]
    pseudonym_ids: list[str] = []
    case_ids: list[str] = []

    try:
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://testserver"
        ) as client:
            tokens = await _login_map(client, users)
            aww_hdr = {"Authorization": f"Bearer {tokens['aww1']}"}
            phc_hdr = {"Authorization": f"Bearer {tokens['phc']}"}

            pid = (
                await client.post(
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
                        "dob": "2024-03-10",
                        "child_name": "Tara Atram",
                        "mother_name": "Radha Atram",
                    },
                )
            ).json()["pseudonym_id"]
            pseudonym_ids.append(pid)

            case_id = f"CASE-{prefix}-1"
            case_ids.append(case_id)
            async with AsyncSessionLocal() as db:
                await set_system_rls_context(db)
                now = clock.get_now()
                db.add(
                    CaseRecord(
                        case_id=case_id,
                        pseudonym_id=pid,
                        awc_id="AWC-GDC-001",
                        village_lgd_code="538401",
                        sector_id="GDC-SEC-01",
                        block_id="GDC-BLK-01",
                        phc_id="PHC-GDC-01",
                        status=CaseStatus.CONFIRMED_CASE.value,
                        tier1_primary_flag=ClinicalFlag.SAM_COMPLICATED.value,
                        care_level=CareLevel.EXPRESS_LANE_NRC.value,
                        is_express_lane=True,
                        owner_user_id=users["phc"]["user_id"],
                        owner_role=Role.PHC_MO.value,
                        sla_due_at=now + timedelta(hours=2),
                    )
                )
                await db.commit()

            # Transition to REFERRED auto-populates referral_qr_sig8
            ref_resp = await client.post(
                f"/api/v1/cases/{case_id}/transition",
                headers=phc_hdr,
                json={"to_status": CaseStatus.REFERRED.value, "notes": "Refer to PHC NRC"},
            )
            assert ref_resp.status_code == 200

            qr_resp = await client.get(
                f"/api/v1/cases/{case_id}/referral-qr", headers=aww_hdr
            )
            assert qr_resp.status_code == 200
            qr_data = qr_resp.json()
            assert qr_data["qr_payload"].startswith(f"PS:R:{case_id}:{pid}:")
            assert len(qr_data["qr_sig8"]) == 8

            # Wrong signature -> 400
            bad_arr = await client.post(
                f"/api/v1/cases/{case_id}/verify-arrival",
                headers=phc_hdr,
                json={"sig8": "DEAD0000"},
            )
            assert bad_arr.status_code == 400

            # Valid QR -> ARRIVED_VERIFIED
            arr_resp = await client.post(
                f"/api/v1/cases/{case_id}/verify-arrival",
                headers=phc_hdr,
                json={
                    "qr_payload": qr_data["qr_payload"],
                    "transition_key": f"arr-{prefix}",
                },
            )
            assert arr_resp.status_code == 200
            arr_data = arr_resp.json()
            assert arr_data["status"] == CaseStatus.ARRIVED_VERIFIED.value
            assert arr_data["arrival_verified_at"] is not None
            assert arr_data["arrival_latency_hours"] >= 0.0

            # Idempotent replay returns same verification
            arr_replay = await client.post(
                f"/api/v1/cases/{case_id}/verify-arrival",
                headers=phc_hdr,
                json={
                    "qr_payload": qr_data["qr_payload"],
                    "transition_key": f"arr-{prefix}",
                },
            )
            assert arr_replay.status_code == 200
            assert arr_replay.json()["idempotent_replay"] is True
    finally:
        await _cleanup_handover_data(
            user_ids=user_ids,
            pseudonym_ids=pseudonym_ids,
            batch_ids=[],
            case_ids=case_ids,
            event_ids=[],
        )


@pytest.mark.asyncio
async def test_handover_anticollusion_72h_expiry_and_aww_flags() -> None:
    prefix = f"anti-{uuid4().hex[:6]}"
    users = await _seed_handover_users(prefix)
    user_ids = [u["user_id"] for u in users.values()]
    pid = f"PS-GDC-{uuid4().hex[:6].upper()}"
    pseudonym_ids = [pid]

    try:
        async with AsyncSessionLocal() as db:
            await set_system_rls_context(db)
            now = clock.get_now()
            db.add(
                Beneficiary(
                    pseudonym_id=pid,
                    source_child_ref=f"{prefix}-C1",
                    awc_id="AWC-GDC-001",
                    village_lgd_code="538401",
                    sector_id="GDC-SEC-01",
                    block_id="GDC-BLK-01",
                    district_id="GDC",
                    sex="M",
                    dob=date(2024, 5, 1),
                )
            )
            await db.flush()

            # AWW1: 3 stale handovers initiated 75h ago -> auto-expire + flagged (>=3 expired)
            stale_ts = now - timedelta(hours=75)
            for idx in range(3):
                db.add(
                    HandoverEvent(
                        handover_id=f"HO-{prefix}-STALE-{idx}",
                        pseudonym_id=pid,
                        awc_id="AWC-GDC-001",
                        aww_user_id=users["aww1"]["user_id"],
                        batch_id=f"B-{idx}",
                        item_type="THR_ENERGIZED_MIX",
                        status=HandoverStatus.PENDING_BENEFICIARY_ACK.value,
                        audio_played_flag=False,
                        captured_at_device_utc=stale_ts + timedelta(minutes=idx),
                        initiated_at=stale_ts + timedelta(minutes=idx),
                    )
                )

            # AWW2: duplicate signature_hash across 2 offline canvas confirms
            for idx in range(2):
                cap = now - timedelta(hours=2 + idx)
                db.add(
                    HandoverEvent(
                        handover_id=f"HO-{prefix}-DUP-{idx}",
                        pseudonym_id=pid,
                        awc_id="AWC-GDC-002",
                        aww_user_id=users["aww2"]["user_id"],
                        batch_id=f"B-DUP-{idx}",
                        item_type="THR_ENERGIZED_MIX",
                        status=HandoverStatus.VERIFIED_COMPLETED.value,
                        verification_path="OFFLINE_CANVAS",
                        signature_hash=f"same-sig-{prefix}",
                        audio_played_flag=True,
                        captured_at_device_utc=cap,
                        initiated_at=cap,
                        verified_at=cap,
                        verified_by_user_id=users["aww2"]["user_id"],
                    )
                )

            # AWW3: 3 offline confirms within < 5s consecutive intervals
            burst_base = now - timedelta(minutes=20)
            for idx in range(3):
                cap = burst_base + timedelta(seconds=idx * 2)
                db.add(
                    HandoverEvent(
                        handover_id=f"HO-{prefix}-BURST-{idx}",
                        pseudonym_id=pid,
                        awc_id="AWC-GDC-001",
                        aww_user_id=users["aww3"]["user_id"],
                        batch_id=f"B-BURST-{idx}",
                        item_type="THR_ENERGIZED_MIX",
                        status=HandoverStatus.VERIFIED_COMPLETED.value,
                        verification_path="OFFLINE_CANVAS",
                        signature_hash=f"uniq-sig-{prefix}-{idx}",
                        audio_played_flag=True,
                        captured_at_device_utc=cap,
                        initiated_at=cap,
                        verified_at=cap,
                        verified_by_user_id=users["aww3"]["user_id"],
                    )
                )
            await db.commit()

        async with AsyncSessionLocal() as db:
            summary = await run_handover_anticollusion_check(db)
            assert summary["expired_count"] >= 3
            flagged_map = {item["aww_user_id"]: item["reasons"] for item in summary["flagged_awws"]}
            assert users["aww1"]["user_id"] in flagged_map
            assert any("EXPIRED_UNCONFIRMED_GE_3" in r for r in flagged_map[users["aww1"]["user_id"]])
            assert users["aww2"]["user_id"] in flagged_map
            assert any("DUPLICATE_SIGNATURE_HASH" in r for r in flagged_map[users["aww2"]["user_id"]])
            assert users["aww3"]["user_id"] in flagged_map
            assert "RAPID_OFFLINE_CONFIRM_LT_5S" in flagged_map[users["aww3"]["user_id"]]

        async with AsyncSessionLocal() as db:
            await set_system_rls_context(db)
            expired_rows = (
                await db.scalars(
                    select(HandoverEvent).where(
                        HandoverEvent.handover_id.like(f"HO-{prefix}-STALE-%")
                    )
                )
            ).all()
            assert len(expired_rows) == 3
            assert all(r.status == HandoverStatus.EXPIRED_UNCONFIRMED.value for r in expired_rows)

            alert_rows = (
                await db.execute(
                    text(
                        "SELECT target_id FROM clinical_core.audit_log "
                        "WHERE action = 'HANDOVER_ANTICOLLUSION_ALERT' "
                        "AND target_id IN (:a1, :a2, :a3)"
                    ),
                    {
                        "a1": users["aww1"]["user_id"],
                        "a2": users["aww2"]["user_id"],
                        "a3": users["aww3"]["user_id"],
                    },
                )
            ).all()
            assert {r[0] for r in alert_rows} == {
                users["aww1"]["user_id"],
                users["aww2"]["user_id"],
                users["aww3"]["user_id"],
            }
    finally:
        await _cleanup_handover_data(
            user_ids=user_ids,
            pseudonym_ids=pseudonym_ids,
            batch_ids=[],
            case_ids=[],
            event_ids=[],
        )


@pytest.mark.asyncio
async def test_handover_single_child_qr_yes_no_fallback_and_anti_collusion(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("AUTH_STUB_MODE", "false")
    monkeypatch.setenv("DEMO_TIME_WARP", "false")
    monkeypatch.setenv("ENV", "demo")
    monkeypatch.setenv("MOCK_SMS", "true")
    prefix = f"yesno-{uuid4().hex[:6]}"
    users = await _seed_handover_users(prefix)
    user_ids = [u["user_id"] for u in users.values()]
    pseudonym_ids: list[str] = []
    event_ids = [uuid4(), uuid4()]

    try:
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://testserver"
        ) as client:
            tokens = await _login_map(client, users)
            aww_hdr = {"Authorization": f"Bearer {tokens['aww1']}"}
            aww2_hdr = {"Authorization": f"Bearer {tokens['aww2']}"}
            asha_hdr = {"Authorization": f"Bearer {tokens['asha']}"}

            # Mint two children at AWC-GDC-001 (one for QR forgery/wrong-child test)
            pids: list[str] = []
            for idx, nm in enumerate(("Tara", "Rohan")):
                r = await client.post(
                    "/api/v1/identity/mint",
                    headers=aww_hdr,
                    json={
                        "source_child_ref": f"{prefix}-C{idx}",
                        "awc_id": "AWC-GDC-001",
                        "village_lgd_code": "538401",
                        "sector_id": "GDC-SEC-01",
                        "block_id": "GDC-BLK-01",
                        "district_id": "GDC",
                        "sex": "F",
                        "dob": "2024-06-01",
                        "child_name": f"{nm} Kumoti",
                        "mother_name": "Meera Kumoti",
                        "guardian_phone": "+919822334455",
                    },
                )
                assert r.status_code == 200
                pids.append(r.json()["pseudonym_id"])
            pseudonym_ids.extend(pids)
            pid_main, pid_other = pids[0], pids[1]

            child_qr_main = (
                await client.post(
                    "/api/v1/qr/sign-child-card",
                    headers=aww_hdr,
                    json={"pseudonym_id": pid_main},
                )
            ).json()["qr_payload"]
            child_qr_other = (
                await client.post(
                    "/api/v1/qr/sign-child-card",
                    headers=aww_hdr,
                    json={"pseudonym_id": pid_other},
                )
            ).json()["qr_payload"]
            batch_qr, _ = sign_thr_batch_qr(f"B-{prefix.upper()}", "THR_ENERGIZED_MIX", "2912")

            # --- A. YES path validation checks ---
            # 1. Missing child_qr_payload -> 422
            assert (
                await client.post(
                    "/api/v1/handovers/initiate",
                    headers=aww_hdr,
                    json={
                        "pseudonym_id": pid_main,
                        "awc_id": "AWC-GDC-001",
                        "item_type": "THR_ENERGIZED_MIX",
                        "child_qr_present": True,
                    },
                )
            ).status_code == 422

            # 2. Tampered QR -> 400
            assert (
                await client.post(
                    "/api/v1/handovers/initiate",
                    headers=aww_hdr,
                    json={
                        "pseudonym_id": pid_main,
                        "awc_id": "AWC-GDC-001",
                        "item_type": "THR_ENERGIZED_MIX",
                        "child_qr_present": True,
                        "child_qr_payload": child_qr_main[:-4] + "FFFF",
                    },
                )
            ).status_code == 400

            # 3. Packet QR supplied instead of Child QR -> 400
            assert (
                await client.post(
                    "/api/v1/handovers/initiate",
                    headers=aww_hdr,
                    json={
                        "pseudonym_id": pid_main,
                        "awc_id": "AWC-GDC-001",
                        "item_type": "THR_ENERGIZED_MIX",
                        "child_qr_present": True,
                        "child_qr_payload": batch_qr,
                    },
                )
            ).status_code == 400

            # 4. Different child's signed QR -> 400
            assert (
                await client.post(
                    "/api/v1/handovers/initiate",
                    headers=aww_hdr,
                    json={
                        "pseudonym_id": pid_main,
                        "awc_id": "AWC-GDC-001",
                        "item_type": "THR_ENERGIZED_MIX",
                        "child_qr_present": True,
                        "child_qr_payload": child_qr_other,
                    },
                )
            ).status_code == 400

            # 5. Valid Yes without batch_id -> 200 with omitted lot defaulted & audit logged
            yes_no_batch = await client.post(
                "/api/v1/handovers/initiate",
                headers=aww_hdr,
                json={
                    "pseudonym_id": pid_main,
                    "awc_id": "AWC-GDC-001",
                    "item_type": "THR_ENERGIZED_MIX",
                    "child_qr_present": True,
                    "child_qr_payload": child_qr_main,
                },
            )
            assert yes_no_batch.status_code == 200
            yes_body = yes_no_batch.json()
            assert yes_body["child_qr_present"] is True
            assert yes_body["batch_id"] == "THR-DEFAULT"
            assert "OFFLINE_CANVAS" in yes_body["allowed_verification_paths"]
            assert (
                await client.post(
                    f"/api/v1/handovers/{yes_body['handover_id']}/confirm-otp",
                    headers=aww_hdr,
                    json={"otp": yes_body["debug_otp"]},
                )
            ).status_code == 200

            # --- B. NO path validation + 409 offline canvas guard ---
            # 1. Missing no_qr_reason -> 422
            assert (
                await client.post(
                    "/api/v1/handovers/initiate",
                    headers=aww_hdr,
                    json={
                        "pseudonym_id": pid_main,
                        "awc_id": "AWC-GDC-001",
                        "item_type": "THR_ENERGIZED_MIX",
                        "child_qr_present": False,
                    },
                )
            ).status_code == 422

            # 2. Supplying child_qr_payload alongside child_qr_present=False -> 422
            assert (
                await client.post(
                    "/api/v1/handovers/initiate",
                    headers=aww_hdr,
                    json={
                        "pseudonym_id": pid_main,
                        "awc_id": "AWC-GDC-001",
                        "item_type": "THR_ENERGIZED_MIX",
                        "child_qr_present": False,
                        "child_qr_payload": child_qr_main,
                        "no_qr_reason": "CARD_LOST",
                    },
                )
            ).status_code == 422

            # 3. Valid No (CARD_LOST) -> reissue recommended + OFFLINE_CANVAS disabled
            no_lost_resp = await client.post(
                "/api/v1/handovers/initiate",
                headers=aww_hdr,
                json={
                    "pseudonym_id": pid_main,
                    "awc_id": "AWC-GDC-001",
                    "item_type": "THR_ENERGIZED_MIX",
                    "child_qr_present": False,
                    "no_qr_reason": "CARD_LOST",
                    "batch_id": f"LOT-{prefix}",
                },
            )
            assert no_lost_resp.status_code == 200
            h_lost = no_lost_resp.json()
            assert h_lost["child_qr_present"] is False
            assert h_lost["no_qr_reason"] == "CARD_LOST"
            assert h_lost["qr_reissue_recommended"] is True
            assert h_lost["allowed_verification_paths"] == [
                "MOTHER_OTP",
                "ONE_TAP_SMS",
                "ASHA_COSIGN",
            ]

            # Offline canvas confirm on No-QR handover MUST return 409 Conflict!
            guard_1 = await client.post(
                "/api/v1/handovers/offline-confirm",
                headers=aww_hdr,
                json={
                    "handover_id": h_lost["handover_id"],
                    "child_qr_present": False,
                    "signature_hash": "sigcanvasnoqr123",
                    "audio_played_flag": True,
                },
            )
            assert guard_1.status_code == 409

            guard_2 = await client.post(
                "/api/v1/handovers/offline-confirm",
                headers=aww_hdr,
                json={
                    "handover_id": h_lost["handover_id"],
                    "child_qr_present": True,
                    "signature_hash": "sigcanvasnoqr123",
                    "audio_played_flag": True,
                },
            )
            assert guard_2.status_code == 409

            # Sync outbox HANDOVER_OFFLINE_CONFIRM also returns CONFLICT when QR is absent
            sync_conflict = await client.post(
                "/api/v1/sync/outbox",
                headers=aww_hdr,
                json={
                    "events": [
                        {
                            "client_event_id": str(event_ids[0]),
                            "event_type": "HANDOVER_OFFLINE_CONFIRM",
                            "captured_at_device_utc": datetime.now(timezone.utc).isoformat(),
                            "payload": {
                                "handover_id": h_lost["handover_id"],
                                "child_qr_present": False,
                                "signature_hash": "sigcanvasnoqr123",
                                "audio_played_flag": True,
                            },
                        },
                        {
                            "client_event_id": str(event_ids[1]),
                            "event_type": "HANDOVER_OFFLINE_CONFIRM",
                            "captured_at_device_utc": datetime.now(timezone.utc).isoformat(),
                            "payload": {
                                "handover_id": h_lost["handover_id"],
                                "child_qr_present": True,
                                "signature_hash": "sigcanvasnoqr123",
                                "audio_played_flag": True,
                            },
                        },
                    ]
                },
            )
            assert sync_conflict.status_code == 200
            assert [r["status"] for r in sync_conflict.json()["results"]] == ["CONFLICT", "CONFLICT"]

            # Complete No-QR handover via Mother 4-digit OTP -> succeeds & preserves no_qr metadata
            otp_ok = await client.post(
                f"/api/v1/handovers/{h_lost['handover_id']}/confirm-otp",
                headers=aww_hdr,
                json={"otp": h_lost["debug_otp"]},
            )
            assert otp_ok.status_code == 200
            assert otp_ok.json()["status"] == HandoverStatus.VERIFIED_COMPLETED.value
            assert otp_ok.json()["child_qr_present"] is False
            assert otp_ok.json()["no_qr_reason"] == "CARD_LOST"
            assert otp_ok.json()["qr_reissue_recommended"] is True

            # Complete No-QR (CARD_FORGOTTEN -> qr_reissue_recommended=False) via 1-Tap SMS Ack
            no_forgot = (
                await client.post(
                    "/api/v1/handovers/initiate",
                    headers=aww_hdr,
                    json={
                        "pseudonym_id": pid_main,
                        "awc_id": "AWC-GDC-001",
                        "item_type": "THR_ENERGIZED_MIX",
                        "child_qr_present": False,
                        "no_qr_reason": "CARD_FORGOTTEN",
                    },
                )
            ).json()
            assert no_forgot["qr_reissue_recommended"] is False
            ack_ok = await client.post(
                f"/api/v1/ack/{no_forgot['debug_ack_token']}",
                json={"choice": "CONFIRMED"},
            )
            assert ack_ok.status_code == 200
            assert ack_ok.json()["status"] == HandoverStatus.VERIFIED_COMPLETED.value

            # Complete No-QR (NOT_ISSUED_YET) via ASHA Co-Sign (also rejecting missing reason & wrong QR)
            no_unissued = (
                await client.post(
                    "/api/v1/handovers/initiate",
                    headers=aww_hdr,
                    json={
                        "pseudonym_id": pid_main,
                        "awc_id": "AWC-GDC-001",
                        "item_type": "THR_ENERGIZED_MIX",
                        "child_qr_present": False,
                        "no_qr_reason": "NOT_ISSUED_YET",
                    },
                )
            ).json()
            assert no_unissued["qr_reissue_recommended"] is True

            assert (
                await client.post(
                    "/api/v1/handovers/asha-cosign",
                    headers=asha_hdr,
                    json={"handover_id": no_unissued["handover_id"], "child_qr_present": False},
                )
            ).status_code == 422

            assert (
                await client.post(
                    "/api/v1/handovers/asha-cosign",
                    headers=asha_hdr,
                    json={
                        "handover_id": no_unissued["handover_id"],
                        "child_qr_present": True,
                        "child_qr_payload": child_qr_other,
                    },
                )
            ).status_code == 400

            asha_ok = await client.post(
                "/api/v1/handovers/asha-cosign",
                headers=asha_hdr,
                json={
                    "handover_id": no_unissued["handover_id"],
                    "child_qr_present": False,
                    "no_qr_reason": "NOT_ISSUED_YET",
                    "notes": "Verified at home; new Child QR card needed",
                },
            )
            assert asha_ok.status_code == 200
            assert asha_ok.json()["status"] == HandoverStatus.VERIFIED_BY_ASHA_COSIGN.value
            assert asha_ok.json()["child_qr_present"] is False

            # --- C. AWC 30-day No-QR Anomaly KPI + Watchdog Supervisory Alert (>20% & >=5 handovers) ---
            pid_awc2 = (
                await client.post(
                    "/api/v1/identity/mint",
                    headers=aww2_hdr,
                    json={
                        "source_child_ref": f"{prefix}-AWC2",
                        "awc_id": "AWC-GDC-002",
                        "village_lgd_code": "538402",
                        "sector_id": "GDC-SEC-01",
                        "block_id": "GDC-BLK-01",
                        "district_id": "GDC",
                        "sex": "M",
                        "dob": "2024-08-01",
                        "child_name": "Kunal Madavi",
                        "mother_name": "Anita Madavi",
                    },
                )
            ).json()["pseudonym_id"]
            pseudonym_ids.append(pid_awc2)
            qr_awc2 = (
                await client.post(
                    "/api/v1/qr/sign-child-card",
                    headers=aww2_hdr,
                    json={"pseudonym_id": pid_awc2},
                )
            ).json()["qr_payload"]

            for idx in range(5):
                use_qr = idx < 3
                r = await client.post(
                    "/api/v1/handovers/initiate",
                    headers=aww2_hdr,
                    json={
                        "pseudonym_id": pid_awc2,
                        "awc_id": "AWC-GDC-002",
                        "item_type": "THR_ENERGIZED_MIX",
                        "child_qr_present": use_qr,
                        "child_qr_payload": qr_awc2 if use_qr else None,
                        "no_qr_reason": None if use_qr else "CARD_FORGOTTEN",
                    },
                )
                assert r.status_code == 200

            kpi_awc2 = (await client.get("/api/v1/handovers/kpi", headers=aww2_hdr)).json()
            assert kpi_awc2["no_qr_rate_pct"] >= 40.0
            assert kpi_awc2["no_qr_anomaly_alert"] is True

        async with AsyncSessionLocal() as db:
            watchdog = await run_handover_anticollusion_check(db)
            flagged = {item["aww_user_id"]: item["reasons"] for item in watchdog["flagged_awws"]}
            assert users["aww2"]["user_id"] in flagged
            assert any("HIGH_NO_QR_FALLBACK_RATE" in r for r in flagged[users["aww2"]["user_id"]])
    finally:
        await _cleanup_handover_data(
            user_ids=user_ids,
            pseudonym_ids=pseudonym_ids,
            batch_ids=[],
            case_ids=[],
            event_ids=event_ids,
        )
