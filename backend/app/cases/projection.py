from __future__ import annotations

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.cases.models import CaseRecord
from app.cases.schemas import (
    CaseDetailProjection,
    CaseListItemProjection,
    CaseNamedListItem,
    CaseNamedResponse,
    CasePhcConsentedListItem,
    CasePhcConsentedResponse,
    CasePseudonymisedListItem,
    CasePseudonymisedResponse,
)
from app.consent.service import active_consent_filters
from app.identity.crypto import decrypt_pii
from app.identity.models import BeneficiaryPii, ConsentGrant
from app.shared.auth_stub import Principal, apply_rls_context
from app.shared.enums import CaseStatus, Role

OEDEMA_POSITIVE = {"+", "++", "+++"}
DEFAULT_SLA_HOURS: dict[CaseStatus, int] = {
    CaseStatus.PENDING_REMEASURE: 7 * 24,
    CaseStatus.FLAGGED: 48,
    CaseStatus.CONFIRMED_CASE: 24,
    CaseStatus.REFERRED: 24,
    CaseStatus.ARRIVED_VERIFIED: 24,
    CaseStatus.IN_NRC_CARE: 14 * 24,
    CaseStatus.IN_FOLLOWUP: 7 * 24,
    CaseStatus.POST_DISCHARGE_FOLLOWUP: 15 * 24,
}


def has_text(val: str | None) -> bool:
    return bool(val and val.strip())


async def get_active_phc_consent(
    db: AsyncSession, pseudonym_id: str
) -> tuple[BeneficiaryPii, ConsentGrant] | None:
    return (
        await db.execute(
            select(BeneficiaryPii, ConsentGrant)
            .join(
                ConsentGrant,
                ConsentGrant.pseudonym_id == BeneficiaryPii.pseudonym_id,
            )
            .where(
                BeneficiaryPii.pseudonym_id == pseudonym_id,
                ConsentGrant.phc_referral_sharing.is_(True),
                *active_consent_filters(),
            )
            .order_by(ConsentGrant.granted_at.desc())
            .limit(1)
        )
    ).first()


async def fetch_scoped_case(
    db: AsyncSession, principal: Principal, case_id: str
) -> CaseRecord:
    await apply_rls_context(db, principal)
    case = await db.scalar(select(CaseRecord).where(CaseRecord.case_id == case_id))
    if case is None:
        raise HTTPException(status_code=404, detail="Case not found")
    return case


