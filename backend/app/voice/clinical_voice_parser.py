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

_DEVANAGARI_DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")

_DECIMAL_MARKERS = frozenset(
    {
        "पॉईंट",
        "पॉइंट",
        "पाईंट",
        "पाइंट",
        "पॉइन्ट",
        "दशांश",
        "दशमलव",
        "point",
        "dot",
    }
)

_HUNDRED_MARKERS = frozenset({"शंभर", "सौ", "hundred"})

_STANDALONE_FRACTIONS: dict[str, float] = {
    "अर्धा": 0.5,
    "अर्ध": 0.5,
    "आधा": 0.5,
    "half": 0.5,
    "पाव": 0.25,
    "quarter": 0.25,
    "दीड": 1.5,
    "डेढ़": 1.5,
    "अडीच": 2.5,
    "ढाई": 2.5,
}

_PREFIX_FRACTION_MODIFIERS: dict[str, float] = {
    "साडे": 0.5,
    "साढ़े": 0.5,
    "सव्वा": 0.25,
    "सवा": 0.25,
    "पावणे": -0.25,
    "पौने": -0.25,
}

_SPOKEN_INTEGERS: dict[str, int] = {
    # 0-9
    "शून्य": 0, "सिफर": 0, "zero": 0,
    "एक": 1, "one": 1,
    "दोन": 2, "दो": 2, "two": 2,
    "तीन": 3, "three": 3,
    "चार": 4, "four": 4,
    "पाच": 5, "पांच": 5, "पाँच": 5, "five": 5,
    "सहा": 6, "छह": 6, "छः": 6, "छ": 6, "six": 6,
    "सात": 7, "seven": 7,
    "आठ": 8, "eight": 8,
    "नऊ": 9, "नौ": 9, "nine": 9,
    # 10-19
    "दहा": 10, "दस": 10, "ten": 10,
    "अकरा": 11, "ग्यारह": 11, "eleven": 11,
    "बारा": 12, "बारह": 12, "twelve": 12,
    "तेरा": 13, "तेरह": 13, "thirteen": 13,
    "चौदा": 14, "चौदह": 14, "fourteen": 14,
    "पंधरा": 15, "पंद्रह": 15, "पन्द्रह": 15, "fifteen": 15,
    "सोळा": 16, "सोलह": 16, "sixteen": 16,
    "सतरा": 17, "सत्रह": 17, "seventeen": 17,
    "अठरा": 18, "अठारह": 18, "eighteen": 18,
    "एकोणीस": 19, "उन्नीस": 19, "nineteen": 19,
    # 20-29
    "वीस": 20, "बीस": 20, "twenty": 20,
    "एकवीस": 21, "इक्कीस": 21,
    "बावीस": 22, "बाईस": 22,
    "तेवीस": 23, "तेईस": 23,
    "चोवीस": 24, "चौबीस": 24,
    "पंचवीस": 25, "पच्चीस": 25,
    "सव्वीस": 26, "छब्बीस": 26,
    "सत्तावीस": 27, "सत्ताईस": 27,
    "अठ्ठावीस": 28, "अट्ठाईस": 28,
    "एकोणतीस": 29, "उनतीस": 29, "उनत्तीस": 29,
    # 30-39
    "तीस": 30, "thirty": 30,
    "एकतीस": 31, "इकतीस": 31, "इकत्तीस": 31,
    "बत्तीस": 32,
    "तेहतीस": 33, "तैंतीस": 33,
    "चौतीस": 34, "चौंतीस": 34,
    "पस्तीस": 35, "पैंतीस": 35,
    "छत्तीस": 36,
    "सदतीस": 37, "सैंतीस": 37,
    "अडतीस": 38, "अड़तीस": 38,
    "एकोणचाळीस": 39, "उनतालीस": 39,
    # 40-49
    "चाळीस": 40, "चालीस": 40, "forty": 40,
    "एक्केचाळीस": 41, "इकतालीस": 41,
    "बेचाळीस": 42, "बयालीस": 42,
    "त्रेचाळीस": 43, "तैंतालीस": 43, "तितालीस": 43,
    "चव्वेचाळीस": 44, "चौवालीस": 44,
    "पंचेचाळीस": 45, "पैंतालीस": 45,
    "शेचाळीस": 46, "छियालीस": 46,
    "सत्तेचाळीस": 47, "सैंतालीस": 47,
    "अठ्ठेचाळीस": 48, "अड़तालीस": 48,
    "एकोणपन्नास": 49, "उनचास": 49,
    # 50-59
    "पन्नास": 50, "पचास": 50, "fifty": 50,
    "एक्कावन्न": 51, "इक्यावन": 51,
    "बावन्न": 52, "बावन": 52,
    "त्रेपन्न": 53, "तिरेपन": 53,
    "चोपन्न": 54, "चौवन": 54,
    "पंचावन्न": 55, "पचपन": 55,
    "छप्पन्न": 56, "छप्पन": 56,
    "सत्तावन्न": 57, "सत्तावन": 57,
    "अठ्ठावन्न": 58, "अट्ठावन": 58,
    "एकोणसाठ": 59, "उनसठ": 59,
    # 60-69
    "साठ": 60, "sixty": 60,
    "एकसष्ट": 61, "इकसठ": 61,
    "बासष्ट": 62, "बासठ": 62,
    "त्रेसष्ट": 63, "तिरसठ": 63,
    "चौसष्ट": 64, "चौंसठ": 64,
    "पासष्ट": 65, "पैंसठ": 65,
    "सहासष्ट": 66, "छियासठ": 66,
    "सदुसष्ट": 67, "सड़सठ": 67, "सडसठ": 67,
    "अडुसष्ट": 68, "अड़सठ": 68, "अडसठ": 68,
    "एकोणसत्तर": 69, "उनहत्तर": 69,
    # 70-79
    "सत्तर": 70, "seventy": 70,
    "एक्काहत्तर": 71, "इकहत्तर": 71,
    "बाहत्तर": 72, "बहत्तर": 72,
    "त्र्याहत्तर": 73, "तिहत्तर": 73,
    "चौऱ्याहत्तर": 74, "चौरहत्तर": 74, "चौहत्तर": 74,
    "पंच्याहत्तर": 75, "पचहत्तर": 75,
    "शहात्तर": 76, "छिहत्तर": 76,
    "सत्याहत्तर": 77, "सतहत्तर": 77,
    "अठ्ठ्याहत्तर": 78, "अठहत्तर": 78,
    "एकोणऐंशी": 79, "उन्यासी": 79, "उनासी": 79,
    # 80-89
    "ऐंशी": 80, "अस्सी": 80, "eighty": 80,
    "एक्क्याऐंशी": 81, "इक्यासी": 81,
    "ब्याऐंशी": 82, "बयासी": 82,
    "त्र्याऐंशी": 83, "तिरासी": 83,
    "चौऱ्याऐंशी": 84, "चौरासी": 84,
    "पंच्याऐंशी": 85, "पचासी": 85,
    "शहाऐंशी": 86, "छियासी": 86,
    "सत्याऐंशी": 87, "सतासी": 87,
    "अठ्ठ्याऐंशी": 88, "अठासी": 88,
    "एकोणनव्वद": 89, "नवासी": 89,
    # 90-100
    "नव्वद": 90, "नब्बे": 90, "ninety": 90,
    "एक्क्याण्णव": 91, "इक्यानवे": 91,
    "ब्याण्णव": 92, "बयानवे": 92,
    "त्र्याण्णव": 93, "तिरानवे": 93,
    "चौऱ्याण्णव": 94, "चौरानवे": 94,
    "पंच्याण्णव": 95, "पचानवे": 95,
    "शहाण्णव": 96, "छियानवे": 96,
    "सत्याण्णव": 97, "सत्तानवे": 97,
    "अठ्ठ्याण्णव": 98, "अट्ठानवे": 98,
    "नव्व्याण्णव": 99, "निन्यानवे": 99,
    "शंभर": 100, "सौ": 100, "hundred": 100,
}

