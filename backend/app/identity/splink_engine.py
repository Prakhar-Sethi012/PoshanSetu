from difflib import SequenceMatcher
from typing import Any
from uuid import uuid4

from fastapi import HTTPException
import pandas as pd
from sqlalchemy import and_, select, text
from sqlalchemy.ext.asyncio import AsyncSession
from splink import DuckDBAPI, Linker, SettingsCreator, block_on
import splink.comparison_library as cl

from app.identity.crypto import decrypt_pii
from app.identity.models import (
    Beneficiary,
    BeneficiaryPii,
    BirthRecord,
    GuardianContact,
    MaternalProfile,
    MotherChildLink,
    SplinkReviewQueue,
)
from app.identity.schemas import (
    MotherChildLinkResultItem,
    SplinkAutoMergeItem,
    SplinkQueueCreatedItem,
    SplinkQueueItemProjection,
    SplinkQueuePseudonymisedItem,
    SplinkQueueResponse,
    SplinkQueueSupervisorItem,
    SplinkResolveRequest,
    SplinkResolveResponse,
    SplinkRunRequest,
    SplinkRunResponse,
)
from app.shared import clock
from app.shared.audit_stub import log_audit_event
from app.shared.auth_stub import Principal, set_system_rls_context
from app.shared.enums import Role

AUTO_MERGE_THRESHOLD = 0.95
REVIEW_QUEUE_MIN_THRESHOLD = 0.70


async def _cascade_beneficiary_references(
    db: AsyncSession,
    duplicate_pseudonym_id: str,
    canonical_pseudonym_id: str,
) -> None:
    await set_system_rls_context(db)
    collision_tables = {
        "awc_daily_tracks": "clinical_core",
        "household_members": "clinical_core",
        "immunization_records": "clinical_core",
    }
    for table_name, schema_name in collision_tables.items():
        unique_indexes = (
            await db.execute(
                text(
                    """
                    SELECT index_name, array_agg(column_name ORDER BY ordinal_position) AS columns
                    FROM (
                        SELECT index_class.relname AS index_name,
                               attribute.attname AS column_name,
                               key.ordinality AS ordinal_position,
                               index_info.indnkeyatts AS key_column_count
                        FROM pg_index index_info
                        JOIN pg_class table_class ON table_class.oid = index_info.indrelid
                        JOIN pg_namespace table_schema ON table_schema.oid = table_class.relnamespace
                        JOIN pg_class index_class ON index_class.oid = index_info.indexrelid
                        JOIN LATERAL unnest(index_info.indkey) WITH ORDINALITY
                            AS key(attnum, ordinality) ON key.ordinality <= index_info.indnkeyatts
                        JOIN pg_attribute attribute
                          ON attribute.attrelid = table_class.oid
                         AND attribute.attnum = key.attnum
                        WHERE table_schema.nspname = :schema_name
                          AND table_class.relname = :table_name
                          AND index_info.indisunique
                          AND NOT index_info.indisprimary
                    ) unique_columns
                    GROUP BY index_name
                    HAVING bool_or(column_name = 'pseudonym_id')
                    """
                ),
                {"schema_name": schema_name, "table_name": table_name},
            )
        ).mappings().all()
        for unique_index in unique_indexes:
            columns = list(unique_index["columns"])
            other_columns = [column for column in columns if column != "pseudonym_id"]
            collision_match = " AND ".join(
                f'duplicate_row."{column}" = canonical_row."{column}"'
                for column in other_columns
            ) or "TRUE"
            await db.execute(
                text(
                    f'DELETE FROM "{schema_name}"."{table_name}" AS duplicate_row '
                    f'USING "{schema_name}"."{table_name}" AS canonical_row '
                    "WHERE duplicate_row.pseudonym_id = :duplicate_id "
                    "AND canonical_row.pseudonym_id = :canonical_id "
                    f"AND {collision_match}"
                ),
                {
                    "duplicate_id": duplicate_pseudonym_id,
                    "canonical_id": canonical_pseudonym_id,
                },
            )

    cascade_tables = (
        ("clinical_core", "asha_visits"),
        ("clinical_core", "frontline_flags"),
        ("clinical_core", "awc_daily_tracks"),
        ("clinical_core", "home_visits"),
        ("clinical_core", "adolescent_assessments"),
        ("clinical_core", "household_members"),
        ("clinical_core", "immunization_records"),
        ("clinical_core", "grievance_tickets"),
        ("pii_vault", "beneficiary_kyc_frs"),
        ("pii_vault", "authorized_nominees"),
    )
    for schema_name, table_name in cascade_tables:
        await db.execute(
            text(
                f'UPDATE "{schema_name}"."{table_name}" '
                "SET pseudonym_id = :canonical_id "
                "WHERE pseudonym_id = :duplicate_id"
            ),
            {
                "duplicate_id": duplicate_pseudonym_id,
                "canonical_id": canonical_pseudonym_id,
            },
        )

