from __future__ import annotations

import json
import logging
from typing import Any

import httpx

from app.core.config import get_settings
from app.core.redis_client import get_async_redis_client
from app.shared.clock import get_now
from app.voice.clinical_voice_parser import (
    VoiceTriageRequest,
    VoiceTriageResponse,
    parse_clinical_voice,
)

logger = logging.getLogger("poshan_setu.voice")

_ULCA_PIPELINE_CONFIG_URL = (
    "https://meity-auth.ulcacontrib.org/ulca/apis/v0/model/getModelsPipeline"
)
_BHASHINI_PIPELINE_URL = "https://dhruva-api.bhashini.gov.in/services/inference/pipeline"
_ULCA_PIPELINE_ID = "64392f96daac500b55c543cd"
_ULCA_CACHE_TTL_SECONDS = 86400
_LOCAL_ULCA_CACHE: dict[str, tuple[float, dict[str, Any]]] = {}


def _extract_ulca_endpoint(data: dict[str, Any], default_api_key: str) -> dict[str, Any]:
    endpoint = data.get("pipelineInferenceAPIEndPoint") or {}
    auth_info = endpoint.get("inferenceApiKey") or {}
    service_id: str | None = None
    for item in data.get("pipelineResponseConfig") or []:
        if item.get("taskType") == "asr":
            cfgs = item.get("config") or []
            if cfgs and cfgs[0].get("serviceId"):
                service_id = str(cfgs[0]["serviceId"])
                break
    return {
        "callback_url": str(endpoint.get("callbackUrl") or _BHASHINI_PIPELINE_URL),
        "auth_header_name": str(auth_info.get("name") or "Authorization"),
        "auth_header_value": str(auth_info.get("value") or default_api_key),
        "service_id": service_id,
    }


async def _get_ulca_pipeline_config(
    client: httpx.AsyncClient,
    *,
    source_language: str,
    user_id: str,
    api_key: str,
) -> dict[str, Any]:
    cache_key = f"bhashini:ulca_config:{source_language}"
    now_ts = get_now().timestamp()

    local_entry = _LOCAL_ULCA_CACHE.get(cache_key)
    if local_entry is not None and local_entry[0] > now_ts:
        return local_entry[1]

    try:
        redis_client = get_async_redis_client()
        cached_raw = await redis_client.get(cache_key)
        if cached_raw:
            parsed = json.loads(cached_raw.decode("utf-8") if isinstance(cached_raw, bytes) else cached_raw)
            _LOCAL_ULCA_CACHE[cache_key] = (now_ts + _ULCA_CACHE_TTL_SECONDS, parsed)
            return parsed
    except Exception:
        pass

    config_resp = await client.post(
        _ULCA_PIPELINE_CONFIG_URL,
        headers={"ulcaApiKey": api_key, "userID": user_id},
        json={
            "pipelineTasks": [
                {
                    "taskType": "asr",
                    "config": {"language": {"sourceLanguage": source_language}},
                }
            ],
            "pipelineRequestConfig": {"pipelineId": _ULCA_PIPELINE_ID},
        },
    )
    config_resp.raise_for_status()
    parsed = _extract_ulca_endpoint(config_resp.json(), api_key)
    _LOCAL_ULCA_CACHE[cache_key] = (now_ts + _ULCA_CACHE_TTL_SECONDS, parsed)
    try:
        redis_client = get_async_redis_client()
        await redis_client.set(cache_key, json.dumps(parsed), ex=_ULCA_CACHE_TTL_SECONDS)
    except Exception:
        pass
    return parsed


async def run_voice_triage(request: VoiceTriageRequest) -> VoiceTriageResponse:
    """Invoke 2-step ULCA/Bhashini ASR when configured & enabled, else offline clinical parser."""
    settings = get_settings()
    api_key = settings.bhashini_api_key.strip()
    user_id = settings.bhashini_user_id.strip()

    if settings.mock_bhashini or not api_key or not user_id or not request.audio_base64:
        return parse_clinical_voice(request, mode="offline_fallback")

    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            ulca_cfg = await _get_ulca_pipeline_config(
                client,
                source_language=request.language,
                user_id=user_id,
                api_key=api_key,
            )
            asr_config: dict[str, Any] = {
                "language": {"sourceLanguage": request.language}
            }
            if ulca_cfg.get("service_id"):
                asr_config["serviceId"] = ulca_cfg["service_id"]

            resp = await client.post(
                ulca_cfg["callback_url"],
                headers={
                    ulca_cfg["auth_header_name"]: ulca_cfg["auth_header_value"],
                    "userID": user_id,
                },
                json={
                    "pipelineTasks": [{"taskType": "asr", "config": asr_config}],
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
