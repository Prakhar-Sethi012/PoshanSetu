from __future__ import annotations

from datetime import timedelta
import hashlib
import secrets

from fastapi import HTTPException
from sqlalchemy import case, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.otp_store import send_otp_sms
from app.cases.models import CaseRecord
from app.cdpo.models import AwcDirectory
from app.core.config import get_settings
from app.identity.crypto import decrypt_pii
from app.handovers.models import (
    ChildQrCard,
    HandoverAnticollusionAlert,
    HandoverEvent,
)
from app.handovers.otp_store import HandoverOtpStore
from app.handovers.qr import verify_qr_payload
from app.handovers.schemas import (
    AntiCollusionIndicatorSchema,
    BeneficiaryAckRecordSchema,
    HandoverAshaCosignRequest,
    HandoverEventResponse,
    HandoverInitiateRequest,
    HandoverInitiateResponse,
    HandoverKpiResponse,
    HandoverListResponse,
    HandoverOfflineConfirmRequest,
    StockMovementRecordSchema,
)
from app.identity.models import Beneficiary, GuardianContact
from app.shared import clock
from app.shared.audit_stub import log_audit_event
from app.shared.auth_stub import Principal, apply_rls_context, set_system_rls_context
from app.shared.enums import HandoverStatus, QrPayloadType, Role, UrgencyTier
from app.shared.notification_dto import NotificationRequestDTO, SafeTemplateVars
from app.shared.notify_stub import NotificationDispatcherProtocol
from uuid import uuid4

from app.handovers.otp_store import hash_handover_otp
from app.stock.models import StockLedgerEntry

TERMINAL_HANDOVER_STATUSES: frozenset[str] = frozenset(
    {
        HandoverStatus.VERIFIED_COMPLETED.value,
        HandoverStatus.VERIFIED_BY_ASHA_COSIGN.value,
        HandoverStatus.DISPUTED.value,
        HandoverStatus.EXPIRED_UNCONFIRMED.value,
    }
)


def sha256_hex(raw: str) -> str:
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def is_demo_mock_sms() -> bool:
    settings = get_settings()
    return settings.env == "demo" and settings.mock_sms


_NO_QR_MARKER_PREFIX = "NO_QR:"
_DEFAULT_STOCK_LOT = "THR-DEFAULT"
_OFFLINE_NO_QR_DETAIL = (
    "Offline canvas confirmation requires scanning the child's unique QR card. "
    "Complete this handover via Mother 4-digit OTP, Mother 1-tap SMS link, or ASHA QR Co-Sign."
)


def encode_no_qr_marker(reason: str | None) -> str | None:
    if not reason:
        return None
    return f"{_NO_QR_MARKER_PREFIX}{reason}"


def decode_qr_metadata(event: HandoverEvent) -> tuple[bool, str | None, bool]:
    if not event.child_qr_present:
        reason = event.no_qr_reason
        if not reason and (event.signature_hash or "").startswith(_NO_QR_MARKER_PREFIX):
            reason = (event.signature_hash or "")[len(_NO_QR_MARKER_PREFIX) :] or None
        reissue = reason in {"CARD_LOST", "NOT_ISSUED_YET"}
        return False, reason, reissue
    marker = event.signature_hash or ""
    if marker.startswith(_NO_QR_MARKER_PREFIX):
        reason = event.no_qr_reason or marker[len(_NO_QR_MARKER_PREFIX) :] or None
        reissue = reason in {"CARD_LOST", "NOT_ISSUED_YET"}
        return False, reason, reissue
    return True, None, False


def _derive_ack_fields(event: HandoverEvent) -> tuple[str, str]:
    if event.acknowledgement_method and event.assurance_level:
        return event.acknowledgement_method, event.assurance_level
    vp = event.verification_path or ""
    if vp == "ASHA_COSIGN":
        return "INDEPENDENT_ASHA_CORROBORATION", "MEDIUM_ASHA_CORROBORATION"
    if vp == "OFFLINE_CANVAS":
        return "OFFLINE_CANVAS_LOW_ASSURANCE", "LOW_OFFLINE_CANVAS"
    if vp in {"ONE_TAP_ACK", "ONE_TAP_DISPUTE"}:
        return "ONE_TAP_SMS", "HIGH_ONE_TAP_SMS"
    if vp == "OTP":
        return "MOTHER_OTP", "HIGH_MOTHER_OTP"
    return "PENDING", "NONE"


