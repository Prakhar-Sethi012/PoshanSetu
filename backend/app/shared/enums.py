from enum import StrEnum


class Role(StrEnum):
    AWW = "AWW"
    ASHA = "ASHA"
    SUPERVISOR = "SUPERVISOR"
    CDPO = "CDPO"
    PHC_MO = "PHC_MO"
    DPO = "DPO"
    BENEFICIARY = "BENEFICIARY"


class QualityStatus(StrEnum):
    VALID = "VALID"
    FLAGGED_STRUCTURAL = "FLAGGED_STRUCTURAL"
    FLAGGED_BIV = "FLAGGED_BIV"
    FLAGGED_LONGITUDINAL = "FLAGGED_LONGITUDINAL"


class BivRootCause(StrEnum):
    """Explicit diagnostic cause derived from flagged Z-score indices (replaces ambiguous numeric Flag 4/5/6)."""
    SUSPECT_HEIGHT = "SUSPECT_HEIGHT"       # HAZ + WHZ extreme, WAZ normal
    SUSPECT_WEIGHT = "SUSPECT_WEIGHT"       # WAZ + WHZ extreme, HAZ normal
    SUSPECT_DOB_AGE = "SUSPECT_DOB_AGE"     # HAZ + WAZ extreme, WHZ normal
    SUSPECT_MULTIPLE = "SUSPECT_MULTIPLE"   # All indices extreme or single ambiguous outlier


class ClinicalFlag(StrEnum):
    NORMAL = "NORMAL"
    MAM = "MAM"
    SAM_UNCOMPLICATED = "SAM_UNCOMPLICATED"
    SAM_COMPLICATED = "SAM_COMPLICATED"
    SUW = "SUW"
    MUW = "MUW"
    STUNTED = "STUNTED"
    # Early-Warning Tier 1
    FALTERING_WEIGHT_2M = "FALTERING_WEIGHT_2M"
    ACUTE_WHZ_DROP = "ACUTE_WHZ_DROP"
    STAGNANT_MAM = "STAGNANT_MAM"
    # Newborn Day-1 Watchlist (strictly distinguished thresholds)
    DAY1_LBW_WATCHLIST = "DAY1_LBW_WATCHLIST"           # birth_weight < 2.5 kg
    DAY1_FACILITY_CARE_LBW = "DAY1_FACILITY_CARE_LBW"   # birth_weight < 1.8 kg (SNCU/facility cut-off)
    DAY1_VLBW_URGENT = "DAY1_VLBW_URGENT"               # birth_weight < 1.5 kg (true VLBW)
    DAY1_PRETERM = "DAY1_PRETERM"                       # gestational_age < 37 weeks
    # Pregnant Women
    PW_ANAEMIA = "PW_ANAEMIA"                           # Hb < 11.0 g/dL
    PW_SEVERE_ANAEMIA = "PW_SEVERE_ANAEMIA"             # Hb < 7.0 g/dL (Express Lane)
    PW_HYPERTENSION = "PW_HYPERTENSION"                 # BP >= 140/90 mmHg
    PW_SEVERE_HYPERTENSION = "PW_SEVERE_HYPERTENSION"   # BP >= 160/110 mmHg (Express Lane)
    PW_POOR_GWG = "PW_POOR_GWG"                         # < 1.0 kg/month from week 14
    PW_MISSED_ANC = "PW_MISSED_ANC"                     # >15d high-risk / >30d normal missed ANC
    # Post-Discharge Loop Closure
    POST_DISCHARGE_RELAPSE = "POST_DISCHARGE_RELAPSE"   # Express Lane


class CaseStatus(StrEnum):
    FLAGGED = "FLAGGED"
    PENDING_REMEASURE = "PENDING_REMEASURE"
    CONFIRMED_CASE = "CONFIRMED_CASE"
    REFERRED = "REFERRED"
    ARRIVED_VERIFIED = "ARRIVED_VERIFIED"
    IN_NRC_CARE = "IN_NRC_CARE"                         # Non-terminal; admission leads to discharge loop
    IN_FOLLOWUP = "IN_FOLLOWUP"
    POST_DISCHARGE_FOLLOWUP = "POST_DISCHARGE_FOLLOWUP"
    CLOSED_RECOVERED = "CLOSED_RECOVERED"
    CLOSED_WITH_PROOF = "CLOSED_WITH_PROOF"
    CLOSED_FALSE_POSITIVE = "CLOSED_FALSE_POSITIVE"
    CLOSED_MIGRATED_OUT = "CLOSED_MIGRATED_OUT"
    CLOSED_DIED = "CLOSED_DIED"


class ClosureOutcome(StrEnum):
    """Valid terminal outcomes (NRC admission moves to IN_NRC_CARE, never closes a case)."""
    RECOVERED_AT_AWC = "RECOVERED_AT_AWC"
    NRC_DISCHARGED_RECOVERED = "NRC_DISCHARGED_RECOVERED"
    PHC_OUTPATIENT_TREATED = "PHC_OUTPATIENT_TREATED"
    FAMILY_REFUSED_COUNSELLED = "FAMILY_REFUSED_COUNSELLED"
    FALSE_POSITIVE_REMEASURED = "FALSE_POSITIVE_REMEASURED"
    MIGRATED_OUT = "MIGRATED_OUT"
    DIED = "DIED"


