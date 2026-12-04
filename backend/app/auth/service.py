from uuid import uuid4
from fastapi import HTTPException
from pydantic import ValidationError
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.models import AuthSession, SyncProcessedEvent, User
from app.auth.schemas import (
    OfflineVerifierPayload,
    OutboxBatchResponse,
    OutboxEventItem,
    OutboxEventResult,
    PrincipalWithPrefs,
    TokenResponse,
)
from app.auth.security import (
    OFFLINE_VERIFIER_ITERATIONS,
    create_access_token,
    derive_offline_verifier,
    generate_refresh_token,
    hash_refresh_token,
    refresh_expiry_from_now,
    verify_mpin,
)
from app.core.rate_limit import (
    assert_not_locked_out,
    increment_counter,
    reset_counter,
)
from app.shared.audit_stub import log_audit_event
from app.shared.auth_stub import Principal, apply_rls_context
from app.shared.clock import get_now
from app.shared.enums import Role

REFRESH_COOKIE_NAME = "poshan_refresh_token"
_LOGIN_WINDOW_SECONDS = 15 * 60
_LOGIN_MAX_FAILURES = 5
_DUMMY_MPIN_SALT = "00112233445566778899aabbccddeeff"
_DUMMY_MPIN_HASH = "0" * 64


def _user_to_principal_prefs(user: User) -> PrincipalWithPrefs:
    return PrincipalWithPrefs(
        user_id=user.user_id,
        role=Role(user.role),
        awc_id=user.awc_id,
        village_lgd_code=user.village_lgd_code,
        sector_id=user.sector_id,
        block_id=user.block_id,
        phc_id=user.phc_id,
        district_id=user.district_id,
        preferred_locale=user.preferred_locale,
    )


