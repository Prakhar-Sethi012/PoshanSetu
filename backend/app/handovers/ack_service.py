from __future__ import annotations

from datetime import timedelta

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.handovers.ledger import assert_pending_handover, sha256_hex, to_event_response
from app.handovers.models import HandoverEvent
from app.handovers.otp_store import (
    HANDOVER_OTP_TTL_SECONDS,
    MAX_HANDOVER_OTP_ATTEMPTS,
    HandoverOtpStore,
    verify_handover_otp_hash,
)
from app.handovers.schemas import (
    HandoverAckSubmitRequest,
    HandoverAckSubmitResponse,
    HandoverAckViewResponse,
    HandoverEventResponse,
    HandoverOtpConfirmRequest,
)
from app.shared import clock
from app.shared.audit_stub import log_audit_event
from app.shared.auth_stub import Principal, apply_rls_context, set_system_rls_context
from app.shared.enums import HandoverStatus


class HandoverAckService:
    def __init__(self, otp_store: HandoverOtpStore) -> None:
        self._otp_store = otp_store

    async def confirm_otp(
        self,
        db: AsyncSession,
        principal: Principal,
        handover_id: str,
        req: HandoverOtpConfirmRequest,
    ) -> HandoverEventResponse:
        await apply_rls_context(db, principal)
        event = await db.scalar(
            select(HandoverEvent).where(HandoverEvent.handover_id == handover_id)
        )
        if event is None:
            raise HTTPException(status_code=404, detail="Handover event not found")
        assert_pending_handover(event)

        otp_record = await self._otp_store.get_otp(handover_id, db=db)
        if otp_record is None:
            raise HTTPException(status_code=400, detail="Handover OTP missing or expired")
        if not verify_handover_otp_hash(handover_id, req.otp, otp_record["otp_hash"]):
            attempts = await self._otp_store.record_failed_attempt(handover_id, db=db)
            if attempts >= MAX_HANDOVER_OTP_ATTEMPTS:
                raise HTTPException(
                    status_code=429,
                    detail="Too many failed OTP attempts; handover OTP invalidated",
                    headers={"Retry-After": str(HANDOVER_OTP_TTL_SECONDS)},
                )
            raise HTTPException(status_code=400, detail="Invalid handover OTP")

        now = clock.get_now()
        event.status = HandoverStatus.VERIFIED_COMPLETED.value
        event.verification_path = "OTP"
        event.acknowledgement_method = "MOTHER_OTP"
        event.assurance_level = "HIGH_MOTHER_OTP"
        event.verified_at = now
        event.verified_by_user_id = principal.user_id

        await self._otp_store.delete_otp(handover_id, db=db)
        await log_audit_event(
            db,
            actor_id=principal.user_id,
            action="HANDOVER_VERIFIED_OTP",
            target_id=handover_id,
            payload={"pseudonym_id": event.pseudonym_id, "batch_id": event.batch_id},
        )
        await db.commit()
        return to_event_response(event)

    async def get_ack_view(
        self,
        db: AsyncSession,
        token: str,
    ) -> HandoverAckViewResponse:
        await set_system_rls_context(db)
        token_hash = sha256_hex(token)
        event = await db.scalar(
            select(HandoverEvent).where(HandoverEvent.ack_token_hash == token_hash)
        )
        if event is None:
            raise HTTPException(status_code=404, detail="Invalid acknowledgment link")
        return HandoverAckViewResponse(
            handover_id=event.handover_id,
            awc_id=event.awc_id,
            batch_id=event.batch_id,
            item_type=event.item_type,
            status=event.status,
            initiated_at=event.initiated_at,
            can_respond=(event.status == HandoverStatus.PENDING_BENEFICIARY_ACK.value),
        )

    async def submit_ack(
        self,
        db: AsyncSession,
        token: str,
        req: HandoverAckSubmitRequest,
    ) -> HandoverAckSubmitResponse:
        await set_system_rls_context(db)
        token_hash = sha256_hex(token)
        event = await db.scalar(
            select(HandoverEvent).where(HandoverEvent.ack_token_hash == token_hash)
        )
        if event is None:
            raise HTTPException(status_code=404, detail="Invalid acknowledgment link")
        assert_pending_handover(event)

        now = clock.get_now()
        if (now - event.initiated_at) > timedelta(hours=72):
            event.status = HandoverStatus.EXPIRED_UNCONFIRMED.value
            await log_audit_event(
                db,
                actor_id="system-ack-window",
                action="HANDOVER_EXPIRED_UNCONFIRMED",
                target_id=event.handover_id,
                payload={"awc_id": event.awc_id, "aww_user_id": event.aww_user_id},
            )
            await db.commit()
            raise HTTPException(status_code=409, detail="Handover confirmation window (>72h) has expired")

        if req.choice == "CONFIRMED":
            event.status = HandoverStatus.VERIFIED_COMPLETED.value
            event.verification_path = "ONE_TAP_ACK"
            event.acknowledgement_method = "ONE_TAP_SMS"
            event.assurance_level = "HIGH_ONE_TAP_SMS"
            audit_action = "HANDOVER_VERIFIED_ACK"
        else:
            event.status = HandoverStatus.DISPUTED.value
            event.verification_path = "ONE_TAP_DISPUTE"
            event.acknowledgement_method = "ONE_TAP_SMS"
            event.assurance_level = "HIGH_ONE_TAP_SMS"
            event.flagged_for_review = True
            audit_action = "HANDOVER_DISPUTED"

        event.verified_at = now
        event.verified_by_user_id = f"beneficiary:{event.pseudonym_id}"
        await self._otp_store.delete_otp(event.handover_id, db=db)

        await log_audit_event(
            db,
            actor_id=f"beneficiary:{event.pseudonym_id}",
            action=audit_action,
            target_id=event.handover_id,
            payload={"batch_id": event.batch_id, "choice": req.choice},
        )
        await db.commit()
        return HandoverAckSubmitResponse(
            handover_id=event.handover_id,
            status=event.status,
            verification_path=event.verification_path,
            verified_at=now,
        )