class HandoverStatus(StrEnum):
    PENDING_BENEFICIARY_ACK = "PENDING_BENEFICIARY_ACK"
    VERIFIED_COMPLETED = "VERIFIED_COMPLETED"
    VERIFIED_BY_ASHA_COSIGN = "VERIFIED_BY_ASHA_COSIGN"
    FALLBACK_COMPLETED = "FALLBACK_COMPLETED"
    FLAGGED_FOR_REVIEW = "FLAGGED_FOR_REVIEW"
    DISPUTED = "DISPUTED"
    EXPIRED_UNCONFIRMED = "EXPIRED_UNCONFIRMED"


class QrPayloadType(StrEnum):
    CHILD_CARD = "C"      # PS:C:{pseudonym_id}:{awc_id}:{sig8}
    THR_BATCH = "B"       # PS:B:{batch_id}:{item_type}:{exp_yymm}:{sig8}
    REFERRAL_SLIP = "R"   # PS:R:{case_id}:{pseudonym_id}:{sig8}


class ConsentPurpose(StrEnum):
    """DPDP Act 2023 granular opt-ins (core nutrition follow-up is NOT an opt-in)."""
    PHC_REFERRAL_SHARING = "phc_referral_sharing"
    ABDM_RECORD_SYNC = "abdm_record_sync"
    SMS_NOTIFICATIONS = "sms_notifications"


class UrgencyTier(StrEnum):
    EXPRESS = "EXPRESS"
    ROUTINE = "ROUTINE"
    OTP = "OTP"


class EvaluationSourceType(StrEnum):
    MEASUREMENT = "MEASUREMENT"
    MATERNAL = "MATERNAL"
    BIRTH = "BIRTH"


class MeasurementSource(StrEnum):
    POSHAN_EXPORT = "POSHAN_EXPORT"
    REMEASURE = "REMEASURE"
    REGISTER = "REGISTER"


class CareLevel(StrEnum):
    ROUTINE_AWC = "ROUTINE_AWC"
    MAM_SUW_MONITORING = "MAM_SUW_MONITORING"
    AT_RISK_EARLY_WARNING = "AT_RISK_EARLY_WARNING"
    SAM_UNCOMPLICATED_AWC_PHC = "SAM_UNCOMPLICATED_AWC_PHC"
    EXPRESS_LANE_NRC = "EXPRESS_LANE_NRC"
    HBNC_LBW_WATCHLIST = "HBNC_LBW_WATCHLIST"
    SNCU_FACILITY_REFERRAL = "SNCU_FACILITY_REFERRAL"
    PW_ROUTINE_JOINT = "PW_ROUTINE_JOINT"
    PW_EXPRESS_PHC = "PW_EXPRESS_PHC"


class StockItemType(StrEnum):
    RUTF = "RUTF"
    IFA = "IFA"
    THR = "THR"
    F75_F100 = "F75_F100"
    ORS_ZINC = "ORS_ZINC"


class GrievanceStatus(StrEnum):
    OPEN = "OPEN"
    IN_PROGRESS = "IN_PROGRESS"
    RESOLVED = "RESOLVED"


class RegistrationRequestStatus(StrEnum):
    PENDING = "PENDING"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"


class CdpoActionType(StrEnum):
    ISSUE_NOTICE = "ISSUE_NOTICE"
    APPROVE_RATION_OVERRIDE = "APPROVE_RATION_OVERRIDE"
    ASSIGN_RELIEF_WORKER = "ASSIGN_RELIEF_WORKER"
    ROUTE_TO_NRC_MO = "ROUTE_TO_NRC_MO"
    PAUSE_AUTO_ROUTING = "PAUSE_AUTO_ROUTING"


class IncentiveStatus(StrEnum):
    PENDING = "PENDING"
    APPROVED = "APPROVED"
    HELD = "HELD"


class SecurityIncidentStatus(StrEnum):
    OPEN = "OPEN"
    INVESTIGATING = "INVESTIGATING"
    RESOLVED = "RESOLVED"


class ImmunizationStatus(StrEnum):
    DUE = "DUE"
    ADMINISTERED = "ADMINISTERED"
    MISSED = "MISSED"
    CONTRAINDICATED = "CONTRAINDICATED"


# Locked Clinical & Gadchiroli Calibration Constants
HBNC_VISIT_DAYS: tuple[int, ...] = (1, 3, 7, 14, 21, 28, 42)
POST_DISCHARGE_VISIT_DAYS: tuple[int, ...] = (15, 30, 45, 60)

LBW_THRESHOLD_KG: float = 2.5
FACILITY_CARE_LBW_KG: float = 1.8
VLBW_THRESHOLD_KG: float = 1.5

# Gadchiroli District Calibration (NFHS-5 District Fact Sheet) + NFHS-6 Benchmark Reference
GADCHIROLI_WASTING_TARGET_PCT: float = 30.0
GADCHIROLI_SEVERE_WASTING_TARGET_PCT: float = 16.5
