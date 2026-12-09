from contextlib import asynccontextmanager
import json
import logging
from pathlib import Path
import time
from uuid import uuid4

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text

from app.core.config import get_settings, require_demo_mode, validate_runtime_security
from app.core.redis_client import close_async_redis, ping_async_redis
from app.ml_ranker.trainer import load_or_train_tier2_bundle
from app.shared.clock import get_now
from app.shared.db import AsyncSessionLocal, engine
from app.auth.router import router as auth_router, sync_router
from app.identity.router import router as identity_router, splink_router
from app.immunizations.router import router as immunizations_router
from app.consent.router import router as consent_router
from app.fhir.router import router as fhir_router
from app.cases.router import router as cases_router, phc_router, cdpo_router
from app.asha.router import router as asha_router
from app.aww.router import router as aww_router
from app.beneficiary.router import router as beneficiary_router
from app.oversight.router import router as oversight_router
from app.stock.router import router as stock_router
from app.media.router import router as media_router
from app.handovers.router import router as handovers_router, ack_router, qr_router
from app.governance.router import router as governance_router, audit_router
from app.demo.router import router as demo_router
from app.ingestion.router import router as ingest_router, measurements_router
from app.quality.router import router as quality_router
from app.clinical.router import router as clinical_router
from app.ml_ranker.router import router as ml_router
from app.voice.router import router as voice_router
from app.notifications.router import (
    demo_outbox_router,
    notifications_router,
    router as webhooks_router,
)
from app.analytics.router import router as analytics_router
from app.cdpo.router import router as phase4_cdpo_router

_http_logger = logging.getLogger("poshan_setu.http")

_HTTP_STATUS_CODES: dict[int, str] = {
    400: "BAD_REQUEST",
    401: "UNAUTHORIZED",
    403: "FORBIDDEN",
    404: "NOT_FOUND",
    409: "CONFLICT",
    413: "PAYLOAD_TOO_LARGE",
    422: "VALIDATION_ERROR",
    429: "RATE_LIMITED",
    503: "SERVICE_UNAVAILABLE",
}


def _request_id_for(request: Request) -> str:
    rid = getattr(request.state, "request_id", None)
    if rid:
        return str(rid)
    new_id = request.headers.get("X-Request-ID") or uuid4().hex
    request.state.request_id = new_id
    return new_id


@asynccontextmanager
async def _lifespan(application: FastAPI):
    del application
    Path(get_settings().media_storage_dir).mkdir(parents=True, exist_ok=True)
    load_or_train_tier2_bundle()
    yield
    await close_async_redis()
    await engine.dispose()


