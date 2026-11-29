from __future__ import annotations

from fastapi import APIRouter, Depends

from app.shared.auth_stub import RequireAnyAuthenticated, RequireFieldAndPhcMo
from app.voice.bhashini_client import run_voice_triage
from app.voice.clinical_voice_parser import VoiceTriageRequest, VoiceTriageResponse

router = APIRouter(tags=["voice"])


@router.get("/status", dependencies=[RequireAnyAuthenticated])
async def voice_status() -> dict[str, str]:
    return {"status": "ok", "module": "voice"}


@router.get("/supported-languages", dependencies=[RequireAnyAuthenticated])
async def supported_languages() -> list[dict[str, str]]:
    return [
        {"code": "mr", "name": "Marathi"},
        {"code": "hi", "name": "Hindi"},
        {"code": "gon", "name": "Gondi"},
        {"code": "en", "name": "English"},
    ]


@router.post(
    "/triage",
    response_model=VoiceTriageResponse,
    dependencies=[RequireFieldAndPhcMo],
)
async def voice_triage(payload: VoiceTriageRequest) -> VoiceTriageResponse:
    return await run_voice_triage(payload)