def allowed_verification_paths_for(child_qr_present: bool) -> list[str]:
    if child_qr_present:
        return ["MOTHER_OTP", "ONE_TAP_SMS", "OFFLINE_CANVAS", "ASHA_COSIGN"]
    return ["MOTHER_OTP", "ONE_TAP_SMS", "ASHA_COSIGN"]


def to_event_response(event: HandoverEvent) -> HandoverEventResponse:
    child_qr_present, no_qr_reason, qr_reissue_recommended = decode_qr_metadata(event)
    ack_method, assurance = _derive_ack_fields(event)
    ack_device = event.asha_device_id if event.verification_path == "ASHA_COSIGN" else None
    stock_rec = StockMovementRecordSchema(
        handover_id=event.handover_id,
        awc_id=event.awc_id,
        batch_id=event.batch_id,
        item_type=event.item_type,
        deducted_by_user_id=event.aww_user_id,
        device_id=event.aww_device_id,
        deducted_at=event.initiated_at,
    )
    ack_rec = BeneficiaryAckRecordSchema(
        acknowledged=event.verified_at is not None,
        acknowledgement_method=ack_method,
        assurance_level=assurance,
        verified_by_user_id=event.verified_by_user_id,
        device_id=ack_device,
        acknowledged_at=event.verified_at,
    )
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
        child_qr_present=child_qr_present,
        no_qr_reason=no_qr_reason,
        qr_reissue_recommended=qr_reissue_recommended,
        allowed_verification_paths=allowed_verification_paths_for(child_qr_present),
        flagged_for_review=bool(event.flagged_for_review),
        aww_device_id=event.aww_device_id,
        asha_user_id=event.asha_user_id,
        asha_device_id=event.asha_device_id,
        cosigned_at=event.cosigned_at,
        acknowledgement_method=ack_method,
        assurance_level=assurance,
        dispatched_stock_moved=bool(event.dispatched_stock_moved),
        stock_movement_record=stock_rec,
        beneficiary_ack_record=ack_rec,
    )


async def _assert_child_qr_active(
    db: AsyncSession,
    *,
    pseudonym_id: str,
    qr_sig8: str,
    card_version: int | None,
    actor_id: str,
) -> None:
    cards = (
        await db.scalars(
            select(ChildQrCard).where(ChildQrCard.pseudonym_id == pseudonym_id)
        )
    ).all()
    if not cards:
        return
    matched = [c for c in cards if c.qr_sig8.upper() == qr_sig8.upper()]
    revoked_match = any(c.status != "ACTIVE" for c in matched)
    active_versions = [c.card_version for c in cards if c.status == "ACTIVE"]
    superseded_legacy = (
        not matched
        and card_version is not None
        and active_versions
        and card_version < max(active_versions)
    )
    if revoked_match or superseded_legacy:
        await log_audit_event(
            db,
            actor_id=actor_id,
            action="QR_CARD_REVOKED_ATTEMPT",
            target_id=pseudonym_id,
            payload={
                "qr_sig8": qr_sig8,
                "card_version": card_version,
                "active_versions": active_versions,
            },
        )
        await db.commit()
        raise HTTPException(
            status_code=409,
            detail="Child QR card has been revoked; scan active replacement or use No-QR fallback",
            headers={"X-Error-Code": "QR_CARD_REVOKED"},
        )


async def _maybe_deduct_thr_stock(
    db: AsyncSession,
    *,
    awc_id: str,
    handover_id: str,
    actor_id: str,
    now,
) -> bool:
    """Deduct 1 THR unit if AWC has initialized THR stock with positive balance; never blocks handovers."""
    existing = await db.scalar(
        select(StockLedgerEntry).where(
            StockLedgerEntry.ref_handover_id == handover_id,
            StockLedgerEntry.txn_type == "HANDOVER_DEDUCT",
        )
    )
    if existing is not None:
        return True
    latest = await db.scalar(
        select(StockLedgerEntry)
        .where(
            StockLedgerEntry.scope_type == "AWC",
            StockLedgerEntry.scope_id == awc_id,
            StockLedgerEntry.item_type == "THR",
        )
        .order_by(StockLedgerEntry.recorded_at.desc(), StockLedgerEntry.entry_id.desc())
        .limit(1)
    )
    if latest is None or latest.balance_after <= 0:
        return False
    db.add(
        StockLedgerEntry(
            entry_id=f"STK-{uuid4().hex[:12].upper()}",
            scope_type="AWC",
            scope_id=awc_id,
            item_type="THR",
            txn_type="HANDOVER_DEDUCT",
            delta_units=-1,
            balance_after=latest.balance_after - 1,
            ref_handover_id=handover_id,
            notes=f"Auto-deducted for handover {handover_id}",
            recorded_by=actor_id,
            recorded_at=now,
        )
    )
    return True