_PII_FORBIDDEN_KEYS = frozenset(
    {
        "child_name",
        "mother_name",
        "father_name",
        "address",
        "phone",
        "guardian_phone",
        "left_child_name",
        "right_child_name",
        "left_mother_name",
        "right_mother_name",
    }
)


def derive_match_reasons(
    comparison_scores: dict[str, Any],
    *,
    match_probability: float | None = None,
    left_ben: Beneficiary | None = None,
    right_ben: Beneficiary | None = None,
) -> list[str]:
    """Derive human-readable, zero-PII match reasons from Splink comparison scores."""
    reasons: list[str] = []

    mother_sim = comparison_scores.get("mother_name_similarity")
    gamma_mother = int(comparison_scores.get("gamma_mother_name") or 0)
    if isinstance(mother_sim, (int, float)):
        pct = int(round(float(mother_sim) * 100))
        if float(mother_sim) >= 0.999:
            reasons.append("Exact mother name match")
        elif pct >= 70:
            reasons.append(f"Mother name {pct}% match")
        elif gamma_mother >= 1:
            reasons.append("Similar mother name")
    elif gamma_mother >= 1:
        reasons.append("Similar mother name")

    child_sim = comparison_scores.get("child_name_similarity")
    gamma_child = int(comparison_scores.get("gamma_child_name") or 0)
    if isinstance(child_sim, (int, float)):
        pct = int(round(float(child_sim) * 100))
        if float(child_sim) >= 0.999:
            reasons.append("Exact child name match")
        elif pct >= 70:
            reasons.append(f"Child name {pct}% match")
        elif gamma_child >= 1:
            reasons.append("Similar child name")
    elif gamma_child >= 1:
        reasons.append("Similar child name")

    if bool(comparison_scores.get("phone_last4_exact")) or int(
        comparison_scores.get("gamma_phone_last4") or 0
    ) >= 1:
        reasons.append("Same phone last 4 digits")

    dob_diff_days = comparison_scores.get("dob_diff_days")
    if dob_diff_days is None and left_ben is not None and right_ben is not None:
        dob_diff_days = abs((left_ben.dob - right_ben.dob).days)

    if bool(comparison_scores.get("dob_exact")) or int(
        comparison_scores.get("gamma_dob") or 0
    ) >= 1:
        reasons.append("Exact DOB match")
    elif dob_diff_days is not None and 0 < int(dob_diff_days) <= 7:
        days = int(dob_diff_days)
        reasons.append(f"DOB within {days} {'day' if days == 1 else 'days'}")
    elif bool(comparison_scores.get("dob_year_exact")):
        reasons.append("Same birth year")

    if bool(comparison_scores.get("sex_exact")):
        reasons.append("Same sex")

    left_awc = comparison_scores.get("left_awc_id")
    right_awc = comparison_scores.get("right_awc_id")
    same_sector = comparison_scores.get("same_sector")
    if same_sector is None and left_ben is not None and right_ben is not None:
        same_sector = left_ben.sector_id == right_ben.sector_id

    if left_awc and right_awc and left_awc == right_awc:
        reasons.append("Same AWC")
    elif bool(same_sector):
        reasons.append("Same sector")
    elif comparison_scores.get("block_id"):
        reasons.append("Same block")

    if not reasons:
        if match_probability is not None:
            reasons.append(
                f"Probabilistic linkage score {int(round(float(match_probability) * 100))}%"
            )
        else:
            reasons.append("Probabilistic identity match")

    return reasons


