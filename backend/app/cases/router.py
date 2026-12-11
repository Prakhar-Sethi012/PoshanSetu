from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.cases.intake import _load_awc_hierarchy_map
from app.cases.models import CaseRecord
from app.clinical.models import AncIntervention, MaternalProfile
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
    EscortBarrierItem,
    PhcInboxResponse,
    PostDischargeFollowupRequest,
    PostDischargeFollowupResponse,
    PostDischargeTimelineResponse,
    ShadowModeToggleRequest,
)
from app.cases.service import CaseService
from app.shared.auth_stub import (
    AshaPrincipal,
    CdpoPrincipal,
    ClinicalCarePrincipal,
    EscortBarrierPrincipal,
    FieldAndPhcMoPrincipal,
    LinkageOversightPrincipal,
    PhcOversightPrincipal,
    PhcVerificationPrincipal,
    RequireAnyAuthenticated,
    apply_rls_context,
)
from app.shared.db import get_db
from app.shared.enums import CaseStatus, Role

router = APIRouter(tags=["cases"])
phc_router = APIRouter(tags=["phc"])
cdpo_router = APIRouter(tags=["cdpo"])

_case_service = CaseService()


@router.get("/status", dependencies=[RequireAnyAuthenticated])
async def cases_status() -> dict[str, str]:
    return {"status": "ok", "module": "cases"}


