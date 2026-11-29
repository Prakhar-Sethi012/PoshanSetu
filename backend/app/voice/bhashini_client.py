from __future__ import annotations

import logging

import httpx

from app.core.config import get_settings
from app.voice.clinical_voice_parser import (
    VoiceTriageRequest,
    VoiceTriageResponse,
    parse_clinical_voice,
)

logger = logging.getLogger("poshan_setu.voice")

_BHASHINI_PIPELINE_URL = "https://dhruva-api.bhashini.gov.in/services/inference/pipeline"


async def run_voice_triage(request: VoiceTriageRequest) -> VoiceTriageResponse:
    """Invoke Bhashini ASR/NMT/TTS when configured, or fall back cleanly to offline clinical parser."""
    settings = get_settings()
    api_key = settings.bhashini_api_key.strip()
    user_id = settings.bhashini_user_id.strip()

    if not api_key or not user_id or not request.audio_base64:
        return parse_clinical_voice(request, mode="offline_fallback")

    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            resp = await client.post(
                _BHASHINI_PIPELINE_URL,
                headers={"Authorization": api_key, "userID": user_id},
                json={
                    "pipelineTasks": [{"taskType": "asr", "config": {"language": {"sourceLanguage": request.language}}}],
                    "inputData": {"audio": [{"audioContent": request.audio_base64}]},
                },
            )
            resp.raise_for_status()
            data = resp.json()
            transcript = (
                data.get("pipelineResponse", [{}])[0]
                .get("output", [{}])[0]
                .get("source")
            )
            return parse_clinical_voice(
                request,
                override_transcript=transcript or request.transcript_text,
                mode="bhashini_live",
            )
    except Exception as exc:
        logger.warning("Bhashini live call failed (%s); using offline_fallback.", exc)
        return parse_clinical_voice(request, mode="offline_fallback")
