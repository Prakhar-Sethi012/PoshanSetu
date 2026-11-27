import os
from pathlib import Path
from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.routing import APIRoute, _EffectiveRouteContext, _IncludedRouter
from starlette.routing import BaseRoute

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


def create_app() -> FastAPI:
    """FastAPI application factory enforcing strict ENV=demo guard for demo routes."""
    application = FastAPI(
        title="PoshanSetu API",
        version="0.1.0",
        description="Maternal & Early Childhood Nutrition Data Governance & Decision-Support Platform",
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @application.get("/health")
    async def health() -> dict[str, str]:
        return {
            "status": "ok",
            "now_utc": get_now().isoformat(),
            "env": os.getenv("ENV", "demo"),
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
    if os.getenv("ENV", "demo").lower() == "demo":
        application.include_router(demo_router, prefix="/api/v1/demo")
        application.include_router(demo_outbox_router, prefix="/api/v1/demo/mock-sms-outbox")

    _flatten_included_routers(application)
    return application


def _unwrap_router_branch(branch: _IncludedRouter) -> list[BaseRoute]:
    resolved: list[BaseRoute] = []
    for cand in branch.effective_candidates():
        if isinstance(cand, _IncludedRouter):
            resolved.extend(_unwrap_router_branch(cand))
        elif isinstance(cand, _EffectiveRouteContext):
            if isinstance(cand.original_route, APIRoute):
                resolved.append(
                    APIRoute(
                        path=cand.path,
                        endpoint=cand.endpoint,
                        response_model=cand.response_model,
                        status_code=cand.status_code,
                        tags=cand.tags,
                        dependencies=cand.dependencies,
                        summary=cand.summary,
                        description=cand.description,
                        response_description=cand.response_description,
                        responses=cand.responses,
                        deprecated=cand.deprecated,
                        name=cand.name,
                        methods=cand.methods,
                        operation_id=cand.operation_id,
                        response_model_include=cand.response_model_include,
                        response_model_exclude=cand.response_model_exclude,
                        response_model_by_alias=cand.response_model_by_alias,
                        response_model_exclude_unset=cand.response_model_exclude_unset,
                        response_model_exclude_defaults=cand.response_model_exclude_defaults,
                        response_model_exclude_none=cand.response_model_exclude_none,
                        include_in_schema=cand.include_in_schema,
                        response_class=cand.response_class,
                        dependency_overrides_provider=cand.dependency_overrides_provider,
                        callbacks=cand.callbacks,
                        openapi_extra=cand.openapi_extra,
                        generate_unique_id_function=cand.generate_unique_id_function,
                        strict_content_type=getattr(cand, "strict_content_type", cand.original_route.strict_content_type),
                        max_body_size=getattr(cand, "max_body_size", None),
                        form_limits=getattr(
                            cand,
                            "form_limits",
                            getattr(cand.original_route, "form_limits", None),
                        ),
                    )
                )
            else:
                resolved.append(cand.starlette_route)
    return resolved


def _flatten_included_routers(application: FastAPI) -> None:
    """Flatten FastAPI 0.165+ lazy _IncludedRouter branches into concrete APIRoute entries."""
    flat: list[BaseRoute] = []
    for route in application.router.routes:
        if isinstance(route, _IncludedRouter):
            flat.extend(_unwrap_router_branch(route))
        else:
            flat.append(route)
    application.router.routes = flat
    application.router._mark_routes_changed()


app = create_app()
