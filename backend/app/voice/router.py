from __future__ import annotations

from fastapi import APIRouter

from app.voice.bhashini_client import run_voice_triage
from app.voice.clinical_voice_parser import VoiceTriageRequest, VoiceTriageResponse

router = APIRouter(tags=["voice"])


@router.get("/status")
async def voice_status() -> dict[str, str]:
    return {"module": "voice", "status": "ok"}


@router.get("/supported-languages")
async def supported_languages() -> list[dict[str, str]]:
    return [
        {"code": "mr", "name": "Marathi"},
        {"code": "hi", "name": "Hindi"},
        {"code": "gon", "name": "Gondi"},
        {"code": "en", "name": "English"},
    ]


@router.post("/triage", response_model=VoiceTriageResponse)
async def voice_triage(payload: VoiceTriageRequest) -> VoiceTriageResponse:
    return await run_voice_triage(payload)