def create_app() -> FastAPI:
    """FastAPI application factory enforcing fail-closed runtime config, CORS, observability, and guards."""
    settings = validate_runtime_security()
    Path(settings.media_storage_dir).mkdir(parents=True, exist_ok=True)
    is_prod = settings.env == "production"

    application = FastAPI(
        title="PoshanSetu API",
        version="0.1.0",
        description="Maternal & Early Childhood Nutrition Data Governance & Decision-Support Platform",
        docs_url=None if is_prod else "/docs",
        redoc_url=None if is_prod else "/redoc",
        openapi_url=None if is_prod else "/openapi.json",
        lifespan=_lifespan,
    )

    allowed_origins = settings.cors_origin_list
    if not allowed_origins or "*" in allowed_origins:
        allowed_origins = ["http://localhost:5173", "http://127.0.0.1:5173"]

    allowed_headers = [
        "Authorization",
        "Content-Type",
        "X-Requested-With",
        "X-Request-ID",
        "X-Device-Id",
        "Accept",
        "Origin",
    ]
    if settings.env in {"development", "demo"} and settings.auth_stub_mode:
        allowed_headers.extend(["X-Dev-Role", "X-Dev-Scope-Id"])

    application.add_middleware(
        CORSMiddleware,
        allow_origins=allowed_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=allowed_headers,
    )

    @application.middleware("http")
    async def request_id_and_structured_logging(request: Request, call_next):
        req_id = _request_id_for(request)
        t0 = time.perf_counter()
        response = await call_next(request)
        elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        response.headers["X-Request-ID"] = req_id
        _http_logger.info(
            json.dumps(
                {
                    "request_id": req_id,
                    "method": request.method,
                    "path": request.url.path,
                    "status_code": response.status_code,
                    "latency_ms": elapsed_ms,
                }
            )
        )
        return response

    @application.exception_handler(HTTPException)
    async def http_exception_handler(request: Request, exc: HTTPException) -> JSONResponse:
        req_id = _request_id_for(request)
        headers = dict(exc.headers or {})
        custom_code = headers.pop("X-Error-Code", None)
        headers["X-Request-ID"] = req_id
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "code": custom_code or _HTTP_STATUS_CODES.get(exc.status_code, f"HTTP_{exc.status_code}"),
                "detail": exc.detail,
                "request_id": req_id,
            },
            headers=headers,
        )

    @application.exception_handler(RequestValidationError)
    async def validation_exception_handler(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        req_id = _request_id_for(request)
        return JSONResponse(
            status_code=422,
            content={
                "code": "VALIDATION_ERROR",
                "detail": jsonable_encoder(exc.errors()),
                "request_id": req_id,
            },
            headers={"X-Request-ID": req_id},
        )

    @application.exception_handler(Exception)
    async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
        req_id = _request_id_for(request)
        _http_logger.exception("Unhandled error request_id=%s path=%s: %s", req_id, request.url.path, exc)
        return JSONResponse(
            status_code=500,
            content={
                "code": "INTERNAL_SERVER_ERROR",
                "detail": "Internal server error",
                "request_id": req_id,
            },
            headers={"X-Request-ID": req_id},
        )

    @application.get("/health")
    async def health() -> dict[str, str]:
        db_status = "error"
        try:
            async with AsyncSessionLocal() as db:
                await db.execute(text("SELECT 1"))
            db_status = "ok"
        except Exception:
            db_status = "error"
        redis_status = await ping_async_redis()
        overall = "ok" if db_status == "ok" and redis_status != "error" else "degraded"
        return {
            "status": overall,
            "now_utc": get_now().isoformat(),
            "env": get_settings().env,
            "db": db_status,
            "redis": redis_status,
        }

    # Dev A routers
    application.include_router(auth_router, prefix="/api/v1/auth")
    application.include_router(sync_router, prefix="/api/v1/sync")
    application.include_router(identity_router, prefix="/api/v1/identity")
    application.include_router(splink_router, prefix="/api/v1/splink")
    application.include_router(consent_router, prefix="/api/v1/consent")
    application.include_router(fhir_router, prefix="/api/v1/fhir")
    application.include_router(cases_router, prefix="/api/v1/cases")
    application.include_router(asha_router, prefix="/api/v1/asha")
    application.include_router(aww_router, prefix="/api/v1/aww")
    application.include_router(beneficiary_router, prefix="/api/v1/beneficiary")
    application.include_router(oversight_router, prefix="/api/v1/oversight")
    application.include_router(stock_router, prefix="/api/v1/stock")
    application.include_router(media_router, prefix="/api/v1/media")
    application.include_router(handovers_router, prefix="/api/v1/handovers")
    application.include_router(ack_router, prefix="/api/v1/ack")
    application.include_router(qr_router, prefix="/api/v1/qr")
    application.include_router(phc_router, prefix="/api/v1/phc")
    application.include_router(cdpo_router, prefix="/api/v1/cdpo")
    application.include_router(phase4_cdpo_router, prefix="/api/v1/cdpo")
    application.include_router(audit_router, prefix="/api/v1/audit")
    application.include_router(governance_router, prefix="/api/v1/governance")

    # Dev B routers
    application.include_router(ingest_router, prefix="/api/v1/ingest")
    application.include_router(measurements_router, prefix="/api/v1/measurements")
    application.include_router(quality_router, prefix="/api/v1/quality")
    application.include_router(clinical_router, prefix="/api/v1/clinical")
    application.include_router(immunizations_router, prefix="/api/v1/immunizations")
    application.include_router(ml_router, prefix="/api/v1/ml")
    application.include_router(voice_router, prefix="/api/v1/voice")
    application.include_router(webhooks_router, prefix="/api/v1/webhooks")
    application.include_router(notifications_router, prefix="/api/v1/notifications")
    application.include_router(analytics_router, prefix="/api/v1/analytics")

    # Hard production guard: never mount /api/v1/demo* outside ENV=demo
    if settings.env == "demo":
        application.include_router(
            demo_router,
            prefix="/api/v1/demo",
            dependencies=[Depends(require_demo_mode)],
        )
        application.include_router(
            demo_outbox_router,
            prefix="/api/v1/demo/mock-sms-outbox",
            dependencies=[Depends(require_demo_mode)],
        )

    return application


app = create_app()
