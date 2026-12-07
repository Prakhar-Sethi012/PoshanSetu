from datetime import date, datetime, timezone
import logging
import os
from pathlib import Path
from uuid import uuid4
from cryptography.fernet import Fernet
from dotenv import dotenv_values, load_dotenv
from pydantic import ValidationError
import pytest
import redis
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import create_async_engine

from app.shared import clock
from app.shared.audit_stub import log_audit_event
from app.shared.clinical_dto import EvaluatedMeasurementDTO, StubCaseIntakeService
from app.shared.enums import (
    BivRootCause,
    CareLevel,
    CaseStatus,
    ClinicalFlag,
    ClosureOutcome,
    ConsentPurpose,
    EvaluationSourceType,
    FACILITY_CARE_LBW_KG,
    GADCHIROLI_SEVERE_WASTING_TARGET_PCT,
    GADCHIROLI_WASTING_TARGET_PCT,
    HBNC_VISIT_DAYS,
    HandoverStatus,
    LBW_THRESHOLD_KG,
    MeasurementSource,
    POST_DISCHARGE_VISIT_DAYS,
    QrPayloadType,
    QualityStatus,
    Role,
    UrgencyTier,
    VLBW_THRESHOLD_KG,
)
from app.shared.fhir_stub import StubFhirRchParser
from app.shared.identity_stub import (
    BeneficiaryMintDTO,
    ResolvedContactDTO,
    StubIdentityMinter,
)
from app.shared.notification_dto import (
    NotificationRequestDTO,
    SafeTemplateVars,
    mask_otp_in_body,
)
from app.shared.notify_stub import StubNotificationDispatcher

_REPO_ROOT = Path(__file__).resolve().parents[2]
_ROOT_ENV = _REPO_ROOT / ".env"
if _ROOT_ENV.exists():
    load_dotenv(_ROOT_ENV, override=False)


def test_pii_firewall_blocks_forbidden_fields() -> None:
    valid_vars = SafeTemplateVars(
        pseudonym_id="PS-GDC-001",
        urgency_tier="EXPRESS",
        sla_deadline="2026-11-27T12:00:00Z",
        otp_code="482910",
    )
    valid_req = NotificationRequestDTO(
        beneficiary_pseudonym_id="PS-GDC-001",
        channel_preference="SMS",
        template_key="express_referral",
        locale="mr",
        urgency=UrgencyTier.EXPRESS,
        template_vars=valid_vars,
    )
    assert valid_req.template_vars.pseudonym_id == "PS-GDC-001"

    for forbidden in ("child_name", "mother_name", "diagnosis_text", "phone_number"):
        with pytest.raises(ValidationError):
            SafeTemplateVars(**{forbidden: "FORBIDDEN_PII"})

    with pytest.raises(ValidationError):
        NotificationRequestDTO(
            template_key="express_referral",
            template_vars=valid_vars,
            child_name="LeakAttempt",  # type: ignore[call-arg]
        )


