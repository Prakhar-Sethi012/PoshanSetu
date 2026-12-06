from fastapi import APIRouter, Depends, Header, Query, Request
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
from app.shared.auth_stub import (
    AshaOversightPrincipal,
    AwwOversightPrincipal,
    ClinicalCarePrincipal,
    FieldAndCdpoPrincipal,
    FieldStaffPrincipal,
    IngestWritePrincipal,
    RequireAnyAuthenticated,
)
from app.shared.db import get_db
from app.shared.enums import HandoverStatus

router = APIRouter(tags=["handovers"])
ack_router = APIRouter(tags=["ack"])
qr_router = APIRouter(tags=["qr"])

_handover_service = HandoverService()


@router.get("/status", dependencies=[RequireAnyAuthenticated])
async def handovers_status() -> dict[str, str]:
    return {"status": "ok", "module": "handovers"}


@router.get("", response_model=HandoverListResponse)
async def list_handovers(
    principal: FieldAndCdpoPrincipal,
    status: HandoverStatus | None = Query(default=None),
    pseudonym_id: str | None = Query(default=None),
    awc_id: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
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
    principal: AwwOversightPrincipal,
    x_device_id: str | None = Header(default=None, alias="X-Device-Id"),
    db: AsyncSession = Depends(get_db),
) -> HandoverInitiateResponse:
    return await _handover_service.initiate_handover(
        db, principal, payload, device_id=payload.device_id or x_device_id
    )


@router.get("/kpi", response_model=HandoverKpiResponse)
async def get_handover_kpi(
    principal: FieldAndCdpoPrincipal,
    db: AsyncSession = Depends(get_db),
) -> HandoverKpiResponse:
    return await _handover_service.get_kpi(db, principal)


@router.post("/{handover_id}/confirm-otp", response_model=HandoverEventResponse)
async def confirm_handover_otp(
    handover_id: str,
    payload: HandoverOtpConfirmRequest,
    principal: FieldAndCdpoPrincipal,
    db: AsyncSession = Depends(get_db),
) -> HandoverEventResponse:
    return await _handover_service.confirm_otp(db, principal, handover_id, payload)


@router.post("/offline-confirm", response_model=HandoverEventResponse)
async def offline_confirm_handover(
    payload: HandoverOfflineConfirmRequest,
    principal: AwwOversightPrincipal,
    x_device_id: str | None = Header(default=None, alias="X-Device-Id"),
    db: AsyncSession = Depends(get_db),
) -> HandoverEventResponse:
    return await _handover_service.record_offline_confirm(
        db, principal, payload, device_id=payload.device_id or x_device_id
    )


@router.post("/asha-cosign", response_model=HandoverEventResponse)
async def asha_cosign_handover(
    payload: HandoverAshaCosignRequest,
    principal: AshaOversightPrincipal,
    x_device_id: str | None = Header(default=None, alias="X-Device-Id"),
    db: AsyncSession = Depends(get_db),
) -> HandoverEventResponse:
    return await _handover_service.asha_cosign(
        db, principal, payload, device_id=payload.device_id or x_device_id
    )


@ack_router.get("/status", dependencies=[RequireAnyAuthenticated])
async def ack_status() -> dict[str, str]:
    return {"status": "ok", "module": "ack"}


@ack_router.get("/{token}", response_model=HandoverAckViewResponse)
async def get_public_ack_prompt(
    token: str,
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> HandoverAckViewResponse:
    await enforce_rate_limit(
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
    await enforce_rate_limit(
        f"rl:ack:ip:{get_client_ip(request)}",
        max_requests=20,
        window_seconds=900,
        detail="Too many acknowledgment submissions from this IP; please retry later",
    )
    return await _handover_service.submit_ack(db, token, payload)


@qr_router.get("/status", dependencies=[RequireAnyAuthenticated])
async def qr_status() -> dict[str, str]:
    return {"status": "ok", "module": "qr"}


@qr_router.post("/sign-batch", response_model=QrBatchSignResponse)
async def sign_batch_qr_endpoint(
    payload: QrBatchSignRequest,
    principal: IngestWritePrincipal,
    db: AsyncSession = Depends(get_db),
) -> QrBatchSignResponse:
    return await _handover_service.sign_batch_qr(db, principal, payload)


@qr_router.post("/sign-child-card", response_model=QrChildCardSignResponse)
async def sign_child_card_qr_endpoint(
    payload: QrChildCardSignRequest,
    principal: FieldStaffPrincipal,
    db: AsyncSession = Depends(get_db),
) -> QrChildCardSignResponse:
    return await _handover_service.sign_child_card(db, principal, payload)


@qr_router.post("/verify", response_model=QrVerifyResponse)
async def verify_qr_endpoint(
    payload: QrVerifyRequest,
    principal: ClinicalCarePrincipal,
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
        card_version=verified.card_version,
    )