async def project_case_detail(
    db: AsyncSession,
    principal: Principal,
    case: CaseRecord,
    *,
    idempotent_replay: bool = False,
    clinical_warnings: list[str] | None = None,
) -> CaseDetailProjection:
    """Project a CaseRecord detail response by RBAC role and PHC referral consent."""
    warnings_list = list(clinical_warnings or [])
    primary_warning = warnings_list[0] if warnings_list else None
    if principal.role == Role.CDPO:
        return CasePseudonymisedResponse(
            view="pseudonymised",
            case_id=case.case_id,
            pseudonym_id=case.pseudonym_id,
            awc_id=case.awc_id,
            village_lgd_code=case.village_lgd_code,
            sector_id=case.sector_id,
            block_id=case.block_id,
            phc_id=case.phc_id,
            status=case.status,
            tier1_primary_flag=case.tier1_primary_flag,
            care_level=case.care_level,
            is_express_lane=case.is_express_lane,
            is_overflow_queue=case.is_overflow_queue,
            owner_user_id=case.owner_user_id,
            owner_role=case.owner_role,
            sla_due_at=case.sla_due_at,
            escalation_level=case.escalation_level,
            acknowledged_at=case.acknowledged_at,
            closure_outcome=case.closure_outcome,
            closed_at=case.closed_at,
            idempotent_replay=idempotent_replay,
            clinical_warning_flag=primary_warning,
            clinical_warnings=warnings_list,
        )

    if principal.role == Role.PHC_MO:
        consented_row = await get_active_phc_consent(db, case.pseudonym_id)
        if consented_row is None:
            return CasePhcConsentedResponse(
                view="phc_consented",
                case_id=case.case_id,
                pseudonym_id=case.pseudonym_id,
                awc_id=case.awc_id,
                phc_id=case.phc_id,
                consent_active=False,
                status="REDACTED",
                tier1_primary_flag="REDACTED",
                care_level="REDACTED",
                is_express_lane=case.is_express_lane,
                is_overflow_queue=case.is_overflow_queue,
                sla_due_at=case.sla_due_at,
                escalation_level=case.escalation_level,
                acknowledged_at=case.acknowledged_at,
                child_name=None,
                mother_name=None,
                admission_weight_kg=None,
                discharge_weight_kg=None,
                target_weight_kg=None,
                closure_outcome=None,
                closed_at=None,
                idempotent_replay=idempotent_replay,
                clinical_warning_flag=primary_warning,
                clinical_warnings=warnings_list,
            )
        pii_row, _grant = consented_row
        return CasePhcConsentedResponse(
            view="phc_consented",
            case_id=case.case_id,
            pseudonym_id=case.pseudonym_id,
            awc_id=case.awc_id,
            phc_id=case.phc_id,
            consent_active=True,
            status=case.status,
            tier1_primary_flag=case.tier1_primary_flag,
            care_level=case.care_level,
            is_express_lane=case.is_express_lane,
            is_overflow_queue=case.is_overflow_queue,
            sla_due_at=case.sla_due_at,
            escalation_level=case.escalation_level,
            acknowledged_at=case.acknowledged_at,
            child_name=decrypt_pii(pii_row.child_name_enc),
            mother_name=decrypt_pii(pii_row.mother_name_enc),
            admission_weight_kg=case.admission_weight_kg,
            discharge_weight_kg=case.discharge_weight_kg,
            target_weight_kg=case.target_weight_kg,
            nrc_facility_id=case.nrc_facility_id,
            nrc_admission_date=case.nrc_admission_date,
            cmam_regimen_json=case.cmam_regimen_json,
            cmam_next_followup_at=case.cmam_next_followup_at,
            triage_appetite_passed=case.triage_appetite_passed,
            escort_status=case.escort_status,
            escort_barrier_reason=case.escort_barrier_reason,
            escort_notes=case.escort_notes,
            counter_referral_note=case.counter_referral_note,
            counter_referral_feeding_plan=case.counter_referral_feeding_plan,
            counter_referral_signed_by=case.counter_referral_signed_by,
            counter_referral_signed_at=case.counter_referral_signed_at,
            closure_outcome=case.closure_outcome,
            closed_at=case.closed_at,
            idempotent_replay=idempotent_replay,
            clinical_warning_flag=primary_warning,
            clinical_warnings=warnings_list,
        )

    pii_row = await db.scalar(
        select(BeneficiaryPii).where(BeneficiaryPii.pseudonym_id == case.pseudonym_id)
    )
    phc_consented = (await get_active_phc_consent(db, case.pseudonym_id)) is not None
    from app.clinical.maternal_continuity import get_maternal_risk_carry_forward

    try:
        maternal_watch = await get_maternal_risk_carry_forward(db, case.pseudonym_id)
    except AttributeError:
        maternal_watch = {"has_maternal_risk": False}
    return CaseNamedResponse(
        view="named",
        case_id=case.case_id,
        pseudonym_id=case.pseudonym_id,
        awc_id=case.awc_id,
        village_lgd_code=case.village_lgd_code,
        sector_id=case.sector_id,
        block_id=case.block_id,
        phc_id=case.phc_id,
        status=case.status,
        tier1_primary_flag=case.tier1_primary_flag,
        care_level=case.care_level,
        is_express_lane=case.is_express_lane,
        is_overflow_queue=case.is_overflow_queue,
        owner_user_id=case.owner_user_id,
        owner_role=case.owner_role,
        sla_due_at=case.sla_due_at,
        escalation_level=case.escalation_level,
        acknowledged_at=case.acknowledged_at,
        child_name=decrypt_pii(pii_row.child_name_enc) if pii_row else None,
        mother_name=decrypt_pii(pii_row.mother_name_enc) if pii_row else None,
        admission_weight_kg=case.admission_weight_kg,
        discharge_weight_kg=case.discharge_weight_kg,
        target_weight_kg=case.target_weight_kg,
        nrc_facility_id=case.nrc_facility_id,
        nrc_admission_date=case.nrc_admission_date,
        cmam_regimen_json=case.cmam_regimen_json,
        cmam_next_followup_at=case.cmam_next_followup_at,
        triage_appetite_passed=case.triage_appetite_passed,
        escort_status=case.escort_status,
        escort_barrier_reason=case.escort_barrier_reason,
        escort_notes=case.escort_notes,
        counter_referral_note=case.counter_referral_note if phc_consented else None,
        counter_referral_feeding_plan=case.counter_referral_feeding_plan if phc_consented else None,
        counter_referral_signed_by=case.counter_referral_signed_by,
        counter_referral_signed_at=case.counter_referral_signed_at,
        closure_outcome=case.closure_outcome,
        closed_at=case.closed_at,
        idempotent_replay=idempotent_replay,
        maternal_risk_watch=maternal_watch if maternal_watch.get("has_maternal_risk") else None,
        clinical_warning_flag=primary_warning,
        clinical_warnings=warnings_list,
    )


