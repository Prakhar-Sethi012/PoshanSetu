import os
from pathlib import Path
from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

_ROOT_ENV = Path(__file__).resolve().parents[2] / ".env"
if _ROOT_ENV.exists():
    load_dotenv(_ROOT_ENV, override=False)
else:
    load_dotenv(override=False)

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

app = FastAPI(
    title="PoshanSetu API",
    version="0.1.0",
    description="Maternal & Early Childhood Nutrition Data Governance & Decision-Support Platform",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
async def health() -> dict[str, str]:
    return {
        "status": "ok",
        "now_utc": get_now().isoformat(),
        "env": os.getenv("ENV", "demo"),
    }


# Dev A routers
app.include_router(auth_router, prefix="/api/v1/auth")
app.include_router(sync_router, prefix="/api/v1/sync")
app.include_router(identity_router, prefix="/api/v1/identity")
app.include_router(splink_router, prefix="/api/v1/splink")
app.include_router(consent_router, prefix="/api/v1/consent")
app.include_router(fhir_router, prefix="/api/v1/fhir")
app.include_router(cases_router, prefix="/api/v1/cases")
app.include_router(handovers_router, prefix="/api/v1/handovers")
app.include_router(ack_router, prefix="/api/v1/ack")
app.include_router(qr_router, prefix="/api/v1/qr")
app.include_router(phc_router, prefix="/api/v1/phc")
app.include_router(cdpo_router, prefix="/api/v1/cdpo")
app.include_router(audit_router, prefix="/api/v1/audit")
app.include_router(governance_router, prefix="/api/v1/governance")

# Dev B routers
app.include_router(ingest_router, prefix="/api/v1/ingest")
app.include_router(measurements_router, prefix="/api/v1/measurements")
app.include_router(quality_router, prefix="/api/v1/quality")
app.include_router(clinical_router, prefix="/api/v1/clinical")
app.include_router(ml_router, prefix="/api/v1/ml")
app.include_router(voice_router, prefix="/api/v1/voice")
app.include_router(webhooks_router, prefix="/api/v1/webhooks")
app.include_router(analytics_router, prefix="/api/v1/analytics")

# Demo-only routes
if os.getenv("ENV", "demo") == "demo":
    app.include_router(demo_router, prefix="/api/v1/demo")
    app.include_router(demo_outbox_router, prefix="/api/v1/demo/mock-sms-outbox")