def test_locked_domain_fixes_and_untrimmed_enums() -> None:
    assert [r.value for r in Role] == [
        "AWW",
        "ASHA",
        "SUPERVISOR",
        "CDPO",
        "PHC_MO",
        "DPO",
        "BENEFICIARY",
    ]
    assert [q.value for q in QualityStatus] == [
        "VALID",
        "FLAGGED_STRUCTURAL",
        "FLAGGED_BIV",
        "FLAGGED_LONGITUDINAL",
    ]
    assert [b.value for b in BivRootCause] == [
        "SUSPECT_HEIGHT",
        "SUSPECT_WEIGHT",
        "SUSPECT_DOB_AGE",
        "SUSPECT_MULTIPLE",
    ]

    expected_flags = {
        "NORMAL",
        "MAM",
        "SAM_UNCOMPLICATED",
        "SAM_COMPLICATED",
        "SUW",
        "MUW",
        "STUNTED",
        "FALTERING_WEIGHT_2M",
        "ACUTE_WHZ_DROP",
        "STAGNANT_MAM",
        "DAY1_LBW_WATCHLIST",
        "DAY1_FACILITY_CARE_LBW",
        "DAY1_VLBW_URGENT",
        "DAY1_PRETERM",
        "PW_ANAEMIA",
        "PW_SEVERE_ANAEMIA",
        "PW_POOR_GWG",
        "PW_MISSED_ANC",
        "POST_DISCHARGE_RELAPSE",
    }
    assert {f.value for f in ClinicalFlag} == expected_flags

    assert CaseStatus.IN_NRC_CARE.value == "IN_NRC_CARE"
    assert len(CaseStatus) == 13
    assert "NRC_ADMITTED" not in {c.value for c in ClosureOutcome}
    assert {c.value for c in ClosureOutcome} == {
        "RECOVERED_AT_AWC",
        "NRC_DISCHARGED_RECOVERED",
        "PHC_OUTPATIENT_TREATED",
        "FAMILY_REFUSED_COUNSELLED",
        "FALSE_POSITIVE_REMEASURED",
        "MIGRATED_OUT",
        "DIED",
    }
    assert len(HandoverStatus) == 7
    assert [q.value for q in QrPayloadType] == ["C", "B", "R"]
    assert [c.value for c in ConsentPurpose] == [
        "phc_referral_sharing",
        "abdm_record_sync",
        "sms_notifications",
    ]
    assert [u.value for u in UrgencyTier] == ["EXPRESS", "ROUTINE", "OTP"]
    assert [e.value for e in EvaluationSourceType] == [
        "MEASUREMENT",
        "MATERNAL",
        "BIRTH",
    ]
    assert [m.value for m in MeasurementSource] == [
        "POSHAN_EXPORT",
        "REMEASURE",
        "REGISTER",
    ]
    assert [c.value for c in CareLevel] == [
        "ROUTINE_AWC",
        "MAM_SUW_MONITORING",
        "AT_RISK_EARLY_WARNING",
        "SAM_UNCOMPLICATED_AWC_PHC",
        "EXPRESS_LANE_NRC",
        "HBNC_LBW_WATCHLIST",
        "SNCU_FACILITY_REFERRAL",
        "PW_ROUTINE_JOINT",
        "PW_EXPRESS_PHC",
    ]

    assert HBNC_VISIT_DAYS == (1, 3, 7, 14, 21, 28, 42)
    assert POST_DISCHARGE_VISIT_DAYS == (15, 30, 45, 60)
    assert LBW_THRESHOLD_KG == 2.5
    assert FACILITY_CARE_LBW_KG == 1.8
    assert VLBW_THRESHOLD_KG == 1.5
    assert GADCHIROLI_WASTING_TARGET_PCT == 30.0
    assert GADCHIROLI_SEVERE_WASTING_TARGET_PCT == 16.5


@pytest.mark.asyncio
async def test_all_four_cross_boundary_stubs_work() -> None:
    minter = StubIdentityMinter()
    minted = await minter.mint_beneficiary(
        None,
        BeneficiaryMintDTO(
            source_child_ref="PT-1001",
            awc_id="AWC-GDC-001",
            village_lgd_code="538401",
            sector_id="GDC-SEC-01",
            block_id="GDC-BLK-01",
            district_id="GDC",
            sex="F",
            dob=date(2025, 1, 15),
            child_name="Aarohi",
            mother_name="Savita",
        ),
    )
    assert minted.pseudonym_id.startswith("PS-GDC-")
    assert minted.created_new is True

    case_service = StubCaseIntakeService()
    biv_res = await case_service.process_evaluation(
        None,
        EvaluatedMeasurementDTO(
            pseudonym_id=minted.pseudonym_id,
            awc_id="AWC-GDC-001",
            village_lgd_code="538401",
            measurement_id="MEAS-01",
            measurement_date=date(2026, 11, 20),
            ingested_at=datetime.now(timezone.utc),
            quality_status=QualityStatus.FLAGGED_BIV,
            biv_root_cause=BivRootCause.SUSPECT_HEIGHT,
        ),
    )
    assert biv_res.resulting_status == CaseStatus.PENDING_REMEASURE

    valid_res = await case_service.process_evaluation(
        None,
        EvaluatedMeasurementDTO(
            pseudonym_id=minted.pseudonym_id,
            awc_id="AWC-GDC-001",
            village_lgd_code="538401",
            measurement_id="MEAS-02",
            measurement_date=date(2026, 11, 20),
            ingested_at=datetime.now(timezone.utc),
            quality_status=QualityStatus.VALID,
            tier1_flags=[ClinicalFlag.SAM_COMPLICATED],
            care_level=CareLevel.EXPRESS_LANE_NRC,
            requires_express_lane=True,
        ),
    )
    assert valid_res.resulting_status == CaseStatus.FLAGGED
    assert valid_res.routed_to_express_lane is True

    notifier = StubNotificationDispatcher()
    notif_id = await notifier.dispatch(
        None,
        NotificationRequestDTO(
            beneficiary_pseudonym_id=minted.pseudonym_id,
            template_key="express_alert",
            urgency=UrgencyTier.EXPRESS,
            template_vars=SafeTemplateVars(
                pseudonym_id=minted.pseudonym_id,
                urgency_tier="EXPRESS",
            ),
        ),
    )
    assert notif_id.startswith("stub-notif-")

    fhir_parser = StubFhirRchParser()
    assert fhir_parser.parse_rch_bundle({}) == []
    parsed = fhir_parser.parse_rch_bundle({"entry": [{"resource": {}}]})
    assert len(parsed) == 1
    assert parsed[0].awc_id == "AWC-GDC-001"

    await log_audit_event(
        None,
        actor_id="test-actor",
        action="HOUR0_SMOKE",
        target_id=minted.pseudonym_id,
        payload={"ok": True},
    )


