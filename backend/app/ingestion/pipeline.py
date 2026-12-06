from __future__ import annotations

from datetime import date, timedelta
import json
import re
from typing import Any
from uuid import uuid4

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.cases.intake import CaseIntakeService
from app.clinical.engine import ClinicalMeasurementRequest, evaluate_clinical_measurement
from app.clinical.maternal_newborn import (
    MaternalAncInput,
    NewbornBirthInput,
    evaluate_maternal_anc,
    evaluate_newborn_birth,
)
from app.fhir.parser import FhirRchParser
from app.identity.service import IdentityService
from app.ingestion.fingerprints import (
    DEFAULT_FINGERPRINT_REGISTRY,
    InMemoryFingerprintRegistry,
    compute_row_sha256,
)
from app.ingestion.parsers import (
    UploadFormatError,
    parse_poshan_csv_bytes,
    parse_poshan_xlsx_bytes,
    parse_rch_csv_bytes,
    parse_register_dicts,
    sniff_poshan_file_format,
)
from app.ingestion.priors import (
    LongitudinalPriors,
    load_longitudinal_priors,
    sync_tier2_ml_mode_from_db,
)
from app.ingestion.schemas import IngestionReceiptDTO, ParsedChildRow
from app.ml_ranker.features import extract_features_from_history
from app.ml_ranker.scorer import enrich_evaluated_dto_with_ml, get_tier2_mode
from app.quality.validators import compute_age_months
from app.shared.audit_stub import log_audit_event
from app.shared.auth_stub import set_system_rls_context
from app.shared.clinical_dto import CaseIntakeProtocol, EvaluatedMeasurementDTO, StubCaseIntakeService
from app.shared.clock import get_now
from app.shared.enums import MeasurementSource, QualityStatus
from app.shared.fhir_dto import MaternalBirthRecordDTO
from app.shared.fhir_stub import FhirRchParserProtocol, StubFhirRchParser
from app.shared.identity_stub import BeneficiaryMintDTO, IdentityMintProtocol, StubIdentityMinter
from scripts.seed_gadchiroli import load_gadchiroli_awcs


def _child_canonical_fields(row: ParsedChildRow) -> dict[str, Any]:
    return {
        "awc_id": row.awc_id,
        "source_child_ref": row.source_child_ref,
        "measurement_date": row.measurement_date,
        "weight_kg": row.weight_kg,
        "height_cm": row.height_cm,
        "muac_cm": row.muac_cm,
        "oedema_grade": row.oedema_grade,
    }


def _select_rch_parser(
    bundle_json: dict[str, Any],
    db: AsyncSession | None,
    fhir_parser: FhirRchParserProtocol | None,
) -> FhirRchParserProtocol:
    if fhir_parser is not None:
        return fhir_parser
    if db is not None:
        return FhirRchParser()
    entries = bundle_json.get("entry") or []
    has_structured_clinical_data = any(
        isinstance(e, dict)
        and isinstance(e.get("resource"), dict)
        and (
            bool((e["resource"].get("code") or {}).get("coding"))
            or bool(e["resource"].get("identifier"))
        )
        for e in entries
    )
    return FhirRchParser() if has_structured_clinical_data else StubFhirRchParser()


async def _is_fingerprint_seen(
    db: AsyncSession | None,
    row_sha256: str,
    registry: InMemoryFingerprintRegistry,
) -> bool:
    if db is not None:
        res = await db.execute(
            text("SELECT 1 FROM clinical_core.ingestion_fingerprints WHERE row_sha256 = :sha"),
            {"sha": row_sha256},
        )
        return res.scalar_one_or_none() is not None
    return registry.contains(row_sha256)


async def _persist_batch_summary(
    db: AsyncSession,
    receipt: IngestionReceiptDTO,
    uploaded_by: str,
    *,
    sector_id: str | None = None,
    block_id: str | None = None,
    awc_id: str | None = None,
) -> None:
    await db.execute(
        text(
            """
            INSERT INTO clinical_core.ingestion_batches (
                batch_id, source_type, uploaded_by, total_rows, new_rows,
                skipped_duplicates, routed_quality_guardian, routed_splink,
                row_errors_json, created_at, sector_id, block_id, awc_id
            ) VALUES (
                :batch_id, :source_type, :uploaded_by, :total_rows, :new_rows,
                :skipped_duplicates, :routed_quality_guardian, :routed_splink,
                CAST(:row_errors_json AS jsonb), :created_at, :sector_id, :block_id, :awc_id
            )
            """
        ),
        {
            "batch_id": receipt.batch_id,
            "source_type": receipt.source_type,
            "uploaded_by": uploaded_by,
            "total_rows": receipt.total_rows,
            "new_rows": receipt.new_rows,
            "skipped_duplicates": receipt.skipped_duplicates,
            "routed_quality_guardian": receipt.routed_quality_guardian,
            "routed_splink": receipt.routed_splink,
            "row_errors_json": json.dumps(receipt.row_errors),
            "created_at": receipt.created_at,
            "sector_id": sector_id,
            "block_id": block_id,
            "awc_id": awc_id,
        },
    )


