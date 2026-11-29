from __future__ import annotations

import re
from typing import Any, Literal
from pydantic import BaseModel, Field, model_validator

_ID_PATTERN = r"^[A-Za-z0-9_.:-]+$"


class VoiceTriageRequest(BaseModel):
    pseudonym_id: str = Field(min_length=3, max_length=64, pattern=_ID_PATTERN)
    awc_id: str = Field(min_length=3, max_length=64, pattern=_ID_PATTERN)
    language: Literal["en", "hi", "mr", "gon"] = "mr"
    transcript_text: str | None = Field(default=None, max_length=4000)
    audio_base64: str | None = Field(default=None, max_length=7_000_000)

    @model_validator(mode="after")
    def _require_transcript_or_audio(self) -> "VoiceTriageRequest":
        has_transcript = bool(self.transcript_text and self.transcript_text.strip())
        has_audio = bool(self.audio_base64 and self.audio_base64.strip())
        if not has_transcript and not has_audio:
            raise ValueError(
                "At least one of non-blank transcript_text or audio_base64 must be provided"
            )
        return self


class VoiceTriageResponse(BaseModel):
    pseudonym_id: str
    language: Literal["en", "hi", "mr", "gon"]
    mode: Literal["bhashini_live", "offline_fallback"]
    normalized_english_text: str
    extracted_measurements: dict[str, Any] = Field(default_factory=dict)
    extracted_danger_signs: list[str] = Field(default_factory=list)
    spoken_guidance_text: str
    audio_base64: str | None = None


_WEIGHT_PATTERNS = (
    re.compile(r"(?:वजन|बरुव|weight)\s*[:\-]?\s*(\d+(?:\.\d+)?)", re.IGNORECASE),
    re.compile(r"(\d+(?:\.\d+)?)\s*(?:किलो|किलोग्राम|kg)\b", re.IGNORECASE),
)
_HEIGHT_PATTERNS = (
    re.compile(r"(?:उंची|ऊंचाई|उंचा|height|length)\s*[:\-]?\s*(\d+(?:\.\d+)?)", re.IGNORECASE),
    re.compile(r"(\d+(?:\.\d+)?)\s*(?:सेमी|से\.मी\.|cm)\b", re.IGNORECASE),
)
_MUAC_PATTERNS = (
    re.compile(r"(?:दंडघेर|एमयूएसी|muac)\s*[:\-]?\s*(\d+(?:\.\d+)?)", re.IGNORECASE),
)

_OEDEMA_KEYWORDS = ("सूज", "सूजन", "सुज", "oedema", "edema", "swelling")
_DANGER_KEYWORD_MAP: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("HIGH_FEVER", ("ताप", "बुखार", "fever")),
    ("NOT_ABLE_TO_DRINK", ("दूध पीत नाही", "दूध नहीं पी रहा", "not feeding", "unable to drink")),
    ("PERSISTENT_VOMITING", ("उलट्या", "उल्टी", "vomiting")),
    ("LETHARGIC", ("सुस्त", "lethargic", "unconscious")),
    ("CONVULSIONS", ("झटके", "convulsions", "fits")),
)

_GUIDANCE_TEMPLATES: dict[str, dict[str, str]] = {
    "urgent": {
        "mr": "तात्काळ चेतावणी: बाळामध्ये सूज किंवा धोक्याची लक्षणे आहेत. कृपया त्वरित PHC किंवा NRC येथे संदर्भित करा.",
        "hi": "तत्काल चेतावनी: बच्चे में सूजन या खतरे के लक्षण हैं। कृपया तुरंत PHC या NRC रेफर करें।",
        "gon": "तुरंत चेतावणी: पीला तें सुज या धोक्याची लक्षणे मंता. त्वरित PHC या NRC ते कळवा.",
        "en": "Urgent alert: oedema or danger signs detected. Refer immediately to PHC or NRC Express Lane.",
    },
    "routine": {
        "mr": "नोंद घेतली आहे: वजन व उंची अद्यतनित केली आहे. नियमित पोषण समुपदेशन व पुढील मोजमाप सुरू ठेवा.",
        "hi": "रिकॉर्ड दर्ज: वजन और ऊंचाई अपडेट कर दी गई है। नियमित पोषण परामर्श और अगली जांच जारी रखें।",
        "gon": "नोंद जाली: बरुव अन उंचा अपडेट जाले. नियमित पोषण सल्ला चालू ठेवा.",
        "en": "Recorded: weight and height captured. Continue routine nutrition counselling and follow-up.",
    },
}


def parse_clinical_voice(
    request: VoiceTriageRequest,
    override_transcript: str | None = None,
    mode: Literal["bhashini_live", "offline_fallback"] = "offline_fallback",
) -> VoiceTriageResponse:
    """Deterministic multilingual clinical NLP extractor for Marathi, Hindi, Gondi, and English."""
    text_in = (override_transcript or request.transcript_text or "").strip()
    extracted: dict[str, Any] = {}

    for pat in _WEIGHT_PATTERNS:
        m = pat.search(text_in)
        if m:
            extracted["weight_kg"] = float(m.group(1))
            break

    for pat in _HEIGHT_PATTERNS:
        m = pat.search(text_in)
        if m:
            extracted["height_cm"] = float(m.group(1))
            break

    for pat in _MUAC_PATTERNS:
        m = pat.search(text_in)
        if m:
            extracted["muac_cm"] = float(m.group(1))
            break

    lowered = text_in.lower()
    if any(kw in text_in or kw in lowered for kw in _OEDEMA_KEYWORDS):
        extracted["oedema_grade"] = "+"
    else:
        extracted["oedema_grade"] = "NONE"

    danger_signs: list[str] = []
    for code, keywords in _DANGER_KEYWORD_MAP:
        if any(kw in text_in or kw in lowered for kw in keywords):
            danger_signs.append(code)

    parts: list[str] = []
    if "weight_kg" in extracted:
        parts.append(f"weight={extracted['weight_kg']}kg")
    if "height_cm" in extracted:
        parts.append(f"height={extracted['height_cm']}cm")
    if "muac_cm" in extracted:
        parts.append(f"muac={extracted['muac_cm']}cm")
    if extracted["oedema_grade"] != "NONE":
        parts.append(f"oedema={extracted['oedema_grade']}")
    if danger_signs:
        parts.append(f"danger_signs={','.join(danger_signs)}")

    normalized_english = "; ".join(parts) if parts else (text_in or "No clinical measurements extracted")
    tier_key = "urgent" if (extracted["oedema_grade"] != "NONE" or danger_signs) else "routine"
    spoken_guidance = _GUIDANCE_TEMPLATES[tier_key][request.language]

    return VoiceTriageResponse(
        pseudonym_id=request.pseudonym_id,
        language=request.language,
        mode=mode,
        normalized_english_text=normalized_english,
        extracted_measurements=extracted,
        extracted_danger_signs=danger_signs,
        spoken_guidance_text=spoken_guidance,
        audio_base64=None,
    )