@router.get("", response_model=CaseListResponse)
async def list_cases(
    principal: ClinicalCarePrincipal,
    status: CaseStatus | None = Query(default=None),
    is_express_lane: bool | None = Query(default=None),
    sam_nrc_only: bool = Query(default=False),
    awc_id: str | None = Query(default=None),
    pseudonym_id: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int | None = Query(
        default=None,
        ge=0,
        description="Offset pagination (mutually exclusive with cursor).",
    ),
    cursor: str | None = Query(
        default=None,
        description="Keyset pagination cursor from previous next_cursor (mutually exclusive with offset).",
    ),
    db: AsyncSession = Depends(get_db),
) -> CaseListResponse:
    if cursor is not None and offset is not None:
        raise HTTPException(
            status_code=422,
            detail=(
                "Cannot specify both 'cursor' and 'offset'; choose either keyset "
                "pagination (cursor) or offset pagination (offset)."
            ),
        )
    return await _case_service.list_cases(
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


@router.get("/escort-barriers", response_model=list[EscortBarrierItem])
async def list_escort_barriers(
    principal: EscortBarrierPrincipal,
    db: AsyncSession = Depends(get_db),
) -> list[EscortBarrierItem]:
    await apply_rls_context(db, principal)
    rows = (
        await db.scalars(
            select(CaseRecord)
            .where(CaseRecord.escort_status == "DELAYED")
            .order_by(CaseRecord.escort_updated_at.desc(), CaseRecord.created_at.desc())
        )
    ).all()
    return [
        EscortBarrierItem(
            case_id=r.case_id,
            pseudonym_id=r.pseudonym_id,
            awc_id=r.awc_id,
            village_lgd_code=r.village_lgd_code,
            sector_id=r.sector_id,
            block_id=r.block_id,
            status=r.status,
            tier1_primary_flag=r.tier1_primary_flag,
            escort_status=r.escort_status or "DELAYED",
            escort_barrier_reason=r.escort_barrier_reason,
            escort_notes=r.escort_notes,
            escort_updated_at=r.escort_updated_at,
            sla_due_at=r.sla_due_at,
        )
        for r in rows
    ]


@router.get("/by-referral-code/{sig8}", response_model=CaseDetailProjection)
async def get_case_by_referral_code(
    sig8: str,
    principal: ClinicalCarePrincipal,
    db: AsyncSession = Depends(get_db),
) -> CaseDetailProjection:
    return await _case_service.get_case_by_referral_code(db, principal, sig8)


@router.get("/{case_id}", response_model=CaseDetailProjection)
async def get_case_detail(
    case_id: str,
    principal: ClinicalCarePrincipal,
    db: AsyncSession = Depends(get_db),
) -> CaseDetailProjection:
    return await _case_service.get_case(db, principal, case_id)


@router.post("/{case_id}/transition", response_model=CaseDetailProjection)
async def transition_case(
    case_id: str,
    payload: CaseTransitionRequest,
    principal: ClinicalCarePrincipal,
    db: AsyncSession = Depends(get_db),
) -> CaseDetailProjection:
    return await _case_service.transition_case(db, principal, case_id, payload)


@router.post("/{case_id}/acknowledge", response_model=CaseDetailProjection)
async def acknowledge_case(
    case_id: str,
    principal: PhcVerificationPrincipal,
    payload: CaseAcknowledgeRequest = CaseAcknowledgeRequest(),
    db: AsyncSession = Depends(get_db),
) -> CaseDetailProjection:
    return await _case_service.acknowledge_case(db, principal, case_id, payload)


@router.post("/{case_id}/acknowledge-escalation", response_model=CaseEscalationAckResponse)
async def acknowledge_escalation(
    case_id: str,
    principal: CdpoPrincipal,
    payload: CaseEscalationAckRequest = CaseEscalationAckRequest(),
    db: AsyncSession = Depends(get_db),
) -> CaseEscalationAckResponse:
    return await _case_service.acknowledge_escalation(db, principal, case_id, payload)


@router.post("/{case_id}/watch-action", response_model=CaseWatchActionResponse)
async def log_case_watch_action(
    case_id: str,
    payload: CaseWatchActionRequest,
    principal: LinkageOversightPrincipal,
    db: AsyncSession = Depends(get_db),
) -> CaseWatchActionResponse:
    return await _case_service.log_watch_action(db, principal, case_id, payload)


@router.post("/{case_id}/discharge", response_model=CaseDetailProjection)
async def discharge_case(
    case_id: str,
    payload: CaseDischargeRequest,
    principal: PhcOversightPrincipal,
    db: AsyncSession = Depends(get_db),
) -> CaseDetailProjection:
    return await _case_service.discharge_case(db, principal, case_id, payload)


@router.post("/{case_id}/triage", response_model=CaseDetailProjection)
async def triage_case(
    case_id: str,
    payload: CaseTriageRequest,
    principal: PhcOversightPrincipal,
    db: AsyncSession = Depends(get_db),
) -> CaseDetailProjection:
    return await _case_service.triage_case(db, principal, case_id, payload)


@router.post("/{case_id}/cmam-exit", response_model=CaseDetailProjection)
async def cmam_exit_case(
    case_id: str,
    payload: CaseCmamExitRequest,
    principal: PhcOversightPrincipal,
    db: AsyncSession = Depends(get_db),
) -> CaseDetailProjection:
    return await _case_service.cmam_exit(db, principal, case_id, payload)


@router.post("/{case_id}/escort", response_model=CaseDetailProjection)
async def record_case_escort(
    case_id: str,
    payload: CaseEscortRequest,
    principal: AshaPrincipal,
    db: AsyncSession = Depends(get_db),
) -> CaseDetailProjection:
    return await _case_service.record_escort(db, principal, case_id, payload)


@router.get(
    "/{case_id}/post-discharge-timeline",
    response_model=PostDischargeTimelineResponse,
)
async def get_post_discharge_timeline(
    case_id: str,
    principal: ClinicalCarePrincipal,
    db: AsyncSession = Depends(get_db),
) -> PostDischargeTimelineResponse:
    return await _case_service.get_post_discharge_timeline(db, principal, case_id)


@router.post(
    "/{case_id}/post-discharge-followup",
    response_model=PostDischargeFollowupResponse,
)
async def post_discharge_followup(
    case_id: str,
    payload: PostDischargeFollowupRequest,
    principal: FieldAndPhcMoPrincipal,
    db: AsyncSession = Depends(get_db),
) -> PostDischargeFollowupResponse:
    return await _case_service.record_post_discharge_followup(
        db, principal, case_id, payload
    )


@router.post("/{case_id}/close", response_model=CaseDetailProjection)
async def close_case(
    case_id: str,
    payload: CaseCloseRequest,
    principal: ClinicalCarePrincipal,
    db: AsyncSession = Depends(get_db),
) -> CaseDetailProjection:
    return await _case_service.close_case(db, principal, case_id, payload)


@router.get(
    "/{case_id}/referral-qr",
    response_model=CaseReferralQrResponse,
)
async def get_case_referral_qr(
    case_id: str,
    principal: ClinicalCarePrincipal,
    db: AsyncSession = Depends(get_db),
) -> CaseReferralQrResponse:
    return await _case_service.get_referral_qr(db, principal, case_id)


@router.post(
    "/{case_id}/verify-arrival",
    response_model=CaseVerifyArrivalResponse,
)
async def verify_case_arrival(
    case_id: str,
    payload: CaseVerifyArrivalRequest,
    principal: PhcVerificationPrincipal,
    db: AsyncSession = Depends(get_db),
) -> CaseVerifyArrivalResponse:
    return await _case_service.verify_arrival(db, principal, case_id, payload)


@phc_router.get("/status", dependencies=[RequireAnyAuthenticated])
async def phc_status() -> dict[str, str]:
    return {"status": "ok", "module": "phc"}


@phc_router.get("/inbox", response_model=PhcInboxResponse)
async def get_phc_inbox(
    principal: PhcOversightPrincipal,
    db: AsyncSession = Depends(get_db),
) -> PhcInboxResponse:
    return await _case_service.get_phc_inbox(db, principal)


@phc_router.get("/anc-alerts")
async def get_phc_anc_alerts(
    principal: PhcOversightPrincipal,
    db: AsyncSession = Depends(get_db),
) -> list[dict]:
    await apply_rls_context(db, principal)
    hierarchy = _load_awc_hierarchy_map()

    interventions = (
        await db.scalars(
            select(AncIntervention).order_by(AncIntervention.updated_at.desc())
        )
    ).all()

    def _in_scope(awc_id: str, phc_id: str) -> bool:
        _, block_id, mapped_phc = hierarchy.get(awc_id, ("GDC-SEC-01", "GDC-BLK-01", phc_id))
        if principal.role == Role.PHC_MO and principal.phc_id:
            return (phc_id or mapped_phc) == principal.phc_id
        if principal.role == Role.CDPO and principal.block_id:
            return block_id == principal.block_id
        if principal.role == Role.SUPERVISOR and principal.sector_id:
            sector_id, _, _ = hierarchy.get(awc_id, ("GDC-SEC-01", "GDC-BLK-01", phc_id))
            return sector_id == principal.sector_id
        return True

    by_mother: dict[str, list[AncIntervention]] = {}
    for row in interventions:
        if not _in_scope(row.awc_id, row.phc_id):
            continue
        by_mother.setdefault(row.mother_pseudonym_id, []).append(row)

    # Also include high-risk MaternalProfiles (Hb < 7.0 or hypertension_flag) without intervention rows yet
    profiles = (
        await db.scalars(
            select(MaternalProfile).where(
                (MaternalProfile.hb_g_dl < 7.0) | (MaternalProfile.hypertension_flag.is_(True))
            )
        )
    ).all()
    profile_map: dict[str, MaternalProfile] = {p.mother_pseudonym_id: p for p in profiles}
    if by_mother:
        extra_profiles = (
            await db.scalars(
                select(MaternalProfile).where(
                    MaternalProfile.mother_pseudonym_id.in_(list(by_mother.keys()))
                )
            )
        ).all()
        for p in extra_profiles:
            profile_map[p.mother_pseudonym_id] = p

    all_mothers = sorted(set(by_mother.keys()) | set(profile_map.keys()))
    alerts: list[dict] = []
    for mother_pid in all_mothers:
        prof = profile_map.get(mother_pid)
        history = by_mother.get(mother_pid, [])
        awc_id = (history[0].awc_id if history else (prof.awc_id if prof else "AWC-GDC-001"))
        _, _, mapped_phc = hierarchy.get(awc_id, ("GDC-SEC-01", "GDC-BLK-01", "PHC-GDC-01"))
        phc_id = history[0].phc_id if history else mapped_phc
        if not _in_scope(awc_id, phc_id):
            continue
        latest = history[0] if history else None
        alerts.append(
            {
                "intervention_id": latest.intervention_id if latest else None,
                "mother_pseudonym_id": mother_pid,
                "awc_id": awc_id,
                "phc_id": phc_id,
                "gestational_week": (latest.gestational_week if latest else None) or (prof.gestational_week if prof else None),
                "hb_g_dl": (latest.hb_g_dl if latest and latest.hb_g_dl is not None else (prof.hb_g_dl if prof else None)),
                "bp_mmhg": (latest.bp_mmhg if latest else None) or (prof.last_bp_mmhg if prof else None),
                "hypertension_flag": bool(
                    (latest.hypertension_flag if latest else False)
                    or (prof.hypertension_flag if prof else False)
                ),
                "action": latest.action if latest else "IV_IRON_SUCROSE",
                "clearance_status": latest.clearance_status if latest else "REFERRED",
                "doctor_user_id": latest.doctor_user_id if latest else None,
                "note": latest.note if latest else None,
                "updated_at": (latest.updated_at.isoformat() if latest else (prof.updated_at.isoformat() if prof else None)),
                "history": [
                    {
                        "intervention_id": h.intervention_id,
                        "action": h.action,
                        "clearance_status": h.clearance_status,
                        "doctor_user_id": h.doctor_user_id,
                        "note": h.note,
                        "updated_at": h.updated_at.isoformat(),
                    }
                    for h in history
                ],
            }
        )
    return alerts


@cdpo_router.get("/status", dependencies=[RequireAnyAuthenticated])
async def cdpo_status() -> dict[str, str]:
    return {"status": "ok", "module": "cdpo"}


@cdpo_router.post("/shadow-mode", response_model=BlockTriageStateResponse)
async def toggle_shadow_mode(
    payload: ShadowModeToggleRequest,
    principal: CdpoPrincipal,
    db: AsyncSession = Depends(get_db),
) -> BlockTriageStateResponse:
    return await _case_service.toggle_shadow_mode(db, principal, payload)


@cdpo_router.post("/batch-triage", response_model=BlockTriageStateResponse)
async def toggle_batch_triage(
    payload: BatchTriageToggleRequest,
    principal: LinkageOversightPrincipal,
    db: AsyncSession = Depends(get_db),
) -> BlockTriageStateResponse:
    return await _case_service.toggle_batch_triage(db, principal, payload)
