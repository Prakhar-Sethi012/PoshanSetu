from fastapi import APIRouter, Depends, Header
from sqlalchemy.ext.asyncio import AsyncSession

from app.beneficiary.schemas import (
    ActiveOtpItem,
    BeneficiaryAuthResponse,
    BeneficiaryDashboardResponse,
    BeneficiaryDpdpEraseRequest,
    BeneficiaryForgotMpinInitiateRequest,
    BeneficiaryLoginRequest,
    BeneficiaryProfileResponse,
    BeneficiaryProfileUpdateRequest,
    BeneficiaryRegisterAccountInitiateRequest,
    BeneficiaryRegisterAccountRequest,
    BeneficiaryResetMpinRequest,
    FamilyRegistrationCreateRequest,
    FamilyRegistrationResponse,
    FamilyRegOtpInitiateRequest,
    FrsEnrollRequest,
    GrievanceCreateRequest,
    GrievanceTicketResponse,
    KycInitiateOtpRequest,
    KycStatusResponse,
    KycVerifyOtpRequest,
    MobileChangeInitiateRequest,
    MobileChangeVerifyRequest,
    NomineeCreateRequest,
    NomineeResponse,
    OtpChallengeResponse,
)
from app.beneficiary.service import BeneficiaryService
from app.identity.schemas import DpdpErasureResponse
from app.shared.auth_stub import (
    BeneficiaryPrincipal,
    Principal,
    resolve_principal_from_headers,
)
from app.shared.db import get_db
from app.shared.enums import Role

router = APIRouter(tags=["beneficiary"])
_ben_service = BeneficiaryService()


@router.post("/auth/login", response_model=BeneficiaryAuthResponse)
async def beneficiary_login(
    payload: BeneficiaryLoginRequest,
    db: AsyncSession = Depends(get_db),
) -> BeneficiaryAuthResponse:
    return await _ben_service.login(db, payload)


@router.post("/auth/register-account/initiate-otp", response_model=OtpChallengeResponse)
async def beneficiary_register_initiate_otp(
    payload: BeneficiaryRegisterAccountInitiateRequest,
) -> OtpChallengeResponse:
    return await _ben_service.initiate_register_otp(payload.phone)


@router.post("/auth/register-account", response_model=BeneficiaryAuthResponse)
async def beneficiary_register_account(
    payload: BeneficiaryRegisterAccountRequest,
    db: AsyncSession = Depends(get_db),
) -> BeneficiaryAuthResponse:
    return await _ben_service.register_account(db, payload)


@router.post("/auth/forgot-mpin/initiate", response_model=OtpChallengeResponse)
async def beneficiary_forgot_mpin_initiate(
    payload: BeneficiaryForgotMpinInitiateRequest,
    db: AsyncSession = Depends(get_db),
) -> OtpChallengeResponse:
    return await _ben_service.initiate_forgot_mpin(db, payload)