def project_case_list_item(
    principal: Principal,
    case: CaseRecord,
    *,
    pii_map: dict[str, BeneficiaryPii],
    active_consent_pids: set[str],
) -> CaseListItemProjection:
    """Project a CaseRecord list item by RBAC role and PHC referral consent."""
    if principal.role == Role.CDPO:
        return CasePseudonymisedListItem(
            view="pseudonymised",
            case_id=case.case_id,
            pseudonym_id=case.pseudonym_id,
            awc_id=case.awc_id,
            village_lgd_code=case.village_lgd_code,
            sector_id=case.sector_id,
            block_id=case.block_id,
            phc_id=case.phc_id,
            status=case.status,
            tier1_primary_flag=case.tier1_primary_flag,
            care_level=case.care_level,
            is_express_lane=case.is_express_lane,
            is_overflow_queue=case.is_overflow_queue,
            owner_user_id=case.owner_user_id,
            owner_role=case.owner_role,
            sla_due_at=case.sla_due_at,
            escalation_level=case.escalation_level,
            acknowledged_at=case.acknowledged_at,
            created_at=case.created_at,
        )
    if principal.role == Role.PHC_MO:
        consented = case.pseudonym_id in active_consent_pids
        pii_row = pii_map.get(case.pseudonym_id) if consented else None
        return CasePhcConsentedListItem(
            view="phc_consented",
            case_id=case.case_id,
            pseudonym_id=case.pseudonym_id,
            awc_id=case.awc_id,
            phc_id=case.phc_id,
            consent_active=consented,
            status=case.status if consented else "REDACTED",
            tier1_primary_flag=case.tier1_primary_flag if consented else "REDACTED",
            care_level=case.care_level if consented else "REDACTED",
            is_express_lane=case.is_express_lane,
            is_overflow_queue=case.is_overflow_queue,
            owner_role=case.owner_role,
            sla_due_at=case.sla_due_at,
            escalation_level=case.escalation_level,
            acknowledged_at=case.acknowledged_at,
            created_at=case.created_at,
            child_name=decrypt_pii(pii_row.child_name_enc) if pii_row else None,
            mother_name=decrypt_pii(pii_row.mother_name_enc) if pii_row else None,
            admission_weight_kg=case.admission_weight_kg if consented else None,
            discharge_weight_kg=case.discharge_weight_kg if consented else None,
            target_weight_kg=case.target_weight_kg if consented else None,
            nrc_facility_id=case.nrc_facility_id if consented else None,
            nrc_admission_date=case.nrc_admission_date if consented else None,
            cmam_regimen_json=case.cmam_regimen_json if consented else None,
            triage_appetite_passed=case.triage_appetite_passed if consented else None,
            escort_status=case.escort_status if consented else None,
            escort_barrier_reason=case.escort_barrier_reason if consented else None,
            counter_referral_note=case.counter_referral_note if consented else None,
            counter_referral_feeding_plan=case.counter_referral_feeding_plan if consented else None,
        )
    pii_row = pii_map.get(case.pseudonym_id)
    consented = case.pseudonym_id in active_consent_pids
    return CaseNamedListItem(
        view="named",
        case_id=case.case_id,
        pseudonym_id=case.pseudonym_id,
        awc_id=case.awc_id,
        village_lgd_code=case.village_lgd_code,
        sector_id=case.sector_id,
        block_id=case.block_id,
        phc_id=case.phc_id,
        status=case.status,
        tier1_primary_flag=case.tier1_primary_flag,
        care_level=case.care_level,
        is_express_lane=case.is_express_lane,
        is_overflow_queue=case.is_overflow_queue,
        owner_user_id=case.owner_user_id,
        owner_role=case.owner_role,
        sla_due_at=case.sla_due_at,
        escalation_level=case.escalation_level,
        acknowledged_at=case.acknowledged_at,
        created_at=case.created_at,
        child_name=decrypt_pii(pii_row.child_name_enc) if pii_row else None,
        mother_name=decrypt_pii(pii_row.mother_name_enc) if pii_row else None,
        admission_weight_kg=case.admission_weight_kg,
        discharge_weight_kg=case.discharge_weight_kg,
        target_weight_kg=case.target_weight_kg,
        nrc_facility_id=case.nrc_facility_id,
        nrc_admission_date=case.nrc_admission_date,
        cmam_regimen_json=case.cmam_regimen_json,
        triage_appetite_passed=case.triage_appetite_passed,
        escort_status=case.escort_status,
        escort_barrier_reason=case.escort_barrier_reason,
        counter_referral_note=case.counter_referral_note if consented else None,
        counter_referral_feeding_plan=case.counter_referral_feeding_plan if consented else None,
    )
