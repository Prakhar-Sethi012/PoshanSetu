from __future__ import annotations

from typing import Literal
from pydantic import BaseModel, ConfigDict


class ProtocolActionItem(BaseModel):
    """Advisory-only MoHFW / Mission Poshan 2.0 action mapped from a positive TreeSHAP driver."""

    model_config = ConfigDict(extra="forbid")

    feature_key: str
    risk_driver: str
    action_code: str
    protocol_action: str
    responsible_role: str
    sla_window: str
    protocol_reference: str
    advisory_only: Literal[True] = True


_DEFAULT_PROTOCOL_REF = "MoHFW / Mission Poshan 2.0"

FEATURE_TO_MOHFW_ACTION: dict[str, ProtocolActionItem] = {
    "prior_missed_followups": ProtocolActionItem(
        feature_key="prior_missed_followups",
        risk_driver="Repeated missed AWC/home checkups",
        action_code="ASHA_AWW_HOME_VISIT_48H",
        protocol_action="Schedule structured ASHA/AWW home-visit follow-up and growth plotting via MCP card",
        responsible_role="ASHA / AWW",
        sla_window="Within 48h",
        protocol_reference=_DEFAULT_PROTOCOL_REF,
    ),
    "maternal_anaemia_flag": ProtocolActionItem(
        feature_key="maternal_anaemia_flag",
        risk_driver="Maternal anaemia during pregnancy/lactation",
        action_code="ANM_ASHA_IFA_VHSND_AUDIT",
        protocol_action="Audit maternal IFA supplementation, diet counselling, and PHC/ANC Hb re-check",
        responsible_role="ANM / ASHA",
        sla_window="Next VHSND",
        protocol_reference=_DEFAULT_PROTOCOL_REF,
    ),
    "whz_velocity_30d": ProtocolActionItem(
        feature_key="whz_velocity_30d",
        risk_driver="Acute weight-for-height drop or growth faltering",
        action_code="AWW_BIWEEKLY_TRACKING_THR",
        protocol_action="Initiate bi-weekly weight/length tracking, feeding counselling, and THR compliance verification",
        responsible_role="AWW",
        sla_window="Bi-weekly",
        protocol_reference=_DEFAULT_PROTOCOL_REF,
    ),
    "weight_velocity_30d": ProtocolActionItem(
        feature_key="weight_velocity_30d",
        risk_driver="Acute weight-for-height drop or growth faltering",
        action_code="AWW_BIWEEKLY_TRACKING_THR",
        protocol_action="Initiate bi-weekly weight/length tracking, feeding counselling, and THR compliance verification",
        responsible_role="AWW",
        sla_window="Bi-weekly",
        protocol_reference=_DEFAULT_PROTOCOL_REF,
    ),
    "consecutive_faltering_months": ProtocolActionItem(
        feature_key="consecutive_faltering_months",
        risk_driver="Acute weight-for-height drop or growth faltering",
        action_code="AWW_BIWEEKLY_TRACKING_THR",
        protocol_action="Initiate bi-weekly weight/length tracking, feeding counselling, and THR compliance verification",
        responsible_role="AWW",
        sla_window="Bi-weekly",
        protocol_reference=_DEFAULT_PROTOCOL_REF,
    ),
    "prior_nrc_discharge_flag": ProtocolActionItem(
        feature_key="prior_nrc_discharge_flag",
        risk_driver="Post-NRC discharge vulnerability window",
        action_code="POST_NRC_HBYC_RELAPSE_WATCH",
        protocol_action="Enforce post-NRC quarterly/HBYC home-visit schedule and monitor for relapse signs",
        responsible_role="ASHA / AWW",
        sla_window="Day 15/30",
        protocol_reference=_DEFAULT_PROTOCOL_REF,
    ),
    "is_migrant_flag": ProtocolActionItem(
        feature_key="is_migrant_flag",
        risk_driver="High distance to facility or seasonal migration",
        action_code="OFFLINE_QR_PASSPORT_ESCORT",
        protocol_action="Issue offline QR continuity passport and arrange ASHA facility escort if danger signs appear",
        responsible_role="ASHA / Supervisor",
        sla_window="Priority / 48h",
        protocol_reference=_DEFAULT_PROTOCOL_REF,
    ),
    "distance_to_phc_km": ProtocolActionItem(
        feature_key="distance_to_phc_km",
        risk_driver="High distance to facility or seasonal migration",
        action_code="OFFLINE_QR_PASSPORT_ESCORT",
        protocol_action="Issue offline QR continuity passport and arrange ASHA facility escort if danger signs appear",
        responsible_role="ASHA / Supervisor",
        sla_window="Priority / 48h",
        protocol_reference=_DEFAULT_PROTOCOL_REF,
    ),
    "whz": ProtocolActionItem(
        feature_key="whz",
        risk_driver="Low weight-for-height SD indicating acute wasting risk",
        action_code="CMAM_MUAC_APPETITE_ASSESS",
        protocol_action="Conduct MUAC verification, appetite check, and EDNP/CMAM counselling per Poshan 2.0 SAM/MAM protocol",
        responsible_role="AWW / ANM",
        sla_window="Within 24h",
        protocol_reference=_DEFAULT_PROTOCOL_REF,
    ),
    "waz": ProtocolActionItem(
        feature_key="waz",
        risk_driver="Low weight-for-age SD indicating underweight vulnerability",
        action_code="MCP_WAZ_GROWTH_COUNSELLING",
        protocol_action="Verify age-specific meal frequency, dietary diversity, and MCP growth chart plotting with caregiver",
        responsible_role="AWW / ASHA",
        sla_window="Within 7d",
        protocol_reference=_DEFAULT_PROTOCOL_REF,
    ),
    "haz": ProtocolActionItem(
        feature_key="haz",
        risk_driver="Low length/height-for-age SD indicating linear stunting risk",
        action_code="IYCF_WASH_DIET_DIVERSITY",
        protocol_action="Provide age-appropriate complementary feeding, micronutrient, and WASH hygiene counselling at home visit",
        responsible_role="AWW / ASHA",
        sla_window="Next VHSND",
        protocol_reference=_DEFAULT_PROTOCOL_REF,
    ),
    "age_months": ProtocolActionItem(
        feature_key="age_months",
        risk_driver="High-vulnerability early-childhood growth window (<24 months)",
        action_code="HBYC_IYCF_AGE_SPECIFIC_VISIT",
        protocol_action="Conduct age-specific IYCF / exclusive breastfeeding counselling and HBYC home follow-up",
        responsible_role="ASHA / AWW",
        sla_window="Within 7d",
        protocol_reference=_DEFAULT_PROTOCOL_REF,
    ),
    "sex_binary": ProtocolActionItem(
        feature_key="sex_binary",
        risk_driver="Sex-stratified growth curve monitoring and feeding equity check",
        action_code="MCP_SEX_SPECIFIC_CURVE_AUDIT",
        protocol_action="Plot weight and length/height on sex-specific WHO MCP growth chart and screen for care-seeking barriers",
        responsible_role="AWW",
        sla_window="Next AWC Visit",
        protocol_reference=_DEFAULT_PROTOCOL_REF,
    ),
    "birth_lbw_flag": ProtocolActionItem(
        feature_key="birth_lbw_flag",
        risk_driver="Low birth weight (<2.5 kg) neonatal vulnerability",
        action_code="HBNC_LBW_THERMAL_FEEDING",
        protocol_action="Enforce HBNC Day 1/3/7/14/21/28/42 home visits for thermal care, feeding checks, and weight monitoring",
        responsible_role="ASHA / ANM",
        sla_window="HBNC Schedule",
        protocol_reference=_DEFAULT_PROTOCOL_REF,
    ),
    "awc_quality_score": ProtocolActionItem(
        feature_key="awc_quality_score",
        risk_driver="Low AWC anthropometric measurement quality score",
        action_code="SUPERVISOR_SCALE_CALIBRATION",
        protocol_action="Conduct Supervisor AWC visit to calibrate digital scales/stadiometer and re-measure flagged children",
        responsible_role="Supervisor / AWW",
        sla_window="Within 72h",
        protocol_reference=_DEFAULT_PROTOCOL_REF,
    ),
    "monsoon_season_flag": ProtocolActionItem(
        feature_key="monsoon_season_flag",
        risk_driver="Monsoon access barrier and seasonal infection risk",
        action_code="MONSOON_BUFFER_THR_ORS_ZINC",
        protocol_action="Pre-position buffer THR rations, ORS/Zinc kits, and schedule ASHA monsoon tele-follow-up",
        responsible_role="ASHA / AWW",
        sla_window="Priority / On danger signs",
        protocol_reference=_DEFAULT_PROTOCOL_REF,
    ),
}


def map_shap_drivers_to_actions(
    top_positive_features: list[str],
) -> list[ProtocolActionItem]:
    """Deterministically map top positive TreeSHAP feature keys into deduplicated MoHFW protocol actions."""
    actions: list[ProtocolActionItem] = []
    seen_action_codes: set[str] = set()
    for feature_key in top_positive_features:
        spec = FEATURE_TO_MOHFW_ACTION.get(feature_key)
        if spec is None or spec.action_code in seen_action_codes:
            continue
        seen_action_codes.add(spec.action_code)
        actions.append(spec.model_copy())
    return actions