def project_splink_queue_item(
    principal: Principal,
    row: SplinkReviewQueue,
    *,
    left_ben: Beneficiary | None = None,
    right_ben: Beneficiary | None = None,
    left_pii: BeneficiaryPii | None = None,
    right_pii: BeneficiaryPii | None = None,
) -> SplinkQueueItemProjection:
    """Project a Splink review queue entry strictly according to caller RBAC role."""
    scores = _sanitise_comparison_payload(dict(row.comparison_payload_json or {}))
    match_reasons = derive_match_reasons(
        scores,
        match_probability=row.match_probability,
        left_ben=left_ben,
        right_ben=right_ben,
    )
    if principal.role == Role.CDPO:
        return SplinkQueuePseudonymisedItem(
            view="pseudonymised",
            review_id=row.review_id,
            left_pseudonym_id=row.left_pseudonym_id,
            right_pseudonym_id=row.right_pseudonym_id,
            match_probability=row.match_probability,
            comparison_scores=scores,
            match_reasons=match_reasons,
            status=row.status,
            resolved_by=row.resolved_by,
            resolved_at=row.resolved_at,
        )
    return SplinkQueueSupervisorItem(
        view="supervisor",
        review_id=row.review_id,
        left_pseudonym_id=row.left_pseudonym_id,
        right_pseudonym_id=row.right_pseudonym_id,
        match_probability=row.match_probability,
        comparison_scores=scores,
        match_reasons=match_reasons,
        status=row.status,
        resolved_by=row.resolved_by,
        resolved_at=row.resolved_at,
        left_child_name=decrypt_pii(left_pii.child_name_enc) if left_pii else None,
        left_mother_name=decrypt_pii(left_pii.mother_name_enc) if left_pii else None,
        left_dob=left_ben.dob if left_ben else None,
        right_child_name=decrypt_pii(right_pii.child_name_enc) if right_pii else None,
        right_mother_name=decrypt_pii(right_pii.mother_name_enc) if right_pii else None,
        right_dob=right_ben.dob if right_ben else None,
    )


def _normalize_text(val: str | None) -> str:
    if not val:
        return ""
    return " ".join(val.strip().lower().split())


def _first_token(full_name: str) -> str:
    parts = _normalize_text(full_name).split()
    return parts[0] if parts else ""


def _string_similarity(a: str, b: str) -> float:
    if not a or not b:
        return 0.0
    return round(SequenceMatcher(None, a, b).ratio(), 4)


def _build_splink_settings() -> SettingsCreator:
    jw_first = cl.JaroWinklerAtThresholds("first_name", [0.9, 0.75]).configure(
        m_probabilities=[0.70, 0.22, 0.06, 0.02],
        u_probabilities=[0.01, 0.03, 0.08, 0.88],
    )
    jw_child = cl.JaroWinklerAtThresholds("child_name", [0.9, 0.78]).configure(
        m_probabilities=[0.60, 0.28, 0.09, 0.03],
        u_probabilities=[0.008, 0.02, 0.06, 0.912],
    )
    jw_mother = cl.JaroWinklerAtThresholds("mother_name", [0.88]).configure(
        m_probabilities=[0.65, 0.25, 0.10],
        u_probabilities=[0.015, 0.04, 0.945],
    )
    em_dob = cl.ExactMatch("dob").configure(
        m_probabilities=[0.88, 0.12],
        u_probabilities=[0.015, 0.985],
    )
    em_phone = cl.ExactMatch("phone_last4").configure(
        m_probabilities=[0.82, 0.18],
        u_probabilities=[0.03, 0.97],
    )
    em_sex = cl.ExactMatch("sex").configure(
        m_probabilities=[0.98, 0.02],
        u_probabilities=[0.50, 0.50],
    )
    return SettingsCreator(
        link_type="dedupe_only",
        unique_id_column_name="unique_id",
        blocking_rules_to_generate_predictions=[
            block_on("block_id", "phonetic_surname"),
            block_on("block_id", "dob_year"),
            block_on("block_id", "phone_last4"),
        ],
        comparisons=[jw_first, jw_child, jw_mother, em_dob, em_phone, em_sex],
        probability_two_random_records_match=0.002,
        retain_intermediate_calculation_columns=True,
    )


def _sanitise_comparison_payload(raw_payload: dict[str, Any]) -> dict[str, Any]:
    return {
        k: v for k, v in raw_payload.items() if k not in _PII_FORBIDDEN_KEYS
    }


def _scope_filter_beneficiaries(
    stmt,
    *,
    block_id: str | None = None,
    sector_id: str | None = None,
):
    if block_id:
        stmt = stmt.where(Beneficiary.block_id == block_id)
    if sector_id:
        stmt = stmt.where(Beneficiary.sector_id == sector_id)
    return stmt


