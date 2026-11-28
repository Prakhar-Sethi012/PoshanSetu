from fastapi import APIRouter, Body, Cookie, Depends, Request, Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.schemas import (
    LoginRequest,
    LogoutRequest,
    OutboxBatchRequest,
    OutboxBatchResponse,
    PrincipalWithPrefs,
    RefreshRequest,
    TokenResponse,
)
from app.auth.service import (
    REFRESH_COOKIE_NAME,
    AuthService,
    SyncOutboxService,
)
from app.auth.security import REFRESH_TOKEN_TTL_DAYS
from app.core.rate_limit import get_client_ip
from app.shared.auth_stub import Principal, require_role
from app.shared.db import get_db
from app.shared.enums import Role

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


@router.get("/status", dependencies=[Depends(require_role())])
async def auth_status() -> dict[str, str]:
    return {"module": "auth", "status": "ready"}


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
    payload: LogoutRequest | None = Body(default=None),
    poshan_refresh_token: str | None = Cookie(default=None),
    principal: Principal = Depends(require_role()),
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
    principal: Principal = Depends(require_role()),
    db: AsyncSession = Depends(get_db),
) -> PrincipalWithPrefs:
    return await _auth_service.get_me(db, principal)


@sync_router.get("/status", dependencies=[Depends(require_role())])
async def sync_status() -> dict[str, str]:
    return {"module": "sync", "status": "ready"}


@sync_router.post("/outbox", response_model=OutboxBatchResponse)
async def process_sync_outbox(
    payload: OutboxBatchRequest,
    principal: Principal = Depends(
        require_role(
            Role.AWW,
            Role.ASHA,
            Role.SUPERVISOR,
            Role.CDPO,
            Role.PHC_MO,
        )
    ),
    db: AsyncSession = Depends(get_db),
) -> OutboxBatchResponse:
    return await _sync_service.process_batch(db, principal, payload.events)
