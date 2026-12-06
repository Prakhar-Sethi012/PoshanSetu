from dataclasses import dataclass
from datetime import datetime
import hashlib
import hmac
import re
from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.shared import clock
from app.shared.audit_stub import log_audit_event
from app.shared.enums import QrPayloadType

_YYMM_RE = re.compile(r"^\d{4}$")
_CHILD_VERSION_RE = re.compile(r"^v([1-9]\d*)$")


@dataclass(frozen=True)
class VerifiedQrPayload:
    qr_type: QrPayloadType
    sig8: str
    raw_payload: str
    pseudonym_id: str | None = None
    awc_id: str | None = None
    batch_id: str | None = None
    item_type: str | None = None
    exp_yymm: str | None = None
    case_id: str | None = None
    card_version: int | None = None


def _get_qr_secret() -> bytes:
    return get_settings().qr_hmac_secret.encode("utf-8")


def _validate_token_part(value: str, field_name: str) -> str:
    cleaned = value.strip()
    if not cleaned or ":" in cleaned:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid {field_name}: must be non-empty and cannot contain ':'",
        )
    return cleaned


def validate_yymm(exp_yymm: str) -> tuple[int, int]:
    cleaned = exp_yymm.strip()
    if not _YYMM_RE.match(cleaned):
        raise HTTPException(status_code=400, detail="Invalid exp_yymm format (expected YYMM)")
    yy = int(cleaned[:2])
    mm = int(cleaned[2:])
    if mm < 1 or mm > 12:
        raise HTTPException(status_code=400, detail="Invalid exp_yymm month (expected 01..12)")
    return 2000 + yy, mm


def is_yymm_expired(exp_yymm: str, now: datetime | None = None) -> bool:
    year, month = validate_yymm(exp_yymm)
    current = now or clock.get_now()
    return (year * 100 + month) < (current.year * 100 + current.month)


