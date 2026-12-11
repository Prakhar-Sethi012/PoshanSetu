from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from app.cases.discharge import (
    CaseDischargeService,
    spawn_post_discharge_tasks_for_case,
)
from app.cases.models import CaseRecord
from app.cases.projection import (
    fetch_scoped_case,
    get_active_phc_consent as _get_active_phc_consent,
    project_case_detail,
)
from app.cases.queries import CaseQueryService
from app.cases.schemas import (
    BatchTriageToggleRequest,
    BlockTriageStateResponse,
    CaseAcknowledgeRequest,
    CaseCloseRequest,
    CaseCmamExitRequest,
    CaseDetailProjection,
    CaseDischargeRequest,
    CaseEscalationAckRequest,
    CaseEscalationAckResponse,
    CaseEscortRequest,
    CaseListResponse,
    CaseReferralQrResponse,
    CaseTransitionRequest,
    CaseTriageRequest,
    CaseVerifyArrivalRequest,
    CaseVerifyArrivalResponse,
    CaseWatchActionRequest,
    CaseWatchActionResponse,
    PhcInboxResponse,
    PostDischargeFollowupRequest,
    PostDischargeFollowupResponse,
    PostDischargeTimelineResponse,
    ShadowModeToggleRequest,
)
from app.cases.transitions import CaseTransitionService
from app.shared.auth_stub import Principal
from app.shared.enums import CaseStatus


