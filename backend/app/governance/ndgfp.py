import csv
import io
from typing import Any, Literal

from fastapi import HTTPException
from fastapi.responses import Response
from sqlalchemy import bindparam, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.cases.fsm import TERMINAL_STATUSES
from app.governance.schemas import NdgfpExportResponse, NdgfpExportRow, NdgfpMetadata
from app.governance.suppression import suppress_table_rows
from app.shared import clock
from app.shared.audit_stub import log_audit_event
from app.shared.auth_stub import Principal, set_system_rls_context
from app.shared.enums import CaseStatus, Role

_NDGFP_COUNT_COLUMNS = [
    "total_beneficiaries",
    "active_cases",
    "express_lane_cases",
    "sam_cases",
    "mam_cases",
    "recovered_cases",
]


async def build_ndgfp_export(
    db: AsyncSession,
    principal: Principal,
    *,
    export_format: Literal["json", "csv"] = "json",
    block_id: str | None = None,
) -> NdgfpExportResponse | Response:
    if principal.role not in {Role.CDPO, Role.DPO}:
        raise HTTPException(
            status_code=403,
            detail="Only CDPO and DPO roles are permitted to export NDGFP datasets",
        )

    target_block = block_id
    target_district: str | None = None
    if principal.role == Role.CDPO:
        if block_id and principal.block_id and block_id != principal.block_id:
            raise HTTPException(
                status_code=403,
                detail="CDPO cannot export NDGFP data outside assigned block",
            )
        target_block = block_id or principal.block_id
    else:
        target_district = principal.district_id

    await set_system_rls_context(db)

    where_clauses = ["b.merged_into_pseudonym_id IS NULL"]
    params: dict[str, Any] = {
        "terminal_statuses": [s.value for s in TERMINAL_STATUSES],
        "recovered_status": CaseStatus.CLOSED_RECOVERED.value,
    }
    if target_block:
        where_clauses.append("b.block_id = :block_id")
        params["block_id"] = target_block
    if target_district:
        where_clauses.append("b.district_id = :district_id")
        params["district_id"] = target_district

    where_sql = " AND ".join(where_clauses)

    agg_sql = text(
        f"""
        WITH ben_counts AS (
            SELECT
                b.block_id,
                b.sector_id,
                b.village_lgd_code,
                COUNT(*)::int AS total_beneficiaries
            FROM clinical_core.beneficiaries b
            WHERE {where_sql}
            GROUP BY b.block_id, b.sector_id, b.village_lgd_code
        ),
        case_counts AS (
            SELECT
                c.block_id,
                c.sector_id,
                c.village_lgd_code,
                COUNT(*) FILTER (WHERE c.status NOT IN :terminal_statuses)::int AS active_cases,
                COUNT(*) FILTER (WHERE c.is_express_lane IS TRUE)::int AS express_lane_cases,
                COUNT(*) FILTER (WHERE c.tier1_primary_flag LIKE 'SAM%')::int AS sam_cases,
                COUNT(*) FILTER (WHERE c.tier1_primary_flag = 'MAM')::int AS mam_cases,
                COUNT(*) FILTER (
                    WHERE c.status = :recovered_status
                       OR c.closure_outcome IN ('RECOVERED_AT_AWC', 'NRC_DISCHARGED_RECOVERED')
                )::int AS recovered_cases
            FROM clinical_core.cases c
            JOIN clinical_core.beneficiaries b ON b.pseudonym_id = c.pseudonym_id
            WHERE {where_sql}
            GROUP BY c.block_id, c.sector_id, c.village_lgd_code
        ),
        sector_quality AS (
            SELECT
                sector_id,
                ROUND(AVG(quality_score)::numeric, 2)::float AS avg_score
            FROM clinical_core.awc_quality_scores
            GROUP BY sector_id
        )
        SELECT
            bc.block_id,
            bc.sector_id,
            bc.village_lgd_code,
            bc.total_beneficiaries,
            COALESCE(cc.active_cases, 0) AS active_cases,
            COALESCE(cc.express_lane_cases, 0) AS express_lane_cases,
            COALESCE(cc.sam_cases, 0) AS sam_cases,
            COALESCE(cc.mam_cases, 0) AS mam_cases,
            COALESCE(cc.recovered_cases, 0) AS recovered_cases,
            sq.avg_score AS avg_awc_quality_score
        FROM ben_counts bc
        LEFT JOIN case_counts cc
          ON cc.block_id = bc.block_id
         AND cc.sector_id = bc.sector_id
         AND cc.village_lgd_code = bc.village_lgd_code
        LEFT JOIN sector_quality sq
          ON sq.sector_id = bc.sector_id
        ORDER BY bc.block_id ASC, bc.sector_id ASC, bc.village_lgd_code ASC
        """
    ).bindparams(bindparam("terminal_statuses", expanding=True))

    raw_rows = (await db.execute(agg_sql, params)).mappings().all()
    dict_rows = [dict(r) for r in raw_rows]
    suppressed_rows = suppress_table_rows(
        dict_rows,
        _NDGFP_COUNT_COLUMNS,
        threshold=5,
        mask_label="<5",
    )

    scores = [
        float(r["avg_awc_quality_score"])
        for r in dict_rows
        if r.get("avg_awc_quality_score") is not None
    ]
    overall_avg_quality = round(sum(scores) / len(scores), 2) if scores else None

    if target_block:
        lgd_scope = f"BLOCK:{target_block}"
    elif target_district:
        lgd_scope = f"DISTRICT:{target_district}"
    else:
        lgd_scope = "ALL"

    now = clock.get_now()
    metadata = NdgfpMetadata(
        policy_framework="National Data Governance Framework Policy (NDGFP), MeitY 2022",
        dataset_version="1.0.0",
        lgd_scope=lgd_scope,
        suppression_rule="Primary suppression for counts 1..4 (<5) + complementary secondary suppression",
        avg_awc_quality_score=overall_avg_quality,
        generated_at_utc=now.isoformat(),
        pii_contained=False,
    )

    await log_audit_event(
        db,
        actor_id=principal.user_id,
        action="NDGFP_EXPORT_GENERATED",
        target_id=lgd_scope,
        payload={
            "format": export_format,
            "row_count": len(suppressed_rows),
            "pii_contained": False,
        },
    )
    await db.commit()

    export_rows = [NdgfpExportRow.model_validate(r) for r in suppressed_rows]

    if export_format == "csv":
        buf = io.StringIO()
        buf.write(f"# policy_framework: {metadata.policy_framework}\n")
        buf.write(f"# dataset_version: {metadata.dataset_version}\n")
        buf.write(f"# lgd_scope: {metadata.lgd_scope}\n")
        buf.write(f"# suppression_rule: {metadata.suppression_rule}\n")
        buf.write(f"# avg_awc_quality_score: {metadata.avg_awc_quality_score}\n")
        buf.write(f"# generated_at_utc: {metadata.generated_at_utc}\n")
        buf.write("# pii_contained: false\n")

        fieldnames = [
            "block_id",
            "sector_id",
            "village_lgd_code",
            *_NDGFP_COUNT_COLUMNS,
            "avg_awc_quality_score",
        ]
        writer = csv.DictWriter(buf, fieldnames=fieldnames)
        writer.writeheader()
        for item in export_rows:
            writer.writerow(item.model_dump())
        return Response(
            content=buf.getvalue(),
            media_type="text/csv; charset=utf-8",
            headers={
                "Content-Disposition": 'attachment; filename="poshansetu_ndgfp_export.csv"'
            },
        )

    return NdgfpExportResponse(metadata=metadata, rows=export_rows)