def compute_qr_sig8(unsigned_body: str) -> str:
    digest = hmac.new(
        _get_qr_secret(),
        unsigned_body.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()
    return digest[:8].upper()


def sign_child_card_qr(
    pseudonym_id: str,
    awc_id: str,
    card_version: int | None = None,
) -> tuple[str, str]:
    pid = _validate_token_part(pseudonym_id, "pseudonym_id")
    awc = _validate_token_part(awc_id, "awc_id")
    if card_version is not None:
        if card_version < 1:
            raise HTTPException(status_code=400, detail="card_version must be >= 1")
        unsigned = f"PS:{QrPayloadType.CHILD_CARD.value}:{pid}:{awc}:v{card_version}"
    else:
        unsigned = f"PS:{QrPayloadType.CHILD_CARD.value}:{pid}:{awc}"
    sig8 = compute_qr_sig8(unsigned)
    return f"{unsigned}:{sig8}", sig8


def sign_thr_batch_qr(batch_id: str, item_type: str, exp_yymm: str) -> tuple[str, str]:
    bid = _validate_token_part(batch_id, "batch_id")
    itype = _validate_token_part(item_type, "item_type")
    validate_yymm(exp_yymm)
    unsigned = f"PS:{QrPayloadType.THR_BATCH.value}:{bid}:{itype}:{exp_yymm.strip()}"
    sig8 = compute_qr_sig8(unsigned)
    return f"{unsigned}:{sig8}", sig8


def sign_referral_slip_qr(case_id: str, pseudonym_id: str) -> tuple[str, str]:
    cid = _validate_token_part(case_id, "case_id")
    pid = _validate_token_part(pseudonym_id, "pseudonym_id")
    unsigned = f"PS:{QrPayloadType.REFERRAL_SLIP.value}:{cid}:{pid}"
    sig8 = compute_qr_sig8(unsigned)
    return f"{unsigned}:{sig8}", sig8


async def _fail_verify(
    db: AsyncSession | None,
    actor_id: str,
    qr_payload: str,
    reason: str,
    *,
    commit_on_error: bool = True,
) -> None:
    if db is not None:
        await log_audit_event(
            db,
            actor_id=actor_id,
            action="QR_VERIFY_FAILED",
            target_id=(qr_payload or "empty")[:64],
            payload={"reason": reason},
        )
        if commit_on_error:
            await db.commit()
    raise HTTPException(status_code=400, detail=reason)


async def verify_qr_payload(
    qr_payload: str,
    *,
    expected_type: QrPayloadType | None = None,
    db: AsyncSession | None = None,
    actor_id: str = "system-qr",
    now: datetime | None = None,
    commit_on_error: bool = True,
) -> VerifiedQrPayload:
    parts = qr_payload.strip().split(":") if qr_payload else []
    if len(parts) < 5 or parts[0] != "PS":
        await _fail_verify(
            db,
            actor_id,
            qr_payload,
            "Malformed QR payload prefix or segment count",
            commit_on_error=commit_on_error,
        )

    try:
        qr_type = QrPayloadType(parts[1])
    except ValueError:
        await _fail_verify(
            db,
            actor_id,
            qr_payload,
            f"Unsupported QR payload type: {parts[1]}",
            commit_on_error=commit_on_error,
        )

    if expected_type is not None and qr_type != expected_type:
        await _fail_verify(
            db,
            actor_id,
            qr_payload,
            f"Unexpected QR payload type {qr_type.value}; expected {expected_type.value}",
            commit_on_error=commit_on_error,
        )

    if qr_type == QrPayloadType.CHILD_CARD:
        if len(parts) == 5:
            pseudonym_id, awc_id, actual_sig8 = parts[2], parts[3], parts[4]
            card_version = 1
            unsigned = ":".join(parts[:4])
        elif len(parts) == 6:
            v_match = _CHILD_VERSION_RE.match(parts[4])
            if v_match is None:
                await _fail_verify(
                    db,
                    actor_id,
                    qr_payload,
                    "Invalid CHILD_CARD QR version segment",
                    commit_on_error=commit_on_error,
                )
            assert v_match is not None
            pseudonym_id, awc_id, actual_sig8 = parts[2], parts[3], parts[5]
            card_version = int(v_match.group(1))
            unsigned = ":".join(parts[:5])
        else:
            await _fail_verify(
                db,
                actor_id,
                qr_payload,
                "Invalid CHILD_CARD QR segment count",
                commit_on_error=commit_on_error,
            )
            raise AssertionError("unreachable")
        if not pseudonym_id or not awc_id or len(actual_sig8) != 8:
            await _fail_verify(
                db,
                actor_id,
                qr_payload,
                "Invalid CHILD_CARD QR fields",
                commit_on_error=commit_on_error,
            )
        expected_sig8 = compute_qr_sig8(unsigned)
        if not hmac.compare_digest(actual_sig8.upper(), expected_sig8):
            await _fail_verify(
                db,
                actor_id,
                qr_payload,
                "QR HMAC signature verification failed",
                commit_on_error=commit_on_error,
            )
        return VerifiedQrPayload(
            qr_type=qr_type,
            sig8=expected_sig8,
            raw_payload=qr_payload.strip(),
            pseudonym_id=pseudonym_id,
            awc_id=awc_id,
            card_version=card_version,
        )

    if qr_type == QrPayloadType.THR_BATCH:
        if len(parts) != 6:
            await _fail_verify(
                db,
                actor_id,
                qr_payload,
                "Invalid THR_BATCH QR segment count",
                commit_on_error=commit_on_error,
            )
        batch_id, item_type, exp_yymm, actual_sig8 = parts[2], parts[3], parts[4], parts[5]
        if not batch_id or not item_type or len(actual_sig8) != 8:
            await _fail_verify(
                db,
                actor_id,
                qr_payload,
                "Invalid THR_BATCH QR fields",
                commit_on_error=commit_on_error,
            )
        expected_sig8 = compute_qr_sig8(":".join(parts[:5]))
        if not hmac.compare_digest(actual_sig8.upper(), expected_sig8):
            await _fail_verify(
                db,
                actor_id,
                qr_payload,
                "QR HMAC signature verification failed",
                commit_on_error=commit_on_error,
            )
        try:
            expired = is_yymm_expired(exp_yymm, now=now)
        except HTTPException as exc:
            await _fail_verify(
                db,
                actor_id,
                qr_payload,
                str(exc.detail),
                commit_on_error=commit_on_error,
            )
        if expired:
            await _fail_verify(
                db,
                actor_id,
                qr_payload,
                f"THR batch QR has expired (exp_yymm={exp_yymm})",
                commit_on_error=commit_on_error,
            )
        return VerifiedQrPayload(
            qr_type=qr_type,
            sig8=expected_sig8,
            raw_payload=qr_payload.strip(),
            batch_id=batch_id,
            item_type=item_type,
            exp_yymm=exp_yymm,
        )

    # QrPayloadType.REFERRAL_SLIP
    if len(parts) != 5:
        await _fail_verify(
            db,
            actor_id,
            qr_payload,
            "Invalid REFERRAL_SLIP QR segment count",
            commit_on_error=commit_on_error,
        )
    case_id, pseudonym_id, actual_sig8 = parts[2], parts[3], parts[4]
    if not case_id or not pseudonym_id or len(actual_sig8) != 8:
        await _fail_verify(
            db,
            actor_id,
            qr_payload,
            "Invalid REFERRAL_SLIP QR fields",
            commit_on_error=commit_on_error,
        )
    expected_sig8 = compute_qr_sig8(":".join(parts[:4]))
    if not hmac.compare_digest(actual_sig8.upper(), expected_sig8):
        await _fail_verify(
            db,
            actor_id,
            qr_payload,
            "QR HMAC signature verification failed",
            commit_on_error=commit_on_error,
        )
    return VerifiedQrPayload(
        qr_type=qr_type,
        sig8=expected_sig8,
        raw_payload=qr_payload.strip(),
        case_id=case_id,
        pseudonym_id=pseudonym_id,
    )