_PUNCT_STRIP = ",;:!?।|()[]{}\"'"


def _parse_int_token(tok: str) -> int | None:
    clean = tok.strip(_PUNCT_STRIP).lower()
    if not clean:
        return None
    if clean in _SPOKEN_INTEGERS:
        return _SPOKEN_INTEGERS[clean]
    if clean.isdigit():
        return int(clean)
    return None


def _normalize_spoken_numbers(raw_text: str) -> str:
    """Convert Devanagari digits and Marathi/Hindi spoken numbers + decimal markers into ASCII numerals."""
    translated = raw_text.translate(_DEVANAGARI_DIGITS)
    tokens = translated.split()
    out: list[str] = []
    i = 0
    n_tok = len(tokens)

    while i < n_tok:
        raw_tok = tokens[i]
        clean = raw_tok.strip(_PUNCT_STRIP).lower()
        trailing = raw_tok[len(raw_tok.rstrip(_PUNCT_STRIP)):]
        leading = raw_tok[:len(raw_tok) - len(raw_tok.lstrip(_PUNCT_STRIP))]

        if clean in _STANDALONE_FRACTIONS:
            out.append(f"{leading}{_STANDALONE_FRACTIONS[clean]:g}{trailing}")
            i += 1
            continue

        if clean in _PREFIX_FRACTION_MODIFIERS and i + 1 < n_tok:
            next_val = _parse_int_token(tokens[i + 1])
            if next_val is not None:
                combined = float(next_val) + _PREFIX_FRACTION_MODIFIERS[clean]
                out.append(f"{leading}{combined:g}")
                i += 2
                continue

        base_int = _parse_int_token(raw_tok)
        if base_int is not None:
            j = i + 1
            val = base_int
            if j < n_tok and tokens[j].strip(_PUNCT_STRIP).lower() in _HUNDRED_MARKERS:
                val = (1 if val == 0 else val) * 100
                j += 1
                if j < n_tok:
                    rem = _parse_int_token(tokens[j])
                    if rem is not None and 0 < rem < 100:
                        val += rem
                        j += 1
            elif 20 <= val <= 90 and val % 10 == 0 and j < n_tok:
                unit = _parse_int_token(tokens[j])
                if unit is not None and 1 <= unit <= 9:
                    val += unit
                    j += 1

            if j + 1 < n_tok and tokens[j].strip(_PUNCT_STRIP).lower() in _DECIMAL_MARKERS:
                frac_parts: list[str] = []
                k = j + 1
                while k < n_tok:
                    frac_val = _parse_int_token(tokens[k])
                    if frac_val is None:
                        break
                    frac_parts.append(str(frac_val))
                    k += 1
                    # Multi-digit fractional token (e.g. "75") completes decimal part
                    if frac_val >= 10:
                        break
                if frac_parts:
                    out.append(f"{leading}{val}.{''.join(frac_parts)}")
                    i = k
                    continue

            if clean in _SPOKEN_INTEGERS or j > i + 1:
                out.append(f"{leading}{val}{trailing}")
                i = j
                continue

        out.append(raw_tok)
        i += 1

    return " ".join(out)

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
    numeric_text = _normalize_spoken_numbers(text_in)
    extracted: dict[str, Any] = {}

    for pat in _WEIGHT_PATTERNS:
        m = pat.search(numeric_text)
        if m:
            extracted["weight_kg"] = float(m.group(1))
            break

    for pat in _HEIGHT_PATTERNS:
        m = pat.search(numeric_text)
        if m:
            extracted["height_cm"] = float(m.group(1))
            break

    for pat in _MUAC_PATTERNS:
        m = pat.search(numeric_text)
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
