from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.cases.schemas import (
    BatchTriageToggleRequest,
    BlockTriageStateResponse,
    CaseAcknowledgeRequest,
    CaseCloseRequest,
    CaseDischargeRequest,
    CaseListResponse,
    CaseNamedResponse,
    CasePhcConsentedResponse,
    CasePseudonymisedResponse,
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
from app.shared.auth_stub import Principal, require_role
from app.shared.db import get_db
from app.shared.enums import CaseStatus, Role

router = APIRouter(tags=["cases"])
phc_router = APIRouter(tags=["phc"])
cdpo_router = APIRouter(tags=["cdpo"])

_case_service = CaseService()


@router.get("/status", dependencies=[Depends(require_role())])
async def cases_status() -> dict[str, str]:
    return {"module": "cases", "status": "ready"}


@router.get("", response_model=CaseListResponse)
async def list_cases(
    status: CaseStatus | None = Query(default=None),
    is_express_lane: bool | None = Query(default=None),
    awc_id: str | None = Query(default=None),
    pseudonym_id: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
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
) -> CaseListResponse:
    return await _case_service.list_cases(
        db,
        principal,
        status=status,
        is_express_lane=is_express_lane,
        awc_id=awc_id,
        pseudonym_id=pseudonym_id,
        limit=limit,
        offset=offset,
    )


@router.get(
    "/{case_id}",
    response_model=(
        CaseNamedResponse | CasePseudonymisedResponse | CasePhcConsentedResponse
    ),
)
async def get_case_detail(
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
    return await _case_service.get_case(db, principal, case_id)


@router.post(
    "/{case_id}/transition",
    response_model=(
        CaseNamedResponse | CasePseudonymisedResponse | CasePhcConsentedResponse
    ),
)
async def transition_case(
    case_id: str,
    payload: CaseTransitionRequest,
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
    return await _case_service.transition_case(db, principal, case_id, payload)


@router.post(
    "/{case_id}/acknowledge",
    response_model=(
        CaseNamedResponse | CasePseudonymisedResponse | CasePhcConsentedResponse
    ),
)
async def acknowledge_case(
    case_id: str,
    payload: CaseAcknowledgeRequest = CaseAcknowledgeRequest(),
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
    return await _case_service.acknowledge_case(db, principal, case_id, payload)


@router.post(
    "/{case_id}/discharge",
    response_model=(
        CaseNamedResponse | CasePseudonymisedResponse | CasePhcConsentedResponse
    ),
)
async def discharge_case(
    case_id: str,
    payload: CaseDischargeRequest,
    principal: Principal = Depends(
        require_role(Role.PHC_MO, Role.SUPERVISOR, Role.CDPO)
    ),
    db: AsyncSession = Depends(get_db),
):
    return await _case_service.discharge_case(db, principal, case_id, payload)


@router.get(
    "/{case_id}/post-discharge-timeline",
    response_model=PostDischargeTimelineResponse,
)
async def get_post_discharge_timeline(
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
) -> PostDischargeTimelineResponse:
    return await _case_service.get_post_discharge_timeline(db, principal, case_id)


@router.post(
    "/{case_id}/post-discharge-followup",
    response_model=PostDischargeFollowupResponse,
)
async def post_discharge_followup(
    case_id: str,
    payload: PostDischargeFollowupRequest,
    principal: Principal = Depends(
        require_role(Role.AWW, Role.ASHA, Role.SUPERVISOR, Role.PHC_MO)
    ),
    db: AsyncSession = Depends(get_db),
) -> PostDischargeFollowupResponse:
    return await _case_service.record_post_discharge_followup(
        db, principal, case_id, payload
    )


@router.post(
    "/{case_id}/close",
    response_model=(
        CaseNamedResponse | CasePseudonymisedResponse | CasePhcConsentedResponse
    ),
)
async def close_case(
    case_id: str,
    payload: CaseCloseRequest,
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
    return await _case_service.close_case(db, principal, case_id, payload)


@router.get(
    "/{case_id}/referral-qr",
    response_model=CaseReferralQrResponse,
)
async def get_case_referral_qr(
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
) -> CaseReferralQrResponse:
    return await _case_service.get_referral_qr(db, principal, case_id)


@router.post(
    "/{case_id}/verify-arrival",
    response_model=CaseVerifyArrivalResponse,
)
async def verify_case_arrival(
    case_id: str,
    payload: CaseVerifyArrivalRequest,
    principal: Principal = Depends(require_role(Role.PHC_MO, Role.SUPERVISOR)),
    db: AsyncSession = Depends(get_db),
) -> CaseVerifyArrivalResponse:
    return await _case_service.verify_arrival(db, principal, case_id, payload)


@phc_router.get("/status", dependencies=[Depends(require_role())])
async def phc_status() -> dict[str, str]:
    return {"module": "phc", "status": "ready"}


@phc_router.get("/inbox", response_model=PhcInboxResponse)
async def get_phc_inbox(
    principal: Principal = Depends(
        require_role(Role.PHC_MO, Role.SUPERVISOR, Role.CDPO)
    ),
    db: AsyncSession = Depends(get_db),
) -> PhcInboxResponse:
    return await _case_service.get_phc_inbox(db, principal)


@cdpo_router.get("/status", dependencies=[Depends(require_role())])
async def cdpo_status() -> dict[str, str]:
    return {"module": "cdpo", "status": "ready"}


@cdpo_router.post("/shadow-mode", response_model=BlockTriageStateResponse)
async def toggle_shadow_mode(
    payload: ShadowModeToggleRequest,
    principal: Principal = Depends(require_role(Role.CDPO)),
    db: AsyncSession = Depends(get_db),
) -> BlockTriageStateResponse:
    return await _case_service.toggle_shadow_mode(db, principal, payload)


@cdpo_router.post("/batch-triage", response_model=BlockTriageStateResponse)
async def toggle_batch_triage(
    payload: BatchTriageToggleRequest,
    principal: Principal = Depends(require_role(Role.CDPO, Role.SUPERVISOR)),
    db: AsyncSession = Depends(get_db),
) -> BlockTriageStateResponse:
    return await _case_service.toggle_batch_triage(db, principal, payload)