async def link_mother_child_records(
    db: AsyncSession,
    *,
    block_id: str | None = None,
    sector_id: str | None = None,
    actor_id: str = "system-splink",
) -> list[MotherChildLinkResultItem]:
    """Link maternal profiles / birth records to child beneficiaries in clinical_core.mother_child_links."""
    await set_system_rls_context(db)

    ben_stmt = _scope_filter_beneficiaries(
        select(Beneficiary).where(Beneficiary.merged_into_pseudonym_id.is_(None)),
        block_id=block_id,
        sector_id=sector_id,
    )
    beneficiaries = {b.pseudonym_id: b for b in (await db.scalars(ben_stmt)).all()}
    if not beneficiaries:
        return []

    existing_pairs = set(
        (
            row.mother_pseudonym_id,
            row.child_pseudonym_id,
        )
        for row in (await db.scalars(select(MotherChildLink))).all()
    )
    created: list[MotherChildLinkResultItem] = []

    async def _create_link(
        mother_pid: str,
        child_pid: str,
        method: str,
        prob: float,
    ) -> None:
        if (mother_pid, child_pid) in existing_pairs:
            return
        existing_pairs.add((mother_pid, child_pid))
        link = MotherChildLink(
            link_id=f"MCL-{uuid4().hex[:10].upper()}",
            mother_pseudonym_id=mother_pid,
            child_pseudonym_id=child_pid,
            link_method=method,
            match_probability=prob,
        )
        db.add(link)
        await db.flush()
        await log_audit_event(
            db,
            actor_id=actor_id,
            action="MOTHER_CHILD_LINKED",
            target_id=link.link_id,
            payload={
                "mother_pseudonym_id": mother_pid,
                "child_pseudonym_id": child_pid,
                "link_method": method,
                "match_probability": prob,
            },
        )
        created.append(
            MotherChildLinkResultItem(
                link_id=link.link_id,
                mother_pseudonym_id=mother_pid,
                child_pseudonym_id=child_pid,
                link_method=method,
                match_probability=prob,
            )
        )

    births = (await db.scalars(select(BirthRecord))).all()
    for br in births:
        if not br.mother_pseudonym_id:
            continue
        if br.child_pseudonym_id and br.child_pseudonym_id in beneficiaries:
            await _create_link(
                br.mother_pseudonym_id,
                br.child_pseudonym_id,
                "BIRTH_RECORD_RCH",
                1.0,
            )
            continue
        if not br.child_pseudonym_id:
            candidates = [
                b
                for b in beneficiaries.values()
                if b.awc_id == br.awc_id and b.dob == br.delivery_date
            ]
            if len(candidates) == 1:
                await _create_link(
                    br.mother_pseudonym_id,
                    candidates[0].pseudonym_id,
                    "BIRTH_DOB_AWC_MATCH",
                    0.96,
                )

    # MaternalProfile -> child linkage using shared AWC/village + in-memory decrypted mother name or phone_last4
    maternal_rows = (await db.scalars(select(MaternalProfile))).all()
    if maternal_rows:
        pii_rows = {
            p.pseudonym_id: p
            for p in (await db.scalars(select(BeneficiaryPii))).all()
        }
        contact_rows = {
            c.pseudonym_id: c
            for c in (await db.scalars(select(GuardianContact))).all()
        }
        for mp in maternal_rows:
            mother_pii = pii_rows.get(mp.mother_pseudonym_id)
            mother_contact = contact_rows.get(mp.mother_pseudonym_id)
            mother_own_name = (
                _normalize_text(decrypt_pii(mother_pii.child_name_enc))
                if mother_pii is not None
                else None
            )
            mother_phone4 = mother_contact.phone_last4 if mother_contact else None
            if not mother_own_name and not mother_phone4:
                continue

            for child in beneficiaries.values():
                if child.pseudonym_id == mp.mother_pseudonym_id:
                    continue
                if child.awc_id != mp.awc_id or child.village_lgd_code != mp.village_lgd_code:
                    continue
                child_pii = pii_rows.get(child.pseudonym_id)
                if child_pii is None:
                    continue
                child_mother_name = _normalize_text(decrypt_pii(child_pii.mother_name_enc))
                child_contact = contact_rows.get(child.pseudonym_id)
                child_phone4 = child_contact.phone_last4 if child_contact else None

                name_sim = _string_similarity(mother_own_name or "", child_mother_name)
                phone_match = bool(mother_phone4 and child_phone4 and mother_phone4 == child_phone4)
                if name_sim >= 0.85 and (phone_match or not mother_phone4 or not child_phone4):
                    score = round(min(0.99, 0.75 * name_sim + (0.24 if phone_match else 0.15)), 4)
                    await _create_link(
                        mp.mother_pseudonym_id,
                        child.pseudonym_id,
                        "SPLINK_MOTHER_PII",
                        score,
                    )

    return created