class AuthService:
    async def login(
        self,
        db: AsyncSession,
        phone_or_login: str,
        mpin: str,
        *,
        client_ip: str = "unknown",
    ) -> TokenResponse:
        normalized_login = phone_or_login.strip().lower()
        rl_key = f"rl:login:{normalized_login}:{client_ip}"
        await assert_not_locked_out(
            rl_key,
            max_failures=_LOGIN_MAX_FAILURES,
            detail="Too many failed login attempts; please retry after 15 minutes",
        )

        user = await db.scalar(
            select(User).where(User.phone_or_login == phone_or_login)
        )
        # Constant-time mitigation: always perform full 100k PBKDF2-SHA256 verification.
        mpin_ok = verify_mpin(
            mpin,
            user.mpin_hash if user is not None else _DUMMY_MPIN_HASH,
            user.mpin_salt if user is not None else _DUMMY_MPIN_SALT,
        )
        if not user or not user.is_active or not mpin_ok:
            await increment_counter(rl_key, _LOGIN_WINDOW_SECONDS)
            raise HTTPException(status_code=401, detail="Invalid login or MPIN")

        await reset_counter(rl_key)

        role = Role(user.role)
        raw_refresh = generate_refresh_token()
        now = get_now()
        session = AuthSession(
            session_id=f"sess-{uuid4().hex}",
            user_id=user.user_id,
            refresh_token_hash=hash_refresh_token(raw_refresh),
            token_family_id=f"fam-{uuid4().hex}",
            revoked=False,
            expires_at=refresh_expiry_from_now(now),
        )
        db.add(session)

        access_token, expires_in = create_access_token(
            user_id=user.user_id,
            role=role,
            awc_id=user.awc_id,
            village_lgd_code=user.village_lgd_code,
            sector_id=user.sector_id,
            block_id=user.block_id,
            phc_id=user.phc_id,
            district_id=user.district_id,
        )
        verifier_hash = derive_offline_verifier(mpin, user.mpin_salt)

        await log_audit_event(
            db,
            actor_id=user.user_id,
            action="AUTH_LOGIN",
            target_id=user.user_id,
            payload={"role": role.value, "session_id": session.session_id},
        )
        await db.commit()

        return TokenResponse(
            access_token=access_token,
            expires_in=expires_in,
            refresh_token=raw_refresh,
            principal=_user_to_principal_prefs(user),
            offline_verifier=OfflineVerifierPayload(
                mpin_salt=user.mpin_salt,
                verifier_hash=verifier_hash,
                iterations=OFFLINE_VERIFIER_ITERATIONS,
            ),
        )

    async def refresh(self, db: AsyncSession, raw_refresh_token: str) -> TokenResponse:
        if not raw_refresh_token:
            raise HTTPException(status_code=401, detail="Missing refresh token")

        token_hash = hash_refresh_token(raw_refresh_token)
        session = await db.scalar(
            select(AuthSession).where(AuthSession.refresh_token_hash == token_hash)
        )
        if not session:
            raise HTTPException(status_code=401, detail="Invalid refresh token")

        if session.revoked:
            await db.execute(
                update(AuthSession)
                .where(AuthSession.token_family_id == session.token_family_id)
                .values(revoked=True)
            )
            await log_audit_event(
                db,
                actor_id=session.user_id,
                action="AUTH_REFRESH_REUSE_DETECTED",
                target_id=session.token_family_id,
                payload={"reused_session_id": session.session_id},
            )
            await db.commit()
            raise HTTPException(
                status_code=401,
                detail="Refresh token reuse detected; token family revoked",
            )

        now = get_now()
        if session.expires_at <= now:
            raise HTTPException(status_code=401, detail="Refresh token expired")

        user = await db.scalar(select(User).where(User.user_id == session.user_id))
        if not user or not user.is_active:
            raise HTTPException(status_code=401, detail="User inactive or missing")

        session.revoked = True
        new_raw_refresh = generate_refresh_token()
        new_session = AuthSession(
            session_id=f"sess-{uuid4().hex}",
            user_id=user.user_id,
            refresh_token_hash=hash_refresh_token(new_raw_refresh),
            token_family_id=session.token_family_id,
            revoked=False,
            expires_at=refresh_expiry_from_now(now),
        )
        db.add(new_session)

        role = Role(user.role)
        access_token, expires_in = create_access_token(
            user_id=user.user_id,
            role=role,
            awc_id=user.awc_id,
            village_lgd_code=user.village_lgd_code,
            sector_id=user.sector_id,
            block_id=user.block_id,
            phc_id=user.phc_id,
            district_id=user.district_id,
        )
        await log_audit_event(
            db,
            actor_id=user.user_id,
            action="AUTH_REFRESH",
            target_id=new_session.session_id,
            payload={"token_family_id": session.token_family_id},
        )
        await db.commit()

        return TokenResponse(
            access_token=access_token,
            expires_in=expires_in,
            refresh_token=new_raw_refresh,
            principal=_user_to_principal_prefs(user),
            offline_verifier=None,
        )

    async def logout(
        self, db: AsyncSession, raw_refresh_token: str | None, actor_id: str
    ) -> None:
        if not raw_refresh_token:
            return
        token_hash = hash_refresh_token(raw_refresh_token)
        session = await db.scalar(
            select(AuthSession).where(AuthSession.refresh_token_hash == token_hash)
        )
        if not session:
            return
        await db.execute(
            update(AuthSession)
            .where(AuthSession.token_family_id == session.token_family_id)
            .values(revoked=True)
        )
        await log_audit_event(
            db,
            actor_id=actor_id,
            action="AUTH_LOGOUT",
            target_id=session.token_family_id,
            payload={"session_id": session.session_id},
        )
        await db.commit()

    async def get_me(self, db: AsyncSession, principal: Principal) -> PrincipalWithPrefs:
        user = await db.scalar(select(User).where(User.user_id == principal.user_id))
        if user:
            return _user_to_principal_prefs(user)
        return PrincipalWithPrefs(
            user_id=principal.user_id,
            role=principal.role,
            awc_id=principal.awc_id,
            village_lgd_code=principal.village_lgd_code,
            sector_id=principal.sector_id,
            block_id=principal.block_id,
            phc_id=principal.phc_id,
            district_id=principal.district_id,
            preferred_locale="mr",
        )