@pytest.mark.asyncio
async def test_deterministic_identity_minting_and_resolve_contact() -> None:
    minter = StubIdentityMinter()
    dto = BeneficiaryMintDTO(
        source_child_ref="PT-DET-001",
        awc_id="AWC-GDC-001",
        village_lgd_code="538401",
        sector_id="GDC-SEC-01",
        block_id="GDC-BLK-01",
        district_id="GDC",
        sex="M",
        dob=date(2025, 3, 10),
        child_name="Vivaan",
        mother_name="Meena",
    )
    first = await minter.mint_beneficiary(None, dto)
    second = await minter.mint_beneficiary(None, dto)
    assert first.pseudonym_id == second.pseudonym_id
    assert first.pseudonym_id.startswith("PS-GDC-")

    contact = await minter.resolve_contact(None, first.pseudonym_id)
    assert isinstance(contact, ResolvedContactDTO)
    assert contact.pseudonym_id == first.pseudonym_id
    assert contact.phone is not None and contact.phone.startswith("+91")
    assert contact.preferred_locale in ("en", "mr", "hi")


def test_evaluated_measurement_dto_source_variants_and_care_level() -> None:
    maternal_dto = EvaluatedMeasurementDTO(
        pseudonym_id="PS-GDC-MAT001",
        awc_id="AWC-GDC-001",
        village_lgd_code="538401",
        source_type=EvaluationSourceType.MATERNAL,
        source_record_id="MAT-REC-01",
        measurement_id=None,
        measurement_date=date(2026, 11, 20),
        ingested_at=datetime.now(timezone.utc),
        quality_status=QualityStatus.VALID,
        tier1_flags=[ClinicalFlag.PW_SEVERE_ANAEMIA],
        care_level=CareLevel.PW_EXPRESS_PHC,
        requires_express_lane=True,
    )
    assert maternal_dto.measurement_id is None
    assert maternal_dto.care_level == CareLevel.PW_EXPRESS_PHC

    birth_dto = EvaluatedMeasurementDTO(
        pseudonym_id="PS-GDC-BRT001",
        awc_id="AWC-GDC-001",
        village_lgd_code="538401",
        source_type=EvaluationSourceType.BIRTH,
        source_record_id="BIRTH-REC-01",
        measurement_id=None,
        measurement_date=date(2026, 11, 20),
        ingested_at=datetime.now(timezone.utc),
        quality_status=QualityStatus.VALID,
        tier1_flags=[ClinicalFlag.DAY1_FACILITY_CARE_LBW],
        care_level=CareLevel.SNCU_FACILITY_REFERRAL,
        requires_express_lane=True,
    )
    assert birth_dto.measurement_id is None
    assert birth_dto.care_level == CareLevel.SNCU_FACILITY_REFERRAL

    with pytest.raises(ValidationError):
        EvaluatedMeasurementDTO(
            pseudonym_id="PS-GDC-ERR001",
            awc_id="AWC-GDC-001",
            village_lgd_code="538401",
            source_type=EvaluationSourceType.MEASUREMENT,
            source_record_id="MEAS-MISSING",
            measurement_id=None,
            measurement_date=date(2026, 11, 20),
            ingested_at=datetime.now(timezone.utc),
            quality_status=QualityStatus.VALID,
        )

    with pytest.raises(ValidationError):
        EvaluatedMeasurementDTO(
            pseudonym_id="PS-GDC-ERR002",
            awc_id="AWC-GDC-001",
            village_lgd_code="538401",
            measurement_id="MEAS-03",
            measurement_date=date(2026, 11, 20),
            ingested_at=datetime.now(timezone.utc),
            quality_status=QualityStatus.VALID,
            care_level="NOT_A_VALID_CARE_LEVEL",  # type: ignore[arg-type]
        )


