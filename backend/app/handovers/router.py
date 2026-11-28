from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.rate_limit import enforce_rate_limit, get_client_ip

from app.handovers.qr import verify_qr_payload
from app.handovers.schemas import (
    HandoverAckSubmitRequest,
    HandoverAckSubmitResponse,
    HandoverAckViewResponse,
    HandoverAshaCosignRequest,
    HandoverEventResponse,
    HandoverInitiateRequest,
    HandoverInitiateResponse,
    HandoverKpiResponse,
    HandoverListResponse,
    HandoverOfflineConfirmRequest,
    HandoverOtpConfirmRequest,
    QrBatchSignRequest,
    QrBatchSignResponse,
    QrChildCardSignRequest,
    QrChildCardSignResponse,
    QrVerifyRequest,
    QrVerifyResponse,
)
from app.handovers.service import HandoverService
from app.shared.auth_stub import Principal, require_role
from app.shared.db import get_db
from app.shared.enums import HandoverStatus, Role

router = APIRouter(tags=["handovers"])
ack_router = APIRouter(tags=["ack"])
qr_router = APIRouter(tags=["qr"])

_handover_service = HandoverService()


@router.get("/status", dependencies=[Depends(require_role())])
async def handovers_status() -> dict[str, str]:
    return {"module": "handovers", "status": "ready"}


@router.get("", response_model=HandoverListResponse)
async def list_handovers(
    status: HandoverStatus | None = Query(default=None),
    pseudonym_id: str | None = Query(default=None),
    awc_id: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    principal: Principal = Depends(
        require_role(Role.AWW, Role.ASHA, Role.SUPERVISOR, Role.CDPO)
    ),
    db: AsyncSession = Depends(get_db),
) -> HandoverListResponse:
    return await _handover_service.list_handovers(
        db,
        principal,
        status=status,
        pseudonym_id=pseudonym_id,
        awc_id=awc_id,
        limit=limit,
        offset=offset,
    )


@router.post("/initiate", response_model=HandoverInitiateResponse)
async def initiate_handover(
    payload: HandoverInitiateRequest,
    principal: Principal = Depends(require_role(Role.AWW, Role.SUPERVISOR)),
    db: AsyncSession = Depends(get_db),
) -> HandoverInitiateResponse:
    return await _handover_service.initiate_handover(db, principal, payload)


@router.get("/kpi", response_model=HandoverKpiResponse)
async def get_handover_kpi(
    principal: Principal = Depends(
        require_role(Role.AWW, Role.ASHA, Role.SUPERVISOR, Role.CDPO)
    ),
    db: AsyncSession = Depends(get_db),
) -> HandoverKpiResponse:
    return await _handover_service.get_kpi(db, principal)


@router.post("/{handover_id}/confirm-otp", response_model=HandoverEventResponse)
async def confirm_handover_otp(
    handover_id: str,
    payload: HandoverOtpConfirmRequest,
    principal: Principal = Depends(
        require_role(Role.AWW, Role.ASHA, Role.SUPERVISOR, Role.CDPO)
    ),
    db: AsyncSession = Depends(get_db),
) -> HandoverEventResponse:
    return await _handover_service.confirm_otp(db, principal, handover_id, payload)


@router.post("/offline-confirm", response_model=HandoverEventResponse)
async def offline_confirm_handover(
    payload: HandoverOfflineConfirmRequest,
    principal: Principal = Depends(require_role(Role.AWW, Role.SUPERVISOR)),
    db: AsyncSession = Depends(get_db),
) -> HandoverEventResponse:
    return await _handover_service.record_offline_confirm(db, principal, payload)


@router.post("/asha-cosign", response_model=HandoverEventResponse)
async def asha_cosign_handover(
    payload: HandoverAshaCosignRequest,
    principal: Principal = Depends(require_role(Role.ASHA, Role.SUPERVISOR)),
    db: AsyncSession = Depends(get_db),
) -> HandoverEventResponse:
    return await _handover_service.asha_cosign(db, principal, payload)


@ack_router.get("/status", dependencies=[Depends(require_role())])
async def ack_status() -> dict[str, str]:
    return {"module": "ack", "status": "ready"}


@ack_router.get("/{token}", response_model=HandoverAckViewResponse)
async def get_public_ack_prompt(
    token: str,
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> HandoverAckViewResponse:
    enforce_rate_limit(
        f"rl:ack:ip:{get_client_ip(request)}",
        max_requests=20,
        window_seconds=900,
        detail="Too many acknowledgment requests from this IP; please retry later",
    )
    return await _handover_service.get_ack_view(db, token)


@ack_router.post("/{token}", response_model=HandoverAckSubmitResponse)
async def submit_public_ack(
    token: str,
    payload: HandoverAckSubmitRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> HandoverAckSubmitResponse:
    enforce_rate_limit(
        f"rl:ack:ip:{get_client_ip(request)}",
        max_requests=20,
        window_seconds=900,
        detail="Too many acknowledgment submissions from this IP; please retry later",
    )
    return await _handover_service.submit_ack(db, token, payload)


@qr_router.get("/status", dependencies=[Depends(require_role())])
async def qr_status() -> dict[str, str]:
    return {"module": "qr", "status": "ready"}


@qr_router.post("/sign-batch", response_model=QrBatchSignResponse)
async def sign_batch_qr_endpoint(
    payload: QrBatchSignRequest,
    principal: Principal = Depends(require_role(Role.AWW, Role.SUPERVISOR, Role.CDPO)),
    db: AsyncSession = Depends(get_db),
) -> QrBatchSignResponse:
    return await _handover_service.sign_batch_qr(db, principal, payload)


@qr_router.post("/sign-child-card", response_model=QrChildCardSignResponse)
async def sign_child_card_qr_endpoint(
    payload: QrChildCardSignRequest,
    principal: Principal = Depends(require_role(Role.AWW, Role.ASHA, Role.SUPERVISOR)),
    db: AsyncSession = Depends(get_db),
) -> QrChildCardSignResponse:
    return await _handover_service.sign_child_card(db, principal, payload)


@qr_router.post("/verify", response_model=QrVerifyResponse)
async def verify_qr_endpoint(
    payload: QrVerifyRequest,
    principal: Principal = Depends(
        require_role(Role.AWW, Role.ASHA, Role.SUPERVISOR, Role.CDPO, Role.PHC_MO)
    ),
    db: AsyncSession = Depends(get_db),
) -> QrVerifyResponse:
    verified = await verify_qr_payload(
        payload.qr_payload,
        db=db,
        actor_id=principal.user_id,
    )
    return QrVerifyResponse(
        valid=True,
        qr_type=verified.qr_type.value,
        sig8=verified.sig8,
        pseudonym_id=verified.pseudonym_id,
        awc_id=verified.awc_id,
        batch_id=verified.batch_id,
        item_type=verified.item_type,
        exp_yymm=verified.exp_yymm,
        case_id=verified.case_id,
    )