async def _process_child_rows(
    *,
    source_type: str,
    parsed_rows: list[ParsedChildRow],
    row_errors: list[dict[str, Any]],
    db: AsyncSession | None,
    uploaded_by: str,
    minter: IdentityMintProtocol,
    case_intake: CaseIntakeProtocol,
    registry: InMemoryFingerprintRegistry,
    auto_commit: bool = True,
    caller_awc_id: str | None = None,
    caller_sector_id: str | None = None,
    caller_block_id: str | None = None,
    recorded_by_role: str | None = None,
) -> IngestionReceiptDTO:
    now_utc = get_now()
    batch_id = f"BATCH-{now_utc.strftime('%Y%m%d%H%M%S')}-{uuid4().hex[:6].upper()}"

    if db is not None:
        await set_system_rls_context(db)
        await sync_tier2_ml_mode_from_db(db)

    new_rows = 0
    skipped_duplicates = 0
    routed_quality_guardian = 0
    routed_clinical_valid = 0
    routed_express_lane = 0
    routed_splink = 0
    evaluations: list[EvaluatedMeasurementDTO] = []

    pending_fingerprints: list[tuple[str, str]] = []
    seen_in_batch: set[str] = set()

    for row in parsed_rows:
        row_sha256 = compute_row_sha256(source_type, _child_canonical_fields(row))
        if row_sha256 in seen_in_batch or await _is_fingerprint_seen(db, row_sha256, registry):
            skipped_duplicates += 1
            continue
        seen_in_batch.add(row_sha256)

        new_rows += 1
        if row.abha_raw is None or row.migration_status != "RESIDENT":
            routed_splink += 1

        minted = await minter.mint_beneficiary(
            db,
            BeneficiaryMintDTO(
                source_child_ref=row.source_child_ref,
                awc_id=row.awc_id,
                village_lgd_code=row.village_lgd_code,
                sector_id=row.sector_id,
                block_id=row.block_id,
                district_id=row.district_id,
                sex=row.sex or "F",
                dob=row.dob,
                child_name=row.child_name,
                mother_name=row.mother_name,
                guardian_phone=row.guardian_phone,
                abha_raw=row.abha_raw,
                migration_status=row.migration_status,
                school_going_flag=row.school_going_flag,
            ),
        )

        priors = (
            await load_longitudinal_priors(
                db,
                pseudonym_id=minted.pseudonym_id,
                awc_id=row.awc_id,
                before_date=row.measurement_date,
            )
            if db is not None
            else LongitudinalPriors()
        )

        measurement_id = f"MEAS-{uuid4().hex[:10].upper()}"
        dto = evaluate_clinical_measurement(
            ClinicalMeasurementRequest(
                pseudonym_id=minted.pseudonym_id,
                awc_id=row.awc_id,
                village_lgd_code=row.village_lgd_code,
                measurement_id=measurement_id,
                sex=row.sex,
                dob=row.dob,
                measurement_date=row.measurement_date,
                weight_kg=row.weight_kg,
                height_cm=row.height_cm,
                posture=row.posture,
                muac_cm=row.muac_cm,
                oedema_grade=row.oedema_grade,
                feeding_difficulty_flag=row.feeding_difficulty_flag,
                source=row.source,
                danger_signs=row.danger_signs,
                temperature_c=row.temperature_c,
                appetite_test_passed=row.appetite_test_passed,
                prior_visits=priors.prior_visits,
                post_discharge=priors.post_discharge,
            ),
            reference_today=now_utc.date(),
            ingested_at=now_utc,
        )

        if dto.quality_status == QualityStatus.VALID:
            routed_clinical_valid += 1
            _, age_months = compute_age_months(row.dob, row.measurement_date)
            features = extract_features_from_history(
                pseudonym_id=minted.pseudonym_id,
                sex=row.sex,
                age_months=age_months,
                measurement_date=row.measurement_date,
                whz=dto.whz,
                waz=dto.waz,
                haz=dto.haz,
                current_weight_kg=row.weight_kg,
                prior_weights_and_whz=priors.prior_weights_and_whz,
                prior_missed_followups=priors.prior_missed_followups,
                prior_nrc_discharge_flag=priors.prior_nrc_discharge_flag,
                birth_weight_kg=priors.birth_weight_kg,
                maternal_hb_g_dl=priors.maternal_hb_g_dl,
                migration_status=row.migration_status,
                awc_quality_score=priors.awc_quality_score,
                village_lgd_code=row.village_lgd_code,
            )
            dto = enrich_evaluated_dto_with_ml(dto, features)
        else:
            routed_quality_guardian += 1

        if db is not None:
            await db.execute(
                text(
                    """
                    INSERT INTO clinical_core.measurements (
                        measurement_id, pseudonym_id, awc_id, measurement_date,
                        poshan_sync_timestamp, ingested_at, weight_kg, height_cm, posture, muac_cm,
                        oedema_grade, feeding_difficulty_flag, temperature_c,
                        recorded_by_user_id, recorded_by_role,
                        whz, waz, haz, baz,
                        quality_status, source, client_event_id
                    ) VALUES (
                        :measurement_id, :pseudonym_id, :awc_id, :measurement_date,
                        :poshan_sync_timestamp, :ingested_at, :weight_kg, :height_cm, :posture, :muac_cm,
                        :oedema_grade, :feeding_difficulty_flag, :temperature_c,
                        :recorded_by_user_id, :recorded_by_role,
                        :whz, :waz, :haz, :baz,
                        :quality_status, :source, :client_event_id
                    )
                    """
                ),
                {
                    "measurement_id": measurement_id,
                    "pseudonym_id": minted.pseudonym_id,
                    "awc_id": row.awc_id,
                    "measurement_date": row.measurement_date,
                    "poshan_sync_timestamp": row.poshan_sync_timestamp,
                    "ingested_at": now_utc,
                    "weight_kg": row.weight_kg,
                    "height_cm": row.height_cm,
                    "posture": row.posture,
                    "muac_cm": row.muac_cm,
                    "oedema_grade": row.oedema_grade,
                    "feeding_difficulty_flag": row.feeding_difficulty_flag,
                    "temperature_c": row.temperature_c,
                    "recorded_by_user_id": uploaded_by,
                    "recorded_by_role": recorded_by_role,
                    "whz": dto.whz,
                    "waz": dto.waz,
                    "haz": dto.haz,
                    "baz": dto.baz,
                    "quality_status": dto.quality_status.value,
                    "source": row.source.value,
                    "client_event_id": row.client_event_id,
                },
            )
            if dto.quality_status != QualityStatus.VALID:
                await db.execute(
                    text(
                        """
                        INSERT INTO clinical_core.quality_flags (
                            flag_id, measurement_id, validation_error_codes_json,
                            biv_root_cause, created_at
                        ) VALUES (
                            :flag_id, :measurement_id, CAST(:codes AS jsonb),
                            :biv_root_cause, :created_at
                        )
                        """
                    ),
                    {
                        "flag_id": f"QF-{measurement_id}",
                        "measurement_id": measurement_id,
                        "codes": json.dumps(dto.validation_error_codes),
                        "biv_root_cause": dto.biv_root_cause.value if dto.biv_root_cause else None,
                        "created_at": now_utc,
                    },
                )
            else:
                await db.execute(
                    text(
                        """
                        INSERT INTO clinical_core.clinical_evaluations (
                            eval_id, measurement_id, pseudonym_id, tier1_flags_json,
                            care_level, danger_signs_json, appetite_test_passed,
                            requires_express_lane, evaluated_at
                        ) VALUES (
                            :eval_id, :measurement_id, :pseudonym_id, CAST(:flags AS jsonb),
                            :care_level, CAST(:danger_signs AS jsonb), :appetite_test_passed,
                            :requires_express_lane, :evaluated_at
                        )
                        """
                    ),
                    {
                        "eval_id": f"EVAL-{measurement_id}",
                        "measurement_id": measurement_id,
                        "pseudonym_id": minted.pseudonym_id,
                        "flags": json.dumps([f.value for f in dto.tier1_flags]),
                        "care_level": dto.care_level.value,
                        "danger_signs": json.dumps(dto.danger_signs),
                        "appetite_test_passed": dto.appetite_test_passed,
                        "requires_express_lane": dto.requires_express_lane,
                        "evaluated_at": now_utc,
                    },
                )
                if dto.ml_priority_score is not None:
                    await db.execute(
                        text(
                            """
                            INSERT INTO clinical_core.ml_risk_scores (
                                score_id, pseudonym_id, priority_rank_score,
                                referral_dropout_prob, shap_reasons_json,
                                model_version, mode, scored_at
                            ) VALUES (
                                :score_id, :pseudonym_id, :priority_rank_score,
                                :referral_dropout_prob, CAST(:shap_reasons AS jsonb),
                                'lgbm-gadchiroli-v1', :ml_mode, :scored_at
                            )
                            """
                        ),
                        {
                            "score_id": f"ML-{measurement_id}",
                            "pseudonym_id": minted.pseudonym_id,
                            "priority_rank_score": dto.ml_priority_score,
                            "referral_dropout_prob": dto.referral_dropout_prob or 0.0,
                            "shap_reasons": json.dumps(dto.shap_reasons),
                            "ml_mode": get_tier2_mode(),
                            "scored_at": now_utc,
                        },
                    )

        if isinstance(case_intake, CaseIntakeService):
            case_res = await case_intake.process_evaluation(db, dto, auto_commit=False)
        else:
            case_res = await case_intake.process_evaluation(db, dto)
        if dto.requires_express_lane or case_res.routed_to_express_lane:
            routed_express_lane += 1

        evaluations.append(dto)
        pending_fingerprints.append((row_sha256, measurement_id))

    receipt = IngestionReceiptDTO(
        batch_id=batch_id,
        source_type=source_type,  # type: ignore[arg-type]
        total_rows=len(parsed_rows) + len(row_errors),
        new_rows=new_rows,
        skipped_duplicates=skipped_duplicates,
        routed_quality_guardian=routed_quality_guardian,
        routed_clinical_valid=routed_clinical_valid,
        routed_express_lane=routed_express_lane,
        routed_splink=routed_splink,
        row_errors=row_errors,
        evaluations=evaluations,
        created_at=now_utc,
    )

    if db is not None:
        batch_awc = next((r.awc_id for r in parsed_rows if r.awc_id), caller_awc_id)
        batch_sector = next((r.sector_id for r in parsed_rows if r.sector_id), caller_sector_id)
        batch_block = next((r.block_id for r in parsed_rows if r.block_id), caller_block_id)
        await _persist_batch_summary(
            db,
            receipt,
            uploaded_by=uploaded_by,
            sector_id=batch_sector,
            block_id=batch_block,
            awc_id=batch_awc,
        )
        for sha, meas_id in pending_fingerprints:
            await db.execute(
                text(
                    """
                    INSERT INTO clinical_core.ingestion_fingerprints (row_sha256, batch_id, measurement_id, created_at)
                    VALUES (:sha, :batch_id, :measurement_id, :created_at)
                    """
                ),
                {"sha": sha, "batch_id": batch_id, "measurement_id": meas_id, "created_at": now_utc},
            )
        if auto_commit:
            await db.commit()
    else:
        for sha, meas_id in pending_fingerprints:
            registry.register(sha, meas_id)
        registry.record_batch(receipt)

    return receipt


