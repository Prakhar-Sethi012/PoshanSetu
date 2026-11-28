import hashlib
import secrets
from datetime import timedelta
from uuid import uuid4

from fastapi import HTTPException
from sqlalchemy import case, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.handovers.models import HandoverEvent, QrBatch
from app.handovers.otp_store import (
    HANDOVER_OTP_TTL_SECONDS,
    MAX_HANDOVER_OTP_ATTEMPTS,
    HandoverOtpStore,
    hash_handover_otp,
    verify_handover_otp_hash,
)
from app.handovers.qr import (
    is_yymm_expired,
    sign_child_card_qr,
    sign_thr_batch_qr,
    validate_yymm,
    verify_qr_payload,
)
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
from app.identity.lgd_registry import get_awc_hierarchy
from app.identity.models import Beneficiary, GuardianContact
from app.notifications.dispatcher import LiveNotificationDispatcher
from app.shared import clock
from app.shared.audit_stub import log_audit_event
from app.shared.auth_stub import Principal, apply_rls_context, set_system_rls_context
from app.shared.enums import HandoverStatus, QrPayloadType, Role, UrgencyTier
from app.shared.notification_dto import NotificationRequestDTO, SafeTemplateVars
from app.shared.notify_stub import NotificationDispatcherProtocol

TERMINAL_HANDOVER_STATUSES: frozenset[str] = frozenset(
    {
        HandoverStatus.VERIFIED_COMPLETED.value,
        HandoverStatus.VERIFIED_BY_ASHA_COSIGN.value,
        HandoverStatus.DISPUTED.value,
        HandoverStatus.EXPIRED_UNCONFIRMED.value,
    }
)


def _sha256_hex(raw: str) -> str:
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _is_demo_mock_sms() -> bool:
    settings = get_settings()
    return settings.env == "demo" and settings.mock_sms


def _to_event_response(event: HandoverEvent) -> HandoverEventResponse:
    return HandoverEventResponse(
        handover_id=event.handover_id,
        pseudonym_id=event.pseudonym_id,
        awc_id=event.awc_id,
        aww_user_id=event.aww_user_id,
        batch_id=event.batch_id,
        item_type=event.item_type,
        status=event.status,
        verification_path=event.verification_path,
        audio_played_flag=event.audio_played_flag,
        captured_at_device_utc=event.captured_at_device_utc,
        initiated_at=event.initiated_at,
        verified_at=event.verified_at,
        verified_by_user_id=event.verified_by_user_id,
    )


def _assert_pending_handover(event: HandoverEvent) -> None:
    if event.status != HandoverStatus.PENDING_BENEFICIARY_ACK.value:
        raise HTTPException(
            status_code=409,
            detail=f"Handover {event.handover_id} is already in terminal state {event.status}",
        )


