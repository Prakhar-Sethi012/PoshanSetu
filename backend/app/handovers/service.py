from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from app.handovers.ack_service import HandoverAckService
from app.handovers.ledger import (
    TERMINAL_HANDOVER_STATUSES,
    HandoverLedgerService,
    is_demo_mock_sms as _is_demo_mock_sms,
)
from app.handovers.otp_store import HandoverOtpStore
from app.handovers.qr_service import QrService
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
)
from app.notifications.dispatcher import LiveNotificationDispatcher
from app.shared.auth_stub import Principal
from app.shared.enums import HandoverStatus
from app.shared.notify_stub import NotificationDispatcherProtocol


class HandoverService:
    """Backwards-compatible facade composing QR signing, beneficiary ACK/OTP, and ledger state."""

    def __init__(
        self,
        otp_store: HandoverOtpStore | None = None,
        notifier: NotificationDispatcherProtocol | None = None,
    ) -> None:
        self._otp_store = otp_store or HandoverOtpStore()
        self._notifier = notifier or LiveNotificationDispatcher()
        self._qr = QrService()
        self._ack = HandoverAckService(otp_store=self._otp_store)
        self._ledger = HandoverLedgerService(
            otp_store=self._otp_store, notifier=self._notifier
        )

    async def sign_batch_qr(
        self,
        db: AsyncSession,
        principal: Principal,
        req: QrBatchSignRequest,
    ) -> QrBatchSignResponse:
        return await self._qr.sign_batch_qr(db, principal, req)

    async def sign_child_card(
        self,
        db: AsyncSession,
        principal: Principal,
        req: QrChildCardSignRequest,
    ) -> QrChildCardSignResponse:
        return await self._qr.sign_child_card(db, principal, req)

    async def initiate_handover(
        self,
        db: AsyncSession,
        principal: Principal,
        req: HandoverInitiateRequest,
        *,
        device_id: str | None = None,
    ) -> HandoverInitiateResponse:
        return await self._ledger.initiate_handover(
            db, principal, req, device_id=device_id
        )

    async def get_kpi(
        self,
        db: AsyncSession,
        principal: Principal,
    ) -> HandoverKpiResponse:
        return await self._ledger.get_kpi(db, principal)

    async def confirm_otp(
        self,
        db: AsyncSession,
        principal: Principal,
        handover_id: str,
        req: HandoverOtpConfirmRequest,
    ) -> HandoverEventResponse:
        return await self._ack.confirm_otp(db, principal, handover_id, req)

    async def get_ack_view(
        self,
        db: AsyncSession,
        token: str,
    ) -> HandoverAckViewResponse:
        return await self._ack.get_ack_view(db, token)

    async def submit_ack(
        self,
        db: AsyncSession,
        token: str,
        req: HandoverAckSubmitRequest,
    ) -> HandoverAckSubmitResponse:
        return await self._ack.submit_ack(db, token, req)

    async def record_offline_confirm(
        self,
        db: AsyncSession,
        principal: Principal,
        req: HandoverOfflineConfirmRequest,
        *,
        auto_commit: bool = True,
        device_id: str | None = None,
    ) -> HandoverEventResponse:
        return await self._ledger.record_offline_confirm(
            db, principal, req, auto_commit=auto_commit, device_id=device_id
        )

    async def asha_cosign(
        self,
        db: AsyncSession,
        principal: Principal,
        req: HandoverAshaCosignRequest,
        *,
        device_id: str | None = None,
    ) -> HandoverEventResponse:
        return await self._ledger.asha_cosign(db, principal, req, device_id=device_id)

    async def list_handovers(
        self,
        db: AsyncSession,
        principal: Principal,
        *,
        status: HandoverStatus | None = None,
        pseudonym_id: str | None = None,
        awc_id: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> HandoverListResponse:
        return await self._ledger.list_handovers(
            db,
            principal,
            status=status,
            pseudonym_id=pseudonym_id,
            awc_id=awc_id,
            limit=limit,
            offset=offset,
        )


__all__ = [
    "HandoverService",
    "TERMINAL_HANDOVER_STATUSES",
    "_is_demo_mock_sms",
]