def test_mask_otp_in_body() -> None:
    masked = mask_otp_in_body("Your OTP is 482910", "482910")
    assert "482910" not in masked
    assert "******" in masked
    assert mask_otp_in_body("Routine follow-up", None) == "Routine follow-up"
    assert mask_otp_in_body("Routine follow-up", "") == "Routine follow-up"


def test_env_example_fernet_key_valid() -> None:
    env_example = _REPO_ROOT / ".env.example"
    values = dotenv_values(env_example)
    key = values.get("PII_ENCRYPTION_KEY")
    assert key is not None
    fernet = Fernet(key.encode("utf-8"))
    token = fernet.encrypt(b"poshan-setu-fernet-check")
    assert fernet.decrypt(token) == b"poshan-setu-fernet-check"


def test_clock_uses_shared_pool_and_warns_on_unreachable_redis(
    caplog: pytest.LogCaptureFixture,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    assert isinstance(clock._REDIS_POOL, redis.ConnectionPool)
    assert clock._REDIS_POOL.max_connections == 10
    assert clock.get_redis_client().connection_pool is clock._REDIS_POOL

    monkeypatch.setenv("DEMO_TIME_WARP", "true")
    monkeypatch.delenv("DISABLE_REDIS_TIME_WARP", raising=False)
    monkeypatch.setattr(clock, "_redis_retry_after", 0.0)

    def _raise_unreachable(_key: str) -> bytes | None:
        raise redis.exceptions.ConnectionError("Simulated Redis unreachable")

    monkeypatch.setattr(clock._REDIS_CLIENT, "get", _raise_unreachable)
    with caplog.at_level(logging.WARNING, logger="poshan_setu.clock"):
        now = clock.get_now()

    assert now.tzinfo == timezone.utc
    assert any(
        "falling back to system UTC" in record.getMessage()
        for record in caplog.records
        if record.levelno == logging.WARNING
    )


@pytest.mark.asyncio
async def test_audit_log_append_only_trigger() -> None:
    database_url = os.getenv(
        "DATABASE_URL",
        "postgresql+asyncpg://poshan:poshan_dev@localhost:5432/poshan_setu",
    )
    engine = create_async_engine(database_url, echo=False)
    target_id = f"hour0-trigger-{uuid4().hex[:8]}"
    dummy_hash = "0" * 64

    try:
        async with engine.connect() as conn:
            trans = await conn.begin()
            try:
                await conn.execute(
                    text(
                        """
                        INSERT INTO clinical_core.audit_log
                        (actor_id, action, target_id, payload_hash, prev_hash, row_hash)
                        VALUES (:actor_id, :action, :target_id, :payload_hash, :prev_hash, :row_hash)
                        """
                    ),
                    {
                        "actor_id": "test-hour0",
                        "action": "TRIGGER_CHECK",
                        "target_id": target_id,
                        "payload_hash": dummy_hash,
                        "prev_hash": dummy_hash,
                        "row_hash": dummy_hash,
                    },
                )

                sp_update = await conn.begin_nested()
                with pytest.raises(DBAPIError) as update_exc:
                    await conn.execute(
                        text(
                            "UPDATE clinical_core.audit_log SET action = 'TAMPERED' WHERE target_id = :target_id"
                        ),
                        {"target_id": target_id},
                    )
                await sp_update.rollback()
                assert "clinical_core.audit_log is strictly append-only" in str(update_exc.value)

                sp_delete = await conn.begin_nested()
                with pytest.raises(DBAPIError) as delete_exc:
                    await conn.execute(
                        text("DELETE FROM clinical_core.audit_log WHERE target_id = :target_id"),
                        {"target_id": target_id},
                    )
                await sp_delete.rollback()
                assert "clinical_core.audit_log is strictly append-only" in str(delete_exc.value)

                sp_truncate = await conn.begin_nested()
                with pytest.raises(DBAPIError) as truncate_exc:
                    await conn.execute(text("TRUNCATE TABLE clinical_core.audit_log"))
                await sp_truncate.rollback()
                assert "clinical_core.audit_log is strictly append-only" in str(truncate_exc.value)

                row_count = await conn.scalar(
                    text("SELECT count(*) FROM clinical_core.audit_log WHERE target_id = :target_id"),
                    {"target_id": target_id},
                )
                assert row_count == 1
            finally:
                await trans.rollback()
    finally:
        await engine.dispose()


@pytest.mark.asyncio
async def test_measurements_source_and_client_event_id_uniqueness() -> None:
    database_url = os.getenv(
        "DATABASE_URL",
        "postgresql+asyncpg://poshan:poshan_dev@localhost:5432/poshan_setu",
    )
    engine = create_async_engine(database_url, echo=False)
    pseudo_id = f"PS-GDC-TST{uuid4().hex[:4].upper()}"
    dup_event_id = str(uuid4())

    try:
        async with engine.connect() as conn:
            trans = await conn.begin()
            try:
                await conn.execute(
                    text(
                        """
                        INSERT INTO clinical_core.beneficiaries
                        (pseudonym_id, source_child_ref, awc_id, village_lgd_code, sector_id, block_id, district_id, sex, dob)
                        VALUES (:pseudonym_id, 'REF-TST-01', 'AWC-GDC-001', '538401', 'GDC-SEC-01', 'GDC-BLK-01', 'GDC', 'F', :dob)
                        """
                    ),
                    {"pseudonym_id": pseudo_id, "dob": date(2025, 1, 15)},
                )

                await conn.execute(
                    text(
                        """
                        INSERT INTO clinical_core.measurements
                        (measurement_id, pseudonym_id, awc_id, measurement_date, weight_kg, quality_status, source, client_event_id)
                        VALUES (:mid, :pid, 'AWC-GDC-001', :mdate, 7.5, 'VALID', :source, CAST(:ceid AS uuid))
                        """
                    ),
                    {
                        "mid": f"MEAS-{uuid4().hex[:8]}",
                        "pid": pseudo_id,
                        "mdate": date(2026, 11, 20),
                        "source": MeasurementSource.REMEASURE.value,
                        "ceid": dup_event_id,
                    },
                )

                # Two NULL client_event_id rows (e.g. POSHAN_EXPORT) must both succeed
                for _ in range(2):
                    await conn.execute(
                        text(
                            """
                            INSERT INTO clinical_core.measurements
                            (measurement_id, pseudonym_id, awc_id, measurement_date, weight_kg, quality_status, source, client_event_id)
                            VALUES (:mid, :pid, 'AWC-GDC-001', :mdate, 7.6, 'VALID', :source, NULL)
                            """
                        ),
                        {
                            "mid": f"MEAS-{uuid4().hex[:8]}",
                            "pid": pseudo_id,
                            "mdate": date(2026, 11, 21),
                            "source": MeasurementSource.POSHAN_EXPORT.value,
                        },
                    )

                sp_dup = await conn.begin_nested()
                with pytest.raises(DBAPIError) as dup_exc:
                    await conn.execute(
                        text(
                            """
                            INSERT INTO clinical_core.measurements
                            (measurement_id, pseudonym_id, awc_id, measurement_date, weight_kg, quality_status, source, client_event_id)
                            VALUES (:mid, :pid, 'AWC-GDC-001', :mdate, 7.7, 'VALID', :source, CAST(:ceid AS uuid))
                            """
                        ),
                        {
                            "mid": f"MEAS-{uuid4().hex[:8]}",
                            "pid": pseudo_id,
                            "mdate": date(2026, 11, 22),
                            "source": MeasurementSource.REMEASURE.value,
                            "ceid": dup_event_id,
                        },
                    )
                await sp_dup.rollback()
                assert "uq_clinical_core_measurements_client_event_id" in str(dup_exc.value)
            finally:
                await trans.rollback()
    finally:
        await engine.dispose()
