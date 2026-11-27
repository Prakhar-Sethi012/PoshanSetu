from __future__ import annotations

from typing import Any

TEMPLATES: dict[str, dict[str, str]] = {
    "EXPRESS_SAM_REFERRAL": {
        "en": "URGENT [{pseudonym_id}] at {awc_name} ({village_name}): Express Lane NRC/PHC referral ({visit_window}). {action_summary}",
        "hi": "तत्काल [{pseudonym_id}] {awc_name} ({village_name}): एक्सप्रेस लेन NRC/PHC रेफरल ({visit_window})। {action_summary}",
        "mr": "तातडीचे [{pseudonym_id}] {awc_name} ({village_name}): एक्सप्रेस लेन NRC/PHC संदर्भ ({visit_window}). {action_summary}",
        "gon": "तुरंत [{pseudonym_id}] {awc_name} ({village_name}): एक्सप्रेस लेन NRC/PHC संदर्भ ({visit_window}). {action_summary}",
    },
    "DAY1_LBW_HBNC": {
        "en": "HBNC Watchlist [{pseudonym_id}] at {awc_name} ({village_name}): Schedule Day 3/7/14/21/28/42 visits ({visit_window}). {action_summary}",
        "hi": "HBNC निगरानी [{pseudonym_id}] {awc_name} ({village_name}): दिवस 3/7/14/21/28/42 गृह भेंट ({visit_window})। {action_summary}",
        "mr": "HBNC देखरेख [{pseudonym_id}] {awc_name} ({village_name}): दिवस 3/7/14/21/28/42 गृहभेट ({visit_window}). {action_summary}",
        "gon": "HBNC देखरेख [{pseudonym_id}] {awc_name} ({village_name}): दिवस 3/7/14/21/28/42 भेट ({visit_window}). {action_summary}",
    },
    "PW_SEVERE_ANAEMIA": {
        "en": "URGENT Maternal [{pseudonym_id}] at {awc_name} ({village_name}): Severe anaemia PHC referral ({visit_window}). {action_summary}",
        "hi": "तत्काल मातृ [{pseudonym_id}] {awc_name} ({village_name}): गंभीर एनीमिया PHC रेफरल ({visit_window})। {action_summary}",
        "mr": "तातडीचे माता [{pseudonym_id}] {awc_name} ({village_name}): तीव्र रक्तक्षय PHC संदर्भ ({visit_window}). {action_summary}",
        "gon": "तुरंत माता [{pseudonym_id}] {awc_name} ({village_name}): गंभीर रक्ताल्पता PHC संदर्भ ({visit_window}). {action_summary}",
    },
    "POST_DISCHARGE_FOLLOWUP": {
        "en": "NRC Follow-up [{pseudonym_id}] at {awc_name} ({village_name}): Post-discharge check due ({visit_window}). {action_summary}",
        "hi": "NRC फॉलो-अप [{pseudonym_id}] {awc_name} ({village_name}): डिस्चार्ज के बाद जांच ({visit_window})। {action_summary}",
        "mr": "NRC पाठपुरावा [{pseudonym_id}] {awc_name} ({village_name}): डिस्चार्ज नंतरची तपासणी ({visit_window}). {action_summary}",
        "gon": "NRC पाठपुरावा [{pseudonym_id}] {awc_name} ({village_name}): डिस्चार्ज नंतर तपासणी ({visit_window}). {action_summary}",
    },
    "REMEASURE_QUALITY_ALERT": {
        "en": "Quality Alert [{pseudonym_id}] at {awc_name} ({village_name}): Re-measurement required ({visit_window}). {action_summary}",
        "hi": "गुणवत्ता अलर्ट [{pseudonym_id}] {awc_name} ({village_name}): पुनः माप आवश्यक ({visit_window})। {action_summary}",
        "mr": "गुणवत्ता सूचना [{pseudonym_id}] {awc_name} ({village_name}): पुन्हा मोजमाप आवश्यक ({visit_window}). {action_summary}",
        "gon": "गुणवत्ता सूचना [{pseudonym_id}] {awc_name} ({village_name}): परत मोजमाप आवश्यक ({visit_window}). {action_summary}",
    },
}


def render_template(template_code: str, language: str, vars_dict: dict[str, Any]) -> str:
    if template_code not in TEMPLATES:
        raise ValueError(f"Unknown notification template_code: {template_code!r}")
    lang_map = TEMPLATES[template_code]
    template_str = lang_map.get(language, lang_map["en"])
    safe_ctx = {
        "pseudonym_id": vars_dict.get("pseudonym_id") or "",
        "awc_name": vars_dict.get("awc_name") or "",
        "village_name": vars_dict.get("village_name") or "",
        "visit_window": vars_dict.get("visit_window") or "",
        "action_summary": vars_dict.get("action_summary") or "",
    }
    return template_str.format(**safe_ctx).strip()
