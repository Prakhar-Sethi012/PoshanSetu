from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.identity.crypto import decrypt_pii
from app.identity.models import BeneficiaryPii, CaseRecord, ConsentGrant
from app.shared.audit_stub import log_audit_event
from app.shared.auth_stub import Principal, apply_rls_context, require_role
from app.shared.db import get_db
from app.shared.enums import Role

router = APIRouter(tags=["cases"])
phc_router = APIRouter(tags=["phc"])
cdpo_router = APIRouter(tags=["cdpo"])


class CaseNamedResponse(BaseModel):
    case_id: str
    pseudonym_id: str
    awc_id: str
    village_lgd_code: str
    sector_id: str
    block_id: str
    phc_id: str | None = None
    status: str
    tier1_primary_flag: str
    care_level: str
    is_express_lane: bool
    escalation_level: int
    child_name: str | None = None
    mother_name: str | None = None
    admission_weight_kg: float | None = None
    discharge_weight_kg: float | None = None
    target_weight_kg: float | None = None


class CasePseudonymisedResponse(BaseModel):
    """CDPO view: zero PII fields permitted."""

    case_id: str
    pseudonym_id: str
    awc_id: str
    village_lgd_code: str
    sector_id: str
    block_id: str
    phc_id: str | None = None
    status: str
    tier1_primary_flag: str
    care_level: str
    is_express_lane: bool
    escalation_level: int


class CasePhcConsentedResponse(BaseModel):
    case_id: str
    pseudonym_id: str
    awc_id: str
    phc_id: str | None = None
    consent_active: bool
    status: str
    tier1_primary_flag: str
    care_level: str
    is_express_lane: bool
    child_name: str | None = None
    mother_name: str | None = None
    admission_weight_kg: float | None = None
    discharge_weight_kg: float | None = None
    target_weight_kg: float | None = None


@router.get("/status")
async def cases_status() -> dict[str, str]:
    return {"module": "cases", "status": "guard-ready"}


@router.get(
    "/{case_id}",
    response_model=(
        CaseNamedResponse | CasePseudonymisedResponse | CasePhcConsentedResponse
    ),
)
async def get_case_detail_guard(
    case_id: str,
    principal: Principal = Depends(
        require_role(
            Role.AWW,
            Role.ASHA,
            Role.SUPERVISOR,
            Role.CDPO,
            Role.PHC_MO,
        )
    ),
    db: AsyncSession = Depends(get_db),
):
    await apply_rls_context(db, principal)
    case = await db.scalar(select(CaseRecord).where(CaseRecord.case_id == case_id))
    if case is None:
        raise HTTPException(status_code=404, detail="Case not found")

    if principal.role == Role.CDPO:
        await log_audit_event(
            db,
            actor_id=principal.user_id,
            action="CASE_PSEUDONYMISED_READ",
            target_id=case_id,
            payload={"role": principal.role.value},
        )
        await db.commit()
        return CasePseudonymisedResponse(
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
            escalation_level=case.escalation_level,
        )

    if principal.role == Role.PHC_MO:
        consented_row = (
            await db.execute(
                select(BeneficiaryPii, ConsentGrant)
                .join(
                    ConsentGrant,
                    ConsentGrant.pseudonym_id == BeneficiaryPii.pseudonym_id,
                )
                .where(
                    BeneficiaryPii.pseudonym_id == case.pseudonym_id,
                    ConsentGrant.status == "ACTIVE",
                    ConsentGrant.phc_referral_sharing.is_(True),
                )
                .order_by(ConsentGrant.granted_at.desc())
                .limit(1)
            )
        ).first()

        if consented_row is None:
            await log_audit_event(
                db,
                actor_id=principal.user_id,
                action="CASE_READ_REDACTED_NO_CONSENT",
                target_id=case_id,
                payload={"role": principal.role.value, "consent_active": False},
            )
            await db.commit()
            return CasePhcConsentedResponse(
                case_id=case.case_id,
                pseudonym_id=case.pseudonym_id,
                awc_id=case.awc_id,
                phc_id=case.phc_id,
                consent_active=False,
                status="REDACTED",
                tier1_primary_flag="REDACTED",
                care_level="REDACTED",
                is_express_lane=case.is_express_lane,
                child_name=None,
                mother_name=None,
                admission_weight_kg=None,
                discharge_weight_kg=None,
                target_weight_kg=None,
            )

        pii_row, _grant = consented_row
        await log_audit_event(
            db,
            actor_id=principal.user_id,
            action="CASE_READ_PHC_CONSENTED",
            target_id=case_id,
            payload={"role": principal.role.value, "consent_active": True},
        )
        await db.commit()
        return CasePhcConsentedResponse(
            case_id=case.case_id,
            pseudonym_id=case.pseudonym_id,
            awc_id=case.awc_id,
            phc_id=case.phc_id,
            consent_active=True,
            status=case.status,
            tier1_primary_flag=case.tier1_primary_flag,
            care_level=case.care_level,
            is_express_lane=case.is_express_lane,
            child_name=decrypt_pii(pii_row.child_name_enc),
            mother_name=decrypt_pii(pii_row.mother_name_enc),
            admission_weight_kg=case.admission_weight_kg,
            discharge_weight_kg=case.discharge_weight_kg,
            target_weight_kg=case.target_weight_kg,
        )

    pii_row = await db.scalar(
        select(BeneficiaryPii).where(BeneficiaryPii.pseudonym_id == case.pseudonym_id)
    )
    await log_audit_event(
        db,
        actor_id=principal.user_id,
        action="CASE_READ",
        target_id=case_id,
        payload={"role": principal.role.value},
    )
    await db.commit()
    return CaseNamedResponse(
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
        escalation_level=case.escalation_level,
        child_name=decrypt_pii(pii_row.child_name_enc) if pii_row else None,
        mother_name=decrypt_pii(pii_row.mother_name_enc) if pii_row else None,
        admission_weight_kg=case.admission_weight_kg,
        discharge_weight_kg=case.discharge_weight_kg,
        target_weight_kg=case.target_weight_kg,
    )


@phc_router.get("/status")
async def phc_status() -> dict[str, str]:
    return {"module": "phc", "status": "stub"}


@cdpo_router.get("/status")
async def cdpo_status() -> dict[str, str]:
    return {"module": "cdpo", "status": "stub"}
