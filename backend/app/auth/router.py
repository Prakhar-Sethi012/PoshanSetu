from fastapi import APIRouter, Body, Cookie, Depends, Header, Request, Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.schemas import (
    ForgotMpinInitiateRequest,
    ForgotMpinInitiateResponse,
    LoginRequest,
    LogoutRequest,
    MobileUpdateInitiateRequest,
    MobileUpdateInitiateResponse,
    MobileUpdateVerifyRequest,
    OutboxBatchRequest,
    OutboxBatchResponse,
    PrincipalWithPrefs,
    ProfileUpdateRequest,
    RefreshRequest,
    ResendOtpRequest,
    ResendOtpResponse,
    ResetMpinRequest,
    ResetMpinResponse,
    TokenResponse,
)
from app.auth.service import (
    REFRESH_COOKIE_NAME,
    AuthService,
    SyncOutboxService,
)
from app.auth.security import REFRESH_TOKEN_TTL_DAYS
from app.core.rate_limit import get_client_ip
from app.shared.auth_stub import (
    AnyAuthenticatedPrincipal,
    ClinicalCarePrincipal,
    Principal,
    RequireAnyAuthenticated,
    resolve_principal_from_headers,
)
from app.shared.db import get_db

router = APIRouter(tags=["auth"])
sync_router = APIRouter(tags=["sync"])

_auth_service = AuthService()
_sync_service = SyncOutboxService()


def _set_refresh_cookie(response: Response, refresh_token: str) -> None:
    response.set_cookie(
        key=REFRESH_COOKIE_NAME,
        value=refresh_token,
        httponly=True,
        samesite="lax",
        max_age=REFRESH_TOKEN_TTL_DAYS * 24 * 3600,
        path="/api/v1/auth",
    )


@router.get("/status", dependencies=[RequireAnyAuthenticated])
async def auth_status() -> dict[str, str]:
    return {"status": "ok", "module": "auth"}


@router.post("/login", response_model=TokenResponse)
async def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    db: AsyncSession = Depends(get_db),
) -> TokenResponse:
    token_resp = await _auth_service.login(
        db,
        payload.phone_or_login,
        payload.mpin,
        client_ip=get_client_ip(request),
    )
    _set_refresh_cookie(response, token_resp.refresh_token)
    return token_resp


@router.post("/refresh", response_model=TokenResponse)
async def refresh(
    request: Request,
    response: Response,
    payload: RefreshRequest | None = Body(default=None),
    poshan_refresh_token: str | None = Cookie(default=None),
    db: AsyncSession = Depends(get_db),
) -> TokenResponse:
    raw_token = (
        (payload.refresh_token if payload else None)
        or poshan_refresh_token
        or request.cookies.get(REFRESH_COOKIE_NAME)
        or ""
    )
    token_resp = await _auth_service.refresh(db, raw_token)
    _set_refresh_cookie(response, token_resp.refresh_token)
    return token_resp


@router.post("/logout")
async def logout(
    request: Request,
    response: Response,
    principal: AnyAuthenticatedPrincipal,
    payload: LogoutRequest | None = Body(default=None),
    poshan_refresh_token: str | None = Cookie(default=None),
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    raw_token = (
        (payload.refresh_token if payload else None)
        or poshan_refresh_token
        or request.cookies.get(REFRESH_COOKIE_NAME)
    )
    await _auth_service.logout(db, raw_token, actor_id=principal.user_id)
    response.delete_cookie(key=REFRESH_COOKIE_NAME, path="/api/v1/auth")
    return {"status": "logged_out"}


@router.get("/me", response_model=PrincipalWithPrefs)
async def me(
    principal: AnyAuthenticatedPrincipal,
    db: AsyncSession = Depends(get_db),
) -> PrincipalWithPrefs:
    return await _auth_service.get_me(db, principal)


@router.patch("/me", response_model=PrincipalWithPrefs)
async def update_me(
    payload: ProfileUpdateRequest,
    principal: AnyAuthenticatedPrincipal,
    db: AsyncSession = Depends(get_db),
) -> PrincipalWithPrefs:
    return await _auth_service.update_profile(db, principal, payload)


@router.post("/me/mobile/initiate", response_model=MobileUpdateInitiateResponse)
async def initiate_mobile_update(
    payload: MobileUpdateInitiateRequest,
    principal: AnyAuthenticatedPrincipal,
    db: AsyncSession = Depends(get_db),
) -> MobileUpdateInitiateResponse:
    return await _auth_service.initiate_mobile_update(db, principal, payload)


@router.post("/me/mobile/verify", response_model=PrincipalWithPrefs)
async def verify_mobile_update(
    payload: MobileUpdateVerifyRequest,
    principal: AnyAuthenticatedPrincipal,
    db: AsyncSession = Depends(get_db),
) -> PrincipalWithPrefs:
    return await _auth_service.verify_mobile_update(db, principal, payload)


@router.post("/forgot-mpin/initiate", response_model=ForgotMpinInitiateResponse)
async def forgot_mpin_initiate(
    request: Request,
    payload: ForgotMpinInitiateRequest,
    db: AsyncSession = Depends(get_db),
) -> ForgotMpinInitiateResponse:
    return await _auth_service.forgot_mpin_initiate(
        db, payload, client_ip=get_client_ip(request)
    )


@router.post("/reset-mpin", response_model=ResetMpinResponse)
async def reset_mpin(
    request: Request,
    payload: ResetMpinRequest,
    db: AsyncSession = Depends(get_db),
) -> ResetMpinResponse:
    return await _auth_service.reset_mpin(
        db, payload, client_ip=get_client_ip(request)
    )


@router.post("/resend-otp", response_model=ResendOtpResponse)
async def resend_otp(
    payload: ResendOtpRequest,
    authorization: str | None = Header(default=None),
    x_dev_role: str | None = Header(default=None),
    x_dev_scope_id: str | None = Header(default=None),
    db: AsyncSession = Depends(get_db),
) -> ResendOtpResponse:
    principal: Principal | None = None
    if payload.purpose != "reset_mpin" or authorization is not None:
        principal = resolve_principal_from_headers(authorization, x_dev_role, x_dev_scope_id)
    return await _auth_service.resend_otp(db, principal, payload)


@sync_router.get("/status", dependencies=[RequireAnyAuthenticated])
async def sync_status() -> dict[str, str]:
    return {"status": "ok", "module": "sync"}


@sync_router.post("/outbox", response_model=OutboxBatchResponse)
async def process_sync_outbox(
    payload: OutboxBatchRequest,
    principal: ClinicalCarePrincipal,
    db: AsyncSession = Depends(get_db),
) -> OutboxBatchResponse:
    return await _sync_service.process_batch(db, principal, payload.events)