def assert_pending_handover(event: HandoverEvent) -> None:
    if event.status != HandoverStatus.PENDING_BENEFICIARY_ACK.value:
        raise HTTPException(
            status_code=409,
            detail=f"Handover {event.handover_id} is already in terminal state {event.status}",
        )


class HandoverLedgerService:
    def __init__(
        self,
        otp_store: HandoverOtpStore,
        notifier: NotificationDispatcherProtocol,
    ) -> None:
        self._otp_store = otp_store
        self._notifier = notifier

    async def initiate_handover(
        self,
        db: AsyncSession,
        principal: Principal,
        req: HandoverInitiateRequest,
        *,
        device_id: str | None = None,
    ) -> HandoverInitiateResponse:
        await apply_rls_context(db, principal)
        now = clock.get_now()

        verified_child_awc: str | None = None
        if req.child_qr_present:
            assert req.child_qr_payload is not None
            child_qr = await verify_qr_payload(
                req.child_qr_payload,
                expected_type=QrPayloadType.CHILD_CARD,
                db=db,
                actor_id=principal.user_id,
                now=now,
            )
            if child_qr.pseudonym_id != req.pseudonym_id:
                await log_audit_event(
                    db,
                    actor_id=principal.user_id,
                    action="QR_VERIFY_FAILED",
                    target_id=req.pseudonym_id,
                    payload={
                        "reason": "Child QR pseudonym mismatch",
                        "expected_pseudonym_id": req.pseudonym_id,
                        "actual_pseudonym_id": child_qr.pseudonym_id,
                    },
                )
                await db.commit()
                raise HTTPException(
                    status_code=400,
                    detail="Scanned Child QR does not match requested pseudonym_id",
                )
            await _assert_child_qr_active(
                db,
                pseudonym_id=req.pseudonym_id,
                qr_sig8=child_qr.sig8,
                card_version=child_qr.card_version,
                actor_id=principal.user_id,
            )
            verified_child_awc = child_qr.awc_id

        ben = await db.scalar(
            select(Beneficiary).where(Beneficiary.pseudonym_id == req.pseudonym_id)
        )
        if ben is None:
            # Distinguish missing ID (404) from cross-centre beneficiary access (403).
            if principal.role == Role.AWW and principal.awc_id:
                await set_system_rls_context(db)
                other_ben = await db.scalar(
                    select(Beneficiary).where(
                        Beneficiary.pseudonym_id == req.pseudonym_id,
                        Beneficiary.deleted_at.is_(None),
                    )
                )
                await apply_rls_context(db, principal)
                if other_ben is not None and other_ben.awc_id != principal.awc_id:
                    raise HTTPException(
                        status_code=403,
                        detail=f"This child is registered at {other_ben.awc_id}, not your assigned centre ({principal.awc_id}).",
                    )
            raise HTTPException(status_code=404, detail="Beneficiary not found or outside RLS scope")
        if principal.role == Role.AWW and principal.awc_id and principal.awc_id != ben.awc_id:
            raise HTTPException(
                status_code=403,
                detail=f"This child is registered at {ben.awc_id}, not your assigned centre ({principal.awc_id}).",
            )
        if ben.awc_id != req.awc_id or (
            verified_child_awc is not None and verified_child_awc != ben.awc_id
        ):
            raise HTTPException(status_code=400, detail="Child AWC does not match beneficiary record")

        if ben.beneficiary_type == "CHILD":
            today_d = now.date()
            age_months = (
                (today_d.year - ben.dob.year) * 12
                + (today_d.month - ben.dob.month)
                - (1 if today_d.day < ben.dob.day else 0)
            )
            if age_months < 6:
                raise HTTPException(
                    status_code=422,
                    detail="Infants under 6 months are exclusively breastfed — give Take-Home Ration to the Lactating Mother instead.",
                )
            if age_months >= 36:
                sam_or_mam_case = await db.scalar(
                    select(CaseRecord.case_id)
                    .where(
                        CaseRecord.pseudonym_id == ben.pseudonym_id,
                        or_(
                            CaseRecord.tier1_primary_flag.like("SAM%"),
                            CaseRecord.tier1_primary_flag.like("MAM%"),
                        ),
                        ~CaseRecord.status.like("CLOSED_%"),
                    )
                    .limit(1)
                )
                if sam_or_mam_case is None:
                    raise HTTPException(
                        status_code=422,
                        detail="Normal children aged 3–6 years receive daily hot cooked meals and snacks via Daily Track, not Take-Home Ration.",
                    )

        handover_id = f"HO-{uuid4().hex[:10].upper()}"
        otp_code = f"{secrets.randbelow(10000):04d}"
        ack_token = secrets.token_urlsafe(24)

        await set_system_rls_context(db)
        contact_for_otp = await db.scalar(
            select(GuardianContact).where(GuardianContact.pseudonym_id == ben.pseudonym_id)
        )
        phone_for_otp = decrypt_pii(contact_for_otp.phone_enc) if contact_for_otp is not None else None
        awc_row = await db.scalar(
            select(AwcDirectory).where(AwcDirectory.awc_id == ben.awc_id)
        )
        requested_by_awc = (
            f"{awc_row.awc_name} ({ben.awc_id})"
            if awc_row is not None and awc_row.awc_name
            else ben.awc_id
        )
        await apply_rls_context(db, principal)

        await self._otp_store.set_otp(
            handover_id,
            hash_handover_otp(handover_id, otp_code),
            db=db,
            beneficiary_id=ben.pseudonym_id,
            target_phone=phone_for_otp,
            code=otp_code,
            requested_by_awc=requested_by_awc,
        )
        await send_otp_sms(phone_for_otp, otp_code, "HANDOVER_CONFIRM")

        captured_at = req.captured_at_device_utc or now
        stock_lot = (req.batch_id or "").strip() or _DEFAULT_STOCK_LOT
        signature_marker = None if req.child_qr_present else encode_no_qr_marker(req.no_qr_reason)
        aww_device = (device_id or req.device_id or "").strip() or None

        event = HandoverEvent(
            handover_id=handover_id,
            pseudonym_id=ben.pseudonym_id,
            awc_id=ben.awc_id,
            aww_user_id=principal.user_id,
            batch_id=stock_lot,
            item_type=req.item_type.strip(),
            status=HandoverStatus.PENDING_BENEFICIARY_ACK.value,
            verification_path=None,
            ack_token_hash=sha256_hex(ack_token),
            signature_hash=signature_marker,
            audio_played_flag=req.audio_played_flag,
            captured_at_device_utc=captured_at,
            initiated_at=now,
            verified_at=None,
            verified_by_user_id=None,
            child_qr_present=req.child_qr_present,
            no_qr_reason=req.no_qr_reason,
            aww_device_id=aww_device,
            acknowledgement_method="PENDING",
            assurance_level="NONE",
            flagged_for_review=False,
            dispatched_stock_moved=True,
        )
        db.add(event)
        await db.flush()
        await _maybe_deduct_thr_stock(
            db,
            awc_id=event.awc_id,
            handover_id=event.handover_id,
            actor_id=principal.user_id,
            now=now,
        )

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
                "child_qr_present": req.child_qr_present,
                "no_qr_reason": req.no_qr_reason,
                "qr_reissue_recommended": req.no_qr_reason in {"CARD_LOST", "NOT_ISSUED_YET"},
            },
        )
        await db.commit()

        show_debug = is_demo_mock_sms()
        return HandoverInitiateResponse(
            **to_event_response(event).model_dump(),
            debug_otp=otp_code if show_debug else None,
            debug_ack_token=ack_token if show_debug else None,
        )

    async def get_kpi(
        self,
        db: AsyncSession,
        principal: Principal,
    ) -> HandoverKpiResponse:
        await apply_rls_context(db, principal)
        now = clock.get_now()
        cutoff_30d = now - timedelta(days=30)

        stmt = select(
            func.coalesce(
                func.sum(
                    case(
                        (
                            HandoverEvent.status.in_(
                                [
                                    HandoverStatus.VERIFIED_COMPLETED.value,
                                    HandoverStatus.VERIFIED_BY_ASHA_COSIGN.value,
                                    HandoverStatus.FALLBACK_COMPLETED.value,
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
            func.coalesce(
                func.sum(
                    case(
                        (
                            or_(
                                HandoverEvent.flagged_for_review.is_(True),
                                HandoverEvent.status == HandoverStatus.FLAGGED_FOR_REVIEW.value,
                            ),
                            1,
                        ),
                        else_=0,
                    )
                ),
                0,
            ).label("flagged_count"),
            func.coalesce(
                func.sum(
                    case(
                        (HandoverEvent.status == HandoverStatus.FALLBACK_COMPLETED.value, 1),
                        else_=0,
                    )
                ),
                0,
            ).label("fallback_count"),
            func.coalesce(
                func.sum(
                    case(
                        (HandoverEvent.verification_path == "OFFLINE_CANVAS", 1),
                        else_=0,
                    )
                ),
                0,
            ).label("low_canvas_count"),
            func.count(HandoverEvent.handover_id).label("total"),
            func.coalesce(
                func.sum(
                    case(
                        (
                            or_(
                                HandoverEvent.child_qr_present.is_(False),
                                HandoverEvent.signature_hash.like(f"{_NO_QR_MARKER_PREFIX}%"),
                            ),
                            1,
                        ),
                        else_=0,
                    )
                ),
                0,
            ).label("no_qr_total"),
        )
        row = (await db.execute(stmt)).one()

        awc_30d_rows = (
            await db.execute(
                select(
                    HandoverEvent.awc_id,
                    func.count(HandoverEvent.handover_id).label("tot_30d"),
                    func.coalesce(
                        func.sum(
                            case(
                                (
                                    or_(
                                        HandoverEvent.child_qr_present.is_(False),
                                        HandoverEvent.signature_hash.like(f"{_NO_QR_MARKER_PREFIX}%"),
                                    ),
                                    1,
                                ),
                                else_=0,
                            )
                        ),
                        0,
                    ).label("no_qr_30d"),
                )
                .where(HandoverEvent.initiated_at >= cutoff_30d)
                .group_by(HandoverEvent.awc_id)
            )
        ).all()

        recent_total = sum(int(r.tot_30d or 0) for r in awc_30d_rows)
        recent_no_qr = sum(int(r.no_qr_30d or 0) for r in awc_30d_rows)
        no_qr_rate_pct = round((recent_no_qr / recent_total) * 100.0, 2) if recent_total > 0 else 0.0
        no_qr_anomaly_alert = any(
            int(r.tot_30d or 0) >= 5 and ((int(r.no_qr_30d or 0) / int(r.tot_30d)) * 100.0) > 20.0
            for r in awc_30d_rows
        )

        # Scope anti-collusion alerts dynamically via caller's RLS-filtered AWC/handover set
        scoped_awcs = [r.awc_id for r in awc_30d_rows if r.awc_id]
        indicators: list[AntiCollusionIndicatorSchema] = []
        if scoped_awcs:
            alert_rows = (
                await db.scalars(
                    select(HandoverAnticollusionAlert)
                    .where(
                        HandoverAnticollusionAlert.awc_id.in_(scoped_awcs),
                        HandoverAnticollusionAlert.status == "OPEN",
                    )
                    .order_by(HandoverAnticollusionAlert.created_at.desc())
                    .limit(50)
                )
            ).all()
            for alert in alert_rows:
                det = alert.details_json or {}
                indicators.append(
                    AntiCollusionIndicatorSchema(
                        indicator=alert.indicator_code,
                        severity="HIGH" if alert.severity == "HIGH" else "MEDIUM",
                        action=str(det.get("action") or "SUPERVISOR_REVIEW"),
                        detail=str(det.get("detail")) if det.get("detail") else None,
                        subject_id=alert.pseudonym_id or alert.aww_user_id or alert.awc_id,
                        value=float(det["value"]) if det.get("value") is not None else None,
                    )
                )

        if no_qr_anomaly_alert and not any(
            ind.indicator == "QR_LESS_RATE_EXCEEDED" for ind in indicators
        ):
            indicators.append(
                AntiCollusionIndicatorSchema(
                    indicator="QR_LESS_RATE_EXCEEDED",
                    severity="HIGH",
                    action="SUPERVISOR_ALERT",
                    detail=f"30-day QR-less handover rate {no_qr_rate_pct}% exceeds 20% threshold",
                    value=no_qr_rate_pct,
                )
            )

        return HandoverKpiResponse(
            verified_deliveries=int(row.verified or 0),
            pending_ack=int(row.pending or 0),
            disputed=int(row.disputed or 0),
            expired_unconfirmed=int(row.expired or 0),
            total_handovers=int(row.total or 0),
            no_qr_handovers=int(row.no_qr_total or 0),
            no_qr_rate_pct=no_qr_rate_pct,
            no_qr_anomaly_alert=no_qr_anomaly_alert,
            flagged_for_review_count=int(row.flagged_count or 0),
            fallback_completed_count=int(row.fallback_count or 0),
            low_assurance_canvas_count=int(row.low_canvas_count or 0),
            anti_collusion_indicators=indicators,
        )

    async def record_offline_confirm(
        self,
        db: AsyncSession,
        principal: Principal,
        req: HandoverOfflineConfirmRequest,
        *,
        auto_commit: bool = True,
        device_id: str | None = None,
    ) -> HandoverEventResponse:
        await apply_rls_context(db, principal)
        now = clock.get_now()

        if not req.child_qr_present:
            raise HTTPException(status_code=409, detail=_OFFLINE_NO_QR_DETAIL)

        sig_hash = (req.signature_hash or "").strip()
        if not sig_hash and req.signature_payload_b64:
            sig_hash = sha256_hex(req.signature_payload_b64.strip())

        captured_at = req.captured_at_device_utc or now
        if req.handover_id:
            event = await db.scalar(
                select(HandoverEvent).where(HandoverEvent.handover_id == req.handover_id)
            )
            if event is None:
                raise HTTPException(status_code=404, detail="Handover event not found")
            assert_pending_handover(event)

            init_qr_present, _, _ = decode_qr_metadata(event)
            supplied_qr = (req.child_qr_payload or "").strip()
            if not init_qr_present and not supplied_qr:
                raise HTTPException(status_code=409, detail=_OFFLINE_NO_QR_DETAIL)

            if supplied_qr:
                verified_child = await verify_qr_payload(
                    supplied_qr,
                    expected_type=QrPayloadType.CHILD_CARD,
                    db=db,
                    actor_id=principal.user_id,
                    now=now,
                    commit_on_error=auto_commit,
                )
                if (
                    verified_child.pseudonym_id != event.pseudonym_id
                    or verified_child.awc_id != event.awc_id
                ):
                    await log_audit_event(
                        db,
                        actor_id=principal.user_id,
                        action="QR_VERIFY_FAILED",
                        target_id=event.handover_id,
                        payload={
                            "reason": "Offline confirm child QR mismatch",
                            "expected_pseudonym_id": event.pseudonym_id,
                            "actual_pseudonym_id": verified_child.pseudonym_id,
                        },
                    )
                    if auto_commit:
                        await db.commit()
                    raise HTTPException(
                        status_code=400,
                        detail="Scanned child QR does not match handover record",
                    )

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

            event.status = HandoverStatus.VERIFIED_COMPLETED.value
            event.verification_path = "OFFLINE_CANVAS"
            event.signature_hash = sig_hash
            event.audio_played_flag = True
            event.captured_at_device_utc = captured_at
            event.verified_at = now
            event.verified_by_user_id = principal.user_id
            event.child_qr_present = True
            event.no_qr_reason = None
            event.acknowledgement_method = "OFFLINE_CANVAS_LOW_ASSURANCE"
            event.assurance_level = "LOW_OFFLINE_CANVAS"
            event.dispatched_stock_moved = True
            await _maybe_deduct_thr_stock(
                db,
                awc_id=event.awc_id,
                handover_id=event.handover_id,
                actor_id=principal.user_id,
                now=now,
            )
            if device_id or req.device_id:
                event.aww_device_id = (device_id or req.device_id or "").strip() or event.aww_device_id
            await self._otp_store.delete_otp(event.handover_id, db=db)
        else:
            supplied_qr = (req.child_qr_payload or "").strip()
            if not supplied_qr:
                raise HTTPException(
                    status_code=422,
                    detail="Offline confirm without handover_id requires child_qr_payload",
                )
            child = await verify_qr_payload(
                supplied_qr,
                expected_type=QrPayloadType.CHILD_CARD,
                db=db,
                actor_id=principal.user_id,
                now=now,
                commit_on_error=auto_commit,
            )
            if req.pseudonym_id and req.pseudonym_id.strip() != child.pseudonym_id:
                await log_audit_event(
                    db,
                    actor_id=principal.user_id,
                    action="QR_VERIFY_FAILED",
                    target_id=req.pseudonym_id.strip(),
                    payload={
                        "reason": "Offline confirm child QR pseudonym mismatch",
                        "expected_pseudonym_id": req.pseudonym_id.strip(),
                        "actual_pseudonym_id": child.pseudonym_id,
                    },
                )
                if auto_commit:
                    await db.commit()
                raise HTTPException(
                    status_code=400,
                    detail="Scanned child QR does not match requested pseudonym_id",
                )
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

            pseudonym_id = child.pseudonym_id or ""
            awc_id = (req.awc_id or child.awc_id or "").strip()
            batch_id = (req.batch_id or "").strip() or _DEFAULT_STOCK_LOT
            item_type = (req.item_type or "THR_ENERGIZED_MIX").strip()

            ben = await db.scalar(
                select(Beneficiary).where(Beneficiary.pseudonym_id == pseudonym_id)
            )
            if ben is None:
                raise HTTPException(status_code=404, detail="Beneficiary not found or outside RLS scope")
            if awc_id != ben.awc_id or child.awc_id != ben.awc_id:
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
                child_qr_present=True,
                no_qr_reason=None,
                aww_device_id=(device_id or req.device_id or "").strip() or None,
                acknowledgement_method="OFFLINE_CANVAS_LOW_ASSURANCE",
                assurance_level="LOW_OFFLINE_CANVAS",
                flagged_for_review=False,
                dispatched_stock_moved=True,
            )
            db.add(event)
            await db.flush()
            await _maybe_deduct_thr_stock(
                db,
                awc_id=event.awc_id,
                handover_id=event.handover_id,
                actor_id=principal.user_id,
                now=now,
            )

        await log_audit_event(
            db,
            actor_id=principal.user_id,
            action="HANDOVER_VERIFIED_OFFLINE",
            target_id=event.handover_id,
            payload={
                "pseudonym_id": event.pseudonym_id,
                "batch_id": event.batch_id,
                "signature_hash": sig_hash,
                "child_qr_present": True,
            },
        )
        if auto_commit:
            await db.commit()
        else:
            await db.flush()
        return to_event_response(event)

    async def asha_cosign(
        self,
        db: AsyncSession,
        principal: Principal,
        req: HandoverAshaCosignRequest,
        *,
        device_id: str | None = None,
    ) -> HandoverEventResponse:
        await apply_rls_context(db, principal)
        now = clock.get_now()

        event = await db.scalar(
            select(HandoverEvent).where(HandoverEvent.handover_id == req.handover_id)
        )
        if event is None:
            raise HTTPException(status_code=404, detail="Handover event not found or outside RLS scope")
        assert_pending_handover(event)

        effective_asha_device = (device_id or req.device_id or "").strip() or None
        if (
            effective_asha_device
            and event.aww_device_id
            and effective_asha_device.lower() == event.aww_device_id.strip().lower()
        ):
            event.flagged_for_review = True
            alert = HandoverAnticollusionAlert(
                alert_id=f"HCA-{uuid4().hex[:10].upper()}",
                handover_id=event.handover_id,
                aww_user_id=event.aww_user_id,
                pseudonym_id=event.pseudonym_id,
                awc_id=event.awc_id,
                indicator_code="SAME_DEVICE_FALLBACK_CONCENTRATION",
                severity="HIGH",
                details_json={
                    "action": "DEVICE_RISK_FLAG",
                    "detail": "ASHA co-sign attempted from the same device_id used by AWW to initiate handover",
                    "aww_device_id": event.aww_device_id,
                    "asha_device_id": effective_asha_device,
                },
                status="OPEN",
                created_at=now,
            )
            db.add(alert)
            await log_audit_event(
                db,
                actor_id=principal.user_id,
                action="HANDOVER_SAME_DEVICE_COLLUSION_BLOCKED",
                target_id=event.handover_id,
                payload={
                    "alert_id": alert.alert_id,
                    "aww_user_id": event.aww_user_id,
                    "asha_user_id": principal.user_id,
                    "device_id": effective_asha_device,
                },
            )
            await db.commit()
            raise HTTPException(
                status_code=409,
                detail="ASHA co-sign must come from ASHA's own authenticated device, not the initiating AWW's device.",
                headers={"X-Error-Code": "SAME_DEVICE_COLLUSION"},
            )

        if req.child_qr_present:
            assert req.child_qr_payload is not None
            child_qr = await verify_qr_payload(
                req.child_qr_payload,
                expected_type=QrPayloadType.CHILD_CARD,
                db=db,
                actor_id=principal.user_id,
                now=now,
            )
            if child_qr.pseudonym_id != event.pseudonym_id or child_qr.awc_id != event.awc_id:
                await log_audit_event(
                    db,
                    actor_id=principal.user_id,
                    action="QR_VERIFY_FAILED",
                    target_id=event.handover_id,
                    payload={
                        "reason": "ASHA co-sign child QR metadata mismatch",
                        "expected_pseudonym_id": event.pseudonym_id,
                        "actual_pseudonym_id": child_qr.pseudonym_id,
                        "expected_awc_id": event.awc_id,
                        "actual_awc_id": child_qr.awc_id,
                    },
                )
                await db.commit()
                raise HTTPException(
                    status_code=400,
                    detail="Scanned child QR does not match handover record",
                )
        elif not (event.signature_hash or "").startswith(_NO_QR_MARKER_PREFIX):
            event.signature_hash = encode_no_qr_marker(req.no_qr_reason)

        event.status = HandoverStatus.VERIFIED_BY_ASHA_COSIGN.value
        event.verification_path = "ASHA_COSIGN"
        event.verified_at = now
        event.verified_by_user_id = principal.user_id
        event.asha_user_id = principal.user_id
        event.asha_device_id = effective_asha_device
        event.cosigned_at = now
        event.acknowledgement_method = "INDEPENDENT_ASHA_CORROBORATION"
        event.assurance_level = "MEDIUM_ASHA_CORROBORATION"
        event.child_qr_present = req.child_qr_present
        event.no_qr_reason = req.no_qr_reason
        await self._otp_store.delete_otp(event.handover_id, db=db)

        await log_audit_event(
            db,
            actor_id=principal.user_id,
            action="HANDOVER_VERIFIED_ASHA_COSIGN",
            target_id=event.handover_id,
            payload={
                "pseudonym_id": event.pseudonym_id,
                "batch_id": event.batch_id,
                "child_qr_present": req.child_qr_present,
                "no_qr_reason": req.no_qr_reason,
                "asha_device_id": effective_asha_device,
                "notes": req.notes,
            },
        )
        await db.commit()
        return to_event_response(event)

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
        if principal.role == Role.AWW:
            filters.append(HandoverEvent.awc_id == (principal.awc_id or ""))
        elif principal.role == Role.ASHA:
            filters.append(
                HandoverEvent.pseudonym_id.in_(
                    select(Beneficiary.pseudonym_id).where(
                        Beneficiary.village_lgd_code == (principal.village_lgd_code or "")
                    )
                )
            )
        elif principal.role == Role.SUPERVISOR:
            filters.append(
                HandoverEvent.pseudonym_id.in_(
                    select(Beneficiary.pseudonym_id).where(
                        Beneficiary.sector_id == (principal.sector_id or "")
                    )
                )
            )
        elif principal.role == Role.CDPO:
            filters.append(
                HandoverEvent.pseudonym_id.in_(
                    select(Beneficiary.pseudonym_id).where(
                        Beneficiary.block_id == (principal.block_id or "")
                    )
                )
            )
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
            items=[to_event_response(row) for row in rows],
            total=total,
            limit=limit,
            offset=offset,
        )