async def ingest_poshan_file(
    *,
    raw_bytes: bytes,
    filename: str = "poshan_export.csv",
    db: AsyncSession | None = None,
    uploaded_by: str = "system-ingest",
    minter: IdentityMintProtocol | None = None,
    case_intake: CaseIntakeProtocol | None = None,
    registry: InMemoryFingerprintRegistry | None = None,
    auto_commit: bool = True,
    caller_awc_id: str | None = None,
    caller_sector_id: str | None = None,
    caller_block_id: str | None = None,
    recorded_by_role: str | None = None,
) -> IngestionReceiptDTO:
    """Ingest a Poshan Tracker CSV or XLSX file through the wired Dev A + Dev B pipeline."""
    fmt = sniff_poshan_file_format(raw_bytes, filename)
    if fmt == "xlsx":
        parsed_rows, row_errors = parse_poshan_xlsx_bytes(raw_bytes, default_source=MeasurementSource.POSHAN_EXPORT)
    else:
        parsed_rows, row_errors = parse_poshan_csv_bytes(raw_bytes, default_source=MeasurementSource.POSHAN_EXPORT)

    active_minter = minter or (IdentityService() if db is not None else StubIdentityMinter())
    active_intake = case_intake or (CaseIntakeService() if db is not None else StubCaseIntakeService())

    return await _process_child_rows(
        source_type="POSHAN_CSV",
        parsed_rows=parsed_rows,
        row_errors=row_errors,
        db=db,
        uploaded_by=uploaded_by,
        minter=active_minter,
        case_intake=active_intake,
        registry=registry if registry is not None else DEFAULT_FINGERPRINT_REGISTRY,
        auto_commit=auto_commit,
        caller_awc_id=caller_awc_id,
        caller_sector_id=caller_sector_id,
        caller_block_id=caller_block_id,
        recorded_by_role=recorded_by_role,
    )


