"""Verification tests for Dev A backend alignment fixes."""

from __future__ import annotations

from datetime import date, datetime, timezone
from uuid import uuid4

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select

from app.cases.models import CaseRecord
from app.governance.models import AuditLog
from app.main import app
from app.shared.db import AsyncSessionLocal
from app.shared.enums import CareLevel, ClinicalFlag, QualityStatus, Role
from app.shared.clinical_dto import EvaluatedMeasurementDTO
from app.cases.intake import CaseIntakeService
from tests.dev_a.test_express_lane import (
    RecordingNotifier,
    _seed_beneficiaries,
    _seed_express_users,
)


@pytest.mark.asyncio
async def test_cdpo_cannot_acknowledge_clinical_case_and_escalation_ack_preserves_clock() -> None:
    prefix = f"align-{uuid4().hex[:6]}"
    block_id = "GDC-BLK-01"
    phc_id = "PHC-GDC-01"
    users = await _seed_express_users(prefix, block_id, phc_id)
    pids = await _seed_beneficiaries(prefix, 1, block_id)

    async with AsyncSessionLocal() as db:
        intake = CaseIntakeService(notifier=RecordingNotifier())
        res = await intake.process_evaluation(
            db,
            EvaluatedMeasurementDTO(
                pseudonym_id=pids[0],
                awc_id="AWC-GDC-001",
                village_lgd_code="538401",
                measurement_id=f"MEAS-{prefix}-01",
                measurement_date=date(2026, 11, 27),
                ingested_at=datetime(2026, 11, 27, 10, 0, 0, tzinfo=timezone.utc),
                quality_status=QualityStatus.VALID,
                tier1_flags=[ClinicalFlag.SAM_COMPLICATED],
                care_level=CareLevel.EXPRESS_LANE_NRC,
                oedema_grade="+++",
                requires_express_lane=True,
            ),
        )
        case_id = res.case_id
        assert case_id is not None

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as client:
        cdpo_login = await client.post(
            "/api/v1/auth/login",
            json={"phone_or_login": users["cdpo"], "mpin": "5678"},
        )
        cdpo_headers = {"Authorization": f"Bearer {cdpo_login.json()['access_token']}"}

        # 1. CDPO calling clinical /acknowledge -> 403
        r_ack = await client.post(
            f"/api/v1/cases/{case_id}/acknowledge",
            json={},
            headers=cdpo_headers,
        )
        assert r_ack.status_code == 403

        # 2. CDPO calling /acknowledge-escalation on non-escalated case -> 409
        r_409 = await client.post(
            f"/api/v1/cases/{case_id}/acknowledge-escalation",
            json={},
            headers=cdpo_headers,
        )
        assert r_409.status_code == 409

        # 3. Escalate to L2 -> 200 OK and acknowledged_at remains None
        async with AsyncSessionLocal() as db:
            case_row = await db.scalar(select(CaseRecord).where(CaseRecord.case_id == case_id))
            assert case_row is not None
            case_row.escalation_level = 2
            case_row.owner_role = Role.CDPO.value
            await db.commit()

        r_200 = await client.post(
            f"/api/v1/cases/{case_id}/acknowledge-escalation",
            json={"notes": "Reviewing L2 escalation"},
            headers=cdpo_headers,
        )
        assert r_200.status_code == 200
        assert r_200.json()["escalation_acknowledged"] is True
        assert "NUDGE_SUPERVISOR" in r_200.json()["available_actions"]

        async with AsyncSessionLocal() as db:
            case_row = await db.scalar(select(CaseRecord).where(CaseRecord.case_id == case_id))
            assert case_row is not None
            assert case_row.acknowledged_at is None

        # 4. Shadow mode & batch triage require reason (422 when missing, 200 + audit_log when present)
        r_shadow_422 = await client.post(
            "/api/v1/cdpo/shadow-mode",
            json={"enabled": True, "duration_days": 14, "reason": "   "},
            headers=cdpo_headers,
        )
        assert r_shadow_422.status_code == 422

        r_batch_422 = await client.post(
            "/api/v1/cdpo/batch-triage",
            json={"active": True, "duration_hours": 24},
            headers=cdpo_headers,
        )
        assert r_batch_422.status_code == 422

        r_shadow_200 = await client.post(
            "/api/v1/cdpo/shadow-mode",
            json={"enabled": True, "duration_days": 14, "reason": "Monthly calibration window"},
            headers=cdpo_headers,
        )
        assert r_shadow_200.status_code == 200
        assert r_shadow_200.json()["reason"] == "Monthly calibration window"

        async with AsyncSessionLocal() as db:
            audit = await db.scalar(
                select(AuditLog)
                .where(AuditLog.action == "CDPO_SHADOW_MODE_TOGGLED")
                .order_by(AuditLog.seq_id.desc())
            )
            assert audit is not None
            assert audit.payload_hash is not None

        await client.post(
            "/api/v1/cdpo/shadow-mode",
            json={"enabled": False},
            headers=cdpo_headers,
        )