class SyncOutboxService:
    async def _dispatch_event(
        self, db: AsyncSession, principal: Principal, item: OutboxEventItem
    ) -> str:
        if item.event_type == "CONSENT_OFFLINE_WITNESS":
            from app.consent.schemas import OfflineWitnessConsentRequest
            from app.consent.service import ConsentService

            payload = dict(item.payload)
            payload.setdefault("captured_at_device_utc", item.captured_at_device_utc)
            req = OfflineWitnessConsentRequest.model_validate(payload)
            grant = await ConsentService().record_offline_witness(
                db, principal, req, auto_commit=False
            )
            return f"Consent {grant.consent_id} recorded"

        if item.event_type == "HANDOVER_OFFLINE_CONFIRM":
            proof_keys = {
                "handover_id",
                "child_qr_present",
                "child_qr_payload",
                "signature_hash",
                "signature_payload_b64",
                "audio_played_flag",
            }
            if any(k in item.payload for k in proof_keys):
                from app.handovers.schemas import HandoverOfflineConfirmRequest
                from app.handovers.service import HandoverService

                payload = dict(item.payload)
                payload.setdefault("captured_at_device_utc", item.captured_at_device_utc)
                req = HandoverOfflineConfirmRequest.model_validate(payload)
                event = await HandoverService().record_offline_confirm(
                    db, principal, req, auto_commit=False
                )
                return f"Handover {event.handover_id} verified offline"

            if not item.payload.get("pseudonym_id") or not (
                item.payload.get("handover_id") or item.payload.get("batch_id")
            ):
                raise ValueError("HANDOVER_OFFLINE_CONFIRM requires pseudonym_id and batch_id/handover_id")
            await log_audit_event(
                db,
                actor_id=principal.user_id,
                action="SYNC_HANDOVER_OFFLINE_CONFIRM",
                target_id=str(item.payload.get("handover_id") or item.payload.get("batch_id")),
                payload=item.payload,
            )
            return "Handover confirmation staged"

        if item.event_type == "MEASUREMENT_REMEASURE":
            from datetime import date
            import json
            from sqlalchemy import text
            from app.cases.intake import CaseIntakeService
            from app.clinical.engine import (
                ClinicalMeasurementRequest,
                evaluate_clinical_measurement,
            )
            from app.identity.models import Beneficiary
            from app.shared.enums import MeasurementSource, QualityStatus

            pid = str(item.payload.get("pseudonym_id") or "").strip()
            if not pid or item.payload.get("weight_kg") is None:
                raise ValueError("MEASUREMENT_REMEASURE requires pseudonym_id and weight_kg")

            ben = await db.scalar(
                select(Beneficiary).where(Beneficiary.pseudonym_id == pid)
            )
            if ben is None:
                raise ValueError(f"Beneficiary {pid} not found or outside RLS scope")

            raw_mdate = item.payload.get("measurement_date")
            m_date = (
                date.fromisoformat(str(raw_mdate)[:10])
                if raw_mdate
                else item.captured_at_device_utc.date()
            )
            now_utc = get_now()
            measurement_id = f"MEAS-SYNC-{uuid4().hex[:8].upper()}"

            dto = evaluate_clinical_measurement(
                ClinicalMeasurementRequest(
                    pseudonym_id=ben.pseudonym_id,
                    awc_id=ben.awc_id,
                    village_lgd_code=ben.village_lgd_code,
                    measurement_id=measurement_id,
                    sex=ben.sex,
                    dob=ben.dob,
                    measurement_date=m_date,
                    weight_kg=float(item.payload["weight_kg"]),
                    height_cm=(
                        float(item.payload["height_cm"])
                        if item.payload.get("height_cm") is not None
                        else None
                    ),
                    posture=item.payload.get("posture") or "RECUMBENT",
                    muac_cm=(
                        float(item.payload["muac_cm"])
                        if item.payload.get("muac_cm") is not None
                        else None
                    ),
                    oedema_grade=str(item.payload.get("oedema_grade") or "NONE"),
                    feeding_difficulty_flag=bool(item.payload.get("feeding_difficulty_flag", False)),
                    source=MeasurementSource.REMEASURE,
                    danger_signs=list(item.payload.get("danger_signs") or []),
                    appetite_test_passed=item.payload.get("appetite_test_passed"),
                ),
                reference_today=now_utc.date(),
                ingested_at=now_utc,
            )

            await db.execute(
                text(
                    """
                    INSERT INTO clinical_core.measurements (
                        measurement_id, pseudonym_id, awc_id, measurement_date,
                        ingested_at, weight_kg, height_cm, posture, muac_cm,
                        oedema_grade, feeding_difficulty_flag, whz, waz, haz, baz,
                        quality_status, source, client_event_id
                    ) VALUES (
                        :measurement_id, :pseudonym_id, :awc_id, :measurement_date,
                        :ingested_at, :weight_kg, :height_cm, :posture, :muac_cm,
                        :oedema_grade, :feeding_difficulty_flag, :whz, :waz, :haz, :baz,
                        :quality_status, :source, :client_event_id
                    )
                    """
                ),
                {
                    "measurement_id": measurement_id,
                    "pseudonym_id": ben.pseudonym_id,
                    "awc_id": ben.awc_id,
                    "measurement_date": m_date,
                    "ingested_at": now_utc,
                    "weight_kg": float(item.payload["weight_kg"]),
                    "height_cm": (
                        float(item.payload["height_cm"])
                        if item.payload.get("height_cm") is not None
                        else None
                    ),
                    "posture": item.payload.get("posture") or "RECUMBENT",
                    "muac_cm": (
                        float(item.payload["muac_cm"])
                        if item.payload.get("muac_cm") is not None
                        else None
                    ),
                    "oedema_grade": str(item.payload.get("oedema_grade") or "NONE"),
                    "feeding_difficulty_flag": bool(item.payload.get("feeding_difficulty_flag", False)),
                    "whz": dto.whz,
                    "waz": dto.waz,
                    "haz": dto.haz,
                    "baz": dto.baz,
                    "quality_status": dto.quality_status.value,
                    "source": MeasurementSource.REMEASURE.value,
                    "client_event_id": item.client_event_id,
                },
            )
            if dto.quality_status != QualityStatus.VALID:
                await db.execute(
                    text(
                        """
                        INSERT INTO clinical_core.quality_flags (
                            flag_id, measurement_id, validation_error_codes_json,
                            biv_root_cause, created_at
                        ) VALUES (
                            :flag_id, :measurement_id, CAST(:codes AS jsonb),
                            :biv_root_cause, :created_at
                        )
                        """
                    ),
                    {
                        "flag_id": f"QF-{measurement_id}",
                        "measurement_id": measurement_id,
                        "codes": json.dumps(dto.validation_error_codes),
                        "biv_root_cause": dto.biv_root_cause.value if dto.biv_root_cause else None,
                        "created_at": now_utc,
                    },
                )
            else:
                await db.execute(
                    text(
                        """
                        INSERT INTO clinical_core.clinical_evaluations (
                            eval_id, measurement_id, pseudonym_id, tier1_flags_json,
                            care_level, danger_signs_json, appetite_test_passed,
                            requires_express_lane, evaluated_at
                        ) VALUES (
                            :eval_id, :measurement_id, :pseudonym_id, CAST(:flags AS jsonb),
                            :care_level, CAST(:danger_signs AS jsonb), :appetite_test_passed,
                            :requires_express_lane, :evaluated_at
                        )
                        """
                    ),
                    {
                        "eval_id": f"EVAL-{measurement_id}",
                        "measurement_id": measurement_id,
                        "pseudonym_id": ben.pseudonym_id,
                        "flags": json.dumps([f.value for f in dto.tier1_flags]),
                        "care_level": dto.care_level.value,
                        "danger_signs": json.dumps(dto.danger_signs),
                        "appetite_test_passed": dto.appetite_test_passed,
                        "requires_express_lane": dto.requires_express_lane,
                        "evaluated_at": now_utc,
                    },
                )

            await CaseIntakeService().process_evaluation(db, dto, auto_commit=False)
            await log_audit_event(
                db,
                actor_id=principal.user_id,
                action="SYNC_MEASUREMENT_REMEASURE",
                target_id=pid,
                payload={
                    "measurement_id": measurement_id,
                    "quality_status": dto.quality_status.value,
                },
            )
            return f"Measurement {measurement_id} ({dto.quality_status.value}) recorded"

        if item.event_type == "CASE_CLOSURE_PROOF":
            from app.cases.schemas import CaseCloseRequest
            from app.cases.service import CaseService

            case_id = str(item.payload.get("case_id") or "")
            if not case_id:
                raise ValueError("CASE_CLOSURE_PROOF requires case_id")
            close_payload = dict(item.payload)
            close_payload.pop("case_id", None)
            close_payload.setdefault("transition_key", f"sync-{item.client_event_id}")
            req = CaseCloseRequest.model_validate(close_payload)
            await CaseService().close_case(
                db, principal, case_id, req, auto_commit=False
            )
            return f"Case {case_id} closed with proof"

        raise ValueError(f"Unsupported event_type {item.event_type}")

    async def process_batch(
        self, db: AsyncSession, principal: Principal, events: list[OutboxEventItem]
    ) -> OutboxBatchResponse:
        results: list[OutboxEventResult] = []
        for item in events:
            existing = await db.scalar(
                select(SyncProcessedEvent).where(
                    SyncProcessedEvent.client_event_id == item.client_event_id
                )
            )
            if existing is not None:
                results.append(
                    OutboxEventResult(
                        client_event_id=item.client_event_id,
                        status="DUPLICATE_SKIPPED",
                        detail=f"Previously processed with status {existing.status}",
                    )
                )
                continue

            try:
                async with db.begin_nested():
                    await apply_rls_context(db, principal)
                    detail = await self._dispatch_event(db, principal, item)
                    db.add(
                        SyncProcessedEvent(
                            client_event_id=item.client_event_id,
                            user_id=principal.user_id,
                            event_type=item.event_type,
                            captured_at_device_utc=item.captured_at_device_utc,
                            processed_at=get_now(),
                            status="APPLIED",
                        )
                    )
                results.append(
                    OutboxEventResult(
                        client_event_id=item.client_event_id,
                        status="APPLIED",
                        detail=detail,
                    )
                )
            except (ValidationError, HTTPException, ValueError) as exc:
                detail = exc.detail if isinstance(exc, HTTPException) else str(exc)
                async with db.begin_nested():
                    db.add(
                        SyncProcessedEvent(
                            client_event_id=item.client_event_id,
                            user_id=principal.user_id,
                            event_type=item.event_type,
                            captured_at_device_utc=item.captured_at_device_utc,
                            processed_at=get_now(),
                            status="CONFLICT",
                        )
                    )
                results.append(
                    OutboxEventResult(
                        client_event_id=item.client_event_id,
                        status="CONFLICT",
                        detail=str(detail),
                    )
                )

        await db.commit()
        return OutboxBatchResponse(results=results)