async def ingest_register_bulk(
    *,
    rows: list[dict[Any, Any]],
    db: AsyncSession | None = None,
    uploaded_by: str = "register-bulk",
    minter: IdentityMintProtocol | None = None,
    case_intake: CaseIntakeProtocol | None = None,
    registry: InMemoryFingerprintRegistry | None = None,
    auto_commit: bool = True,
    caller_awc_id: str | None = None,
    caller_sector_id: str | None = None,
    caller_block_id: str | None = None,
    recorded_by_role: str | None = None,
) -> IngestionReceiptDTO:
    """Ingest bulk register rows through the wired Dev A + Dev B pipeline."""
    parsed_rows, row_errors = parse_register_dicts(rows, default_source=MeasurementSource.REGISTER)
    active_minter = minter or (IdentityService() if db is not None else StubIdentityMinter())
    active_intake = case_intake or (CaseIntakeService() if db is not None else StubCaseIntakeService())

    return await _process_child_rows(
        source_type="REGISTER_BULK",
        parsed_rows=parsed_rows,
        row_errors=row_errors,
        db=db,
        uploaded_by=uploaded_by,
        minter=active_minter,
        case_intake=active_intake,
        registry=registry if registry is not None else DEFAULT_FINGERPRINT_REGISTRY,
        auto_commit=auto_commit,
        caller_awc_id=caller_awc_id,
        caller_sector_id=caller_sector_id,
        caller_block_id=caller_block_id,
        recorded_by_role=recorded_by_role,
    )


