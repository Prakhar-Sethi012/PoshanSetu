from __future__ import annotations

from uuid import uuid4

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.handovers.models import ChildQrCard, QrBatch
from app.handovers.qr import (
    is_yymm_expired,
    sign_child_card_qr,
    sign_thr_batch_qr,
    validate_yymm,
)
from app.handovers.schemas import (
    QrBatchSignRequest,
    QrBatchSignResponse,
    QrChildCardSignRequest,
    QrChildCardSignResponse,
)
from app.identity.lgd_registry import resolve_awc_hierarchy
from app.identity.models import Beneficiary
from app.shared import clock
from app.shared.audit_stub import log_audit_event
from app.shared.auth_stub import Principal, apply_rls_context
from app.shared.enums import Role


class QrService:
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

        lgd = await resolve_awc_hierarchy(db, awc_id)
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
        now = clock.get_now()
        ben = await db.scalar(
            select(Beneficiary).where(Beneficiary.pseudonym_id == req.pseudonym_id)
        )
        if ben is None:
            raise HTTPException(status_code=404, detail="Beneficiary not found or outside RLS scope")
        awc_id = (req.awc_id or ben.awc_id).strip()
        if awc_id != ben.awc_id:
            raise HTTPException(status_code=400, detail="awc_id does not match beneficiary's AWC")

        existing_cards = (
            await db.scalars(
                select(ChildQrCard)
                .where(ChildQrCard.pseudonym_id == ben.pseudonym_id)
                .order_by(ChildQrCard.card_version.desc())
            )
        ).all()
        active_cards = [c for c in existing_cards if c.status == "ACTIVE"]

        if not req.reissue and active_cards and active_cards[0].awc_id == awc_id:
            active_card = active_cards[0]
            qr_payload, sig8 = sign_child_card_qr(
                ben.pseudonym_id, awc_id, card_version=active_card.card_version
            )
            return QrChildCardSignResponse(
                card_id=active_card.card_id,
                pseudonym_id=ben.pseudonym_id,
                awc_id=awc_id,
                card_version=active_card.card_version,
                status=active_card.status,
                qr_sig8=sig8,
                qr_payload=qr_payload,
            )

        revoked_ids: list[str] = []
        revoke_reason = (req.reason or ("CARD_REISSUE" if req.reissue else "AWC_CHANGED")).strip()
        for prev in active_cards:
            prev.status = "REVOKED_LOST"
            prev.revoked_reason = revoke_reason
            prev.revoked_at = now
            revoked_ids.append(prev.card_id)
            await log_audit_event(
                db,
                actor_id=principal.user_id,
                action="CHILD_QR_REVOKED",
                target_id=prev.card_id,
                payload={
                    "pseudonym_id": ben.pseudonym_id,
                    "awc_id": prev.awc_id,
                    "card_version": prev.card_version,
                    "reason": revoke_reason,
                },
            )

        next_version = (existing_cards[0].card_version + 1) if existing_cards else 1
        qr_payload, sig8 = sign_child_card_qr(ben.pseudonym_id, awc_id, card_version=next_version)
        card = ChildQrCard(
            card_id=f"CQR-{uuid4().hex[:10].upper()}",
            pseudonym_id=ben.pseudonym_id,
            awc_id=awc_id,
            card_version=next_version,
            qr_sig8=sig8,
            status="ACTIVE",
            revoked_reason=None,
            issued_by=principal.user_id,
            issued_at=now,
            revoked_at=None,
        )
        db.add(card)
        await db.flush()
        await log_audit_event(
            db,
            actor_id=principal.user_id,
            action="CHILD_QR_ISSUED",
            target_id=card.card_id,
            payload={
                "pseudonym_id": ben.pseudonym_id,
                "awc_id": awc_id,
                "card_version": next_version,
                "reissue": req.reissue,
                "revoked_card_ids": revoked_ids,
            },
        )
        await db.commit()
        return QrChildCardSignResponse(
            card_id=card.card_id,
            pseudonym_id=ben.pseudonym_id,
            awc_id=awc_id,
            card_version=card.card_version,
            status=card.status,
            qr_sig8=sig8,
            qr_payload=qr_payload,
        )