class CaseService:
    """Backwards-compatible facade composing case queries, transitions, and discharge."""

    def __init__(self) -> None:
        self._queries = CaseQueryService()
        self._transitions = CaseTransitionService()
        self._discharge = CaseDischargeService()

    async def _fetch_scoped_case(
        self, db: AsyncSession, principal: Principal, case_id: str
    ) -> CaseRecord:
        return await fetch_scoped_case(db, principal, case_id)

    async def _format_case_response(
        self,
        db: AsyncSession,
        principal: Principal,
        case: CaseRecord,
        *,
        idempotent_replay: bool = False,
    ) -> CaseDetailProjection:
        return await project_case_detail(
            db, principal, case, idempotent_replay=idempotent_replay
        )

    async def get_case(
        self, db: AsyncSession, principal: Principal, case_id: str
    ) -> CaseDetailProjection:
        return await self._queries.get_case(db, principal, case_id)

    async def get_case_by_referral_code(
        self, db: AsyncSession, principal: Principal, sig8: str
    ) -> CaseDetailProjection:
        return await self._queries.get_case_by_referral_code(db, principal, sig8)

    async def list_cases(
        self,
        db: AsyncSession,
        principal: Principal,
        *,
        status: CaseStatus | None = None,
        is_express_lane: bool | None = None,
        sam_nrc_only: bool = False,
        awc_id: str | None = None,
        pseudonym_id: str | None = None,
        limit: int = 50,
        offset: int | None = None,
        cursor: str | None = None,
    ) -> CaseListResponse:
        return await self._queries.list_cases(
            db,
            principal,
            status=status,
            is_express_lane=is_express_lane,
            sam_nrc_only=sam_nrc_only,
            awc_id=awc_id,
            pseudonym_id=pseudonym_id,
            limit=limit,
            offset=offset,
            cursor=cursor,
        )

    async def transition_case(
        self,
        db: AsyncSession,
        principal: Principal,
        case_id: str,
        req: CaseTransitionRequest,
        *,
        auto_commit: bool = True,
    ) -> CaseDetailProjection:
        return await self._transitions.transition_case(
            db, principal, case_id, req, auto_commit=auto_commit
        )

    async def acknowledge_case(
        self,
        db: AsyncSession,
        principal: Principal,
        case_id: str,
        req: CaseAcknowledgeRequest,
    ) -> CaseDetailProjection:
        return await self._transitions.acknowledge_case(db, principal, case_id, req)

    async def acknowledge_escalation(
        self,
        db: AsyncSession,
        principal: Principal,
        case_id: str,
        req: CaseEscalationAckRequest,
    ) -> CaseEscalationAckResponse:
        return await self._transitions.acknowledge_escalation(db, principal, case_id, req)

    async def log_watch_action(
        self,
        db: AsyncSession,
        principal: Principal,
        case_id: str,
        req: CaseWatchActionRequest,
    ) -> CaseWatchActionResponse:
        return await self._transitions.log_watch_action(db, principal, case_id, req)

    async def discharge_case(
        self,
        db: AsyncSession,
        principal: Principal,
        case_id: str,
        req: CaseDischargeRequest,
    ) -> CaseDetailProjection:
        return await self._discharge.discharge_case(db, principal, case_id, req)

    async def triage_case(
        self,
        db: AsyncSession,
        principal: Principal,
        case_id: str,
        req: CaseTriageRequest,
    ) -> CaseDetailProjection:
        return await self._discharge.triage_case(db, principal, case_id, req)

    async def cmam_exit(
        self,
        db: AsyncSession,
        principal: Principal,
        case_id: str,
        req: CaseCmamExitRequest,
    ) -> CaseDetailProjection:
        return await self._discharge.cmam_exit(db, principal, case_id, req)

    async def record_escort(
        self,
        db: AsyncSession,
        principal: Principal,
        case_id: str,
        req: CaseEscortRequest,
    ) -> CaseDetailProjection:
        return await self._discharge.record_escort(db, principal, case_id, req)

    async def get_post_discharge_timeline(
        self, db: AsyncSession, principal: Principal, case_id: str
    ) -> PostDischargeTimelineResponse:
        return await self._queries.get_post_discharge_timeline(db, principal, case_id)

    async def record_post_discharge_followup(
        self,
        db: AsyncSession,
        principal: Principal,
        case_id: str,
        req: PostDischargeFollowupRequest,
    ) -> PostDischargeFollowupResponse:
        return await self._discharge.record_post_discharge_followup(
            db, principal, case_id, req
        )

    async def _validate_closure_proof(
        self,
        db: AsyncSession,
        case: CaseRecord,
        req: CaseCloseRequest,
    ) -> None:
        await self._discharge.validate_closure_proof(db, case, req)

    async def close_case(
        self,
        db: AsyncSession,
        principal: Principal,
        case_id: str,
        req: CaseCloseRequest,
        *,
        auto_commit: bool = True,
    ) -> CaseDetailProjection:
        return await self._discharge.close_case(
            db, principal, case_id, req, auto_commit=auto_commit
        )

    async def get_phc_inbox(
        self, db: AsyncSession, principal: Principal
    ) -> PhcInboxResponse:
        return await self._queries.get_phc_inbox(db, principal)

    async def toggle_shadow_mode(
        self,
        db: AsyncSession,
        principal: Principal,
        req: ShadowModeToggleRequest,
    ) -> BlockTriageStateResponse:
        return await self._transitions.toggle_shadow_mode(db, principal, req)

    async def toggle_batch_triage(
        self,
        db: AsyncSession,
        principal: Principal,
        req: BatchTriageToggleRequest,
    ) -> BlockTriageStateResponse:
        return await self._transitions.toggle_batch_triage(db, principal, req)

    async def get_referral_qr(
        self,
        db: AsyncSession,
        principal: Principal,
        case_id: str,
    ) -> CaseReferralQrResponse:
        return await self._queries.get_referral_qr(db, principal, case_id)

    async def verify_arrival(
        self,
        db: AsyncSession,
        principal: Principal,
        case_id: str,
        req: CaseVerifyArrivalRequest,
    ) -> CaseVerifyArrivalResponse:
        return await self._transitions.verify_arrival(db, principal, case_id, req)


__all__ = [
    "CaseService",
    "spawn_post_discharge_tasks_for_case",
    "_get_active_phc_consent",
]