async def _process_rch_records(
    *,
    source_type: str,
    records: list[MaternalBirthRecordDTO],
    row_errors: list[dict[str, Any]],
    db: AsyncSession | None,
    uploaded_by: str,
    minter: IdentityMintProtocol,
    case_intake: CaseIntakeProtocol,
    registry: InMemoryFingerprintRegistry,
    auto_commit: bool,
    caller_awc_id: str | None = None,
    caller_sector_id: str | None = None,
    caller_block_id: str | None = None,
) -> IngestionReceiptDTO:
    now_utc = get_now()
    prefix = "BATCH-RCHCSV" if source_type == "RCH_CSV" else "BATCH-FHIR"
    batch_id = f"{prefix}-{now_utc.strftime('%Y%m%d%H%M%S')}-{uuid4().hex[:6].upper()}"

    if db is not None:
        await set_system_rls_context(db)

    try:
        awc_map = {a.awc_id: a for a in load_gadchiroli_awcs()}
    except FileNotFoundError:
        awc_map = {}

    new_rows = 0
    skipped_duplicates = 0
    routed_clinical_valid = 0
    routed_express_lane = 0
    evaluations: list[EvaluatedMeasurementDTO] = []
    pending_fingerprints: list[str] = []
    seen_in_batch: set[str] = set()

    for rec in records:
        canonical = {
            "source_ref": rec.source_ref,
            "record_type": rec.record_type,
            "awc_id": rec.awc_id,
            "delivery_date": rec.delivery_date,
            "birth_weight_kg": rec.birth_weight_kg,
            "gestational_week": rec.gestational_week,
            "hb_g_dl": rec.hb_g_dl,
        }
        row_sha256 = compute_row_sha256(source_type, canonical)
        if row_sha256 in seen_in_batch or await _is_fingerprint_seen(db, row_sha256, registry):
            skipped_duplicates += 1
            continue
        seen_in_batch.add(row_sha256)

        new_rows += 1
        awc_meta = awc_map.get(rec.awc_id)
        village_lgd = awc_meta.village_lgd_code if awc_meta else "538401"
        sector_id = awc_meta.sector_id if awc_meta else "GDC-SEC-01"
        block_id = awc_meta.block_id if awc_meta else "GDC-BLK-01"
        district_id = awc_meta.district_id if awc_meta else "GDC"

        minted = await minter.mint_beneficiary(
            db,
            BeneficiaryMintDTO(
                source_child_ref=rec.source_ref,
                awc_id=rec.awc_id,
                village_lgd_code=village_lgd,
                sector_id=sector_id,
                block_id=block_id,
                district_id=district_id,
                sex="F",
                dob=rec.delivery_date or (now_utc.date() - timedelta(days=1)),
                child_name=rec.mother_name or f"RCH {rec.source_ref}",
                mother_name=rec.mother_name or f"RCH Mother {rec.source_ref}",
            ),
        )

        if rec.record_type == "MATERNAL":
            if db is not None:
                await db.execute(
                    text(
                        """
                        INSERT INTO clinical_core.maternal_profiles (
                            mother_pseudonym_id, awc_id, village_lgd_code, rch_ref_id,
                            lmp_date, edd_date, gestational_week, hb_g_dl,
                            anc_weight_kg, ifa_compliant, updated_at
                        ) VALUES (
                            :mother_pseudonym_id, :awc_id, :village_lgd_code, :rch_ref_id,
                            :lmp_date, :edd_date, :gestational_week, :hb_g_dl,
                            :anc_weight_kg, :ifa_compliant, :updated_at
                        )
                        ON CONFLICT (mother_pseudonym_id) DO UPDATE SET
                            gestational_week = COALESCE(EXCLUDED.gestational_week, clinical_core.maternal_profiles.gestational_week),
                            hb_g_dl = COALESCE(EXCLUDED.hb_g_dl, clinical_core.maternal_profiles.hb_g_dl),
                            anc_weight_kg = COALESCE(EXCLUDED.anc_weight_kg, clinical_core.maternal_profiles.anc_weight_kg),
                            ifa_compliant = COALESCE(EXCLUDED.ifa_compliant, clinical_core.maternal_profiles.ifa_compliant),
                            updated_at = EXCLUDED.updated_at
                        """
                    ),
                    {
                        "mother_pseudonym_id": minted.pseudonym_id,
                        "awc_id": rec.awc_id,
                        "village_lgd_code": village_lgd,
                        "rch_ref_id": rec.source_ref,
                        "lmp_date": rec.lmp_date,
                        "edd_date": rec.edd_date,
                        "gestational_week": rec.gestational_week,
                        "hb_g_dl": rec.hb_g_dl,
                        "anc_weight_kg": rec.anc_weight_kg,
                        "ifa_compliant": rec.ifa_compliant,
                        "updated_at": now_utc,
                    },
                )
            dto = evaluate_maternal_anc(
                MaternalAncInput(
                    mother_pseudonym_id=minted.pseudonym_id,
                    source_record_id=rec.source_ref,
                    awc_id=rec.awc_id,
                    village_lgd_code=village_lgd,
                    visit_date=now_utc.date(),
                    gestational_week=rec.gestational_week,
                    hb_g_dl=rec.hb_g_dl,
                    anc_weight_kg=rec.anc_weight_kg,
                ),
                ingested_at=now_utc,
            )
        else:
            delivery_dt = rec.delivery_date or now_utc.date()
            birth_wt = rec.birth_weight_kg if rec.birth_weight_kg is not None else 2.5
            if db is not None:
                await db.execute(
                    text(
                        """
                        INSERT INTO clinical_core.birth_records (
                            birth_id, mother_pseudonym_id, child_pseudonym_id, awc_id,
                            delivery_date, birth_weight_kg, gestational_age_weeks,
                            facility_id, uwin_rch_ref_id, created_at
                        ) VALUES (
                            :birth_id, NULL, :child_pseudonym_id, :awc_id,
                            :delivery_date, :birth_weight_kg, :gestational_age_weeks,
                            :facility_id, :uwin_rch_ref_id, :created_at
                        )
                        """
                    ),
                    {
                        "birth_id": f"BR-{uuid4().hex[:10].upper()}",
                        "child_pseudonym_id": minted.pseudonym_id,
                        "awc_id": rec.awc_id,
                        "delivery_date": delivery_dt,
                        "birth_weight_kg": birth_wt,
                        "gestational_age_weeks": rec.gestational_age_weeks,
                        "facility_id": rec.facility_id,
                        "uwin_rch_ref_id": rec.source_ref,
                        "created_at": now_utc,
                    },
                )
            dto = evaluate_newborn_birth(
                NewbornBirthInput(
                    pseudonym_id=minted.pseudonym_id,
                    source_record_id=rec.source_ref,
                    awc_id=rec.awc_id,
                    village_lgd_code=village_lgd,
                    delivery_date=delivery_dt,
                    birth_weight_kg=birth_wt,
                    gestational_age_weeks=rec.gestational_age_weeks,
                    facility_id=rec.facility_id,
                ),
                ingested_at=now_utc,
            )

        routed_clinical_valid += 1
        if isinstance(case_intake, CaseIntakeService):
            case_res = await case_intake.process_evaluation(db, dto, auto_commit=False)
        else:
            case_res = await case_intake.process_evaluation(db, dto)
        if dto.requires_express_lane or case_res.routed_to_express_lane:
            routed_express_lane += 1

        evaluations.append(dto)
        pending_fingerprints.append(row_sha256)

    receipt = IngestionReceiptDTO(
        batch_id=batch_id,
        source_type=source_type,  # type: ignore[arg-type]
        total_rows=len(records) + len(row_errors),
        new_rows=new_rows,
        skipped_duplicates=skipped_duplicates,
        routed_quality_guardian=0,
        routed_clinical_valid=routed_clinical_valid,
        routed_express_lane=routed_express_lane,
        routed_splink=0,
        row_errors=row_errors,
        evaluations=evaluations,
        created_at=now_utc,
    )

    if db is not None:
        first_awc = next((r.awc_id for r in records if getattr(r, "awc_id", None)), caller_awc_id)
        awc_lookup = {a.awc_id: a for a in load_gadchiroli_awcs()}.get(first_awc) if first_awc else None
        await _persist_batch_summary(
            db,
            receipt,
            uploaded_by=uploaded_by,
            sector_id=awc_lookup.sector_id if awc_lookup else caller_sector_id,
            block_id=awc_lookup.block_id if awc_lookup else caller_block_id,
            awc_id=first_awc,
        )
        for sha in pending_fingerprints:
            await db.execute(
                text(
                    """
                    INSERT INTO clinical_core.ingestion_fingerprints (row_sha256, batch_id, measurement_id, created_at)
                    VALUES (:sha, :batch_id, NULL, :created_at)
                    """
                ),
                {"sha": sha, "batch_id": batch_id, "created_at": now_utc},
            )
        if auto_commit:
            await db.commit()
    else:
        for sha in pending_fingerprints:
            registry.register(sha, None)
        registry.record_batch(receipt)

    return receipt