class HandoverService:
    def __init__(
        self,
        otp_store: HandoverOtpStore | None = None,
        notifier: NotificationDispatcherProtocol | None = None,
    ) -> None:
        self._otp_store = otp_store or HandoverOtpStore()
        self._notifier = notifier or LiveNotificationDispatcher()

    async def sign_batch_qr(
        self,
        db: AsyncSession,
        principal: Principal,
        req: QrBatchSignRequest,
    ) -> QrBatchSignResponse:
        await apply_rls_context(db, principal)
        validate_yymm(req.exp_yymm)
        if is_yymm_expired(req.exp_yymm):
            raise HTTPException(
                status_code=400,
                detail=f"Cannot sign expired THR batch (exp_yymm={req.exp_yymm})",
            )
        awc_id = (req.awc_id or principal.awc_id or "").strip()
        if not awc_id:
            raise HTTPException(status_code=422, detail="awc_id is required to sign a batch QR")

        lgd = get_awc_hierarchy(awc_id)
        if lgd is None:
            raise HTTPException(
                status_code=400,
                detail=f"Unknown awc_id '{awc_id}': not found in canonical LGD registry",
            )

        if principal.role == Role.AWW and principal.awc_id != awc_id:
            raise HTTPException(status_code=403, detail="AWW cannot sign batches for another AWC")
        if principal.role == Role.SUPERVISOR and principal.sector_id != lgd.sector_id:
            raise HTTPException(
                status_code=403,
                detail="Supervisor cannot sign batches outside assigned sector",
            )
        if principal.role == Role.CDPO and principal.block_id != lgd.block_id:
            raise HTTPException(
                status_code=403,
                detail="CDPO cannot sign batches outside assigned block",
            )

        batch_id = (req.batch_id or f"BTH-{uuid4().hex[:8].upper()}").strip()
        existing = await db.scalar(select(QrBatch).where(QrBatch.batch_id == batch_id))
        if existing is not None:
            raise HTTPException(
                status_code=409,
                detail=f"Batch QR already exists for batch_id={batch_id}",
            )

        qr_payload, sig8 = sign_thr_batch_qr(batch_id, req.item_type, req.exp_yymm)
        now = clock.get_now()
        db.add(
            QrBatch(
                batch_id=batch_id,
                awc_id=awc_id,
                item_type=req.item_type.strip(),
                exp_yymm=req.exp_yymm.strip(),
                qr_sig8=sig8,
                issued_by=principal.user_id,
                created_at=now,
            )
        )
        await log_audit_event(
            db,
            actor_id=principal.user_id,
            action="QR_BATCH_SIGNED",
            target_id=batch_id,
            payload={
                "awc_id": awc_id,
                "item_type": req.item_type.strip(),
                "exp_yymm": req.exp_yymm.strip(),
                "qr_sig8": sig8,
            },
        )
        await db.commit()
        return QrBatchSignResponse(
            batch_id=batch_id,
            awc_id=awc_id,
            item_type=req.item_type.strip(),
            exp_yymm=req.exp_yymm.strip(),
            qr_sig8=sig8,
            qr_payload=qr_payload,
            issued_by=principal.user_id,
            created_at=now,
        )

    async def sign_child_card(
        self,
        db: AsyncSession,
        principal: Principal,
        req: QrChildCardSignRequest,
    ) -> QrChildCardSignResponse:
        await apply_rls_context(db, principal)
        ben = await db.scalar(
            select(Beneficiary).where(Beneficiary.pseudonym_id == req.pseudonym_id)
        )
        if ben is None:
            raise HTTPException(status_code=404, detail="Beneficiary not found or outside RLS scope")
        awc_id = (req.awc_id or ben.awc_id).strip()
        if awc_id != ben.awc_id:
            raise HTTPException(status_code=400, detail="awc_id does not match beneficiary's AWC")
        qr_payload, sig8 = sign_child_card_qr(ben.pseudonym_id, awc_id)
        return QrChildCardSignResponse(
            pseudonym_id=ben.pseudonym_id,
            awc_id=awc_id,
            qr_sig8=sig8,
            qr_payload=qr_payload,
        )

    async def initiate_handover(
        self,
        db: AsyncSession,
        principal: Principal,
        req: HandoverInitiateRequest,
    ) -> HandoverInitiateResponse:
        await apply_rls_context(db, principal)
        now = clock.get_now()

        child_qr = await verify_qr_payload(
            req.child_qr,
            expected_type=QrPayloadType.CHILD_CARD,
            db=db,
            actor_id=principal.user_id,
            now=now,
        )
        batch_qr = await verify_qr_payload(
            req.batch_qr,
            expected_type=QrPayloadType.THR_BATCH,
            db=db,
            actor_id=principal.user_id,
            now=now,
        )

        ben = await db.scalar(
            select(Beneficiary).where(Beneficiary.pseudonym_id == child_qr.pseudonym_id)
        )
        if ben is None:
            raise HTTPException(status_code=404, detail="Beneficiary not found or outside RLS scope")
        if child_qr.awc_id != ben.awc_id:
            raise HTTPException(status_code=400, detail="Child QR awc_id does not match beneficiary record")
        if principal.role == Role.AWW and principal.awc_id and principal.awc_id != ben.awc_id:
            raise HTTPException(status_code=403, detail="AWW cannot initiate handover outside own AWC")

        handover_id = f"HO-{uuid4().hex[:10].upper()}"
        otp_code = f"{secrets.randbelow(10000):04d}"
        ack_token = secrets.token_urlsafe(24)

        await self._otp_store.set_otp(
            handover_id,
            hash_handover_otp(handover_id, otp_code),
        )

        captured_at = req.captured_at_device_utc or now
        event = HandoverEvent(
            handover_id=handover_id,
            pseudonym_id=ben.pseudonym_id,
            awc_id=ben.awc_id,
            aww_user_id=principal.user_id,
            batch_id=batch_qr.batch_id or "",
            item_type=batch_qr.item_type or "",
            status=HandoverStatus.PENDING_BENEFICIARY_ACK.value,
            verification_path=None,
            ack_token_hash=_sha256_hex(ack_token),
            signature_hash=None,
            audio_played_flag=req.audio_played_flag,
            captured_at_device_utc=captured_at,
            initiated_at=now,
            verified_at=None,
            verified_by_user_id=None,
        )
        db.add(event)
        await db.flush()

        await set_system_rls_context(db)
        contact = await db.scalar(
            select(GuardianContact).where(GuardianContact.pseudonym_id == ben.pseudonym_id)
        )
        locale = contact.preferred_locale if contact and contact.preferred_locale in {"en", "mr", "hi"} else "mr"

        await self._notifier.dispatch(
            db,
            NotificationRequestDTO(
                beneficiary_pseudonym_id=ben.pseudonym_id,
                channel_preference="SMS",
                template_key="HANDOVER_BENEFICIARY_ACK",
                locale=locale,  # type: ignore[arg-type]
                urgency=UrgencyTier.OTP,
                template_vars=SafeTemplateVars(
                    pseudonym_id=ben.pseudonym_id,
                    otp_code=otp_code,
                    ack_url=f"/api/v1/ack/{ack_token}",
                    item_count=1,
                ),
            ),
        )
        await log_audit_event(
            db,
            actor_id=principal.user_id,
            action="HANDOVER_INITIATED",
            target_id=handover_id,
            payload={
                "pseudonym_id": ben.pseudonym_id,
                "awc_id": ben.awc_id,
                "batch_id": event.batch_id,
                "item_type": event.item_type,
            },
        )
        await db.commit()

        show_debug = _is_demo_mock_sms()
        return HandoverInitiateResponse(
            **_to_event_response(event).model_dump(),
            debug_otp=otp_code if show_debug else None,
            debug_ack_token=ack_token if show_debug else None,
        )

    async def get_kpi(
        self,
        db: AsyncSession,
        principal: Principal,
    ) -> HandoverKpiResponse:
        await apply_rls_context(db, principal)
        stmt = select(
            func.coalesce(
                func.sum(
                    case(
                        (
                            HandoverEvent.status.in_(
                                [
                                    HandoverStatus.VERIFIED_COMPLETED.value,
                                    HandoverStatus.VERIFIED_BY_ASHA_COSIGN.value,
                                ]
                            ),
                            1,
                        ),
                        else_=0,
                    )
                ),
                0,
            ).label("verified"),
            func.coalesce(
                func.sum(
                    case(
                        (
                            HandoverEvent.status == HandoverStatus.PENDING_BENEFICIARY_ACK.value,
                            1,
                        ),
                        else_=0,
                    )
                ),
                0,
            ).label("pending"),
            func.coalesce(
                func.sum(
                    case(
                        (HandoverEvent.status == HandoverStatus.DISPUTED.value, 1),
                        else_=0,
                    )
                ),
                0,
            ).label("disputed"),
            func.coalesce(
                func.sum(
                    case(
                        (
                            HandoverEvent.status == HandoverStatus.EXPIRED_UNCONFIRMED.value,
                            1,
                        ),
                        else_=0,
                    )
                ),
                0,
            ).label("expired"),
            func.count(HandoverEvent.handover_id).label("total"),
        )
        row = (await db.execute(stmt)).one()
        return HandoverKpiResponse(
            verified_deliveries=int(row.verified or 0),
            pending_ack=int(row.pending or 0),
            disputed=int(row.disputed or 0),
            expired_unconfirmed=int(row.expired or 0),
            total_handovers=int(row.total or 0),
        )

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
        _assert_pending_handover(event)

        otp_record = await self._otp_store.get_otp(handover_id)
        if otp_record is None:
            raise HTTPException(status_code=400, detail="Handover OTP missing or expired")
        if not verify_handover_otp_hash(handover_id, req.otp, otp_record["otp_hash"]):
            attempts = await self._otp_store.record_failed_attempt(handover_id)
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
        event.verified_at = now
        event.verified_by_user_id = principal.user_id

        await self._otp_store.delete_otp(handover_id)
        await log_audit_event(
            db,
            actor_id=principal.user_id,
            action="HANDOVER_VERIFIED_OTP",
            target_id=handover_id,
            payload={"pseudonym_id": event.pseudonym_id, "batch_id": event.batch_id},
        )
        await db.commit()
        return _to_event_response(event)

    async def get_ack_view(
        self,
        db: AsyncSession,
        token: str,
    ) -> HandoverAckViewResponse:
        await set_system_rls_context(db)
        token_hash = _sha256_hex(token)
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
        token_hash = _sha256_hex(token)
        event = await db.scalar(
            select(HandoverEvent).where(HandoverEvent.ack_token_hash == token_hash)
        )
        if event is None:
            raise HTTPException(status_code=404, detail="Invalid acknowledgment link")
        _assert_pending_handover(event)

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
            audit_action = "HANDOVER_VERIFIED_ACK"
        else:
            event.status = HandoverStatus.DISPUTED.value
            event.verification_path = "ONE_TAP_DISPUTE"
            audit_action = "HANDOVER_DISPUTED"

        event.verified_at = now
        event.verified_by_user_id = f"beneficiary:{event.pseudonym_id}"
        await self._otp_store.delete_otp(event.handover_id)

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

    async def record_offline_confirm(
        self,
        db: AsyncSession,
        principal: Principal,
        req: HandoverOfflineConfirmRequest,
        *,
        auto_commit: bool = True,
    ) -> HandoverEventResponse:
        await apply_rls_context(db, principal)
        now = clock.get_now()
        sig_hash = (req.signature_hash or "").strip()
        if not sig_hash and req.signature_payload_b64:
            sig_hash = _sha256_hex(req.signature_payload_b64.strip())
        if len(sig_hash) < 8:
            raise HTTPException(
                status_code=422,
                detail="Offline canvas confirm requires signature_hash or signature_payload_b64",
            )
        if not req.audio_played_flag:
            raise HTTPException(
                status_code=422,
                detail="Offline canvas confirm requires audio_played_flag=true",
            )

        captured_at = req.captured_at_device_utc or now
        if req.handover_id:
            event = await db.scalar(
                select(HandoverEvent).where(HandoverEvent.handover_id == req.handover_id)
            )
            if event is None:
                raise HTTPException(status_code=404, detail="Handover event not found")
            _assert_pending_handover(event)
            event.status = HandoverStatus.VERIFIED_COMPLETED.value
            event.verification_path = "OFFLINE_CANVAS"
            event.signature_hash = sig_hash
            event.audio_played_flag = True
            event.captured_at_device_utc = captured_at
            event.verified_at = now
            event.verified_by_user_id = principal.user_id
            await self._otp_store.delete_otp(event.handover_id)
        else:
            if req.child_qr and req.batch_qr:
                child = await verify_qr_payload(
                    req.child_qr,
                    expected_type=QrPayloadType.CHILD_CARD,
                    db=db,
                    actor_id=principal.user_id,
                    now=now,
                    commit_on_error=auto_commit,
                )
                batch = await verify_qr_payload(
                    req.batch_qr,
                    expected_type=QrPayloadType.THR_BATCH,
                    db=db,
                    actor_id=principal.user_id,
                    now=now,
                    commit_on_error=auto_commit,
                )
                pseudonym_id = child.pseudonym_id or ""
                awc_id = child.awc_id or ""
                batch_id = batch.batch_id or ""
                item_type = batch.item_type or ""
            else:
                pseudonym_id = (req.pseudonym_id or "").strip()
                batch_id = (req.batch_id or "").strip()
                item_type = (req.item_type or "THR_RATION").strip()
                awc_id = (req.awc_id or principal.awc_id or "").strip()
                if not pseudonym_id or not batch_id:
                    raise HTTPException(
                        status_code=422,
                        detail="Offline confirm without handover_id requires child_qr+batch_qr or pseudonym_id+batch_id",
                    )

            ben = await db.scalar(
                select(Beneficiary).where(Beneficiary.pseudonym_id == pseudonym_id)
            )
            if ben is None:
                raise HTTPException(status_code=404, detail="Beneficiary not found or outside RLS scope")
            if not awc_id:
                awc_id = ben.awc_id
            elif awc_id != ben.awc_id:
                raise HTTPException(status_code=400, detail="awc_id does not match beneficiary record")

            event = HandoverEvent(
                handover_id=f"HO-{uuid4().hex[:10].upper()}",
                pseudonym_id=ben.pseudonym_id,
                awc_id=awc_id,
                aww_user_id=principal.user_id,
                batch_id=batch_id,
                item_type=item_type,
                status=HandoverStatus.VERIFIED_COMPLETED.value,
                verification_path="OFFLINE_CANVAS",
                ack_token_hash=None,
                signature_hash=sig_hash,
                audio_played_flag=True,
                captured_at_device_utc=captured_at,
                initiated_at=captured_at,
                verified_at=now,
                verified_by_user_id=principal.user_id,
            )
            db.add(event)
            await db.flush()

        await log_audit_event(
            db,
            actor_id=principal.user_id,
            action="HANDOVER_VERIFIED_OFFLINE",
            target_id=event.handover_id,
            payload={
                "pseudonym_id": event.pseudonym_id,
                "batch_id": event.batch_id,
                "signature_hash": sig_hash,
            },
        )
        if auto_commit:
            await db.commit()
        else:
            await db.flush()
        return _to_event_response(event)

    async def asha_cosign(
        self,
        db: AsyncSession,
        principal: Principal,
        req: HandoverAshaCosignRequest,
    ) -> HandoverEventResponse:
        await apply_rls_context(db, principal)
        now = clock.get_now()

        child_qr = await verify_qr_payload(
            req.child_qr,
            expected_type=QrPayloadType.CHILD_CARD,
            db=db,
            actor_id=principal.user_id,
            now=now,
        )
        batch_qr = await verify_qr_payload(
            req.batch_qr,
            expected_type=QrPayloadType.THR_BATCH,
            db=db,
            actor_id=principal.user_id,
            now=now,
        )

        event = await db.scalar(
            select(HandoverEvent).where(HandoverEvent.handover_id == req.handover_id)
        )
        if event is None:
            raise HTTPException(status_code=404, detail="Handover event not found or outside RLS scope")
        _assert_pending_handover(event)

        if (
            child_qr.pseudonym_id != event.pseudonym_id
            or child_qr.awc_id != event.awc_id
            or batch_qr.batch_id != event.batch_id
        ):
            await log_audit_event(
                db,
                actor_id=principal.user_id,
                action="QR_VERIFY_FAILED",
                target_id=event.handover_id,
                payload={
                    "reason": "ASHA co-sign QR metadata mismatch",
                    "expected_pseudonym_id": event.pseudonym_id,
                    "actual_pseudonym_id": child_qr.pseudonym_id,
                    "expected_batch_id": event.batch_id,
                    "actual_batch_id": batch_qr.batch_id,
                },
            )
            await db.commit()
            raise HTTPException(
                status_code=400,
                detail="Scanned child or batch QR does not match handover record",
            )

        event.status = HandoverStatus.VERIFIED_BY_ASHA_COSIGN.value
        event.verification_path = "ASHA_COSIGN"
        event.verified_at = now
        event.verified_by_user_id = principal.user_id
        await self._otp_store.delete_otp(event.handover_id)

        await log_audit_event(
            db,
            actor_id=principal.user_id,
            action="HANDOVER_VERIFIED_ASHA_COSIGN",
            target_id=event.handover_id,
            payload={
                "pseudonym_id": event.pseudonym_id,
                "batch_id": event.batch_id,
                "notes": req.notes,
            },
        )
        await db.commit()
        return _to_event_response(event)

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
        await apply_rls_context(db, principal)
        filters = []
        if status is not None:
            filters.append(HandoverEvent.status == status.value)
        if pseudonym_id:
            filters.append(HandoverEvent.pseudonym_id == pseudonym_id.strip())
        if awc_id:
            filters.append(HandoverEvent.awc_id == awc_id.strip())

        total = int(
            (
                await db.scalar(
                    select(func.count(HandoverEvent.handover_id)).where(*filters)
                )
            )
            or 0
        )
        rows = (
            await db.scalars(
                select(HandoverEvent)
                .where(*filters)
                .order_by(HandoverEvent.initiated_at.desc())
                .limit(limit)
                .offset(offset)
            )
        ).all()

        return HandoverListResponse(
            items=[_to_event_response(row) for row in rows],
            total=total,
            limit=limit,
            offset=offset,
        )