async def run_splink_linkage(
    db: AsyncSession,
    *,
    block_id: str | None = None,
    sector_id: str | None = None,
    actor_id: str = "system-splink",
    include_mother_child: bool = True,
    auto_commit: bool = True,
) -> SplinkRunResponse:
    """Run embedded DuckDB Splink v4/v5 deduplication over in-memory decrypted PII."""
    await set_system_rls_context(db)

    stmt = (
        select(Beneficiary, BeneficiaryPii, GuardianContact)
        .join(BeneficiaryPii, BeneficiaryPii.pseudonym_id == Beneficiary.pseudonym_id)
        .outerjoin(GuardianContact, GuardianContact.pseudonym_id == Beneficiary.pseudonym_id)
        .where(Beneficiary.merged_into_pseudonym_id.is_(None))
    )
    stmt = _scope_filter_beneficiaries(stmt, block_id=block_id, sector_id=sector_id)
    rows = (await db.execute(stmt)).all()

    ben_by_pid: dict[str, Beneficiary] = {}
    records: list[dict[str, Any]] = []
    in_memory_meta: dict[str, dict[str, Any]] = {}

    for ben, pii, contact in rows:
        if ben.pseudonym_id in ben_by_pid:
            continue
        ben_by_pid[ben.pseudonym_id] = ben
        child_name = _normalize_text(decrypt_pii(pii.child_name_enc))
        mother_name = _normalize_text(decrypt_pii(pii.mother_name_enc))
        dob_str = ben.dob.isoformat()
        dob_year = str(pii.dob_year or ben.dob.year)
        phone_last4 = contact.phone_last4 if (contact and contact.phone_last4) else None
        phonetic = (pii.phonetic_surname or "").strip().upper() or "0000"

        records.append(
            {
                "unique_id": ben.pseudonym_id,
                "first_name": _first_token(child_name),
                "child_name": child_name,
                "mother_name": mother_name,
                "dob": dob_str,
                "dob_year": dob_year,
                "block_id": ben.block_id,
                "phonetic_surname": phonetic,
                "phone_last4": phone_last4,
                "sex": ben.sex,
            }
        )
        in_memory_meta[ben.pseudonym_id] = {
            "child_name": child_name,
            "mother_name": mother_name,
            "dob": dob_str,
            "dob_date": ben.dob,
            "dob_year": dob_year,
            "phone_last4": phone_last4,
            "sex": ben.sex,
            "awc_id": ben.awc_id,
            "sector_id": ben.sector_id,
            "block_id": ben.block_id,
        }

    auto_merged: list[SplinkAutoMergeItem] = []
    queued_reviews: list[SplinkQueueCreatedItem] = []

    if len(records) >= 2:
        df = pd.DataFrame(records)
        settings = _build_splink_settings()
        db_api = DuckDBAPI()
        sdf = db_api.register(df)
        linker = Linker(sdf, settings, log_level="ERROR")

        if len(records) >= 50:
            try:
                linker.training.estimate_parameters_using_expectation_maximisation(
                    block_on("block_id", "phonetic_surname")
                )
            except Exception:
                pass

        preds_df = linker.inference.predict(
            threshold_match_probability=REVIEW_QUEUE_MIN_THRESHOLD
        ).as_pandas_dataframe()

        # Deduplicate unordered pairs and keep highest match_probability
        best_pairs: dict[tuple[str, str], dict[str, Any]] = {}
        for rec in preds_df.to_dict(orient="records"):
            pid_l = str(rec["unique_id_l"])
            pid_r = str(rec["unique_id_r"])
            if pid_l == pid_r:
                continue
            pair_key = (pid_l, pid_r) if pid_l < pid_r else (pid_r, pid_l)
            prob = float(rec["match_probability"])
            prev = best_pairs.get(pair_key)
            if prev is None or prob > float(prev["match_probability"]):
                best_pairs[pair_key] = rec

        ordered_candidates = sorted(
            best_pairs.items(),
            key=lambda kv: float(kv[1]["match_probability"]),
            reverse=True,
        )

        merged_map: dict[str, str] = {}

        def _resolve_root(pid: str) -> str:
            cur = pid
            while cur in merged_map:
                cur = merged_map[cur]
            return cur

        existing_queue_rows = (await db.scalars(select(SplinkReviewQueue))).all()
        existing_queue_pairs = {
            (
                min(q.left_pseudonym_id, q.right_pseudonym_id),
                max(q.left_pseudonym_id, q.right_pseudonym_id),
            )
            for q in existing_queue_rows
        }

        for (raw_l, raw_r), pred in ordered_candidates:
            root_l = _resolve_root(raw_l)
            root_r = _resolve_root(raw_r)
            if root_l == root_r:
                continue

            ben_l = ben_by_pid[root_l]
            ben_r = ben_by_pid[root_r]
            if ben_l.merged_into_pseudonym_id or ben_r.merged_into_pseudonym_id:
                continue

            prob = round(float(pred["match_probability"]), 6)

            if prob >= AUTO_MERGE_THRESHOLD:
                if (ben_l.created_at, ben_l.pseudonym_id) <= (
                    ben_r.created_at,
                    ben_r.pseudonym_id,
                ):
                    canonical, duplicate = ben_l, ben_r
                else:
                    canonical, duplicate = ben_r, ben_l

                    await _cascade_beneficiary_references(
                        db, duplicate.pseudonym_id, canonical.pseudonym_id
                    )
                duplicate.merged_into_pseudonym_id = canonical.pseudonym_id
                merged_map[duplicate.pseudonym_id] = canonical.pseudonym_id

                await log_audit_event(
                    db,
                    actor_id=actor_id,
                    action="SPLINK_AUTO_MERGE",
                    target_id=duplicate.pseudonym_id,
                    payload={
                        "canonical_pseudonym_id": canonical.pseudonym_id,
                        "merged_pseudonym_id": duplicate.pseudonym_id,
                        "match_probability": prob,
                    },
                )
                auto_merged.append(
                    SplinkAutoMergeItem(
                        canonical_pseudonym_id=canonical.pseudonym_id,
                        merged_pseudonym_id=duplicate.pseudonym_id,
                        match_probability=prob,
                    )
                )
            elif REVIEW_QUEUE_MIN_THRESHOLD <= prob < AUTO_MERGE_THRESHOLD:
                canonical_pair = (
                    (root_l, root_r) if root_l < root_r else (root_r, root_l)
                )
                if canonical_pair in existing_queue_pairs:
                    continue
                existing_queue_pairs.add(canonical_pair)

                meta_l = in_memory_meta[canonical_pair[0]]
                meta_r = in_memory_meta[canonical_pair[1]]
                safe_payload = _sanitise_comparison_payload(
                    {
                        "block_id": meta_l["block_id"],
                        "same_sector": meta_l["sector_id"] == meta_r["sector_id"],
                        "left_awc_id": meta_l["awc_id"],
                        "right_awc_id": meta_r["awc_id"],
                        "child_name_similarity": _string_similarity(
                            meta_l["child_name"], meta_r["child_name"]
                        ),
                        "mother_name_similarity": _string_similarity(
                            meta_l["mother_name"], meta_r["mother_name"]
                        ),
                        "dob_exact": meta_l["dob"] == meta_r["dob"],
                        "dob_diff_days": abs(
                            (meta_l["dob_date"] - meta_r["dob_date"]).days
                        ),
                        "dob_year_exact": meta_l["dob_year"] == meta_r["dob_year"],
                        "phone_last4_exact": bool(
                            meta_l["phone_last4"]
                            and meta_r["phone_last4"]
                            and meta_l["phone_last4"] == meta_r["phone_last4"]
                        ),
                        "sex_exact": meta_l["sex"] == meta_r["sex"],
                        "gamma_child_name": int(pred.get("gamma_child_name") or 0),
                        "gamma_mother_name": int(pred.get("gamma_mother_name") or 0),
                        "gamma_dob": int(pred.get("gamma_dob") or 0),
                        "gamma_phone_last4": int(pred.get("gamma_phone_last4") or 0),
                        "match_weight": round(float(pred.get("match_weight") or 0.0), 4),
                    }
                )
                review_id = f"SPLK-{uuid4().hex[:10].upper()}"
                db.add(
                    SplinkReviewQueue(
                        review_id=review_id,
                        left_pseudonym_id=canonical_pair[0],
                        right_pseudonym_id=canonical_pair[1],
                        match_probability=prob,
                        comparison_payload_json=safe_payload,
                        status="PENDING",
                    )
                )
                await log_audit_event(
                    db,
                    actor_id=actor_id,
                    action="SPLINK_REVIEW_QUEUED",
                    target_id=review_id,
                    payload={
                        "left_pseudonym_id": canonical_pair[0],
                        "right_pseudonym_id": canonical_pair[1],
                        "match_probability": prob,
                    },
                )
                queued_reviews.append(
                    SplinkQueueCreatedItem(
                        review_id=review_id,
                        left_pseudonym_id=canonical_pair[0],
                        right_pseudonym_id=canonical_pair[1],
                        match_probability=prob,
                        status="PENDING",
                    )
                )

    mc_links: list[MotherChildLinkResultItem] = []
    if include_mother_child:
        mc_links = await link_mother_child_records(
            db,
            block_id=block_id,
            sector_id=sector_id,
            actor_id=actor_id,
        )

    if auto_commit:
        await db.commit()
    else:
        await db.flush()

    return SplinkRunResponse(
        records_evaluated=len(records),
        auto_merged_count=len(auto_merged),
        queued_for_review_count=len(queued_reviews),
        mother_child_links_created=len(mc_links),
        auto_merged=auto_merged,
        queued_reviews=queued_reviews,
        mother_child_links=mc_links,
    )