async def ingest_rch_fhir_bundle(
    *,
    bundle_json: dict[str, Any],
    db: AsyncSession | None = None,
    uploaded_by: str = "rch-fhir",
    fhir_parser: FhirRchParserProtocol | None = None,
    minter: IdentityMintProtocol | None = None,
    case_intake: CaseIntakeProtocol | None = None,
    registry: InMemoryFingerprintRegistry | None = None,
    auto_commit: bool = True,
    caller_awc_id: str | None = None,
    caller_sector_id: str | None = None,
    caller_block_id: str | None = None,
) -> IngestionReceiptDTO:
    """Parse an RCH/U-WIN FHIR Bundle via FhirRchParser and route MATERNAL/BIRTH records."""
    if not isinstance(bundle_json, dict) or bundle_json.get("resourceType") != "Bundle":
        raise ValueError("Payload must be a FHIR Bundle with resourceType='Bundle'")
    active_parser = _select_rch_parser(bundle_json, db, fhir_parser)
    active_minter = minter or (IdentityService() if db is not None else StubIdentityMinter())
    active_intake = case_intake or (CaseIntakeService() if db is not None else StubCaseIntakeService())
    active_registry = registry if registry is not None else DEFAULT_FINGERPRINT_REGISTRY

    records = active_parser.parse_rch_bundle(bundle_json)
    receipt = await _process_rch_records(
        source_type="RCH_FHIR",
        records=records,
        row_errors=[],
        db=db,
        uploaded_by=uploaded_by,
        minter=active_minter,
        case_intake=active_intake,
        registry=active_registry,
        auto_commit=auto_commit,
        caller_awc_id=caller_awc_id,
        caller_sector_id=caller_sector_id,
        caller_block_id=caller_block_id,
    )
    if db is not None:
        immunization_errors, imported_count = await _persist_fhir_immunizations(
            bundle_json, db, uploaded_by
        )
        if immunization_errors:
            receipt.row_errors.extend(immunization_errors)
        receipt.total_rows += imported_count + len(immunization_errors)
        receipt.new_rows += imported_count
        if imported_count:
            await log_audit_event(
                db,
                uploaded_by,
                "FHIR_IMMUNIZATION_IMPORT",
                receipt.batch_id,
                {"imported_count": imported_count},
            )
        if auto_commit:
            await db.commit()
    return receipt


