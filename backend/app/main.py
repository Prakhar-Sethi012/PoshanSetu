from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import get_settings, require_demo_mode, validate_runtime_security
from app.shared.clock import get_now
from app.auth.router import router as auth_router, sync_router
from app.identity.router import router as identity_router, splink_router
from app.consent.router import router as consent_router
from app.fhir.router import router as fhir_router
from app.cases.router import router as cases_router, phc_router, cdpo_router
from app.handovers.router import router as handovers_router, ack_router, qr_router
from app.governance.router import router as governance_router, audit_router
from app.demo.router import router as demo_router
from app.ingestion.router import router as ingest_router, measurements_router
from app.quality.router import router as quality_router
from app.clinical.router import router as clinical_router
from app.ml_ranker.router import router as ml_router
from app.voice.router import router as voice_router
from app.notifications.router import router as webhooks_router, demo_outbox_router
from app.analytics.router import router as analytics_router


def create_app() -> FastAPI:
    """FastAPI application factory enforcing fail-closed runtime config, CORS, and ENV=demo guard."""
    settings = validate_runtime_security()

    application = FastAPI(
        title="PoshanSetu API",
        version="0.1.0",
        description="Maternal & Early Childhood Nutrition Data Governance & Decision-Support Platform",
    )

    allowed_origins = settings.cors_origin_list
    if not allowed_origins or "*" in allowed_origins:
        allowed_origins = ["http://localhost:5173", "http://127.0.0.1:5173"]

    allowed_headers = ["Authorization", "Content-Type", "X-Requested-With", "Accept", "Origin"]
    if settings.env in {"development", "demo"} and settings.auth_stub_mode:
        allowed_headers.extend(["X-Dev-Role", "X-Dev-Scope-Id"])

    application.add_middleware(
        CORSMiddleware,
        allow_origins=allowed_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=allowed_headers,
    )

    @application.get("/health")
    async def health() -> dict[str, str]:
        return {
            "status": "ok",
            "now_utc": get_now().isoformat(),
            "env": get_settings().env,
        }

    # Dev A routers
    application.include_router(auth_router, prefix="/api/v1/auth")
    application.include_router(sync_router, prefix="/api/v1/sync")
    application.include_router(identity_router, prefix="/api/v1/identity")
    application.include_router(splink_router, prefix="/api/v1/splink")
    application.include_router(consent_router, prefix="/api/v1/consent")
    application.include_router(fhir_router, prefix="/api/v1/fhir")
    application.include_router(cases_router, prefix="/api/v1/cases")
    application.include_router(handovers_router, prefix="/api/v1/handovers")
    application.include_router(ack_router, prefix="/api/v1/ack")
    application.include_router(qr_router, prefix="/api/v1/qr")
    application.include_router(phc_router, prefix="/api/v1/phc")
    application.include_router(cdpo_router, prefix="/api/v1/cdpo")
    application.include_router(audit_router, prefix="/api/v1/audit")
    application.include_router(governance_router, prefix="/api/v1/governance")

    # Dev B routers
    application.include_router(ingest_router, prefix="/api/v1/ingest")
    application.include_router(measurements_router, prefix="/api/v1/measurements")
    application.include_router(quality_router, prefix="/api/v1/quality")
    application.include_router(clinical_router, prefix="/api/v1/clinical")
    application.include_router(ml_router, prefix="/api/v1/ml")
    application.include_router(voice_router, prefix="/api/v1/voice")
    application.include_router(webhooks_router, prefix="/api/v1/webhooks")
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