class SplinkService:
    def _resolve_scope(
        self,
        principal: Principal,
        requested_block_id: str | None = None,
    ) -> tuple[str | None, str | None]:
        if principal.role == Role.CDPO:
            if not principal.block_id:
                raise HTTPException(status_code=403, detail="CDPO block scope is required")
            target_block = requested_block_id or principal.block_id
            if requested_block_id and requested_block_id != principal.block_id:
                raise HTTPException(
                    status_code=403,
                    detail="CDPO cannot run or inspect Splink outside assigned block",
                )
            return target_block, None
        if principal.role == Role.SUPERVISOR:
            if not principal.sector_id:
                raise HTTPException(status_code=403, detail="Supervisor sector scope is required")
            if requested_block_id and principal.block_id and requested_block_id != principal.block_id:
                raise HTTPException(
                    status_code=403,
                    detail="Supervisor cannot run Splink outside assigned block",
                )
            return requested_block_id or principal.block_id, principal.sector_id
        raise HTTPException(status_code=403, detail="Role not permitted for Splink operations")

    async def run_linkage(
        self,
        db: AsyncSession,
        principal: Principal,
        req: SplinkRunRequest,
    ) -> SplinkRunResponse:
        target_block, target_sector = self._resolve_scope(principal, req.block_id)
        return await run_splink_linkage(
            db,
            block_id=target_block,
            sector_id=target_sector,
            actor_id=principal.user_id,
            include_mother_child=req.include_mother_child,
            auto_commit=True,
        )

    async def get_queue(
        self,
        db: AsyncSession,
        principal: Principal,
        status_filter: str | None = None,
    ) -> SplinkQueueResponse:
        target_block, target_sector = self._resolve_scope(principal, None)
        await set_system_rls_context(db)

        ben_stmt = _scope_filter_beneficiaries(
            select(Beneficiary),
            block_id=target_block,
            sector_id=target_sector,
        )
        scoped_bens = {b.pseudonym_id: b for b in (await db.scalars(ben_stmt)).all()}
        if not scoped_bens:
            return SplinkQueueResponse(items=[], total=0)

        scoped_pids = list(scoped_bens.keys())
        q_stmt = select(SplinkReviewQueue).where(
            and_(
                SplinkReviewQueue.left_pseudonym_id.in_(scoped_pids),
                SplinkReviewQueue.right_pseudonym_id.in_(scoped_pids),
            )
        )
        if status_filter:
            q_stmt = q_stmt.where(SplinkReviewQueue.status == status_filter.strip().upper())
        q_stmt = q_stmt.order_by(SplinkReviewQueue.match_probability.desc())
        queue_rows = (await db.scalars(q_stmt)).all()

        if principal.role == Role.CDPO:
            cdpo_items: list[SplinkQueueItemProjection] = [
                project_splink_queue_item(principal, row) for row in queue_rows
            ]
            return SplinkQueueResponse(items=cdpo_items, total=len(cdpo_items))

        # SUPERVISOR -> RLS-scoped (left/right both in supervisor scope) decrypted view
        pair_pids = list(
            {p for row in queue_rows for p in (row.left_pseudonym_id, row.right_pseudonym_id)}
        )
        pii_map = {
            p.pseudonym_id: p
            for p in (
                await db.scalars(
                    select(BeneficiaryPii).where(
                        BeneficiaryPii.pseudonym_id.in_(pair_pids)
                    )
                )
            ).all()
        }
        ben_map = {
            b.pseudonym_id: b
            for b in (
                await db.scalars(
                    select(Beneficiary).where(
                        Beneficiary.pseudonym_id.in_(pair_pids)
                    )
                )
            ).all()
        }

        sup_items: list[SplinkQueueItemProjection] = []
        for row in queue_rows:
            left_ben = ben_map.get(row.left_pseudonym_id)
            right_ben = ben_map.get(row.right_pseudonym_id)
            if left_ben is None or right_ben is None:
                continue
            if target_sector and (
                left_ben.sector_id != target_sector or right_ben.sector_id != target_sector
            ):
                continue

            left_pii = pii_map.get(row.left_pseudonym_id)
            right_pii = pii_map.get(row.right_pseudonym_id)
            sup_items.append(
                project_splink_queue_item(
                    principal,
                    row,
                    left_ben=left_ben,
                    right_ben=right_ben,
                    left_pii=left_pii,
                    right_pii=right_pii,
                )
            )
        return SplinkQueueResponse(items=sup_items, total=len(sup_items))

    async def resolve_review(
        self,
        db: AsyncSession,
        principal: Principal,
        review_id: str,
        req: SplinkResolveRequest,
    ) -> SplinkResolveResponse:
        target_block, target_sector = self._resolve_scope(principal, None)
        await set_system_rls_context(db)

        item = await db.scalar(
            select(SplinkReviewQueue).where(SplinkReviewQueue.review_id == review_id)
        )
        if item is None:
            raise HTTPException(status_code=404, detail="Splink review item not found")

        left_ben = await db.scalar(
            select(Beneficiary).where(Beneficiary.pseudonym_id == item.left_pseudonym_id)
        )
        right_ben = await db.scalar(
            select(Beneficiary).where(Beneficiary.pseudonym_id == item.right_pseudonym_id)
        )
        if left_ben is None or right_ben is None:
            raise HTTPException(status_code=404, detail="Linked beneficiary records not found")

        if target_block and (left_ben.block_id != target_block or right_ben.block_id != target_block):
            raise HTTPException(status_code=404, detail="Splink review item outside block scope")
        if target_sector and (left_ben.sector_id != target_sector or right_ben.sector_id != target_sector):
            raise HTTPException(status_code=404, detail="Splink review item outside sector scope")

        if item.status != "PENDING":
            raise HTTPException(
                status_code=409,
                detail=f"Splink review {review_id} already resolved with status {item.status}",
            )

        now = clock.get_now()
        normalized_decision = (
            "CONFIRMED_MERGE"
            if req.decision in {"CONFIRMED_MERGE", "CONFIRM_MERGE"}
            else "KEPT_SEPARATE"
        )
        merged_id: str | None = None
        canonical_id: str | None = None

        if normalized_decision == "CONFIRMED_MERGE":
            canonical_id = req.canonical_pseudonym_id or left_ben.pseudonym_id
            if canonical_id not in {left_ben.pseudonym_id, right_ben.pseudonym_id}:
                raise HTTPException(
                    status_code=422,
                    detail="canonical_pseudonym_id must be one of the queued pair IDs",
                )
            duplicate_ben = (
                right_ben if canonical_id == left_ben.pseudonym_id else left_ben
            )
            await _cascade_beneficiary_references(
                db, duplicate_ben.pseudonym_id, canonical_id
            )
            duplicate_ben.merged_into_pseudonym_id = canonical_id
            merged_id = duplicate_ben.pseudonym_id

        item.status = normalized_decision
        item.resolved_by = principal.user_id
        item.resolved_at = now

        await log_audit_event(
            db,
            actor_id=principal.user_id,
            action=f"SPLINK_REVIEW_{normalized_decision}",
            target_id=item.review_id,
            payload={
                "left_pseudonym_id": item.left_pseudonym_id,
                "right_pseudonym_id": item.right_pseudonym_id,
                "canonical_pseudonym_id": canonical_id,
                "merged_duplicate_pseudonym_id": merged_id,
                "notes": req.notes,
            },
        )
        await db.commit()
        return SplinkResolveResponse(
            review_id=item.review_id,
            left_pseudonym_id=item.left_pseudonym_id,
            right_pseudonym_id=item.right_pseudonym_id,
            status=item.status,
            canonical_pseudonym_id=canonical_id,
            merged_duplicate_pseudonym_id=merged_id,
            resolved_by=principal.user_id,
            resolved_at=now,
        )