_FHIR_UIP_CODES = {
    "BCG",
    "OPV_0",
    "HEP_B_BIRTH",
    "OPV_1",
    "PENTA_1",
    "ROTA_1",
    "IPV_1",
    "PENTA_2",
    "ROTA_2",
    "PENTA_3",
    "IPV_2",
    "MR_1",
    "MR_2",
    "DPT_BOOSTER",
    "TD_1",
    "TD_2",
}


def _fhir_immunization_vaccine_code(resource: dict[str, Any]) -> tuple[str | None, int]:
    protocol = resource.get("protocolApplied") or []
    dose_number = 1
    if protocol and isinstance(protocol[0], dict):
        protocol_dose = protocol[0].get("doseNumberPositiveInt") or protocol[0].get(
            "doseNumberString"
        )
        if protocol_dose is not None:
            match = re.search(r"\d+", str(protocol_dose))
            if match:
                dose_number = max(1, int(match.group()))

    vaccine_code = resource.get("vaccineCode") or {}
    codings = vaccine_code.get("coding") or []
    candidates = [
        value
        for coding in codings
        if isinstance(coding, dict)
        for value in (coding.get("code"), coding.get("display"))
        if value
    ]
    if vaccine_code.get("text"):
        candidates.append(vaccine_code["text"])
    aliases = {
        "HEPATITIS_B": "HEP_B_BIRTH",
        "HEPATITIS_B_BIRTH_DOSE": "HEP_B_BIRTH",
        "HEP_B": "HEP_B_BIRTH",
        "PENTAVALENT": f"PENTA_{dose_number}",
        "PENTAVALENT_VACCINE": f"PENTA_{dose_number}",
        "ROTAVIRUS": f"ROTA_{dose_number}",
        "ROTAVIRUS_VACCINE": f"ROTA_{dose_number}",
        "IPV": f"IPV_{dose_number}",
        "INACTIVATED_POLIO_VACCINE": f"IPV_{dose_number}",
        "OPV": f"OPV_{dose_number}",
        "OPV_BIRTH_DOSE": "OPV_0",
        "ORAL_POLIO_VACCINE_BIRTH_DOSE": "OPV_0",
        "ORAL_POLIO_VACCINE": f"OPV_{dose_number}",
        "MEASLES_RUBELLA": f"MR_{dose_number}",
        "MR": f"MR_{dose_number}",
        "DPT": "DPT_BOOSTER",
        "DPT_BOOSTER": "DPT_BOOSTER",
        "TETANUS_DIPHTHERIA": f"TD_{dose_number}",
        "TD": f"TD_{dose_number}",
    }
    for candidate in candidates:
        normalized = re.sub(r"[^A-Z0-9]+", "_", str(candidate).upper()).strip("_")
        if normalized in _FHIR_UIP_CODES:
            return normalized, dose_number
        if normalized in aliases and aliases[normalized] in _FHIR_UIP_CODES:
            return aliases[normalized], dose_number
    return None, dose_number