@router.post("/auth/reset-mpin")
async def beneficiary_reset_mpin(
    payload: BeneficiaryResetMpinRequest,
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    return await _ben_service.reset_mpin(db, payload)


@router.get("/me", response_model=BeneficiaryProfileResponse)
async def get_beneficiary_me(
    principal: BeneficiaryPrincipal,
    db: AsyncSession = Depends(get_db),
) -> BeneficiaryProfileResponse:
    return await _ben_service.get_me(db, principal)


@router.patch("/me", response_model=BeneficiaryProfileResponse)
async def update_beneficiary_me(
    payload: BeneficiaryProfileUpdateRequest,
    principal: BeneficiaryPrincipal,
    db: AsyncSession = Depends(get_db),
) -> BeneficiaryProfileResponse:
    return await _ben_service.update_me(db, principal, payload)


@router.post("/me/mobile/initiate", response_model=OtpChallengeResponse)
async def initiate_mobile_change(
    payload: MobileChangeInitiateRequest,
    principal: BeneficiaryPrincipal,
) -> OtpChallengeResponse:
    return await _ben_service.initiate_mobile_change(principal, payload.new_phone)


@router.post("/me/mobile/verify", response_model=BeneficiaryProfileResponse)
async def verify_mobile_change(
    payload: MobileChangeVerifyRequest,
    principal: BeneficiaryPrincipal,
    db: AsyncSession = Depends(get_db),
) -> BeneficiaryProfileResponse:
    return await _ben_service.verify_mobile_change(db, principal, payload)


@router.post("/dpdp-erase", response_model=DpdpErasureResponse)
async def beneficiary_dpdp_erase(
    payload: BeneficiaryDpdpEraseRequest,
    principal: BeneficiaryPrincipal,
    db: AsyncSession = Depends(get_db),
) -> DpdpErasureResponse:
    return await _ben_service.dpdp_erase_member(db, principal, payload)


@router.get("/dashboard", response_model=BeneficiaryDashboardResponse)
async def get_beneficiary_dashboard(
    principal: BeneficiaryPrincipal,
    db: AsyncSession = Depends(get_db),
) -> BeneficiaryDashboardResponse:
    return await _ben_service.get_dashboard(db, principal)


@router.get("/active-otp", response_model=list[ActiveOtpItem])
async def get_beneficiary_active_otp(
    principal: BeneficiaryPrincipal,
    db: AsyncSession = Depends(get_db),
) -> list[ActiveOtpItem]:
    return await _ben_service.get_active_otps(db, principal)


@router.post("/register-request/initiate-otp", response_model=OtpChallengeResponse)
async def initiate_family_registration_otp(
    payload: FamilyRegOtpInitiateRequest,
) -> OtpChallengeResponse:
    return await _ben_service.initiate_family_reg_otp(payload.phone)


@router.post("/register-request", response_model=FamilyRegistrationResponse)
async def submit_family_registration(
    payload: FamilyRegistrationCreateRequest,
    authorization: str | None = Header(default=None),
    x_dev_role: str | None = Header(default=None),
    x_dev_scope_id: str | None = Header(default=None),
    db: AsyncSession = Depends(get_db),
) -> FamilyRegistrationResponse:
    principal: Principal | None = None
    if authorization is not None or x_dev_role is not None:
        resolved = resolve_principal_from_headers(authorization, x_dev_role, x_dev_scope_id)
        if resolved.role == Role.BENEFICIARY:
            principal = resolved
    return await _ben_service.create_family_registration_request(db, payload, principal)


@router.get("/register-requests", response_model=list[FamilyRegistrationResponse])
async def list_my_registration_requests(
    principal: BeneficiaryPrincipal,
    db: AsyncSession = Depends(get_db),
) -> list[FamilyRegistrationResponse]:
    return await _ben_service.list_family_registration_requests(db, principal)


@router.get("/kyc", response_model=KycStatusResponse)
async def get_kyc_status(
    principal: BeneficiaryPrincipal,
    db: AsyncSession = Depends(get_db),
) -> KycStatusResponse:
    return await _ben_service.get_kyc_status(db, principal)


@router.post("/kyc/initiate-otp", response_model=OtpChallengeResponse)
async def initiate_kyc_otp(
    payload: KycInitiateOtpRequest,
    principal: BeneficiaryPrincipal,
) -> OtpChallengeResponse:
    return await _ben_service.initiate_kyc_otp(principal, payload)


@router.post("/kyc/verify", response_model=KycStatusResponse)
async def verify_kyc_otp(
    payload: KycVerifyOtpRequest,
    principal: BeneficiaryPrincipal,
    db: AsyncSession = Depends(get_db),
) -> KycStatusResponse:
    return await _ben_service.verify_kyc_otp(db, principal, payload)


@router.post("/kyc/frs", response_model=KycStatusResponse)
async def enroll_frs(
    payload: FrsEnrollRequest,
    principal: BeneficiaryPrincipal,
    db: AsyncSession = Depends(get_db),
) -> KycStatusResponse:
    return await _ben_service.enroll_frs(db, principal, payload)


@router.get("/nominees", response_model=list[NomineeResponse])
async def list_nominees(
    principal: BeneficiaryPrincipal,
    db: AsyncSession = Depends(get_db),
) -> list[NomineeResponse]:
    return await _ben_service.list_nominees(db, principal)


@router.post("/nominees", response_model=NomineeResponse)
async def add_nominee(
    payload: NomineeCreateRequest,
    principal: BeneficiaryPrincipal,
    db: AsyncSession = Depends(get_db),
) -> NomineeResponse:
    return await _ben_service.add_nominee(db, principal, payload)


@router.delete("/nominees/{nominee_id}")
async def delete_nominee(
    nominee_id: str,
    principal: BeneficiaryPrincipal,
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    return await _ben_service.delete_nominee(db, principal, nominee_id)


@router.get("/grievances", response_model=list[GrievanceTicketResponse])
async def list_grievances(
    principal: BeneficiaryPrincipal,
    db: AsyncSession = Depends(get_db),
) -> list[GrievanceTicketResponse]:
    return await _ben_service.list_grievances(db, principal)


@router.post("/grievances", response_model=GrievanceTicketResponse)
async def create_grievance(
    payload: GrievanceCreateRequest,
    principal: BeneficiaryPrincipal,
    db: AsyncSession = Depends(get_db),
) -> GrievanceTicketResponse:
    return await _ben_service.create_grievance(db, principal, payload)


@router.get("/sms-prefs", response_model=dict[str, bool])
async def get_sms_prefs(
    principal: BeneficiaryPrincipal,
    db: AsyncSession = Depends(get_db),
) -> dict[str, bool]:
    me = await _ben_service.get_me(db, principal)
    return {k: bool(v) for k, v in me.sms_prefs.items()}


@router.patch("/sms-prefs", response_model=dict[str, bool])
async def update_sms_prefs(
    payload: dict[str, bool],
    principal: BeneficiaryPrincipal,
    db: AsyncSession = Depends(get_db),
) -> dict[str, bool]:
    me = await _ben_service.update_me(
        db, principal, BeneficiaryProfileUpdateRequest(sms_prefs=payload)
    )
    return {k: bool(v) for k, v in me.sms_prefs.items()}
