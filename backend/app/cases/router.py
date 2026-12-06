from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.cases.schemas import (
    BatchTriageToggleRequest,
    BlockTriageStateResponse,
    CaseAcknowledgeRequest,
    CaseCloseRequest,
    CaseDetailProjection,
    CaseDischargeRequest,
    CaseListResponse,
    CaseReferralQrResponse,
    CaseTransitionRequest,
    CaseVerifyArrivalRequest,
    CaseVerifyArrivalResponse,
    PhcInboxResponse,
    PostDischargeFollowupRequest,
    PostDischargeFollowupResponse,
    PostDischargeTimelineResponse,
    ShadowModeToggleRequest,
)
from app.cases.service import CaseService
from app.shared.auth_stub import (
    CdpoPrincipal,
    ClinicalCarePrincipal,
    FieldAndPhcMoPrincipal,
    LinkageOversightPrincipal,
    PhcOversightPrincipal,
    PhcVerificationPrincipal,
    RequireAnyAuthenticated,
)
from app.shared.db import get_db
from app.shared.enums import CaseStatus

router = APIRouter(tags=["cases"])
phc_router = APIRouter(tags=["phc"])
cdpo_router = APIRouter(tags=["cdpo"])

_case_service = CaseService()


@router.get("/status", dependencies=[RequireAnyAuthenticated])
async def cases_status() -> dict[str, str]:
    return {"status": "ok", "module": "cases"}


@router.get("", response_model=CaseListResponse)
async def list_cases(
    principal: ClinicalCarePrincipal,
    status: CaseStatus | None = Query(default=None),
    is_express_lane: bool | None = Query(default=None),
    awc_id: str | None = Query(default=None),
    pseudonym_id: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int | None = Query(
        default=None,
        ge=0,
        description="Offset pagination (mutually exclusive with cursor).",
    ),
    cursor: str | None = Query(
        default=None,
        description="Keyset pagination cursor from previous next_cursor (mutually exclusive with offset).",
    ),
    db: AsyncSession = Depends(get_db),
) -> CaseListResponse:
    if cursor is not None and offset is not None:
        raise HTTPException(
            status_code=422,
            detail=(
                "Cannot specify both 'cursor' and 'offset'; choose either keyset "
                "pagination (cursor) or offset pagination (offset)."
            ),
        )
    return await _case_service.list_cases(
        db,
        principal,
        status=status,
        is_express_lane=is_express_lane,
        awc_id=awc_id,
        pseudonym_id=pseudonym_id,
        limit=limit,
        offset=offset,
        cursor=cursor,
    )


@router.get("/by-referral-code/{sig8}", response_model=CaseDetailProjection)
async def get_case_by_referral_code(
    sig8: str,
    principal: ClinicalCarePrincipal,
    db: AsyncSession = Depends(get_db),
) -> CaseDetailProjection:
    return await _case_service.get_case_by_referral_code(db, principal, sig8)


@router.get("/{case_id}", response_model=CaseDetailProjection)
async def get_case_detail(
    case_id: str,
    principal: ClinicalCarePrincipal,
    db: AsyncSession = Depends(get_db),
) -> CaseDetailProjection:
    return await _case_service.get_case(db, principal, case_id)


@router.post("/{case_id}/transition", response_model=CaseDetailProjection)
async def transition_case(
    case_id: str,
    payload: CaseTransitionRequest,
    principal: ClinicalCarePrincipal,
    db: AsyncSession = Depends(get_db),
) -> CaseDetailProjection:
    return await _case_service.transition_case(db, principal, case_id, payload)


@router.post("/{case_id}/acknowledge", response_model=CaseDetailProjection)
async def acknowledge_case(
    case_id: str,
    principal: ClinicalCarePrincipal,
    payload: CaseAcknowledgeRequest = CaseAcknowledgeRequest(),
    db: AsyncSession = Depends(get_db),
) -> CaseDetailProjection:
    return await _case_service.acknowledge_case(db, principal, case_id, payload)


@router.post("/{case_id}/discharge", response_model=CaseDetailProjection)
async def discharge_case(
    case_id: str,
    payload: CaseDischargeRequest,
    principal: PhcOversightPrincipal,
    db: AsyncSession = Depends(get_db),
) -> CaseDetailProjection:
    return await _case_service.discharge_case(db, principal, case_id, payload)


@router.get(
    "/{case_id}/post-discharge-timeline",
    response_model=PostDischargeTimelineResponse,
)
async def get_post_discharge_timeline(
    case_id: str,
    principal: ClinicalCarePrincipal,
    db: AsyncSession = Depends(get_db),
) -> PostDischargeTimelineResponse:
    return await _case_service.get_post_discharge_timeline(db, principal, case_id)


@router.post(
    "/{case_id}/post-discharge-followup",
    response_model=PostDischargeFollowupResponse,
)
async def post_discharge_followup(
    case_id: str,
    payload: PostDischargeFollowupRequest,
    principal: FieldAndPhcMoPrincipal,
    db: AsyncSession = Depends(get_db),
) -> PostDischargeFollowupResponse:
    return await _case_service.record_post_discharge_followup(
        db, principal, case_id, payload
    )


@router.post("/{case_id}/close", response_model=CaseDetailProjection)
async def close_case(
    case_id: str,
    payload: CaseCloseRequest,
    principal: ClinicalCarePrincipal,
    db: AsyncSession = Depends(get_db),
) -> CaseDetailProjection:
    return await _case_service.close_case(db, principal, case_id, payload)


@router.get(
    "/{case_id}/referral-qr",
    response_model=CaseReferralQrResponse,
)
async def get_case_referral_qr(
    case_id: str,
    principal: ClinicalCarePrincipal,
    db: AsyncSession = Depends(get_db),
) -> CaseReferralQrResponse:
    return await _case_service.get_referral_qr(db, principal, case_id)


@router.post(
    "/{case_id}/verify-arrival",
    response_model=CaseVerifyArrivalResponse,
)
async def verify_case_arrival(
    case_id: str,
    payload: CaseVerifyArrivalRequest,
    principal: PhcVerificationPrincipal,
    db: AsyncSession = Depends(get_db),
) -> CaseVerifyArrivalResponse:
    return await _case_service.verify_arrival(db, principal, case_id, payload)


@phc_router.get("/status", dependencies=[RequireAnyAuthenticated])
async def phc_status() -> dict[str, str]:
    return {"status": "ok", "module": "phc"}


@phc_router.get("/inbox", response_model=PhcInboxResponse)
async def get_phc_inbox(
    principal: PhcOversightPrincipal,
    db: AsyncSession = Depends(get_db),
) -> PhcInboxResponse:
    return await _case_service.get_phc_inbox(db, principal)


@cdpo_router.get("/status", dependencies=[RequireAnyAuthenticated])
async def cdpo_status() -> dict[str, str]:
    return {"status": "ok", "module": "cdpo"}


@cdpo_router.post("/shadow-mode", response_model=BlockTriageStateResponse)
async def toggle_shadow_mode(
    payload: ShadowModeToggleRequest,
    principal: CdpoPrincipal,
    db: AsyncSession = Depends(get_db),
) -> BlockTriageStateResponse:
    return await _case_service.toggle_shadow_mode(db, principal, payload)


@cdpo_router.post("/batch-triage", response_model=BlockTriageStateResponse)
async def toggle_batch_triage(
    payload: BatchTriageToggleRequest,
    principal: LinkageOversightPrincipal,
    db: AsyncSession = Depends(get_db),
) -> BlockTriageStateResponse:
    return await _case_service.toggle_batch_triage(db, principal, payload)