async def _persist_fhir_immunizations(
    bundle_json: dict[str, Any], db: AsyncSession, uploaded_by: str
) -> tuple[list[dict[str, Any]], int]:
    await set_system_rls_context(db)
    entries = bundle_json.get("entry") or []
    patient_candidates: dict[str, list[str]] = {}
    for entry in entries:
        if not isinstance(entry, dict):
            continue
        resource = entry.get("resource") or {}
        if not isinstance(resource, dict) or resource.get("resourceType") != "Patient":
            continue
        candidates = [
            str(identifier["value"])
            for identifier in resource.get("identifier") or []
            if isinstance(identifier, dict) and identifier.get("value")
        ]
        if resource.get("id"):
            candidates.append(str(resource["id"]))
        for reference in (
            entry.get("fullUrl"),
            f"Patient/{resource['id']}" if resource.get("id") else None,
            str(resource["id"]) if resource.get("id") else None,
        ):
            if reference:
                patient_candidates[str(reference)] = candidates

    errors: list[dict[str, Any]] = []
    imported_count = 0
    for index, entry in enumerate(entries):
        if not isinstance(entry, dict):
            continue
        resource = entry.get("resource") or {}
        if not isinstance(resource, dict) or resource.get("resourceType") != "Immunization":
            continue
        patient = resource.get("patient") or resource.get("subject") or {}
        reference = patient.get("reference") if isinstance(patient, dict) else None
        candidates = list(patient_candidates.get(str(reference), []))
        identifier = patient.get("identifier") if isinstance(patient, dict) else None
        if isinstance(identifier, dict) and identifier.get("value"):
            candidates.append(str(identifier["value"]))
        if reference:
            candidates.append(str(reference).split("/")[-1])

        beneficiary = None
        for candidate in dict.fromkeys(candidates):
            beneficiary = (
                await db.execute(
                    text(
                        """
                        SELECT pseudonym_id, awc_id
                        FROM clinical_core.beneficiaries
                        WHERE source_child_ref = :candidate OR pseudonym_id = :candidate
                        LIMIT 1
                        """
                    ),
                    {"candidate": candidate},
                )
            ).mappings().first()
            if beneficiary is not None:
                break
        if beneficiary is None:
            errors.append({"row": index, "error": "IMMUNIZATION_PATIENT_NOT_MAPPED"})
            continue

        normalized_code, dose_number = _fhir_immunization_vaccine_code(resource)
        if normalized_code is None:
            errors.append({"row": index, "error": "UNSUPPORTED_IMMUNIZATION_VACCINE"})
            continue
        occurrence = resource.get("occurrenceDateTime")
        if not isinstance(occurrence, str) or len(occurrence) < 10:
            errors.append({"row": index, "error": "IMMUNIZATION_OCCURRENCE_DATE_REQUIRED"})
            continue
        try:
            occurrence_date = date.fromisoformat(occurrence[:10])
        except ValueError:
            errors.append({"row": index, "error": "INVALID_IMMUNIZATION_OCCURRENCE_DATE"})
            continue

        fhir_status = str(resource.get("status", "")).lower()
        if fhir_status == "completed":
            status = "ADMINISTERED"
            administered_date = occurrence_date
        elif fhir_status == "not-done":
            status = "MISSED"
            administered_date = None
        else:
            errors.append({"row": index, "error": "UNSUPPORTED_FHIR_IMMUNIZATION_STATUS"})
            continue

        location = resource.get("location") or {}
        location_ref = location.get("reference") if isinstance(location, dict) else None
        facility_id = str(location_ref).split("/")[-1] if location_ref else None
        await db.execute(
            text(
                """
                INSERT INTO clinical_core.immunization_records (
                    immunization_id, pseudonym_id, awc_id, vaccine_code, dose_number,
                    due_date, administered_date, status, facility_or_awc_id,
                    batch_number, source, recorded_by, recorded_role, created_at, updated_at
                ) VALUES (
                    :immunization_id, :pseudonym_id, :awc_id, :vaccine_code, :dose_number,
                    :due_date, :administered_date, :status, :facility_or_awc_id,
                    :batch_number, 'FHIR_RCH', :recorded_by, 'SYSTEM', now(), now()
                )
                ON CONFLICT (pseudonym_id, vaccine_code, dose_number) DO UPDATE SET
                    due_date = EXCLUDED.due_date,
                    administered_date = EXCLUDED.administered_date,
                    status = EXCLUDED.status,
                    facility_or_awc_id = EXCLUDED.facility_or_awc_id,
                    batch_number = EXCLUDED.batch_number,
                    source = 'FHIR_RCH',
                    recorded_by = EXCLUDED.recorded_by,
                    recorded_role = 'SYSTEM',
                    updated_at = now()
                """
            ),
            {
                "immunization_id": uuid4().hex,
                "pseudonym_id": beneficiary["pseudonym_id"],
                "awc_id": beneficiary["awc_id"],
                "vaccine_code": normalized_code,
                "dose_number": dose_number,
                "due_date": occurrence_date,
                "administered_date": administered_date,
                "status": status,
                "facility_or_awc_id": facility_id or beneficiary["awc_id"],
                "batch_number": resource.get("lotNumber"),
                "recorded_by": uploaded_by,
            },
        )
        imported_count += 1
    return errors, imported_count


async def ingest_rch_csv(
    *,
    raw_bytes: bytes,
    db: AsyncSession | None = None,
    uploaded_by: str = "rch-csv",
    minter: IdentityMintProtocol | None = None,
    case_intake: CaseIntakeProtocol | None = None,
    registry: InMemoryFingerprintRegistry | None = None,
    auto_commit: bool = True,
    caller_awc_id: str | None = None,
    caller_sector_id: str | None = None,
    caller_block_id: str | None = None,
) -> IngestionReceiptDTO:
    """Parse RCH/U-WIN CSV rows and persist maternal_profiles + birth_records."""
    records, row_errors = parse_rch_csv_bytes(raw_bytes)
    active_minter = minter or (IdentityService() if db is not None else StubIdentityMinter())
    active_intake = case_intake or (CaseIntakeService() if db is not None else StubCaseIntakeService())
    active_registry = registry if registry is not None else DEFAULT_FINGERPRINT_REGISTRY

    return await _process_rch_records(
        source_type="RCH_CSV",
        records=records,
        row_errors=row_errors,
        db=db,
        uploaded_by=uploaded_by,
        minter=active_minter,
        case_intake=active_intake,
        registry=active_registry,
        auto_commit=auto_commit,
        caller_awc_id=caller_awc_id,
        caller_sector_id=caller_sector_id,
        caller_block_id=caller_block_id,
    )
