import {
  consumeMockActiveOtp,
  getMockStockState,
  handlePhase3Mock,
  MOCK_LOW_STOCK_THRESHOLDS,
  MOCK_STOCK_DISPLAY_NAMES,
  resetMockActiveOtps,
  resetMockStock,
  setMockActiveOtp,
} from "./phase3Mocks";
import { handlePhase4Mock } from "./phase4Mocks";
import {
  addAwwNewCaseFlag,
  addCommunityMuac,
  completeAshaVisit,
  getPortalState,
  resetPortalState,
  toggleVhsndMobilized,
  updateAncAlert,
  updateEscortTracking,
} from "./portalState";
import type {
  CaseStatus,
  AcknowledgementAssuranceLevel,
  AcknowledgementMethod,
  BeneficiaryAckRecord,
  HandoverStatus,
  StockMovementRecord,
  AppetiteTestResponse,
  AuditVerifyResult,
  BeneficiaryDetailNamedResponse,
  BlockTriageStateResponse,
  CaseDetail,
  CaseListResponse,
  CaseNamedListItem,
  CaseNamedResponse,
  CaseReferralQrResponse,
  CaseVerifyArrivalResponse,
  CaseWorklistItem,
  ConsentGrantsPayload,
  ConsentHistoryResponse,
  CrossPortalConvergenceResponse,
  DemoResetResponse,
  DemoSwitchRoleResponse,
  DemoTimeWarpResponse,
  DigestFlushResponse,
  DispatchSafeResponse,
  DistrictSummaryKPI,
  EvaluatedMeasurement,
  FhirBundle,
  HandoverAckSubmitResponse,
  HandoverAckViewResponse,
  HandoverEvent,
  HandoverInitiateResponse,
  HandoverKpiResponse,
  HandoverListResponse,
  HealthStatusResponse,
  IngestionReceipt,
  LocaleCode,
  MeasurementListResponse,
  MeasurementRecord,
  MintedBeneficiaryResult,
  MlModelInfo,
  MlRankResult,
  MockSmsOutboxResponse,
  ModuleStatusResponse,
  NdgfpExportResponse,
  OutboxBatchResponse,
  PhcInboxItem,
  PhcInboxResponse,
  PostDischargeFollowupResponse,
  PostDischargeTimelineResponse,
  Principal,
  QrBatchSignResponse,
  QrChildCardSignResponse,
  QrVerifyResponse,
  QualityEvaluationResult,
  QualityScoreRow,
  Role,
  SplinkCandidate,
  SplinkQueueResponse,
  SplinkResolveResponse,
  SplinkRunResponse,
  SupplyItemSnapshot,
  SuppressedSupplyForecastRow,
  TokenResponse,
  VoiceTriageResponse,
  WhoLmsBundleResponse,
} from "../types";

export const MOCK_PRINCIPAL: Principal = {
  user_id: "AWW-GDC-0142",
  role: "AWW",
  awc_id: "AWC-GDC-001",
  village_lgd_code: "538401",
  sector_id: "GDC-SEC-01",
  block_id: "GDC-BLK-01",
  phc_id: "PHC-GDC-01",
  district_id: "GDC",
  preferred_locale: "mr",
};

export const MOCK_HEALTH_STATUS: HealthStatusResponse = {
  status: "ok",
  now_utc: "2026-11-28T11:00:00+00:00",
  env: "demo",
  db: "ok",
  redis: "ok",
};

export const MOCK_TOKEN_RESPONSE: TokenResponse = {
  access_token: "mock-jwt-access-token",
  token_type: "bearer",
  expires_in: 900,
  refresh_token: "mock-refresh-token",
  principal: MOCK_PRINCIPAL,
  offline_verifier: {
    mpin_salt: "mock-salt-001",
    verifier_hash: "mock-pbkdf2-hash",
    algorithm: "PBKDF2-HMAC-SHA256",
    iterations: 100000,
  },
};

// Storyboard Flows 1-5 + 3 Continuity Hooks
export const MOCK_CASES: CaseNamedListItem[] = [
  {
    view: "named",
    case_id: "CASE-GDC-001",
    pseudonym_id: "PS-GDC-104A2B",
    awc_id: "AWC-GDC-001",
    village_lgd_code: "538401",
    sector_id: "GDC-SEC-01",
    block_id: "GDC-BLK-01",
    phc_id: "PHC-GDC-01",
    status: "REFERRED",
    tier1_primary_flag: "SAM_COMPLICATED",
    care_level: "EXPRESS_LANE_NRC",
    is_express_lane: true,
    is_overflow_queue: false,
    owner_user_id: "MO-PHC-0012",
    owner_role: "PHC_MO",
    sla_due_at: "2026-11-28T12:00:00Z",
    escalation_level: 1,
    acknowledged_at: null,
    created_at: "2026-11-28T09:45:00Z",
    child_name: "Aarav Madavi",
    mother_name: "Sunita Madavi",
  },
  {
    view: "named",
    case_id: "CASE-GDC-002",
    pseudonym_id: "PS-GDC-208C1F",
    awc_id: "AWC-GDC-001",
    village_lgd_code: "538401",
    sector_id: "GDC-SEC-01",
    block_id: "GDC-BLK-01",
    phc_id: null,
    status: "PENDING_REMEASURE",
    tier1_primary_flag: "NORMAL",
    care_level: "ROUTINE_AWC",
    is_express_lane: false,
    is_overflow_queue: false,
    owner_user_id: "AWW-GDC-0142",
    owner_role: "AWW",
    sla_due_at: "2026-11-29T12:00:00Z",
    escalation_level: 0,
    acknowledged_at: null,
    created_at: "2026-11-28T09:15:00Z",
    child_name: "Riya Kumoti",
    mother_name: "Meena Kumoti",
  },
  {
    view: "named",
    case_id: "CASE-HOOK-NRC-DISCHARGE-001",
    pseudonym_id: "PS-GDC-309D4E",
    awc_id: "AWC-GDC-004",
    village_lgd_code: "538404",
    sector_id: "GDC-SEC-01",
    block_id: "GDC-BLK-01",
    phc_id: "PHC-GDC-02",
    status: "POST_DISCHARGE_FOLLOWUP",
    tier1_primary_flag: "SAM_COMPLICATED",
    care_level: "EXPRESS_LANE_NRC",
    is_express_lane: true,
    is_overflow_queue: false,
    owner_user_id: "AWW-GDC-0142",
    owner_role: "AWW",
    sla_due_at: "2026-12-13T12:00:00Z",
    escalation_level: 0,
    acknowledged_at: "2026-11-28T08:00:00Z",
    created_at: "2026-11-13T10:00:00Z",
    child_name: "Kiran Atram",
    mother_name: "Lata Atram",
  },
  {
    view: "named",
    case_id: "CASE-GDC-004",
    pseudonym_id: "PS-GDC-412F9A",
    awc_id: "AWC-GDC-002",
    village_lgd_code: "538402",
    sector_id: "GDC-SEC-01",
    block_id: "GDC-BLK-01",
    phc_id: "PHC-GDC-01",
    status: "FLAGGED",
    tier1_primary_flag: "DAY1_FACILITY_CARE_LBW",
    care_level: "SNCU_FACILITY_REFERRAL",
    is_express_lane: true,
    is_overflow_queue: false,
    owner_user_id: "CDPO-GDC-0004",
    owner_role: "CDPO",
    sla_due_at: "2026-11-28T11:30:00Z",
    escalation_level: 2,
    acknowledged_at: null,
    created_at: "2026-11-28T06:00:00Z",
    child_name: "Ananya Gedam",
    mother_name: "Savita Gedam",
  },  {
    view: "named",
    case_id: "CASE-GDC-005",
    pseudonym_id: "PS-GDC-515A1C",
    awc_id: "AWC-GDC-001",
    village_lgd_code: "538401",
    sector_id: "GDC-SEC-01",
    block_id: "GDC-BLK-01",
    phc_id: null,
    status: "IN_FOLLOWUP",
    tier1_primary_flag: "MAM",
    care_level: "ROUTINE_AWC",
    is_express_lane: false,
    is_overflow_queue: false,
    owner_user_id: "AWW-GDC-0142",
    owner_role: "AWW",
    sla_due_at: "2026-12-06T12:00:00Z",
    escalation_level: 0,
    acknowledged_at: "2026-11-12T10:00:00Z",
    created_at: "2026-11-12T09:00:00Z",
    child_name: "Om Kumre",
    mother_name: "Rekha Kumre",
  },
  {
    view: "named",
    case_id: "CASE-GDC-006",
    pseudonym_id: "PS-GDC-616B2D",
    awc_id: "AWC-GDC-001",
    village_lgd_code: "538401",
    sector_id: "GDC-SEC-01",
    block_id: "GDC-BLK-01",
    phc_id: null,
    status: "PENDING_REMEASURE",
    tier1_primary_flag: "STAGNANT_MAM",
    care_level: "ROUTINE_AWC",
    is_express_lane: false,
    is_overflow_queue: false,
    owner_user_id: "AWW-GDC-0142",
    owner_role: "AWW",
    sla_due_at: "2026-12-03T12:00:00Z",
    escalation_level: 0,
    acknowledged_at: null,
    created_at: "2026-11-20T09:30:00Z",
    child_name: "Ishita Netam",
    mother_name: "Komal Netam",
  },
  {
    view: "named",
    case_id: "CASE-GDC-007",
    pseudonym_id: "PS-GDC-717C3E",
    awc_id: "AWC-GDC-001",
    village_lgd_code: "538401",
    sector_id: "GDC-SEC-01",
    block_id: "GDC-BLK-01",
    phc_id: null,
    status: "IN_FOLLOWUP",
    tier1_primary_flag: "MUW",
    care_level: "ROUTINE_AWC",
    is_express_lane: false,
    is_overflow_queue: false,
    owner_user_id: "AWW-GDC-0142",
    owner_role: "AWW",
    sla_due_at: "2026-12-10T12:00:00Z",
    escalation_level: 0,
    acknowledged_at: "2026-11-02T11:00:00Z",
    created_at: "2026-11-02T10:00:00Z",
    child_name: "Dev Uikey",
    mother_name: "Savita Uikey",
  },
  {
    view: "named",
    case_id: "CASE-GDC-008",
    pseudonym_id: "PS-GDC-818D4F",
    awc_id: "AWC-GDC-001",
    village_lgd_code: "538401",
    sector_id: "GDC-SEC-01",
    block_id: "GDC-BLK-01",
    phc_id: "PHC-GDC-01",
    status: "POST_DISCHARGE_FOLLOWUP",
    tier1_primary_flag: "SAM_COMPLICATED",
    care_level: "EXPRESS_LANE_NRC",
    is_express_lane: false,
    is_overflow_queue: false,
    owner_user_id: "AWW-GDC-0142",
    owner_role: "AWW",
    sla_due_at: "2026-12-08T12:00:00Z",
    escalation_level: 0,
    acknowledged_at: "2026-11-15T09:00:00Z",
    created_at: "2026-10-15T10:00:00Z",
    child_name: "Tara Madavi",
    mother_name: "Pooja Madavi",
  },
  {
    view: "named",
    case_id: "CASE-GDC-009",
    pseudonym_id: "PS-GDC-904R1V",
    awc_id: "AWC-GDC-001",
    village_lgd_code: "538401",
    sector_id: "GDC-SEC-01",
    block_id: "GDC-BLK-01",
    phc_id: "PHC-GDC-01",
    status: "REFERRED",
    tier1_primary_flag: "SAM_UNCOMPLICATED",
    care_level: "SAM_UNCOMPLICATED_AWC_PHC",
    is_express_lane: false,
    is_overflow_queue: false,
    owner_user_id: "SUP-GDC-0031",
    owner_role: "SUPERVISOR",
    sla_due_at: "2026-11-28T13:00:00Z",
    escalation_level: 0,
    acknowledged_at: null,
    created_at: "2026-11-28T09:05:00Z",
    child_name: "Vivaan Deshmukh",
    mother_name: "Priya Deshmukh",
  },
  {
    view: "named",
    case_id: "CASE-GDC-010",
    pseudonym_id: "PS-GDC-1010NR",
    awc_id: "AWC-GDC-001",
    village_lgd_code: "538401",
    sector_id: "GDC-SEC-01",
    block_id: "GDC-BLK-01",
    phc_id: "PHC-GDC-01",
    status: "IN_NRC_CARE",
    tier1_primary_flag: "SAM_COMPLICATED",
    care_level: "EXPRESS_LANE_NRC",
    is_express_lane: false,
    is_overflow_queue: false,
    owner_user_id: "MO-PHC-0012",
    owner_role: "PHC_MO",
    sla_due_at: "2026-12-12T12:00:00Z",
    escalation_level: 0,
    acknowledged_at: "2026-11-24T10:00:00Z",
    created_at: "2026-11-24T09:00:00Z",
    child_name: "Rohan Gedam",
    mother_name: "Kavita Gedam",
  },
];

/** Case details the doctor's NRC screens need from the start (weight when admitted to the NRC). */
const MOCK_NRC_SEED: Record<string, Partial<CaseNamedResponse>> = {
  "CASE-GDC-010": { admission_weight_kg: 6.3 },
};

export const MOCK_CASE_LIST: CaseListResponse = {
  items: MOCK_CASES,
  total: MOCK_CASES.length,
  limit: 50,
  offset: 0,
  next_cursor: null,
};

export const MOCK_PHC_INBOX: PhcInboxResponse = {
  express_lane: [
    {
      case_id: "CASE-GDC-001",
      pseudonym_id: "PS-GDC-104A2B",
      awc_id: "AWC-GDC-001",
      phc_id: "PHC-GDC-01",
      status: "REFERRED",
      tier1_primary_flag: "SAM_COMPLICATED",
      care_level: "EXPRESS_LANE_NRC",
      is_express_lane: true,
      is_overflow_queue: false,
      sla_due_at: "2026-11-28T12:00:00Z",
      escalation_level: 1,
      acknowledged_at: null,
      consent_active: true,
      child_name: "Aarav Madavi",
      mother_name: "Sunita Madavi",
    },
    {
      case_id: "CASE-GDC-004",
      pseudonym_id: "PS-GDC-412F9A",
      awc_id: "AWC-GDC-002",
      phc_id: "PHC-GDC-01",
      status: "REDACTED",
      tier1_primary_flag: "REDACTED",
      care_level: "REDACTED",
      is_express_lane: true,
      is_overflow_queue: false,
      sla_due_at: "2026-11-28T11:30:00Z",
      escalation_level: 2,
      acknowledged_at: null,
      consent_active: false,
      child_name: null,
      mother_name: null,
    },
  ],
  same_day_overflow: [],
  routine_referrals: [
    {
      case_id: "CASE-GDC-009",
      pseudonym_id: "PS-GDC-904R1V",
      awc_id: "AWC-GDC-001",
      phc_id: "PHC-GDC-01",
      status: "REDACTED",
      tier1_primary_flag: "REDACTED",
      care_level: "REDACTED",
      is_express_lane: false,
      is_overflow_queue: false,
      sla_due_at: "2026-11-28T13:00:00Z",
      escalation_level: 0,
      acknowledged_at: null,
      consent_active: false,
      child_name: null,
      mother_name: null,
    },
  ],
  shadow_alerts_count: 0,
  daily_cap_used: 2,
  daily_cap_limit: 5,
  batch_triage_active: false,
  shadow_mode_until: null,
  shadow_mode_active: false,
};

export const MOCK_CASE_DETAIL: CaseNamedResponse = {
  view: "named",
  case_id: "CASE-GDC-001",
  pseudonym_id: "PS-GDC-104A2B",
  awc_id: "AWC-GDC-001",
  village_lgd_code: "538401",
  sector_id: "GDC-SEC-01",
  block_id: "GDC-BLK-01",
  phc_id: "PHC-GDC-01",
  status: "REFERRED",
  tier1_primary_flag: "SAM_COMPLICATED",
  care_level: "EXPRESS_LANE_NRC",
  is_express_lane: true,
  is_overflow_queue: false,
  owner_user_id: "MO-PHC-0012",
  owner_role: "PHC_MO",
  sla_due_at: "2026-11-28T12:00:00Z",
  escalation_level: 1,
  acknowledged_at: "2026-11-28T11:15:00Z",
  child_name: "Aarav Madavi",
  mother_name: "Sunita Madavi",
  admission_weight_kg: null,
  discharge_weight_kg: null,
  target_weight_kg: 7.4,
  closure_outcome: null,
  closed_at: null,
  idempotent_replay: false,
};

export const MOCK_POST_DISCHARGE_TIMELINE: PostDischargeTimelineResponse = {
  case_id: "CASE-HOOK-NRC-DISCHARGE-001",
  pseudonym_id: "PS-GDC-309D4E",
  status: "POST_DISCHARGE_FOLLOWUP",
  admission_weight_kg: 6.1,
  discharge_weight_kg: 7.1,
  target_weight_kg: 7.4,
  tasks: [
    {
      task_id: "pdt-mock-015",
      case_id: "CASE-HOOK-NRC-DISCHARGE-001",
      pseudonym_id: "PS-GDC-309D4E",
      awc_id: "AWC-GDC-004",
      day_offset: 15,
      due_at: "2026-12-13T12:00:00Z",
      status: "SCHEDULED",
      completed_measurement_id: null,
      escalated_at: null,
    },
    {
      task_id: "pdt-mock-030",
      case_id: "CASE-HOOK-NRC-DISCHARGE-001",
      pseudonym_id: "PS-GDC-309D4E",
      awc_id: "AWC-GDC-004",
      day_offset: 30,
      due_at: "2026-12-28T12:00:00Z",
      status: "SCHEDULED",
      completed_measurement_id: null,
      escalated_at: null,
    },
    {
      task_id: "pdt-mock-045",
      case_id: "CASE-HOOK-NRC-DISCHARGE-001",
      pseudonym_id: "PS-GDC-309D4E",
      awc_id: "AWC-GDC-004",
      day_offset: 45,
      due_at: "2027-01-12T12:00:00Z",
      status: "SCHEDULED",
      completed_measurement_id: null,
      escalated_at: null,
    },
    {
      task_id: "pdt-mock-060",
      case_id: "CASE-HOOK-NRC-DISCHARGE-001",
      pseudonym_id: "PS-GDC-309D4E",
      awc_id: "AWC-GDC-004",
      day_offset: 60,
      due_at: "2027-01-27T12:00:00Z",
      status: "SCHEDULED",
      completed_measurement_id: null,
      escalated_at: null,
    },
  ],
  measurements: [
    {
      measurement_id: "MEAS-GDC-001",
      measurement_date: "2026-11-28",
      weight_kg: 7.1,
      whz: -1.85,
      oedema_grade: "NONE",
      quality_status: "VALID",
      source: "POSHAN_EXPORT",
    },
  ],
};

export const MOCK_POST_DISCHARGE_FOLLOWUP: PostDischargeFollowupResponse = {
  task: {
    ...MOCK_POST_DISCHARGE_TIMELINE.tasks[0],
    status: "COMPLETED",
    completed_measurement_id: "MEAS-PD-015",
  },
  case_status: "POST_DISCHARGE_FOLLOWUP",
  tier1_primary_flag: "SAM_COMPLICATED",
  relapse_detected: false,
  routed_to_express_lane: false,
};

export const MOCK_CASE_REFERRAL_QR: CaseReferralQrResponse = {
  case_id: "CASE-GDC-001",
  pseudonym_id: "PS-GDC-104A2B",
  status: "REFERRED",
  qr_sig8: "A1B2C3D4",
  qr_payload: "PS:R:CASE-GDC-001:PS-GDC-104A2B:A1B2C3D4",
};

export const MOCK_CASE_VERIFY_ARRIVAL: CaseVerifyArrivalResponse = {
  case_id: "CASE-GDC-001",
  pseudonym_id: "PS-GDC-104A2B",
  status: "ARRIVED_VERIFIED",
  referral_qr_sig8: "A1B2C3D4",
  arrival_verified_at: "2026-11-28T11:25:00Z",
  arrival_latency_hours: 1.67,
  idempotent_replay: false,
};

export const MOCK_BENEFICIARY_MINT: MintedBeneficiaryResult = {
  pseudonym_id: "PS-GDC-104A2B",
  created_new: true,
};

export const MOCK_BENEFICIARY_DETAIL: BeneficiaryDetailNamedResponse = {
  view: "named",
  pseudonym_id: "PS-GDC-104A2B",
  source_child_ref: "PT-AWC001-0042",
  awc_id: "AWC-GDC-001",
  village_lgd_code: "538401",
  sector_id: "GDC-SEC-01",
  block_id: "GDC-BLK-01",
  district_id: "GDC",
  sex: "M",
  dob: "2025-09-15",
  migration_status: "RESIDENT",
  school_going_flag: false,
  child_name: "Aarav Madavi",
  mother_name: "Sunita Madavi",
  guardian_phone: "+919876543210",
};

export const MOCK_EVALUATIONS: EvaluatedMeasurement[] = [
  {
    pseudonym_id: "PS-GDC-104A2B",
    awc_id: "AWC-GDC-001",
    village_lgd_code: "538401",
    source_type: "MEASUREMENT",
    source_record_id: "MEAS-GDC-001",
    measurement_id: "MEAS-GDC-001",
    measurement_date: "2026-11-28",
    ingested_at: "2026-11-28T08:30:00Z",
    quality_status: "VALID",
    validation_error_codes: [],
    biv_root_cause: null,
    whz: -3.48,
    waz: -3.21,
    haz: -1.94,
    baz: -3.35,
    tier1_flags: ["SAM_COMPLICATED", "SUW", "ACUTE_WHZ_DROP"],
    care_level: "EXPRESS_LANE_NRC",
    danger_signs: ["FAILED_APPETITE_TEST", "LETHARGY"],
    oedema_grade: "NONE",
    appetite_test_passed: false,
    requires_express_lane: true,
    ml_priority_score: 94.0,
    referral_dropout_prob: 0.68,
    shap_reasons: ["Low WHZ (-3.48 SD)", "Long distance to PHC (14.2 km)"],
  },
];

export const MOCK_MATERNAL_EVALUATION: EvaluatedMeasurement = {
  pseudonym_id: "PS-GDC-900MMM",
  awc_id: "AWC-GDC-001",
  village_lgd_code: "538401",
  source_type: "MATERNAL",
  source_record_id: "RCH-ANC-001",
  measurement_id: null,
  measurement_date: "2026-11-28",
  ingested_at: "2026-11-28T08:45:00Z",
    quality_status: "VALID",
  validation_error_codes: [],
  biv_root_cause: null,
  whz: null,
  waz: null,
  haz: null,
  baz: null,
  tier1_flags: ["PW_SEVERE_ANAEMIA"],
  care_level: "PW_EXPRESS_PHC",
  danger_signs: ["HB_LT_7"],
  oedema_grade: null,
  appetite_test_passed: null,
  requires_express_lane: true,
  ml_priority_score: null,
  referral_dropout_prob: null,
  shap_reasons: [],
};

export const MOCK_BIRTH_EVALUATION: EvaluatedMeasurement = {
  pseudonym_id: "PS-GDC-NB01",
  awc_id: "AWC-GDC-001",
  village_lgd_code: "538401",
  source_type: "BIRTH",
  source_record_id: "UWIN-NB-001",
  measurement_id: null,
  measurement_date: "2026-11-28",
  ingested_at: "2026-11-28T09:00:00Z",
  quality_status: "VALID",
  validation_error_codes: [],
  biv_root_cause: null,
  whz: null,
  waz: null,
  haz: null,
  baz: null,
  tier1_flags: ["DAY1_FACILITY_CARE_LBW", "DAY1_PRETERM"],
  care_level: "SNCU_FACILITY_REFERRAL",
  danger_signs: ["BIRTH_WEIGHT_LT_1800G"],
  oedema_grade: null,
  appetite_test_passed: null,
  requires_express_lane: true,
  ml_priority_score: null,
  referral_dropout_prob: null,
  shap_reasons: [],
};

export const MOCK_QUALITY_EVALUATION: QualityEvaluationResult = {
  quality_status: "VALID",
  validation_error_codes: [],
  biv_root_cause: null,
  biv_action_hint: null,
  longitudinal_flags: [],
  zscores: {
    whz: -3.41,
    waz: -2.85,
    haz: -1.52,
    baz: -3.1,
    age_days: 439,
    adjusted_lenhei_cm: 75.0,
    posture_adjusted: false,
    out_of_bounds: [],
  },
};

export const MOCK_APPETITE_TEST: AppetiteTestResponse = {
  required_min_dose_g: 25.0,
  passed: true,
};

export const MOCK_ML_RANK: MlRankResult = {
  pseudonym_id: "PS-GDC-104A2B",
  priority_rank_score: 84.7,
  referral_dropout_prob: 0.412,
  shap_reasons: [
    "Low WHZ (-3.10 SD)",
    "Long distance to PHC (14.2 km)",
    "2 consecutive faltering months",
  ],
  recommended_protocol_actions: [
    {
      feature_key: "whz",
      risk_driver: "Low weight-for-height SD indicating acute wasting risk",
      action_code: "CMAM_MUAC_APPETITE_ASSESS",
      protocol_action:
        "Conduct MUAC verification, appetite check, and EDNP/CMAM counselling per Poshan 2.0 SAM/MAM protocol",
      responsible_role: "AWW / ANM",
      sla_window: "Within 24h",
      protocol_reference: "MoHFW / Mission Poshan 2.0",
      advisory_only: true,
    },
    {
      feature_key: "distance_to_phc_km",
      risk_driver: "High distance to facility or seasonal migration",
      action_code: "OFFLINE_QR_PASSPORT_ESCORT",
      protocol_action:
        "Issue offline QR continuity passport and arrange ASHA facility escort if danger signs appear",
      responsible_role: "ASHA / Supervisor",
      sla_window: "Priority / 48h",
      protocol_reference: "MoHFW / Mission Poshan 2.0",
      advisory_only: true,
    },
    {
      feature_key: "consecutive_faltering_months",
      risk_driver: "Acute weight-for-height drop or growth faltering",
      action_code: "AWW_BIWEEKLY_TRACKING_THR",
      protocol_action:
        "Initiate bi-weekly weight/length tracking, feeding counselling, and THR compliance verification",
      responsible_role: "AWW",
      sla_window: "Bi-weekly",
      protocol_reference: "MoHFW / Mission Poshan 2.0",
      advisory_only: true,
    },
  ],
  model_version: "lgbm-gadchiroli-v1",
  mode: "shadow_only",
};

export const MOCK_ML_MODEL_INFO: MlModelInfo = {
  model_version: "lgbm-gadchiroli-v1",
  mode: "shadow_only",
  feature_names: [
    "whz",
    "waz",
    "haz",
    "age_months",
    "sex_binary",
    "whz_velocity_30d",
    "weight_velocity_30d",
    "consecutive_faltering_months",
    "prior_missed_followups",
    "prior_nrc_discharge_flag",
    "birth_lbw_flag",
    "maternal_anaemia_flag",
    "is_migrant_flag",
    "awc_quality_score",
    "distance_to_phc_km",
    "monsoon_season_flag",
  ],
  artifact_exists: true,
  training_rows: 6000,
  training_seconds: 1.4,
};

export const MOCK_INGESTION_BATCHES: IngestionReceipt[] = [
  {
    batch_id: "BATCH-CSV-20261128-01",
    source_type: "POSHAN_CSV",
    total_rows: 120,
    new_rows: 108,
    skipped_duplicates: 6,
    routed_quality_guardian: 4,
    routed_clinical_valid: 104,
    routed_express_lane: 3,
    routed_splink: 2,
    row_errors: [],
    evaluations: MOCK_EVALUATIONS,
    created_at: "2026-11-28T08:30:00Z",
  },
];

export const MOCK_QUALITY_SCORES: QualityScoreRow[] = [
  {
    awc_id: "AWC-GDC-001",
    sector_id: "GDC-SEC-01",
    computed_date: "2026-11-28",
    quality_score: 91.5,
    digit_heaping_pct: 12.0,
    digit_heaping_alert: false,
    scale_drift_alert: false,
    mean_whz_shift: -0.08,
    trailing_90d_count: 52,
    trailing_30d_count: 18,
    valid_rate_pct: 96.2,
    copy_paste_rate_pct: 0.0,
  },
  {
    awc_id: "AWC-GDC-007",
    sector_id: "GDC-SEC-01",
    computed_date: "2026-11-28",
    quality_score: 64.2,
    digit_heaping_pct: 48.5,
    digit_heaping_alert: true,
    scale_drift_alert: true,
    mean_whz_shift: 0.44,
    trailing_90d_count: 40,
    trailing_30d_count: 14,
    valid_rate_pct: 82.5,
    copy_paste_rate_pct: 18.0,
  },
  {
    awc_id: "AWC-GDC-002",
    sector_id: "GDC-SEC-01",
    computed_date: "2026-11-28",
    quality_score: 78.4,
    digit_heaping_pct: 22.0,
    digit_heaping_alert: false,
    scale_drift_alert: false,
    mean_whz_shift: 0.05,
    trailing_90d_count: 31,
    trailing_30d_count: 11,
    valid_rate_pct: 90.3,
    copy_paste_rate_pct: 2.0,
  },
  {
    awc_id: "AWC-GDC-004",
    sector_id: "GDC-SEC-01",
    computed_date: "2026-11-28",
    quality_score: 58.9,
    digit_heaping_pct: 41.0,
    digit_heaping_alert: true,
    scale_drift_alert: false,
    mean_whz_shift: 0.21,
    trailing_90d_count: 27,
    trailing_30d_count: 9,
    valid_rate_pct: 79.1,
    copy_paste_rate_pct: 9.5,
  },
];

export const MOCK_HANDOVERS: HandoverEvent[] = [
  {
    handover_id: "HO-GDC-001",
    pseudonym_id: "PS-GDC-104A2B",
    awc_id: "AWC-GDC-001",
    aww_user_id: "AWW-GDC-0142",
    batch_id: "THR-2611-01",
    item_type: "THR_ENERGIZED_MIX",
    status: "VERIFIED_BY_ASHA_COSIGN",
    verification_path: "ASHA_COSIGN",
    audio_played_flag: true,
    captured_at_device_utc: "2026-11-28T07:10:00Z",
    initiated_at: "2026-11-28T07:10:00Z",
    verified_at: "2026-11-28T07:14:00Z",
    verified_by_user_id: "ASHA-GDC-0217",
    child_qr_present: true,
    no_qr_reason: null,
    qr_reissue_recommended: false,
    allowed_verification_paths: ["MOTHER_OTP", "ONE_TAP_SMS", "OFFLINE_CANVAS", "ASHA_COSIGN"],
  },
  {
    handover_id: "HO-GDC-002",
    pseudonym_id: "PS-GDC-208C1F",
    awc_id: "AWC-GDC-001",
    aww_user_id: "AWW-GDC-0142",
    batch_id: "THR-2611-01",
    item_type: "THR_ENERGIZED_MIX",
    status: "PENDING_BENEFICIARY_ACK",
    verification_path: null,
    audio_played_flag: false,
    captured_at_device_utc: "2026-11-28T09:20:00Z",
    initiated_at: "2026-11-28T09:20:00Z",
    verified_at: null,
    verified_by_user_id: null,
    child_qr_present: false,
    no_qr_reason: "CARD_LOST",
    qr_reissue_recommended: true,
    allowed_verification_paths: ["MOTHER_OTP", "ONE_TAP_SMS", "ASHA_COSIGN"],
  },
];

const mockHandoverQrState = new Map<string, boolean>([
  ["HO-GDC-001", true],
  ["HO-GDC-002", false],
]);
const mockHandoverOverrides = new Map<string, HandoverEvent>();

class MockHttpError extends Error {
  public readonly status: number;
  public readonly detail: string;

  constructor(status: number, detail: string) {
    super(detail);
    this.status = status;
    this.detail = detail;
  }
}

function parseMockChildQr(payload: unknown): { pseudonym_id: string; awc_id: string } {
  const raw = typeof payload === "string" ? payload.trim() : "";
  const parts = raw.split(":");
  const isV1 =
    parts.length === 5 &&
    parts[0] === "PS" &&
    parts[1] === "C" &&
    Boolean(parts[2]) &&
    Boolean(parts[3]) &&
    parts[4].length === 8;
  const isVersioned =
    parts.length === 6 &&
    parts[0] === "PS" &&
    parts[1] === "C" &&
    Boolean(parts[2]) &&
    Boolean(parts[3]) &&
    /^v[1-9]\d*$/.test(parts[4]) &&
    parts[5].length === 8;
  if (!isV1 && !isVersioned) {
    throw new MockHttpError(400, "Invalid or tampered PS:C child QR payload");
  }
  return { pseudonym_id: parts[2], awc_id: parts[3] };
}

export const MOCK_HANDOVER_LIST: HandoverListResponse = {
  items: MOCK_HANDOVERS,
  total: MOCK_HANDOVERS.length,
  limit: 50,
  offset: 0,
};

export const MOCK_HANDOVER_INITIATE: HandoverInitiateResponse = {
  ...MOCK_HANDOVERS[0],
  status: "PENDING_BENEFICIARY_ACK",
  verification_path: null,
  verified_at: null,
  verified_by_user_id: null,
  debug_otp: "5910",
  debug_ack_token: "mock-ack-token-001",
};

export const MOCK_HANDOVER_KPI: HandoverKpiResponse = {
  verified_deliveries: 14,
  pending_ack: 3,
  disputed: 1,
  expired_unconfirmed: 0,
  total_handovers: 18,
  no_qr_handovers: 2,
  no_qr_rate_pct: 11.11,
  no_qr_anomaly_alert: false,
  flagged_for_review_count: 1,
  fallback_completed_count: 2,
  low_assurance_canvas_count: 1,
  anti_collusion_indicators: [
    {
      indicator: "REPEATED_CARD_LOST",
      severity: "HIGH",
      action: "INVESTIGATE_BENEFICIARY",
      subject_id: "PS-GDC-515A1C",
      value: 2,
      detail: "Child QR card reported lost 2 times in 90 days.",
    },
    {
      indicator: "UNUSUAL_ASHA_COSIGN_PAIRING",
      severity: "MEDIUM",
      action: "SUPERVISOR_REVIEW",
      subject_id: "AWW-GDC-0142 + ASHA-GDC-0217",
      value: 86,
      detail: "One AWW–ASHA pair gave 86% of fallback co-signs in 30 days.",
    },
  ],
};

export const MOCK_HANDOVER_ACK_VIEW: HandoverAckViewResponse = {
  handover_id: "HO-GDC-001",
  awc_id: "AWC-GDC-001",
  batch_id: "THR-2611-01",
  item_type: "THR_ENERGIZED_MIX",
  status: "PENDING_BENEFICIARY_ACK",
  initiated_at: "2026-11-28T07:10:00Z",
  can_respond: true,
};

export const MOCK_HANDOVER_ACK_SUBMIT: HandoverAckSubmitResponse = {
  handover_id: "HO-GDC-001",
  status: "VERIFIED_COMPLETED",
  verification_path: "ONE_TAP_ACK",
  verified_at: "2026-11-28T07:20:00Z",
};

export const MOCK_QR_BATCH_SIGN: QrBatchSignResponse = {
  batch_id: "BTH-GDC-2611-01",
  awc_id: "AWC-GDC-001",
  item_type: "THR_ENERGIZED_MIX",
  exp_yymm: "2706",
  qr_sig8: "DEADBEEF",
  qr_payload: "PS:B:BTH-GDC-2611-01:THR_ENERGIZED_MIX:2706:DEADBEEF",
  issued_by: "AWW-GDC-0142",
  created_at: "2026-11-28T07:00:00Z",
};

export const MOCK_QR_CHILD_SIGN: QrChildCardSignResponse = {
  pseudonym_id: "PS-GDC-104A2B",
  awc_id: "AWC-GDC-001",
  qr_sig8: "CAFEBABE",
  qr_payload: "PS:C:PS-GDC-104A2B:AWC-GDC-001:CAFEBABE",
};

export const MOCK_QR_VERIFY: QrVerifyResponse = {
  valid: true,
  qr_type: "C",
  sig8: "CAFEBABE",
  pseudonym_id: "PS-GDC-104A2B",
  awc_id: "AWC-GDC-001",
  batch_id: null,
  item_type: null,
  exp_yymm: null,
  case_id: null,
};

export const MOCK_SPLINK_CANDIDATES: SplinkCandidate[] = [
  {
    view: "supervisor",
    review_id: "SPL-GDC-001",
    left_pseudonym_id: "PS-GDC-512B01",
    right_pseudonym_id: "PS-GDC-887E11",
    match_probability: 0.87,
    comparison_scores: {
      village_match: true,
      phonetic_surname_jaro: 0.92,
      dob_year_match: true,
      phone_last4_match: true,
    },
    match_reasons: [
      "Exact child name match",
      "Exact mother name match",
      "DOB within 2 days",
      "Same phone last 4 digits",
      "Same village",
    ],
    status: "PENDING",
    resolved_by: null,
    resolved_at: null,
    left_child_name: "Rohan Veladi",
    left_mother_name: "Suman Veladi",
    left_dob: "2025-05-10",
    right_child_name: "Rohan Veladi",
    right_mother_name: "Suman Veladi",
    right_dob: "2025-05-12",
    left_summary: {
      awc_id: "AWC-GDC-001",
      awc_name: "Aheri Central AWC",
      measurement_count: 8,
      handover_count: 4,
      active_case_count: 1,
      consent_verified: true,
      rch_linked: true,
      registered_at: "2025-06-04",
      last_visit_at: "2026-11-26",
    },
    right_summary: {
      awc_id: "AWC-GDC-004",
      awc_name: "Etapalli East AWC",
      measurement_count: 1,
      handover_count: 0,
      active_case_count: 0,
      consent_verified: false,
      rch_linked: false,
      registered_at: "2026-10-12",
      last_visit_at: "2026-10-12",
    },
  },
  {
    view: "supervisor",
    review_id: "SPL-GDC-002",
    left_pseudonym_id: "PS-GDC-604C21",
    right_pseudonym_id: "PS-GDC-619D08",
    match_probability: 0.84,
    comparison_scores: {
      village_match: true,
      phonetic_surname_jaro: 0.94,
      dob_year_match: true,
      phone_last4_match: true,
    },
    match_reasons: [
      "Mother name 94% match",
      "Exact DOB match",
      "Same phone last 4 digits",
      "Same sector",
    ],
    status: "PENDING",
    resolved_by: null,
    resolved_at: null,
    left_child_name: "Kavya Madavi",
    left_mother_name: "Laxmi Madavi",
    left_dob: "2024-09-14",
    right_child_name: "Kavya P. Madavi",
    right_mother_name: "Laxmi Madavi",
    right_dob: "2024-09-14",
    left_summary: {
      awc_id: "AWC-GDC-002",
      awc_name: "Aheri Pada AWC",
      measurement_count: 2,
      handover_count: 1,
      active_case_count: 0,
      consent_verified: false,
      rch_linked: false,
      registered_at: "2026-07-19",
      last_visit_at: "2026-09-02",
    },
    right_summary: {
      awc_id: "AWC-GDC-002",
      awc_name: "Aheri Pada AWC",
      measurement_count: 11,
      handover_count: 6,
      active_case_count: 1,
      consent_verified: true,
      rch_linked: true,
      registered_at: "2024-10-08",
      last_visit_at: "2026-12-01",
    },
  },
];

const MOCK_SPLINK_RUN_EXTRA: SplinkCandidate = {
  view: "supervisor",
  review_id: "SPL-GDC-003",
  left_pseudonym_id: "PS-GDC-701F12",
  right_pseudonym_id: "PS-GDC-709A44",
  match_probability: 0.81,
  comparison_scores: {
    village_match: true,
    phonetic_surname_jaro: 0.9,
    dob_year_match: true,
    phone_last4_match: false,
  },
  match_reasons: [
    "Child name 92% match",
    "DOB within 3 days",
    "Same sector",
  ],
  status: "PENDING",
  resolved_by: null,
  resolved_at: null,
  left_child_name: "Aarav Meshram",
  left_mother_name: "Priya Meshram",
  left_dob: "2025-01-18",
  right_child_name: "Aarav Meshram",
  right_mother_name: "Priya K. Meshram",
  right_dob: "2025-01-21",
  left_summary: {
    awc_id: "AWC-GDC-003",
    awc_name: "Mulchera AWC",
    measurement_count: 6,
    handover_count: 3,
    active_case_count: 0,
    consent_verified: true,
    rch_linked: true,
    registered_at: "2025-02-15",
    last_visit_at: "2026-11-18",
  },
  right_summary: {
    awc_id: "AWC-GDC-005",
    awc_name: "Bhamragad AWC",
    measurement_count: 1,
    handover_count: 1,
    active_case_count: 0,
    consent_verified: false,
    rch_linked: false,
    registered_at: "2026-11-01",
    last_visit_at: "2026-11-01",
  },
};

export const MOCK_SPLINK_QUEUE: SplinkQueueResponse = {
  items: MOCK_SPLINK_CANDIDATES,
  total: MOCK_SPLINK_CANDIDATES.length,
};

export const MOCK_SPLINK_RUN: SplinkRunResponse = {
  records_evaluated: 120,
  auto_merged_count: 1,
  queued_for_review_count: 1,
  mother_child_links_created: 1,
  auto_merged: [
    {
      canonical_pseudonym_id: "PS-GDC-104A2B",
      merged_pseudonym_id: "PS-GDC-104DUP",
      match_probability: 0.97,
    },
  ],
  queued_reviews: [
    {
      review_id: "SPL-GDC-001",
      left_pseudonym_id: "PS-GDC-512B01",
      right_pseudonym_id: "PS-GDC-887E11",
      match_probability: 0.87,
      status: "PENDING",
    },
  ],
  mother_child_links: [
    {
      link_id: "MCL-GDC-001",
      mother_pseudonym_id: "PS-GDC-900MMM",
      child_pseudonym_id: "PS-GDC-NB01",
      link_method: "EXACT_RCH_ID",
      match_probability: 1.0,
    },
  ],
};

export const MOCK_SPLINK_RESOLVE: SplinkResolveResponse = {
  review_id: "SPL-GDC-001",
  left_pseudonym_id: "PS-GDC-512B01",
  right_pseudonym_id: "PS-GDC-887E11",
  status: "CONFIRMED_MERGE",
  canonical_pseudonym_id: "PS-GDC-512B01",
  merged_duplicate_pseudonym_id: "PS-GDC-887E11",
  resolved_by: "SUP-GDC-0031",
  resolved_at: "2026-11-28T11:30:00Z",
};

export const MOCK_CONSENT_GRANT: ConsentGrantsPayload = {
  consent_id: "CNS-GDC-001",
  pseudonym_id: "PS-GDC-104A2B",
  phc_referral_sharing: true,
  abdm_record_sync: false,
  sms_notifications: true,
  channel: "OTP_LINK",
  notice_version: "DPDP-2025-v1",
  locale: "mr",
  status: "ACTIVE",
  granted_at: "2026-11-20T10:00:00Z",
  retention_expires_at: "2029-11-20T10:00:00Z",
  revoked_at: null,
  witness_name: null,
  aww_user_id: null,
};

export const MOCK_CONSENT_HISTORY: ConsentHistoryResponse = {
  pseudonym_id: "PS-GDC-104A2B",
  active_consent: MOCK_CONSENT_GRANT,
  history: [MOCK_CONSENT_GRANT],
};

export const MOCK_FHIR_BUNDLE: FhirBundle = {
  resourceType: "Bundle",
  id: "rch-uwin-bundle-gdc-001",
  type: "document",
  timestamp: "2026-11-28T09:00:00Z",
  entry: [
    {
      fullUrl: "urn:uuid:patient-ps-gdc-104a2b",
      resource: {
        resourceType: "Observation",
        code: { text: "Birth weight" },
        valueQuantity: { value: 1.72, unit: "kg" },
      },
    },
  ],
};

export const MOCK_AUDIT_VERIFY: AuditVerifyResult = {
  verified: true,
  records_checked: 42,
  latest_seq_id: 42,
  head_hash: "8f3c9d104b7e2a661f51e0e2a8c9b4d71934f019d2b3c4a5e6f708192a3b4c5d",
  tampered_at_seq: null,
  expected_hash: null,
  actual_hash: null,
};

export const MOCK_DISTRICT_SUMMARY: DistrictSummaryKPI = {
  computed_at: "2026-11-28T11:00:00Z",
  district_id: "GDC",
  total_children: 6000,
  total_measurements: 22100,
  valid_measurements: 20850,
  biv_flagged_count: 320,
  sam_count: 720,
  mam_count: 1950,
  wasting_pct: 29.8,
  severe_wasting_pct: 16.4,
  express_lane_count: 112,
  lbw_watchlist_count: 210,
  pw_severe_anaemia_count: 18,
  mean_awc_quality_score: 84.15,
  scale_drift_alerts: 2,
  digit_heaping_alerts: 5,
};

export const MOCK_SUPPLY_FORECAST: SuppressedSupplyForecastRow[] = [
  {
    block_id: "GDC-BLK-01",
    block_name: "Gadchiroli",
    uncomplicated_sam_count: 14,
    complicated_sam_count: "<5",
    anaemic_pw_count: 6,
    rutf_sachets_30d: 1050,
    f75_f100_packets_30d: "<5",
    ifa_tablets_30d: 210,
    current_rutf_stock: 350,
    current_ifa_stock: 77,
    rutf_days_of_stock: 10.0,
    ifa_days_of_stock: 11.0,
    rutf_stockout_alert: true,
    ifa_stockout_alert: true,
    weekly_thr_packets: 98,
    weekly_ifa_doses: 49,
    weekly_ors_zinc_kits: "<5",
    nrc_bed_utilization_pct: "<5",
  },
  {
    block_id: "GDC-BLK-02",
    block_name: "Chamorshi",
    uncomplicated_sam_count: 9,
    complicated_sam_count: "<5",
    anaemic_pw_count: 11,
    rutf_sachets_30d: 675,
    f75_f100_packets_30d: 60,
    ifa_tablets_30d: 330,
    current_rutf_stock: 720,
    current_ifa_stock: 140,
    rutf_days_of_stock: 32.0,
    ifa_days_of_stock: 12.7,
    rutf_stockout_alert: false,
    ifa_stockout_alert: true,
    weekly_thr_packets: 77,
    weekly_ifa_doses: 77,
    weekly_ors_zinc_kits: 6,
    nrc_bed_utilization_pct: 40,
  },
  {
    block_id: "GDC-BLK-03",
    block_name: "Aheri",
    uncomplicated_sam_count: 6,
    complicated_sam_count: "<5",
    anaemic_pw_count: 8,
    rutf_sachets_30d: 450,
    f75_f100_packets_30d: 40,
    ifa_tablets_30d: 240,
    current_rutf_stock: 600,
    current_ifa_stock: 300,
    rutf_days_of_stock: 40.0,
    ifa_days_of_stock: 37.5,
    rutf_stockout_alert: false,
    ifa_stockout_alert: false,
    weekly_thr_packets: 56,
    weekly_ifa_doses: 56,
    weekly_ors_zinc_kits: "<5",
    nrc_bed_utilization_pct: 25,
  },
];

export const MOCK_NDGFP_EXPORT: NdgfpExportResponse = {
  metadata: {
    policy_framework: "National Data Governance Framework Policy (NDGFP), MeitY 2022",
    dataset_version: "1.0.0",
    lgd_scope: "DISTRICT:GDC",
    suppression_rule: "Primary suppression for counts 1..4 (<5) + complementary secondary suppression",
    avg_awc_quality_score: 84.2,
    generated_at_utc: "2026-11-28T11:00:00Z",
    pii_contained: false,
  },
  rows: [
    {
      block_id: "GDC-BLK-01",
      sector_id: "GDC-SEC-01",
      village_lgd_code: "538401",
      total_beneficiaries: 140,
      active_cases: 12,
      express_lane_cases: "<5",
      sam_cases: "<5",
      mam_cases: 8,
      recovered_cases: 5,
      avg_awc_quality_score: 86.5,
    },
  ],
};

export const MOCK_VOICE_TRIAGE: VoiceTriageResponse = {
  pseudonym_id: "PS-GDC-104A2B",
  language: "mr",
  mode: "offline_fallback",
  normalized_english_text: "weight=6.8kg; height=74.0cm; oedema=+",
  extracted_measurements: {
    weight_kg: 6.8,
    height_cm: 74.0,
    oedema_grade: "+",
  },
  extracted_danger_signs: [],
  spoken_guidance_text:
    "तात्काळ चेतावणी: बाळामध्ये सूज किंवा धोक्याची लक्षणे आहेत. कृपया त्वरित PHC किंवा NRC येथे संदर्भित करा.",
  audio_base64: null,
};

export const MOCK_SYNC_OUTBOX_RESPONSE: OutboxBatchResponse = {
  results: [
    {
      client_event_id: "01936a1f-4c2d-7a80-b123-9f01e2d3c4b5",
      status: "APPLIED",
      detail: "Handover HO-GDC-001 verified offline",
    },
  ],
};

export const MOCK_MEASUREMENTS: MeasurementRecord[] = [
  {
    measurement_id: "MEAS-GDC-001",
    pseudonym_id: "PS-GDC-104A2B",
    awc_id: "AWC-GDC-001",
    measurement_date: "2026-11-28",
    poshan_sync_timestamp: "2026-11-28T08:00:00Z",
    ingested_at: "2026-11-28T08:30:00Z",
    weight_kg: 6.2,
    height_cm: 76.5,
    posture: "RECUMBENT",
    muac_cm: 11.1,
    oedema_grade: "NONE",
    feeding_difficulty_flag: true,
    whz: -3.48,
    waz: -3.21,
    haz: -1.94,
    baz: -3.35,
    quality_status: "VALID",
    source: "POSHAN_EXPORT",
    client_event_id: null,
    consent_active: true,
  },
  {
    measurement_id: "MEAS-GDC-002",
    pseudonym_id: "PS-GDC-208C1F",
    awc_id: "AWC-GDC-001",
    measurement_date: "2026-11-28",
    poshan_sync_timestamp: null,
    ingested_at: "2026-11-28T09:15:00Z",
    weight_kg: 8.1,
    height_cm: 78.2,
    posture: "RECUMBENT",
    muac_cm: 12.8,
    oedema_grade: "NONE",
    feeding_difficulty_flag: false,
    whz: -1.42,
    waz: -1.25,
    haz: -0.68,
    baz: -1.31,
    quality_status: "VALID",
    source: "REMEASURE",
    client_event_id: "01936a1f-7e22-7b44-a101-1234567890ab",
    consent_active: null,
  },
  {
    measurement_id: "MEAS-GDC-003",
    pseudonym_id: "PS-GDC-104A2B",
    awc_id: "AWC-GDC-001",
    measurement_date: "2026-08-28",
    poshan_sync_timestamp: null,
    ingested_at: "2026-08-28T10:00:00Z",
    weight_kg: 7.0,
    height_cm: 72.0,
    posture: "RECUMBENT",
    muac_cm: 12.0,
    oedema_grade: "NONE",
    feeding_difficulty_flag: false,
    whz: -2.6,
    waz: null,
    haz: null,
    baz: null,
    quality_status: "VALID",
    source: "POSHAN_EXPORT",
    client_event_id: null,
    consent_active: null,
  },
  {
    measurement_id: "MEAS-GDC-004",
    pseudonym_id: "PS-GDC-104A2B",
    awc_id: "AWC-GDC-001",
    measurement_date: "2026-09-28",
    poshan_sync_timestamp: null,
    ingested_at: "2026-09-28T10:00:00Z",
    weight_kg: 6.8,
    height_cm: 73.6,
    posture: "RECUMBENT",
    muac_cm: 11.7,
    oedema_grade: "NONE",
    feeding_difficulty_flag: false,
    whz: -2.9,
    waz: null,
    haz: null,
    baz: null,
    quality_status: "VALID",
    source: "POSHAN_EXPORT",
    client_event_id: null,
    consent_active: null,
  },
  {
    measurement_id: "MEAS-GDC-005",
    pseudonym_id: "PS-GDC-104A2B",
    awc_id: "AWC-GDC-001",
    measurement_date: "2026-10-28",
    poshan_sync_timestamp: null,
    ingested_at: "2026-10-28T10:00:00Z",
    weight_kg: 6.5,
    height_cm: 75.1,
    posture: "RECUMBENT",
    muac_cm: 11.4,
    oedema_grade: "NONE",
    feeding_difficulty_flag: false,
    whz: -3.2,
    waz: null,
    haz: null,
    baz: null,
    quality_status: "VALID",
    source: "POSHAN_EXPORT",
    client_event_id: null,
    consent_active: null,
  },
  {
    measurement_id: "MEAS-GDC-006",
    pseudonym_id: "PS-GDC-208C1F",
    awc_id: "AWC-GDC-001",
    measurement_date: "2026-09-05",
    poshan_sync_timestamp: null,
    ingested_at: "2026-09-05T10:00:00Z",
    weight_kg: 7.4,
    height_cm: 74.0,
    posture: "RECUMBENT",
    muac_cm: 12.6,
    oedema_grade: "NONE",
    feeding_difficulty_flag: false,
    whz: -1.6,
    waz: null,
    haz: null,
    baz: null,
    quality_status: "VALID",
    source: "POSHAN_EXPORT",
    client_event_id: null,
    consent_active: null,
  },
  {
    measurement_id: "MEAS-GDC-007",
    pseudonym_id: "PS-GDC-208C1F",
    awc_id: "AWC-GDC-001",
    measurement_date: "2026-10-05",
    poshan_sync_timestamp: null,
    ingested_at: "2026-10-05T10:00:00Z",
    weight_kg: 7.7,
    height_cm: 75.8,
    posture: "RECUMBENT",
    muac_cm: 12.7,
    oedema_grade: "NONE",
    feeding_difficulty_flag: false,
    whz: -1.5,
    waz: null,
    haz: null,
    baz: null,
    quality_status: "VALID",
    source: "POSHAN_EXPORT",
    client_event_id: null,
    consent_active: null,
  },
  {
    measurement_id: "MEAS-GDC-008",
    pseudonym_id: "PS-GDC-208C1F",
    awc_id: "AWC-GDC-001",
    measurement_date: "2026-12-02",
    poshan_sync_timestamp: null,
    ingested_at: "2026-12-02T10:00:00Z",
    weight_kg: 8.3,
    height_cm: 79.4,
    posture: "RECUMBENT",
    muac_cm: 13.1,
    oedema_grade: "NONE",
    feeding_difficulty_flag: false,
    whz: -1.2,
    waz: null,
    haz: null,
    baz: null,
    quality_status: "VALID",
    source: "POSHAN_EXPORT",
    client_event_id: null,
    consent_active: null,
  },
  {
    measurement_id: "MEAS-GDC-009",
    pseudonym_id: "PS-GDC-309D4E",
    awc_id: "AWC-GDC-001",
    measurement_date: "2026-10-10",
    poshan_sync_timestamp: null,
    ingested_at: "2026-10-10T10:00:00Z",
    weight_kg: 11.2,
    height_cm: 96.0,
    posture: "STANDING",
    muac_cm: 11.3,
    oedema_grade: "NONE",
    feeding_difficulty_flag: false,
    whz: -3.3,
    waz: null,
    haz: null,
    baz: null,
    quality_status: "VALID",
    source: "POSHAN_EXPORT",
    client_event_id: null,
    consent_active: null,
  },
  {
    measurement_id: "MEAS-GDC-010",
    pseudonym_id: "PS-GDC-309D4E",
    awc_id: "AWC-GDC-001",
    measurement_date: "2026-11-13",
    poshan_sync_timestamp: null,
    ingested_at: "2026-11-13T10:00:00Z",
    weight_kg: 11.9,
    height_cm: 96.6,
    posture: "STANDING",
    muac_cm: 11.9,
    oedema_grade: "NONE",
    feeding_difficulty_flag: false,
    whz: -2.7,
    waz: null,
    haz: null,
    baz: null,
    quality_status: "VALID",
    source: "POSHAN_EXPORT",
    client_event_id: null,
    consent_active: null,
  },
  {
    measurement_id: "MEAS-GDC-011",
    pseudonym_id: "PS-GDC-309D4E",
    awc_id: "AWC-GDC-001",
    measurement_date: "2026-12-01",
    poshan_sync_timestamp: null,
    ingested_at: "2026-12-01T10:00:00Z",
    weight_kg: 12.4,
    height_cm: 97.1,
    posture: "STANDING",
    muac_cm: 12.3,
    oedema_grade: "NONE",
    feeding_difficulty_flag: false,
    whz: -2.2,
    waz: null,
    haz: null,
    baz: null,
    quality_status: "VALID",
    source: "POSHAN_EXPORT",
    client_event_id: null,
    consent_active: null,
  },
  {
    measurement_id: "MEAS-GDC-012",
    pseudonym_id: "PS-GDC-412F9A",
    awc_id: "AWC-GDC-001",
    measurement_date: "2026-11-27",
    poshan_sync_timestamp: null,
    ingested_at: "2026-11-27T10:00:00Z",
    weight_kg: 1.9,
    height_cm: 44.0,
    posture: "RECUMBENT",
    muac_cm: null,
    oedema_grade: "NONE",
    feeding_difficulty_flag: false,
    whz: null,
    waz: null,
    haz: null,
    baz: null,
    quality_status: "VALID",
    source: "POSHAN_EXPORT",
    client_event_id: null,
    consent_active: null,
  },
  {
    measurement_id: "MEAS-GDC-013",
    pseudonym_id: "PS-GDC-515A1C",
    awc_id: "AWC-GDC-001",
    measurement_date: "2026-09-12",
    poshan_sync_timestamp: null,
    ingested_at: "2026-09-12T10:00:00Z",
    weight_kg: 9.6,
    height_cm: 84.0,
    posture: "RECUMBENT",
    muac_cm: 12.4,
    oedema_grade: "NONE",
    feeding_difficulty_flag: false,
    whz: -2.1,
    waz: null,
    haz: null,
    baz: null,
    quality_status: "VALID",
    source: "POSHAN_EXPORT",
    client_event_id: null,
    consent_active: null,
  },
  {
    measurement_id: "MEAS-GDC-014",
    pseudonym_id: "PS-GDC-515A1C",
    awc_id: "AWC-GDC-001",
    measurement_date: "2026-10-12",
    poshan_sync_timestamp: null,
    ingested_at: "2026-10-12T10:00:00Z",
    weight_kg: 9.8,
    height_cm: 85.1,
    posture: "RECUMBENT",
    muac_cm: 12.3,
    oedema_grade: "NONE",
    feeding_difficulty_flag: false,
    whz: -2.2,
    waz: null,
    haz: null,
    baz: null,
    quality_status: "VALID",
    source: "POSHAN_EXPORT",
    client_event_id: null,
    consent_active: null,
  },
  {
    measurement_id: "MEAS-GDC-015",
    pseudonym_id: "PS-GDC-515A1C",
    awc_id: "AWC-GDC-001",
    measurement_date: "2026-11-12",
    poshan_sync_timestamp: null,
    ingested_at: "2026-11-12T10:00:00Z",
    weight_kg: 9.8,
    height_cm: 85.9,
    posture: "RECUMBENT",
    muac_cm: 12.2,
    oedema_grade: "NONE",
    feeding_difficulty_flag: false,
    whz: -2.3,
    waz: null,
    haz: null,
    baz: null,
    quality_status: "VALID",
    source: "POSHAN_EXPORT",
    client_event_id: null,
    consent_active: null,
  },
  {
    measurement_id: "MEAS-GDC-016",
    pseudonym_id: "PS-GDC-616B2D",
    awc_id: "AWC-GDC-001",
    measurement_date: "2026-10-20",
    poshan_sync_timestamp: null,
    ingested_at: "2026-10-20T10:00:00Z",
    weight_kg: 12.8,
    height_cm: 99.5,
    posture: "STANDING",
    muac_cm: 12.6,
    oedema_grade: "NONE",
    feeding_difficulty_flag: false,
    whz: -2.4,
    waz: null,
    haz: null,
    baz: null,
    quality_status: "VALID",
    source: "POSHAN_EXPORT",
    client_event_id: null,
    consent_active: null,
  },
  {
    measurement_id: "MEAS-GDC-017",
    pseudonym_id: "PS-GDC-616B2D",
    awc_id: "AWC-GDC-001",
    measurement_date: "2026-11-20",
    poshan_sync_timestamp: null,
    ingested_at: "2026-11-20T10:00:00Z",
    weight_kg: 13.1,
    height_cm: 100.2,
    posture: "STANDING",
    muac_cm: 12.9,
    oedema_grade: "NONE",
    feeding_difficulty_flag: false,
    whz: -2.2,
    waz: null,
    haz: null,
    baz: null,
    quality_status: "VALID",
    source: "POSHAN_EXPORT",
    client_event_id: null,
    consent_active: null,
  },
  {
    measurement_id: "MEAS-GDC-018",
    pseudonym_id: "PS-GDC-717C3E",
    awc_id: "AWC-GDC-001",
    measurement_date: "2026-09-02",
    poshan_sync_timestamp: null,
    ingested_at: "2026-09-02T10:00:00Z",
    weight_kg: 4.1,
    height_cm: 56.0,
    posture: "RECUMBENT",
    muac_cm: null,
    oedema_grade: "NONE",
    feeding_difficulty_flag: false,
    whz: -1.4,
    waz: null,
    haz: null,
    baz: null,
    quality_status: "VALID",
    source: "POSHAN_EXPORT",
    client_event_id: null,
    consent_active: null,
  },
  {
    measurement_id: "MEAS-GDC-019",
    pseudonym_id: "PS-GDC-717C3E",
    awc_id: "AWC-GDC-001",
    measurement_date: "2026-10-02",
    poshan_sync_timestamp: null,
    ingested_at: "2026-10-02T10:00:00Z",
    weight_kg: 4.9,
    height_cm: 59.5,
    posture: "RECUMBENT",
    muac_cm: null,
    oedema_grade: "NONE",
    feeding_difficulty_flag: false,
    whz: -1.2,
    waz: null,
    haz: null,
    baz: null,
    quality_status: "VALID",
    source: "POSHAN_EXPORT",
    client_event_id: null,
    consent_active: null,
  },
  {
    measurement_id: "MEAS-GDC-020",
    pseudonym_id: "PS-GDC-717C3E",
    awc_id: "AWC-GDC-001",
    measurement_date: "2026-11-02",
    poshan_sync_timestamp: null,
    ingested_at: "2026-11-02T10:00:00Z",
    weight_kg: 5.4,
    height_cm: 62.0,
    posture: "RECUMBENT",
    muac_cm: null,
    oedema_grade: "NONE",
    feeding_difficulty_flag: false,
    whz: -1.0,
    waz: null,
    haz: null,
    baz: null,
    quality_status: "VALID",
    source: "POSHAN_EXPORT",
    client_event_id: null,
    consent_active: null,
  },
  {
    measurement_id: "MEAS-GDC-021",
    pseudonym_id: "PS-GDC-717C3E",
    awc_id: "AWC-GDC-001",
    measurement_date: "2026-12-03",
    poshan_sync_timestamp: null,
    ingested_at: "2026-12-03T10:00:00Z",
    weight_kg: 5.9,
    height_cm: 64.3,
    posture: "RECUMBENT",
    muac_cm: null,
    oedema_grade: "NONE",
    feeding_difficulty_flag: false,
    whz: -0.8,
    waz: null,
    haz: null,
    baz: null,
    quality_status: "VALID",
    source: "POSHAN_EXPORT",
    client_event_id: null,
    consent_active: null,
  },
  {
    measurement_id: "MEAS-GDC-022",
    pseudonym_id: "PS-GDC-818D4F",
    awc_id: "AWC-GDC-001",
    measurement_date: "2026-10-15",
    poshan_sync_timestamp: null,
    ingested_at: "2026-10-15T10:00:00Z",
    weight_kg: 11.0,
    height_cm: 98.0,
    posture: "STANDING",
    muac_cm: 11.2,
    oedema_grade: "NONE",
    feeding_difficulty_flag: false,
    whz: -3.4,
    waz: null,
    haz: null,
    baz: null,
    quality_status: "VALID",
    source: "POSHAN_EXPORT",
    client_event_id: null,
    consent_active: null,
  },
  {
    measurement_id: "MEAS-GDC-023",
    pseudonym_id: "PS-GDC-818D4F",
    awc_id: "AWC-GDC-001",
    measurement_date: "2026-11-15",
    poshan_sync_timestamp: null,
    ingested_at: "2026-11-15T10:00:00Z",
    weight_kg: 11.8,
    height_cm: 98.9,
    posture: "STANDING",
    muac_cm: 11.8,
    oedema_grade: "NONE",
    feeding_difficulty_flag: false,
    whz: -2.8,
    waz: null,
    haz: null,
    baz: null,
    quality_status: "VALID",
    source: "POSHAN_EXPORT",
    client_event_id: null,
    consent_active: null,
  },
  {
    measurement_id: "MEAS-GDC-025",
    pseudonym_id: "PS-GDC-904R1V",
    awc_id: "AWC-GDC-001",
    measurement_date: "2026-11-27",
    poshan_sync_timestamp: null,
    ingested_at: "2026-11-27T10:00:00Z",
    weight_kg: 6.4,
    height_cm: 72.0,
    posture: "RECUMBENT",
    muac_cm: 11.1,
    oedema_grade: "NONE",
    feeding_difficulty_flag: true,
    whz: -3.6,
    waz: -3.3,
    haz: -2.0,
    baz: -3.4,
    quality_status: "VALID",
    source: "POSHAN_EXPORT",
    client_event_id: null,
    consent_active: false,
  },
];

export const MOCK_MEASUREMENT_LIST: MeasurementListResponse = {
  items: MOCK_MEASUREMENTS,
  total: MOCK_MEASUREMENTS.length,
  limit: 50,
  offset: 0,
  next_cursor: null,
};

export const MOCK_BLOCK_TRIAGE_STATE: BlockTriageStateResponse = {
  block_id: "GDC-BLK-01",
  shadow_mode_until: null,
  batch_triage_active: false,
  batch_triage_expires_at: null,
  toggled_by: "CDPO-GDC-0004",
  updated_at: "2026-11-28T10:50:00Z",
};

export const MOCK_DEMO_TIME_WARP: DemoTimeWarpResponse = {
  previous_now_utc: "2026-11-28T11:00:00+00:00",
  new_now_utc: "2026-11-28T13:00:00+00:00",
  offset_seconds: 7200,
  triggered_escalations: [
    { case_id: "CASE-GDC-001", escalation_level: 2, owner_role: "CDPO" },
  ],
  overdue_post_discharge_tasks: [],
  expired_handovers: 0,
  flagged_awws: [],
};

export const MOCK_DEMO_RESET: DemoResetResponse = {
  status: "reset_complete",
  now_utc: "2026-11-28T11:05:00+00:00",
  offset_seconds: 0,
  seed_hook_invoked: true,
};

export const MOCK_SMS_OUTBOX: MockSmsOutboxResponse = {
  module: "mock-sms-outbox",
  status: "ok",
  messages: [
    {
      notif_id: "notif-mock-001",
      recipient_user_id: "MO-PHC-0012",
      beneficiary_pseudonym_id: "PS-GDC-104A2B",
      channel: "SMS",
      template_key: "EXPRESS_SAM_REFERRAL",
      locale: "mr",
      urgency: "EXPRESS",
      rendered_body: "तातडीचे [PS-GDC-104A2B] एक्सप्रेस लेन संदर्भ.",
      delivery_status: "MOCK_SENT",
      created_at: "2026-11-28T09:46:00Z",
    },
  ],
};

export const MOCK_WHO_LMS_BUNDLE: WhoLmsBundleResponse = {
  version: "WHO-2006",
  boys: { wfl: {}, wfh: {}, wfa: {}, lhfa: {}, bfa: {} },
  girls: { wfl: {}, wfh: {}, wfa: {}, lhfa: {}, bfa: {} },
};

export const MOCK_DISPATCH_SAFE: DispatchSafeResponse = {
  notif_id: "stub-notif-001",
  pseudonym_id: "PS-GDC-104A2B",
  rendered_body: "[PS-GDC-104A2B] Urgent nutrition follow-up due.",
  delivery_status: "MOCK_SENT",
};

export const MOCK_DIGEST_FLUSH: DigestFlushResponse = {
  flushed_groups: 1,
  bundled_notifications_count: 2,
  summary_messages_sent: 1,
  dry_run: false,
  summaries: [
    {
      recipient_user_id: "demo-phc-01",
      recipient_role: "PHC_MO",
      channel: "SMS",
      locale: "mr",
      overflow_count: 1,
      routine_count: 1,
      bundled_count: 2,
      pseudonym_ids: ["PS-GDC-104A2B", "PS-GDC-209C4D"],
      summary_notif_id: "notif-digest-001",
      delivery_status: "MOCK_SENT",
      rendered_summary:
        "[PoshanSetu Digest] 2 alerts (1 Same-Day Overflow, 1 Routine) for IDs: PS-GDC-104A2B, PS-GDC-209C4D. Open PHC Inbox.",
    },
  ],
};

const MOCK_SLIP_SIG8: Record<string, string> = {
  "CASE-GDC-001": "A1B2C3D4",
  "CASE-GDC-004": "B2C3D4E5",
  "CASE-GDC-009": "C9D8E7F6",
};

function mockSlipSig8(caseId: string): string {
  if (MOCK_SLIP_SIG8[caseId]) return MOCK_SLIP_SIG8[caseId];
  let hash = 0x5a17;
  for (let i = 0; i < caseId.length; i += 1) {
    hash = ((hash << 5) - hash + caseId.charCodeAt(i)) >>> 0;
  }
  return hash.toString(16).toUpperCase().padStart(8, "0").slice(0, 8);
}

/** Whether DPDP health-centre sharing consent is currently ACTIVE for a pseudonym ID. */
function isPhcConsentActive(pseudonymId: string): boolean {
  const all = mockConsents();
  if (pseudonymId in all) {
    return Boolean(all[pseudonymId].active?.phc_referral_sharing);
  }
  return pseudonymId !== "PS-GDC-412F9A" && pseudonymId !== "PS-GDC-904R1V";
}

let mockTriageState: BlockTriageStateResponse = {
  ...MOCK_BLOCK_TRIAGE_STATE,
};

function buildMockSupplyForecast(): SuppressedSupplyForecastRow[] {
  const { balances, openOrders } = getMockStockState();
  const orderQtyFor = (code: string) =>
    openOrders
      .filter((o) => o.item_type === code)
      .reduce((sum, o) => sum + Math.max(0, o.requested_qty - o.received_qty), 0);

  const makeItems = (
    inStockMap: Record<string, number>,
    targetMap: Record<string, number | "<5">,
    orders: Record<string, number>,
  ): SupplyItemSnapshot[] =>
    (["RUTF", "IFA", "F75_F100", "ORS_ZINC"] as const).map((code) => {
      const in_stock = inStockMap[code] ?? 0;
      const min_threshold = MOCK_LOW_STOCK_THRESHOLDS[code] ?? 20;
      const target_stock = targetMap[code];
      const on_order_qty = orders[code] ?? 0;
      const recommended_order_qty =
        typeof target_stock === "number" ? Math.max(0, target_stock - in_stock - on_order_qty) : "<5";
      return {
        item_code: code,
        display_name: MOCK_STOCK_DISPLAY_NAMES[code] ?? code,
        in_stock,
        min_threshold,
        target_stock,
        on_order_qty,
        recommended_order_qty,
        is_low_stock: in_stock < min_threshold,
      };
    });

  const gdcRutf = balances.RUTF ?? 0;
  const gdcIfa = balances.IFA ?? 0;
  const gdcF75 = balances.F75_F100 ?? 0;
  const gdcOrs = balances.ORS_ZINC ?? 0;
  const gdcItems = makeItems(
    { RUTF: gdcRutf, IFA: gdcIfa, F75_F100: gdcF75, ORS_ZINC: gdcOrs },
    { RUTF: 1050, IFA: 210, F75_F100: "<5", ORS_ZINC: "<5" },
    {
      RUTF: orderQtyFor("RUTF"),
      IFA: orderQtyFor("IFA"),
      F75_F100: orderQtyFor("F75_F100"),
      ORS_ZINC: orderQtyFor("ORS_ZINC"),
    },
  );
  const gdcRutfDays = Math.round((gdcRutf / (1050 / 30)) * 10) / 10;
  const gdcIfaDays = Math.round((gdcIfa / (210 / 30)) * 10) / 10;

  const chItems = makeItems(
    { RUTF: 720, IFA: 140, F75_F100: 24, ORS_ZINC: 32 },
    { RUTF: 675, IFA: 330, F75_F100: 60, ORS_ZINC: 25 },
    {},
  );
  const ahItems = makeItems(
    { RUTF: 600, IFA: 300, F75_F100: 20, ORS_ZINC: 30 },
    { RUTF: 450, IFA: 240, F75_F100: 40, ORS_ZINC: "<5" },
    {},
  );

  return [
    {
      ...MOCK_SUPPLY_FORECAST[0],
      current_rutf_stock: gdcRutf,
      current_ifa_stock: gdcIfa,
      rutf_days_of_stock: gdcRutfDays,
      ifa_days_of_stock: gdcIfaDays,
      rutf_stockout_alert: gdcRutf < MOCK_LOW_STOCK_THRESHOLDS.RUTF,
      ifa_stockout_alert: gdcIfa < MOCK_LOW_STOCK_THRESHOLDS.IFA,
      items: gdcItems,
      low_stock_items_count: gdcItems.filter((i) => i.is_low_stock).length,
    },
    {
      ...MOCK_SUPPLY_FORECAST[1],
      items: chItems,
      low_stock_items_count: chItems.filter((i) => i.is_low_stock).length,
    },
    {
      ...MOCK_SUPPLY_FORECAST[2],
      items: ahItems,
      low_stock_items_count: ahItems.filter((i) => i.is_low_stock).length,
    },
  ];
}

function getLiveMockCases(): CaseNamedListItem[] {
  return [...mockAddedCases, ...MOCK_CASES].map((item) => {
    const patch = mockChanges.get(item.case_id);
    if (!patch) return item;
    return {
      ...item,
      status: patch.status ?? item.status,
      tier1_primary_flag: patch.tier1_primary_flag ?? item.tier1_primary_flag,
      care_level: patch.care_level ?? item.care_level,
      is_express_lane: patch.is_express_lane ?? item.is_express_lane,
      is_overflow_queue: patch.is_overflow_queue ?? item.is_overflow_queue,
      escalation_level: patch.escalation_level ?? item.escalation_level,
      owner_role: patch.owner_role ?? item.owner_role,
      acknowledged_at: patch.acknowledged_at !== undefined ? patch.acknowledged_at : item.acknowledged_at,
    };
  });
}

function mockInbox(role: Role): PhcInboxResponse {
  const liveCases = getLiveMockCases();
  const byId = new Map(liveCases.map((entry) => [entry.case_id, entry]));

  const projectItem = (seed: PhcInboxItem): PhcInboxItem | null => {
    const known = byId.get(seed.case_id);
    if (known && String(known.status).startsWith("CLOSED_")) return null;
    const pid = known?.pseudonym_id ?? seed.pseudonym_id;
    const consented = isPhcConsentActive(pid);
    if (role === "PHC_MO" && !consented) {
      return {
        ...seed,
        status: "REDACTED",
        tier1_primary_flag: "REDACTED",
        care_level: "REDACTED",
        escalation_level: known?.escalation_level ?? seed.escalation_level,
        acknowledged_at: known?.acknowledged_at ?? seed.acknowledged_at,
        consent_active: false,
        child_name: null,
        mother_name: null,
      };
    }
    const hidden = role === "CDPO";
    return {
      ...seed,
      status: (known?.status ?? seed.status) as PhcInboxItem["status"],
      tier1_primary_flag: (known?.tier1_primary_flag ?? seed.tier1_primary_flag) as PhcInboxItem["tier1_primary_flag"],
      care_level: (known?.care_level ?? seed.care_level) as PhcInboxItem["care_level"],
      escalation_level: known?.escalation_level ?? seed.escalation_level,
      acknowledged_at: known?.acknowledged_at ?? seed.acknowledged_at,
      consent_active: hidden ? null : consented,
      child_name: hidden ? null : (known?.child_name ?? seed.child_name),
      mother_name: hidden ? null : (known?.mother_name ?? seed.mother_name),
    };
  };

  const baseExpress = MOCK_PHC_INBOX.express_lane.map(projectItem).filter(Boolean) as PhcInboxItem[];
  const baseOverflow = MOCK_PHC_INBOX.same_day_overflow.map(projectItem).filter(Boolean) as PhcInboxItem[];
  const baseRoutine = MOCK_PHC_INBOX.routine_referrals.map(projectItem).filter(Boolean) as PhcInboxItem[];
  const cap = MOCK_PHC_INBOX.daily_cap_limit;
  const expressLane = mockTriageState.batch_triage_active ? [] : baseExpress.slice(0, cap);
  const overflowed = mockTriageState.batch_triage_active ? baseExpress : baseExpress.slice(cap);
  const sameDayOverflow = [...baseOverflow, ...overflowed];

  return {
    ...MOCK_PHC_INBOX,
    express_lane: expressLane,
    same_day_overflow: sameDayOverflow,
    routine_referrals: baseRoutine,
    daily_cap_used: expressLane.length,
    batch_triage_active: mockTriageState.batch_triage_active,
    shadow_mode_until: mockTriageState.shadow_mode_until,
    shadow_mode_active: Boolean(mockTriageState.shadow_mode_until),
  };
}

function projectCaseDetailForRole(detail: CaseNamedResponse, role?: Role): CaseDetail {
  if (role === "CDPO") {
    const {
      view: _v,
      child_name: _cn,
      mother_name: _mn,
      admission_weight_kg: _aw,
      discharge_weight_kg: _dw,
      target_weight_kg: _tw,
      ...rest
    } = detail;
    return { ...rest, view: "pseudonymised" };
  }
  if (role === "PHC_MO") {
    const {
      view: _v,
      village_lgd_code: _vlg,
      sector_id: _sec,
      block_id: _blk,
      owner_user_id: _oui,
      owner_role: _or,
      ...rest
    } = detail;
    if (!isPhcConsentActive(detail.pseudonym_id)) {
      return {
        ...rest,
        view: "phc_consented",
        consent_active: false,
        dpdp_consent_status: "PENDING",
        status: "REDACTED",
        tier1_primary_flag: "REDACTED",
        care_level: "REDACTED",
        child_name: null,
        mother_name: null,
        admission_weight_kg: null,
        discharge_weight_kg: null,
        target_weight_kg: null,
      };
    }
    return { ...rest, view: "phc_consented", consent_active: true, dpdp_consent_status: "ACTIVE" };
  }
  return { ...detail, view: "named" };
}

function projectCaseListItemForRole(item: CaseNamedListItem, role?: Role): CaseWorklistItem {
  if (role === "CDPO") {
    const { view: _v, child_name: _cn, mother_name: _mn, ...rest } = item;
    return { ...rest, view: "pseudonymised" };
  }
  if (role === "PHC_MO") {
    const {
      view: _v,
      village_lgd_code: _vlg,
      sector_id: _sec,
      block_id: _blk,
      owner_user_id: _oui,
      ...rest
    } = item;
    if (!isPhcConsentActive(item.pseudonym_id)) {
      return {
        ...rest,
        view: "phc_consented",
        consent_active: false,
        dpdp_consent_status: "PENDING",
        status: "REDACTED",
        tier1_primary_flag: "REDACTED",
        care_level: "REDACTED",
        child_name: null,
        mother_name: null,
      };
    }
    return { ...rest, view: "phc_consented", consent_active: true, dpdp_consent_status: "ACTIVE" };
  }
  return item;
}

const MOCK_CHILD_AGE: Record<string, { sex: string; dob: string; school_going_flag: boolean }> = {
  "PS-GDC-208C1F": { sex: "F", dob: "2025-10-20", school_going_flag: false },
  "PS-GDC-309D4E": { sex: "M", dob: "2023-05-12", school_going_flag: true },
  "PS-GDC-412F9A": { sex: "F", dob: "2026-11-27", school_going_flag: false },
  "PS-GDC-515A1C": { sex: "M", dob: "2024-02-10", school_going_flag: false },
  "PS-GDC-616B2D": { sex: "F", dob: "2022-08-05", school_going_flag: true },
  "PS-GDC-717C3E": { sex: "M", dob: "2026-07-02", school_going_flag: false },
  "PS-GDC-1010NR": { sex: "M", dob: "2025-08-14", school_going_flag: false },
  "PS-GDC-818D4F": { sex: "F", dob: "2021-12-15", school_going_flag: true },
  "PS-GDC-904R1V": { sex: "M", dob: "2025-07-10", school_going_flag: false },
};

/** Keeps the demo child's name and age the same on the list, the profile and the case. */
function mockChild(pseudonymId: string): Partial<BeneficiaryDetailNamedResponse> {
  const item = MOCK_CASES.find((entry) => entry.pseudonym_id === pseudonymId);
  if (!item) return {};
  return {
    awc_id: item.awc_id,
    village_lgd_code: item.village_lgd_code,
    child_name: item.child_name ?? "",
    mother_name: item.mother_name ?? "",
    ...MOCK_CHILD_AGE[pseudonymId],
  } as Partial<BeneficiaryDetailNamedResponse>;
}

const OFFICER_PRINCIPAL: Partial<Record<Role, Partial<Principal>>> = {
  ASHA: { user_id: "demo-asha-01" },
  SUPERVISOR: { user_id: "SUP-GDC-0031", sector_id: "GDC-SEC-01", block_id: "GDC-BLK-01" },
  PHC_MO: { user_id: "demo-mo-01", phc_id: "PHC-GDC-01" },
  CDPO: { user_id: "CDPO-GDC-0004", block_id: "GDC-BLK-01" },
  DPO: { user_id: "DPO-GDC-0001", district_id: "GDC" },
};

function mockPrincipal(role: Role): Principal {
  const officer = OFFICER_PRINCIPAL[role];
  const base =
    officer && role !== "ASHA"
      ? { awc_id: null, village_lgd_code: null, sector_id: null, block_id: null, phc_id: null }
      : {};
  return { ...MOCK_PRINCIPAL, ...base, ...officer, role };
}

/** What was done to a case in this demo session; a page reload starts again. */
/** Rations given in the demo; kept in the browser so the family's phone (another tab) sees the same list. */
interface MockGiven {
  id: string;
  token: string;
  pid: string;
  at: string;
  ack?: "CONFIRMED" | "DISPUTED";
  qrPresent?: boolean;
  noQrReason?: string | null;
  awc?: string;
  batch?: string | null;
  item?: string;
  awwUser?: string;
  awwDevice?: string | null;
  flagged?: boolean;
  method?: AcknowledgementMethod;
  ackBy?: string | null;
  ackDevice?: string | null;
  ackAt?: string | null;
  ashaUser?: string | null;
  ashaDevice?: string | null;
}

const ASSURANCE: Record<AcknowledgementMethod, AcknowledgementAssuranceLevel> = {
  PENDING: "NONE",
  MOTHER_OTP: "HIGH_MOTHER_OTP",
  ONE_TAP_SMS: "HIGH_ONE_TAP_SMS",
  OFFLINE_CANVAS_LOW_ASSURANCE: "LOW_OFFLINE_CANVAS",
  INDEPENDENT_ASHA_CORROBORATION: "MEDIUM_ASHA_CORROBORATION",
};

/** Stock leaving the centre and the family's receipt are two separate records. */
function mockRecords(
  item: { handover_id: string; awc_id: string; batch_id: string | null; item_type: string; aww_user_id: string; initiated_at: string },
  device: string | null,
  method: AcknowledgementMethod,
  ackBy: string | null,
  ackDevice: string | null,
  ackAt: string | null,
): { stock_movement_record: StockMovementRecord; beneficiary_ack_record: BeneficiaryAckRecord } {
  return {
    stock_movement_record: {
      event_type: "INVENTORY_STOCK_DEDUCTED",
      handover_id: item.handover_id,
      awc_id: item.awc_id,
      batch_id: item.batch_id,
      item_type: item.item_type,
      deducted_by_user_id: item.aww_user_id,
      device_id: device,
      deducted_at: item.initiated_at,
    },
    beneficiary_ack_record: {
      event_type: "BENEFICIARY_ACKNOWLEDGEMENT",
      acknowledged: method !== "PENDING",
      acknowledgement_method: method,
      assurance_level: ASSURANCE[method],
      verified_by_user_id: method === "PENDING" ? null : ackBy,
      device_id: method === "PENDING" ? null : ackDevice,
      acknowledged_at: method === "PENDING" ? null : ackAt,
    },
  };
}

/** The sample list's older rations get the same two records, worked out from how they were confirmed. */
function withMockRecords(item: HandoverEvent): HandoverEvent {
  const method: AcknowledgementMethod =
    item.verification_path === "ASHA_COSIGN"
      ? "INDEPENDENT_ASHA_CORROBORATION"
      : item.verification_path === "OFFLINE_CANVAS"
        ? "OFFLINE_CANVAS_LOW_ASSURANCE"
        : item.verified_at
          ? "ONE_TAP_SMS"
          : "PENDING";
  return {
    ...item,
    acknowledgement_method: method,
    ...mockRecords(item, "DEV-AWW-PHONE", method, item.verified_by_user_id, null, item.verified_at),
  };
}

const SPLINK_DONE_KEY = "ps:mock:splink-resolved";
const SPLINK_EXTRA_KEY = "ps:mock:splink-discovered";

/** "Same child?" pairs already joined or kept apart on this phone. */
function splinkResolved(): string[] {
  try {
    return JSON.parse(localStorage.getItem(SPLINK_DONE_KEY) ?? "[]") as string[];
  } catch {
    return [];
  }
}

function splinkCandidates(): SplinkCandidate[] {
  let hasExtra = false;
  try {
    hasExtra = localStorage.getItem(SPLINK_EXTRA_KEY) === "1";
  } catch {
    hasExtra = false;
  }
  return hasExtra ? [...MOCK_SPLINK_CANDIDATES, MOCK_SPLINK_RUN_EXTRA] : MOCK_SPLINK_CANDIDATES;
}

const MEASURED_KEY = "ps:mock:measurements";

/** Measurements saved from the phone, so the child's growth record shows them straight away. */
function mockMeasured(): MeasurementRecord[] {
  try {
    return JSON.parse(localStorage.getItem(MEASURED_KEY) ?? "[]") as MeasurementRecord[];
  } catch {
    return [];
  }
}

function saveMockMeasured(item: MeasurementRecord) {
  try {
    const rest = mockMeasured().filter((one) => one.measurement_id !== item.measurement_id);
    localStorage.setItem(MEASURED_KEY, JSON.stringify([item, ...rest].slice(0, 200)));
  } catch {
    // The demo keeps working without the saved list.
  }
}

const GIVEN_KEY = "ps:mock:given";

function mockGiven(): MockGiven[] {
  try {
    return JSON.parse(localStorage.getItem(GIVEN_KEY) ?? "[]") as MockGiven[];
  } catch {
    return [];
  }
}

function saveMockGiven(list: MockGiven[]) {
  try {
    localStorage.setItem(GIVEN_KEY, JSON.stringify(list));
  } catch {
    // The demo keeps working without the shared list.
  }
}

/** The family's phone answers by itself in the sample data: a ration not answered within 15 seconds counts as received. */
const FAMILY_ANSWERS_AFTER_MS = 15_000;

function givenToHandover(item: MockGiven): HandoverEvent {
  const autoAnswered = !item.ack && Date.now() - new Date(item.at).getTime() > FAMILY_ANSWERS_AFTER_MS;
  const ack = item.ack ?? (autoAnswered ? "CONFIRMED" : undefined);
  const method: AcknowledgementMethod =
    ack === "CONFIRMED" ? (item.method ?? "ONE_TAP_SMS") : "PENDING";
  const qrPresent = item.qrPresent ?? true;
  const noQrReason = qrPresent ? null : (item.noQrReason ?? null);
  // QR card + family's receipt = verified; no QR card = fallback; flagged patterns wait for the supervisor.
  const status: HandoverStatus =
    ack === "DISPUTED"
      ? "DISPUTED"
      : ack !== "CONFIRMED"
        ? "PENDING_BENEFICIARY_ACK"
        : item.flagged
          ? "FLAGGED_FOR_REVIEW"
          : qrPresent
            ? "VERIFIED_COMPLETED"
            : "FALLBACK_COMPLETED";
  const ackAt = item.ackAt ?? (ack === "CONFIRMED" ? item.at : null);
  const base: HandoverEvent = {
    ...MOCK_HANDOVERS[1],
    handover_id: item.id,
    pseudonym_id: item.pid,
    awc_id: item.awc ?? MOCK_HANDOVERS[1].awc_id,
    batch_id: item.batch ?? MOCK_HANDOVERS[1].batch_id,
    item_type: item.item ?? MOCK_HANDOVERS[1].item_type,
    aww_user_id: item.awwUser ?? MOCK_HANDOVERS[1].aww_user_id,
    status,
    verification_path:
      method === "INDEPENDENT_ASHA_CORROBORATION"
        ? "ASHA_COSIGN"
        : method === "OFFLINE_CANVAS_LOW_ASSURANCE"
          ? "OFFLINE_CANVAS"
          : method === "PENDING"
            ? null
            : method,
    initiated_at: item.at,
    captured_at_device_utc: item.at,
    verified_at: ackAt,
    verified_by_user_id: item.ackBy ?? null,
    child_qr_present: qrPresent,
    no_qr_reason: noQrReason,
    qr_reissue_recommended:
      !qrPresent && (noQrReason === "CARD_LOST" || noQrReason === "NOT_ISSUED_YET"),
    allowed_verification_paths: qrPresent
      ? ["MOTHER_OTP", "ONE_TAP_SMS", "OFFLINE_CANVAS", "ASHA_COSIGN"]
      : ["MOTHER_OTP", "ONE_TAP_SMS", "ASHA_COSIGN"],
    flagged_for_review: Boolean(item.flagged),
    aww_device_id: item.awwDevice ?? null,
    asha_user_id: item.ashaUser ?? null,
    asha_device_id: item.ashaDevice ?? null,
    cosigned_at: method === "INDEPENDENT_ASHA_CORROBORATION" ? ackAt : null,
    acknowledgement_method: method,
  };
  return {
    ...base,
    ...mockRecords(base, item.awwDevice ?? null, method, item.ackBy ?? null, item.ackDevice ?? null, ackAt),
  };
}

/** Marks one sample ration as received, keeping who confirmed it and from which phone. */
function ackMockGiven(id: string, change: Partial<MockGiven>): MockGiven | null {
  const found = mockGiven().find((item) => item.id === id);
  if (!found) return null;
  const next = { ...found, ack: "CONFIRMED" as const, ackAt: new Date().toISOString(), ...change };
  saveMockGiven(mockGiven().map((item) => (item.id === id ? next : item)));
  return next;
}

/** Consents in the sample data, kept per child so the family's page and the worker's page agree. */
type MockConsentRecord = { active: ConsentGrantsPayload | null; history: ConsentGrantsPayload[] };
type ConsentChoices = Pick<ConsentGrantsPayload, "phc_referral_sharing" | "abdm_record_sync" | "sms_notifications" | "locale" | "notice_version">;
const CONSENT_KEY = "ps:mock:consents";
const PENDING_KEY = "ps:mock:consent-pending";

function readMockJson<V>(key: string, fallback: V): V {
  try {
    const raw = localStorage.getItem(key);
    return raw ? (JSON.parse(raw) as V) : fallback;
  } catch {
    return fallback;
  }
}

function writeMockJson(key: string, value: unknown) {
  try {
    localStorage.setItem(key, JSON.stringify(value));
  } catch {
    // The sample data keeps working without saving.
  }
}

function defaultConsentsMap(): Record<string, MockConsentRecord> {
  const revokedSample: ConsentGrantsPayload = {
    ...MOCK_CONSENT_GRANT,
    consent_id: "CNS-GDC-REV-412",
    pseudonym_id: "PS-GDC-412F9A",
    phc_referral_sharing: false,
    sms_notifications: false,
    status: "REVOKED",
    revoked_at: "2026-11-28T07:00:00Z",
  };
  const revokedReferral: ConsentGrantsPayload = {
    ...MOCK_CONSENT_GRANT,
    consent_id: "CNS-GDC-REV-904",
    pseudonym_id: "PS-GDC-904R1V",
    phc_referral_sharing: false,
    sms_notifications: false,
    status: "REVOKED",
    revoked_at: "2026-11-28T09:15:00Z",
  };
  return {
    [MOCK_CONSENT_GRANT.pseudonym_id]: { active: MOCK_CONSENT_GRANT, history: [MOCK_CONSENT_GRANT] },
    "PS-GDC-412F9A": { active: null, history: [revokedSample] },
    "PS-GDC-904R1V": { active: null, history: [revokedReferral] },
  };
}

function mockConsents(): Record<string, MockConsentRecord> {
  return readMockJson<Record<string, MockConsentRecord>>(CONSENT_KEY, defaultConsentsMap());
}

function savePendingConsent(pid: string, choices: ConsentChoices) {
  writeMockJson(PENDING_KEY, { ...readMockJson<Record<string, ConsentChoices>>(PENDING_KEY, {}), [pid]: choices });
}

function grantMockConsent(pid: string, channel: string): ConsentGrantsPayload {
  const all = mockConsents();
  const pending = readMockJson<Record<string, ConsentChoices>>(PENDING_KEY, {})[pid];
  const now = new Date();
  const until = new Date(now);
  until.setFullYear(until.getFullYear() + 3);
  const grant: ConsentGrantsPayload = {
    ...MOCK_CONSENT_GRANT,
    ...pending,
    consent_id: `CNS-${now.getTime().toString(36).toUpperCase()}`,
    pseudonym_id: pid,
    channel,
    status: "ACTIVE",
    granted_at: now.toISOString(),
    retention_expires_at: until.toISOString(),
    revoked_at: null,
    witness_name: null,
    aww_user_id: null,
  };
  const old = all[pid] ?? { active: null, history: [] };
  // A new consent replaces the old one; the old one stays in the history as taken back.
  const history = old.history.map((item) =>
    item.consent_id === old.active?.consent_id ? { ...item, status: "REVOKED" as const, revoked_at: now.toISOString() } : item,
  );
  writeMockJson(CONSENT_KEY, { ...all, [pid]: { active: grant, history: [grant, ...history] } });
  return grant;
}

function revokeMockConsent(consentId: string): ConsentGrantsPayload {
  const all = mockConsents();
  const now = new Date().toISOString();
  for (const [pid, record] of Object.entries(all)) {
    if (record.active?.consent_id !== consentId) continue;
    const revoked = { ...record.active, status: "REVOKED" as const, revoked_at: now };
    writeMockJson(CONSENT_KEY, {
      ...all,
      [pid]: { active: null, history: record.history.map((item) => (item.consent_id === consentId ? revoked : item)) },
    });
    return revoked;
  }
  return { ...MOCK_CONSENT_GRANT, consent_id: consentId, status: "REVOKED", revoked_at: now };
}

const mockChanges = new Map<string, Partial<CaseNamedResponse>>();
const mockTimelines = new Map<string, PostDischargeTimelineResponse>();
let mockAddedCases: CaseNamedListItem[] = [];

function buildPostDischargeTimeline(
  caseId: string,
  pseudonymId: string,
  awcId: string,
  admissionKg: number | null,
  dischargeKg: number | null,
  targetKg: number | null,
): PostDischargeTimelineResponse {
  const baseMs = Date.now();
  const offsets = [15, 30, 45, 60];
  return {
    case_id: caseId,
    pseudonym_id: pseudonymId,
    status: "POST_DISCHARGE_FOLLOWUP",
    admission_weight_kg: admissionKg,
    discharge_weight_kg: dischargeKg,
    target_weight_kg: targetKg,
    tasks: offsets.map((day_offset) => ({
      task_id: `pdt-${caseId}-${day_offset}`,
      case_id: caseId,
      pseudonym_id: pseudonymId,
      awc_id: awcId,
      day_offset,
      due_at: new Date(baseMs + day_offset * 86_400_000).toISOString(),
      status: "SCHEDULED",
      completed_measurement_id: null,
      escalated_at: null,
    })),
    measurements: dischargeKg !== null
      ? [
          {
            measurement_id: `MEAS-DISCH-${caseId}`,
            measurement_date: new Date().toISOString().slice(0, 10),
            weight_kg: dischargeKg,
            whz: -1.9,
            oedema_grade: "NONE",
            quality_status: "VALID",
            source: "REGISTER",
          },
        ]
      : [],
  };
}

function mockCase(caseId: string): CaseNamedResponse {
  return {
    ...MOCK_CASE_DETAIL,
    ...[...mockAddedCases, ...MOCK_CASES, ...SECTOR_SAMPLE.cases].find((item) => item.case_id === caseId),
    ...MOCK_NRC_SEED[caseId],
    case_id: caseId,
    ...mockChanges.get(caseId),
  };
}

function changeMockCase(caseId: string, change: Partial<CaseNamedResponse>): CaseNamedResponse {
  mockChanges.set(caseId, { ...mockChanges.get(caseId), ...change });
  return mockCase(caseId);
}

function mockBody(body: unknown): Record<string, unknown> {
  return typeof body === "string" ? (JSON.parse(body) as Record<string, unknown>) : {};
}

export function getMockFixture<T>(
  path: string,
  method: string = "GET",
  role?: Role,
  locale?: LocaleCode,
  body?: unknown,
): T | null {
  const [rawPath, queryString = ""] = path.split("?");
  const normalized = rawPath.replace(/\/+$/, "") || "/";
  const m = method.toUpperCase();
  const phase3Hit = handlePhase3Mock(m, normalized, body, queryString);
  if (phase3Hit !== undefined) return phase3Hit as T;
  const phase4Hit = handlePhase4Mock(m, normalized, body, queryString);
  if (phase4Hit !== undefined) return phase4Hit as T;
  const effectiveRole: Role = role ?? MOCK_PRINCIPAL.role;
  const effectiveLocale: LocaleCode = locale ?? "mr";

  // Health & Status Probes
  if (m === "GET" && normalized === "/health") {
    return MOCK_HEALTH_STATUS as T;
  }
  const statusMatch = m === "GET" ? normalized.match(/^\/api\/v1\/([a-z-]+)\/status$/) : null;
  if (statusMatch) {
    const statusRes: ModuleStatusResponse = {
      status: "ok",
      module: statusMatch[1] === "webhooks" ? "notifications" : statusMatch[1],
    };
    return statusRes as T;
  }

  // Auth & Sync
  if (m === "POST" && normalized === "/api/v1/auth/login") {
    const loginId = String(mockBody(body).phone_or_login ?? "").trim().toLowerCase();
    const resolvedRole: Role =
      loginId === "demo-asha-01"
        ? "ASHA"
        : loginId === "demo-mo-01" || loginId === "demo-phc-01"
          ? "PHC_MO"
          : loginId === "demo-aww-01"
            ? "AWW"
            : effectiveRole;
    return {
      ...MOCK_TOKEN_RESPONSE,
      principal: { ...mockPrincipal(resolvedRole), preferred_locale: effectiveLocale },
    } as T;
  }
  if (m === "POST" && normalized === "/api/v1/auth/refresh") {
    return {
      ...MOCK_TOKEN_RESPONSE,
      access_token: "mock-jwt-refreshed-token",
      refresh_token: "mock-refresh-token-next",
      principal: { ...mockPrincipal(effectiveRole), preferred_locale: effectiveLocale },
    } as T;
  }
  if (m === "POST" && normalized === "/api/v1/auth/logout") {
    return { status: "logged_out" } as T;
  }
  if (m === "GET" && normalized === "/api/v1/auth/me") {
    return { ...mockPrincipal(effectiveRole), preferred_locale: effectiveLocale } as T;
  }
  if (m === "POST" && normalized === "/api/v1/sync/outbox") {
    const req = mockBody(body);
    const events = Array.isArray(req.events) ? req.events : [];
    if (events.length > 0) {
      return {
        results: events.map((ev) => {
          const item = (ev ?? {}) as Record<string, unknown>;
          const cid = String(item.client_event_id ?? "mock-evt-001");
          const et = String(item.event_type ?? "");
          const payload = (item.payload && typeof item.payload === "object"
            ? item.payload
            : {}) as Record<string, unknown>;
          if (et === "HANDOVER_OFFLINE_CONFIRM") {
            const hid = typeof payload.handover_id === "string" ? payload.handover_id : null;
            const qrPresent = payload.child_qr_present !== false;
            const knownQr = hid ? mockHandoverQrState.get(hid) ?? true : true;
            const suppliedQr =
              typeof payload.child_qr_payload === "string" && payload.child_qr_payload.trim().length > 0;
            if (!qrPresent || (!knownQr && !suppliedQr)) {
              return {
                client_event_id: cid,
                status: "CONFLICT",
                detail:
                  "Offline canvas confirmation requires scanning the child's unique QR card. Complete this handover via Mother 4-digit OTP, Mother 1-tap SMS link, or ASHA QR Co-Sign.",
              };
            }
          }
          if (et.startsWith("MEASUREMENT") && typeof payload.pseudonym_id === "string" && typeof payload.weight_kg === "number") {
            const known = [...MOCK_MEASUREMENTS, ...mockMeasured()].find((one) => one.pseudonym_id === payload.pseudonym_id);
            const now = new Date().toISOString();
            saveMockMeasured({
              measurement_id: `MEAS-${cid}`,
              pseudonym_id: payload.pseudonym_id,
              awc_id: known?.awc_id ?? "AWC-GDC-001",
              measurement_date: typeof payload.measurement_date === "string" ? payload.measurement_date : now.slice(0, 10),
              poshan_sync_timestamp: null,
              ingested_at: now,
              weight_kg: payload.weight_kg,
              height_cm: typeof payload.height_cm === "number" ? payload.height_cm : null,
              posture: typeof payload.posture === "string" ? payload.posture : null,
              muac_cm: typeof payload.muac_cm === "number" ? payload.muac_cm : null,
              oedema_grade: typeof payload.oedema_grade === "string" ? payload.oedema_grade : "NONE",
              feeding_difficulty_flag: Boolean(payload.feeding_difficulty_flag),
              whz: null,
              waz: null,
              haz: null,
              baz: null,
              quality_status: "VALID",
              source: "REMEASURE",
              client_event_id: cid,
              consent_active: true,
            });
          }
          if (et === "CONSENT_OFFLINE_WITNESS") {
            // The "No phone" consent is a real consent too: it becomes the active one and joins the history.
            const pid = String(payload.pseudonym_id ?? "PS-GDC-104A2B");
            savePendingConsent(pid, {
              phc_referral_sharing: Boolean(payload.phc_referral_sharing),
              abdm_record_sync: Boolean(payload.abdm_record_sync),
              sms_notifications: Boolean(payload.sms_notifications),
              locale: String(payload.locale ?? "mr"),
              notice_version: String(payload.notice_version ?? "DPDP-2025-v1"),
            });
            grantMockConsent(pid, "OFFLINE_WITNESS");
          }
          return {
            client_event_id: cid,
            status: "APPLIED",
            detail: `${et || "EVENT"} recorded`,
          };
        }),
      } as T;
    }
    return MOCK_SYNC_OUTBOX_RESPONSE as T;
  }

  // Identity & Splink
  if (m === "POST" && normalized === "/api/v1/identity/mint") {
    return MOCK_BENEFICIARY_MINT as T;
  }
  const benMatch =
    m === "GET" ? normalized.match(/^\/api\/v1\/identity\/beneficiaries\/([^/]+)$/) : null;
  if (benMatch) {
    if (effectiveRole === "CDPO") {
      return {
        view: "pseudonymised",
        pseudonym_id: benMatch[1],
        awc_id: MOCK_BENEFICIARY_DETAIL.awc_id,
        village_lgd_code: MOCK_BENEFICIARY_DETAIL.village_lgd_code,
        sector_id: MOCK_BENEFICIARY_DETAIL.sector_id,
        block_id: MOCK_BENEFICIARY_DETAIL.block_id,
        district_id: MOCK_BENEFICIARY_DETAIL.district_id,
        sex: MOCK_BENEFICIARY_DETAIL.sex,
        dob_year: Number(MOCK_BENEFICIARY_DETAIL.dob.slice(0, 4)),
        migration_status: MOCK_BENEFICIARY_DETAIL.migration_status,
        school_going_flag: MOCK_BENEFICIARY_DETAIL.school_going_flag,
      } as T;
    }
    if (effectiveRole === "PHC_MO") {
      return {
        view: "phc_consented",
        pseudonym_id: benMatch[1],
        awc_id: MOCK_BENEFICIARY_DETAIL.awc_id,
        village_lgd_code: MOCK_BENEFICIARY_DETAIL.village_lgd_code,
        sector_id: MOCK_BENEFICIARY_DETAIL.sector_id,
        block_id: MOCK_BENEFICIARY_DETAIL.block_id,
        sex: MOCK_BENEFICIARY_DETAIL.sex,
        consent_active: true,
        child_name: MOCK_BENEFICIARY_DETAIL.child_name,
        mother_name: MOCK_BENEFICIARY_DETAIL.mother_name,
        guardian_phone: MOCK_BENEFICIARY_DETAIL.guardian_phone,
        dob: MOCK_CHILD_AGE[benMatch[1]]?.dob ?? MOCK_BENEFICIARY_DETAIL.dob,
        clinical_summary: "Consented referral record (RESIDENT)",
      } as T;
    }
    return { ...MOCK_BENEFICIARY_DETAIL, ...mockChild(benMatch[1]), pseudonym_id: benMatch[1] } as T;
  }

  if (m === "POST" && normalized === "/api/v1/splink/run") {
    try {
      localStorage.setItem(SPLINK_EXTRA_KEY, "1");
    } catch {
      // The demo keeps working without storage.
    }
    let done = splinkResolved();
    let all = splinkCandidates();
    let open = all.filter((c) => !done.includes(c.review_id));
    if (open.length === 0) {
      done = done.filter((id) => id !== MOCK_SPLINK_RUN_EXTRA.review_id);
      try {
        localStorage.setItem(SPLINK_DONE_KEY, JSON.stringify(done));
      } catch {
        // Ignore storage error in private mode.
      }
      all = splinkCandidates();
      open = all.filter((c) => !done.includes(c.review_id));
    }
    return {
      ...MOCK_SPLINK_RUN,
      queued_for_review_count: open.length,
      queued_reviews: open.map((c) => ({
        review_id: c.review_id,
        left_pseudonym_id: c.left_pseudonym_id,
        right_pseudonym_id: c.right_pseudonym_id,
        match_probability: c.match_probability,
        status: c.status,
      })),
    } as T;
  }
  if (m === "GET" && normalized === "/api/v1/splink/queue") {
    // A pair that was joined or kept apart leaves the "to check" list.
    const done = splinkResolved();
    const open = splinkCandidates().filter((c) => !done.includes(c.review_id));
    if (effectiveRole === "CDPO") {
      return {
        items: open.map((c) => ({
          view: "pseudonymised",
          review_id: c.review_id,
          left_pseudonym_id: c.left_pseudonym_id,
          right_pseudonym_id: c.right_pseudonym_id,
          match_probability: c.match_probability,
          comparison_scores: c.comparison_scores,
          match_reasons: c.match_reasons ?? [],
          status: c.status,
          resolved_by: c.resolved_by,
          resolved_at: c.resolved_at,
          left_summary: c.left_summary ?? null,
          right_summary: c.right_summary ?? null,
        })),
        total: open.length,
      } as T;
    }
    return { items: open, total: open.length } as T;
  }
  const splinkResolveMatch =
    m === "POST" ? normalized.match(/^\/api\/v1\/splink\/([^/]+)\/resolve$/) : null;
  if (splinkResolveMatch) {
    const { decision } = mockBody(body);
    try {
      localStorage.setItem(SPLINK_DONE_KEY, JSON.stringify([...splinkResolved(), decodeURIComponent(splinkResolveMatch[1])]));
    } catch {
      // The demo keeps working without the saved list.
    }
    return {
      ...MOCK_SPLINK_RESOLVE,
      review_id: splinkResolveMatch[1],
      ...(decision === "KEPT_SEPARATE" && {
        status: "KEPT_SEPARATE",
        canonical_pseudonym_id: null,
        merged_duplicate_pseudonym_id: null,
      }),
    } as T;
  }

  // Consent
  if (m === "POST" && normalized === "/api/v1/consent/initiate-otp") {
    const req = mockBody(body);
    const pid = String(req.pseudonym_id ?? "PS-GDC-104A2B");
    // The choices wait here until the parent types the OTP.
    savePendingConsent(pid, {
      phc_referral_sharing: Boolean(req.phc_referral_sharing),
      abdm_record_sync: Boolean(req.abdm_record_sync),
      sms_notifications: Boolean(req.sms_notifications),
      locale: String(req.locale ?? "mr"),
      notice_version: String(req.notice_version ?? "DPDP-2025-v1"),
    });
    setMockActiveOtp({
      purpose: "DPDP_CONSENT",
      refId: pid,
      code: "482910",
      requested_by: "AWC-GDC-001",
      expires_at: new Date(Date.now() + 900_000).toISOString(),
    });
    return {
      pseudonym_id: pid,
      expires_in_seconds: 600,
      notif_id: "notif-consent-otp-001",
      debug_otp: "482910",
    } as T;
  }
  if (m === "POST" && normalized === "/api/v1/consent/verify") {
    const pid = String(mockBody(body).pseudonym_id ?? "PS-GDC-104A2B");
    consumeMockActiveOtp("DPDP_CONSENT", pid);
    return grantMockConsent(pid, "OTP_LINK") as T;
  }
  if (m === "POST" && normalized === "/api/v1/consent/offline-witness") {
    const req = mockBody(body);
    const pid = String(req.pseudonym_id ?? "PS-GDC-104A2B");
    consumeMockActiveOtp("DPDP_CONSENT", pid);
    savePendingConsent(pid, {
      phc_referral_sharing: Boolean(req.phc_referral_sharing),
      abdm_record_sync: Boolean(req.abdm_record_sync),
      sms_notifications: Boolean(req.sms_notifications),
      locale: String(req.locale ?? "mr"),
      notice_version: String(req.notice_version ?? "DPDP-2025-v1"),
    });
    return {
      ...grantMockConsent(pid, "OFFLINE_WITNESS"),
      witness_name: typeof req.witness_name === "string" ? req.witness_name : null,
      aww_user_id: "AWW-GDC-0142",
    } as T;
  }
  const consentRevokeMatch =
    m === "POST" ? normalized.match(/^\/api\/v1\/consent\/([^/]+)\/revoke$/) : null;
  if (consentRevokeMatch) {
    return revokeMockConsent(decodeURIComponent(consentRevokeMatch[1])) as T;
  }
  const consentHistoryMatch =
    m === "GET" ? normalized.match(/^\/api\/v1\/consent\/([^/]+)$/) : null;
  if (consentHistoryMatch) {
    const pid = decodeURIComponent(consentHistoryMatch[1]);
    const record = mockConsents()[pid] ?? { active: null, history: [] };
    return { pseudonym_id: pid, active_consent: record.active, history: record.history } as T;
  }

  // FHIR
  const fhirReferralMatch =
    m === "GET"
      ? normalized.match(/^\/api\/v1\/fhir\/cases\/([^/]+)\/referral-bundle$/)
      : null;
  if (fhirReferralMatch) {
    return { ...MOCK_FHIR_BUNDLE, id: `referral-${fhirReferralMatch[1]}` } as T;
  }
  const fhirDischargeMatch =
    m === "GET"
      ? normalized.match(/^\/api\/v1\/fhir\/cases\/([^/]+)\/discharge-bundle$/)
      : null;
  if (fhirDischargeMatch) {
    return { ...MOCK_FHIR_BUNDLE, id: `discharge-${fhirDischargeMatch[1]}` } as T;
  }
  if (m === "POST" && normalized === "/api/v1/fhir/parse-rch-bundle") {
    return [MOCK_BIRTH_EVALUATION, MOCK_MATERNAL_EVALUATION] as T;
  }

  // Cases, PHC & CDPO (strict sub-routes matched before /api/v1/cases/{id})
  if (m === "GET" && normalized === "/api/v1/cases") {
    const qp = new URLSearchParams(queryString);
    const wantedStatus = qp.get("status");
    const wantedPid = qp.get("pseudonym_id");
    const filtered = [...getLiveMockCases(), ...sectorExtra(effectiveRole).cases].filter(
      (item) => (!wantedStatus || item.status === wantedStatus) && (!wantedPid || item.pseudonym_id === wantedPid),
    );
    return {
      ...MOCK_CASE_LIST,
      items: filtered.map((item) => projectCaseListItemForRole(item, effectiveRole)),
      total: filtered.length,
    } as T;
  }
  if (m === "GET" && normalized === "/api/v1/phc/inbox") {
    return mockInbox(effectiveRole) as T;
  }
  if (m === "GET" && normalized === "/api/v1/phc/anc-alerts") {
    const st = getPortalState();
    return st.ancAlerts.map((a) => ({
      intervention_id: a.anc_id,
      mother_pseudonym_id: a.pseudonym_id,
      awc_id: a.awc_id,
      phc_id: "PHC-GDC-01",
      gestational_week: a.gestational_weeks,
      hb_g_dl: a.hb_g_dl,
      bp_mmhg: a.bp_mmhg,
      hypertension_flag: a.hypertension,
      action: a.actions_taken[0]?.action ?? "IV_IRON_SUCROSE",
      clearance_status: a.status,
      doctor_user_id: a.actions_taken[0]?.by ?? null,
      note: a.actions_taken[0]?.note ?? null,
      updated_at: a.actions_taken[0]?.at ?? new Date().toISOString(),
      history: a.actions_taken.map((h, i) => ({
        intervention_id: `${a.anc_id}-${i}`,
        action: h.action,
        clearance_status: a.status,
        doctor_user_id: h.by,
        note: h.note,
        updated_at: h.at,
      })),
    })) as T;
  }
  if (m === "GET" && normalized === "/api/v1/cases/escort-barriers") {
    const st = getPortalState();
    return [...getLiveMockCases()]
      .filter((c) => st.escorts[c.case_id]?.status === "DELAYED")
      .map((c) => ({
        case_id: c.case_id,
        pseudonym_id: c.pseudonym_id,
        awc_id: c.awc_id,
        village_lgd_code: c.village_lgd_code,
        sector_id: c.sector_id,
        block_id: c.block_id,
        status: c.status,
        tier1_primary_flag: c.tier1_primary_flag,
        escort_status: "DELAYED",
        escort_barrier_reason: st.escorts[c.case_id]?.barrier_reason ?? "OTHER",
        escort_notes: st.escorts[c.case_id]?.notes ?? null,
        escort_updated_at: st.escorts[c.case_id]?.updated_at ?? new Date().toISOString(),
        sla_due_at: c.sla_due_at,
      })) as T;
  }
  const byRefMatch =
    m === "GET" ? normalized.match(/^\/api\/v1\/cases\/by-referral-code\/([^/]+)$/) : null;
  if (byRefMatch) {
    const sig8 = decodeURIComponent(byRefMatch[1]).trim().toUpperCase();
    const matched = [...getLiveMockCases(), ...sectorExtra(effectiveRole).cases].find(
      (c) => mockSlipSig8(c.case_id).toUpperCase() === sig8,
    );
    if (!matched) {
      throw new MockHttpError(404, "Case not found for referral code");
    }
    return projectCaseDetailForRole(mockCase(matched.case_id), effectiveRole) as T;
  }
  if (m === "POST" && normalized === "/api/v1/cdpo/shadow-mode") {
    const { enabled, duration_days, reason } = mockBody(body);
    const cleaned = typeof reason === "string" ? reason.trim() : "";
    if (enabled === true && cleaned.replace(/\s+/g, "").length < 5) {
      throw new MockHttpError(422, "Governance reason (at least 5 characters) is required when enabling Quiet Mode");
    }
    const days = typeof duration_days === "number" ? duration_days : 14;
    mockTriageState = {
      ...mockTriageState,
      shadow_mode_until: enabled === true ? new Date(Date.now() + days * 86_400_000).toISOString() : null,
      reason: cleaned || null,
      updated_at: new Date().toISOString(),
    };
    return mockTriageState as T;
  }
  if (m === "POST" && normalized === "/api/v1/cdpo/batch-triage") {
    const { active, duration_hours, reason } = mockBody(body);
    const cleaned = typeof reason === "string" ? reason.trim() : "";
    if (active === true && cleaned.replace(/\s+/g, "").length < 5) {
      throw new MockHttpError(422, "Governance reason (at least 5 characters) is required when enabling Group Mode");
    }
    const hours = typeof duration_hours === "number" ? duration_hours : 24;
    mockTriageState = {
      ...mockTriageState,
      batch_triage_active: active === true,
      batch_triage_expires_at: active === true ? new Date(Date.now() + hours * 3_600_000).toISOString() : null,
      reason: cleaned || null,
      updated_at: new Date().toISOString(),
    };
    return mockTriageState as T;
  }

  const caseTimelineMatch =
    m === "GET"
      ? normalized.match(/^\/api\/v1\/cases\/([^/]+)\/post-discharge-timeline$/)
      : null;
  if (caseTimelineMatch) {
    const cid = decodeURIComponent(caseTimelineMatch[1]);
    const stored = mockTimelines.get(cid);
    if (stored) return stored as T;
    const known = mockCase(cid);
    if (cid === MOCK_POST_DISCHARGE_TIMELINE.case_id) {
      return MOCK_POST_DISCHARGE_TIMELINE as T;
    }
    return buildPostDischargeTimeline(
      cid,
      known.pseudonym_id,
      known.awc_id,
      known.admission_weight_kg ?? null,
      known.discharge_weight_kg ?? null,
      known.target_weight_kg ?? null,
    ) as T;
  }
  const caseQrMatch =
    m === "GET" ? normalized.match(/^\/api\/v1\/cases\/([^/]+)\/referral-qr$/) : null;
  if (caseQrMatch) {
    const cid = decodeURIComponent(caseQrMatch[1]);
    const known = mockCase(cid);
    const sig8 = mockSlipSig8(cid);
    return {
      case_id: cid,
      pseudonym_id: known.pseudonym_id,
      status: known.status,
      qr_sig8: sig8,
      qr_payload: `PS:R:${cid}:${known.pseudonym_id}:${sig8}`,
    } as T;
  }
  const caseTransitionMatch =
    m === "POST" ? normalized.match(/^\/api\/v1\/cases\/([^/]+)\/transition$/) : null;
  if (caseTransitionMatch) {
    const cid = decodeURIComponent(caseTransitionMatch[1]);
    const req = mockBody(body);
    return projectCaseDetailForRole(
      changeMockCase(cid, {
        status: String(req.to_status ?? "CONFIRMED_CASE"),
        ...(req.admission_weight_kg !== undefined
          ? { admission_weight_kg: req.admission_weight_kg as number | null }
          : {}),
      }),
      effectiveRole,
    ) as T;
  }
  const caseAckMatch =
    m === "POST" ? normalized.match(/^\/api\/v1\/cases\/([^/]+)\/acknowledge$/) : null;
  if (caseAckMatch) {
    if (effectiveRole !== "PHC_MO" && effectiveRole !== "SUPERVISOR") {
      throw new MockHttpError(403, `Role ${effectiveRole} cannot acknowledge clinical SLA`);
    }
    const cid = decodeURIComponent(caseAckMatch[1]);
    return projectCaseDetailForRole(
      changeMockCase(cid, { acknowledged_at: new Date().toISOString() }),
      effectiveRole,
    ) as T;
  }
  const caseEscAckMatch =
    m === "POST" ? normalized.match(/^\/api\/v1\/cases\/([^/]+)\/acknowledge-escalation$/) : null;
  if (caseEscAckMatch) {
    if (effectiveRole !== "CDPO") {
      throw new MockHttpError(403, "Only CDPO may acknowledge escalated cases");
    }
    const cid = decodeURIComponent(caseEscAckMatch[1]);
    const current = mockCase(cid);
    if (current.escalation_level < 2 && current.owner_role !== "CDPO") {
      throw new MockHttpError(409, "Case is not escalated to CDPO");
    }
    return {
      case_id: current.case_id,
      pseudonym_id: current.pseudonym_id,
      status: current.status,
      escalation_level: current.escalation_level,
      owner_role: current.owner_role ?? "CDPO",
      acknowledged_at: current.acknowledged_at,
      escalation_acknowledged_at: new Date().toISOString(),
      escalation_acknowledged_by: "CDPO-GDC-0004",
      event_type: "CDPO_ESCALATION_ACK",
      admin_actions: ["Nudge Supervisor/PHC", "Log Watch Action"],
      idempotent_replay: false,
    } as T;
  }
  const caseWatchActionMatch =
    m === "POST" ? normalized.match(/^\/api\/v1\/cases\/([^/]+)\/watch-action$/) : null;
  if (caseWatchActionMatch) {
    if (effectiveRole !== "CDPO" && effectiveRole !== "SUPERVISOR") {
      throw new MockHttpError(403, "Only CDPO or SUPERVISOR may log watch actions");
    }
    const cid = decodeURIComponent(caseWatchActionMatch[1]);
    const req = mockBody(body);
    const notes = typeof req.notes === "string" ? req.notes.trim() : "";
    if (!notes) {
      throw new MockHttpError(422, "notes cannot be empty");
    }
    const current = mockCase(cid);
    return {
      event_id: `ce-mock-${Date.now()}`,
      case_id: current.case_id,
      action_type: String(req.action_type ?? "LOG_WATCH_ACTION") as "NUDGE_SUPERVISOR" | "NUDGE_PHC" | "LOG_WATCH_ACTION",
      notes,
      actor_id: effectiveRole === "CDPO" ? "CDPO-GDC-0004" : "SUP-GDC-0031",
      actor_role: effectiveRole,
      sla_due_at: current.sla_due_at ?? new Date().toISOString(),
      acknowledged_at: current.acknowledged_at,
      logged_at: new Date().toISOString(),
      idempotent_replay: false,
    } as T;
  }
  const caseDischargeMatch =
    m === "POST" ? normalized.match(/^\/api\/v1\/cases\/([^/]+)\/discharge$/) : null;
  if (caseDischargeMatch) {
    const cid = decodeURIComponent(caseDischargeMatch[1]);
    const req = mockBody(body);
    const admissionKg = typeof req.admission_weight_kg === "number" ? req.admission_weight_kg : 6.1;
    const dischargeKg = typeof req.discharge_weight_kg === "number" ? req.discharge_weight_kg : 7.1;
    const targetKg = typeof req.target_weight_kg === "number" ? req.target_weight_kg : null;
    const updated = changeMockCase(cid, {
      status: "POST_DISCHARGE_FOLLOWUP",
      is_express_lane: false,
      admission_weight_kg: admissionKg,
      discharge_weight_kg: dischargeKg,
      target_weight_kg: targetKg ?? Number((admissionKg * 1.15).toFixed(2)),
    });
    mockTimelines.set(
      cid,
      buildPostDischargeTimeline(
        cid,
        updated.pseudonym_id,
        updated.awc_id,
        updated.admission_weight_kg,
        updated.discharge_weight_kg,
        updated.target_weight_kg,
      ),
    );
    return projectCaseDetailForRole(updated, effectiveRole) as T;
  }
  const caseTriageMatch =
    m === "POST" ? normalized.match(/^\/api\/v1\/cases\/([^/]+)\/triage$/) : null;
  if (caseTriageMatch) {
    const cid = decodeURIComponent(caseTriageMatch[1]);
    const req = mockBody(body);
    const disp = String(req.disposition ?? "INPATIENT_NRC");
    const toStatus = disp === "OUTPATIENT_CMAM" ? "IN_FOLLOWUP" : "IN_NRC_CARE";
    return projectCaseDetailForRole(
      changeMockCase(cid, {
        status: toStatus,
        is_express_lane: false,
        ...(typeof req.arrival_weight_kg === "number"
          ? { admission_weight_kg: req.arrival_weight_kg }
          : {}),
      }),
      effectiveRole,
    ) as T;
  }
  const caseCmamExitMatch =
    m === "POST" ? normalized.match(/^\/api\/v1\/cases\/([^/]+)\/cmam-exit$/) : null;
  if (caseCmamExitMatch) {
    const cid = decodeURIComponent(caseCmamExitMatch[1]);
    const req = mockBody(body);
    const outcome = String(req.outcome ?? "CURED");
    return projectCaseDetailForRole(
      changeMockCase(cid, {
        status: outcome === "ESCALATE_NRC" ? "IN_NRC_CARE" : "CLOSED_RECOVERED",
        closure_outcome: outcome === "ESCALATE_NRC" ? null : "PHC_OUTPATIENT_TREATED",
        closed_at: outcome === "ESCALATE_NRC" ? null : new Date().toISOString(),
      }),
      effectiveRole,
    ) as T;
  }
  const caseEscortMatch =
    m === "POST" ? normalized.match(/^\/api\/v1\/cases\/([^/]+)\/escort$/) : null;
  if (caseEscortMatch) {
    const cid = decodeURIComponent(caseEscortMatch[1]);
    const req = mockBody(body);
    const escortStatus = String(req.escort_status ?? "PENDING") as "PENDING" | "ACCOMPANIED" | "DELAYED";
    updateEscortTracking({
      case_id: cid,
      status: escortStatus,
      barrier_reason: req.escort_barrier_reason as never,
      notes: typeof req.escort_notes === "string" ? req.escort_notes : undefined,
      updated_at: new Date().toISOString(),
    });
    return projectCaseDetailForRole(mockCase(cid), effectiveRole) as T;
  }
  const caseFollowupMatch =
    m === "POST"
      ? normalized.match(/^\/api\/v1\/cases\/([^/]+)\/post-discharge-followup$/)
      : null;
  if (caseFollowupMatch) {
    const cid = decodeURIComponent(caseFollowupMatch[1]);
    const req = mockBody(body);
    const dayOffset = typeof req.day_offset === "number" ? req.day_offset : 15;
    const weightKg = typeof req.weight_kg === "number" ? req.weight_kg : 7.2;
    const oedema = String(req.oedema_grade ?? "NONE");
    const dangers = Array.isArray(req.danger_signs) ? req.danger_signs : [];
    const current = mockCase(cid);
    const existingTimeline =
      mockTimelines.get(cid) ??
      (cid === MOCK_POST_DISCHARGE_TIMELINE.case_id
        ? { ...MOCK_POST_DISCHARGE_TIMELINE, tasks: MOCK_POST_DISCHARGE_TIMELINE.tasks.map((t) => ({ ...t })) }
        : buildPostDischargeTimeline(
            cid,
            current.pseudonym_id,
            current.awc_id,
            current.admission_weight_kg ?? null,
            current.discharge_weight_kg ?? null,
            current.target_weight_kg ?? null,
          ));
    const relapse =
      oedema !== "NONE" ||
      dangers.length > 0 ||
      (current.discharge_weight_kg !== null && weightKg < current.discharge_weight_kg);
    let completedTask = existingTimeline.tasks[0];
    existingTimeline.tasks = existingTimeline.tasks.map((task) => {
      if (task.day_offset === dayOffset || (typeof req.task_id === "string" && task.task_id === req.task_id)) {
        completedTask = { ...task, status: "COMPLETED", completed_measurement_id: `MEAS-PD-${dayOffset}` };
        return completedTask;
      }
      return task;
    });
    mockTimelines.set(cid, existingTimeline);
    if (relapse) {
      changeMockCase(cid, { tier1_primary_flag: "POST_DISCHARGE_RELAPSE", is_express_lane: true });
    }
    return {
      task: completedTask,
      case_status: current.status,
      tier1_primary_flag: relapse ? "POST_DISCHARGE_RELAPSE" : current.tier1_primary_flag,
      relapse_detected: relapse,
      routed_to_express_lane: relapse,
    } as T;
  }
  const caseCloseMatch =
    m === "POST" ? normalized.match(/^\/api\/v1\/cases\/([^/]+)\/close$/) : null;
  if (caseCloseMatch) {
    const cid = decodeURIComponent(caseCloseMatch[1]);
    return projectCaseDetailForRole(
      changeMockCase(cid, {
        status: "CLOSED_RECOVERED",
        closure_outcome: String(mockBody(body).closure_outcome ?? "RECOVERED_AT_AWC"),
        closed_at: new Date().toISOString(),
      }),
      effectiveRole,
    ) as T;
  }
  const caseVerifyArrivalMatch =
    m === "POST" ? normalized.match(/^\/api\/v1\/cases\/([^/]+)\/verify-arrival$/) : null;
  if (caseVerifyArrivalMatch) {
    const cid = decodeURIComponent(caseVerifyArrivalMatch[1]);
    const req = mockBody(body);
    const expectedSig8 = mockSlipSig8(cid);
    const suppliedSig8 =
      typeof req.qr_payload === "string"
        ? (req.qr_payload.trim().split(":")[4] ?? "").toUpperCase()
        : String(req.sig8 ?? "").trim().toUpperCase();
    if (!suppliedSig8 || suppliedSig8 !== expectedSig8) {
      throw new MockHttpError(400, "Referral QR signature verification failed");
    }
    const arrived = changeMockCase(cid, {
      status: "ARRIVED_VERIFIED",
      acknowledged_at: mockCase(cid).acknowledged_at ?? new Date().toISOString(),
    });
    return {
      case_id: arrived.case_id,
      pseudonym_id: arrived.pseudonym_id,
      status: "ARRIVED_VERIFIED",
      referral_qr_sig8: expectedSig8,
      arrival_verified_at: new Date().toISOString(),
      arrival_latency_hours: 1.67,
      idempotent_replay: false,
    } as T;
  }
  const caseDetailMatch = m === "GET" ? normalized.match(/^\/api\/v1\/cases\/([^/]+)$/) : null;
  if (caseDetailMatch) {
    return projectCaseDetailForRole(
      mockCase(decodeURIComponent(caseDetailMatch[1])),
      effectiveRole,
    ) as T;
  }

  // QR & Handovers & Ack
  if (m === "POST" && normalized === "/api/v1/qr/sign-batch") {
    const asked = { ...MOCK_QR_BATCH_SIGN, ...mockBody(body) };
    return {
      ...asked,
      qr_payload: `PS:B:${asked.batch_id}:${asked.item_type}:${asked.exp_yymm}:${asked.qr_sig8}`,
    } as T;
  }
  if (m === "POST" && normalized === "/api/v1/qr/sign-child-card") {
    const pseudonym_id = String(mockBody(body).pseudonym_id ?? MOCK_QR_CHILD_SIGN.pseudonym_id);
    return {
      ...MOCK_QR_CHILD_SIGN,
      pseudonym_id,
      qr_payload: MOCK_QR_CHILD_SIGN.qr_payload.replace(MOCK_QR_CHILD_SIGN.pseudonym_id, pseudonym_id),
    } as T;
  }
  if (m === "POST" && normalized === "/api/v1/qr/verify") {
    return MOCK_QR_VERIFY as T;
  }
  if (m === "GET" && normalized === "/api/v1/handovers") {
    const status = new URLSearchParams(queryString).get("status");
    const seeded = MOCK_HANDOVERS.map((h) => mockHandoverOverrides.get(h.handover_id) ?? withMockRecords(h));
    const all = [...mockGiven().map(givenToHandover), ...seeded, ...sectorExtra(effectiveRole).handovers];
    const items = all.filter((item) => !status || item.status === status);
    return { ...MOCK_HANDOVER_LIST, items, total: items.length } as T;
  }
  if (m === "GET" && normalized === "/api/v1/handovers/kpi") {
    const recent = mockGiven().map(givenToHandover);
    const seedConfirmed = Array.from(mockHandoverOverrides.values()).filter(
      (item) => item.status !== "PENDING_BENEFICIARY_ACK",
    );
    const completedSeeds = seedConfirmed.length;
    const recentPending = recent.filter((item) => item.status === "PENDING_BENEFICIARY_ACK").length;
    const recentCompleted = recent.filter(
      (item) => item.status === "VERIFIED_COMPLETED" || item.status === "FALLBACK_COMPLETED" || item.status === "VERIFIED_BY_ASHA_COSIGN",
    ).length;
    const extra = sectorExtra(effectiveRole).handovers;
    const extraCount = (status: string) => extra.filter((item) => item.status === status).length;
    return {
      ...MOCK_HANDOVER_KPI,
      verified_deliveries:
        MOCK_HANDOVER_KPI.verified_deliveries + completedSeeds + recentCompleted + extraCount("VERIFIED_COMPLETED") +
        extraCount("FALLBACK_COMPLETED") + extraCount("VERIFIED_BY_ASHA_COSIGN") + extraCount("FLAGGED_FOR_REVIEW"),
      pending_ack: Math.max(0, MOCK_HANDOVER_KPI.pending_ack - completedSeeds + recentPending) + extraCount("PENDING_BENEFICIARY_ACK"),
      disputed: MOCK_HANDOVER_KPI.disputed + extraCount("DISPUTED"),
      expired_unconfirmed: MOCK_HANDOVER_KPI.expired_unconfirmed + extraCount("EXPIRED_UNCONFIRMED"),
      total_handovers: MOCK_HANDOVER_KPI.total_handovers + recent.length + extra.length,
      flagged_for_review_count:
        (MOCK_HANDOVER_KPI.flagged_for_review_count ?? 0) + recent.filter((item) => item.flagged_for_review).length + extraCount("FLAGGED_FOR_REVIEW"),
      fallback_completed_count:
        extraCount("FALLBACK_COMPLETED") +
        (MOCK_HANDOVER_KPI.fallback_completed_count ?? 0) +
        seedConfirmed.filter((item) => item.status === "FALLBACK_COMPLETED").length +
        recent.filter((item) => item.status === "FALLBACK_COMPLETED").length,
      low_assurance_canvas_count:
        (MOCK_HANDOVER_KPI.low_assurance_canvas_count ?? 0) +
        recent.filter((item) => item.acknowledgement_method === "OFFLINE_CANVAS_LOW_ASSURANCE").length,
    } as T;
  }
  if (m === "POST" && normalized === "/api/v1/handovers/initiate") {
    const req = mockBody(body);
    const qrPresent = Boolean(req.child_qr_present);
    const pseudonymId = String(req.pseudonym_id ?? MOCK_HANDOVER_INITIATE.pseudonym_id);
    const awcId = String(req.awc_id ?? MOCK_HANDOVER_INITIATE.awc_id);
    const itemType = String(req.item_type ?? MOCK_HANDOVER_INITIATE.item_type);
    const noQrReason = typeof req.no_qr_reason === "string" ? req.no_qr_reason : null;
    if (qrPresent) {
      if (typeof req.child_qr_payload !== "string" || !req.child_qr_payload.trim()) {
        throw new MockHttpError(422, "child_qr_payload is required when child_qr_present is True");
      }
      const parsed = parseMockChildQr(req.child_qr_payload);
      if (parsed.pseudonym_id !== pseudonymId) {
        throw new MockHttpError(400, "Scanned Child QR does not match requested pseudonym_id");
      }
    } else {
      if (!noQrReason) {
        throw new MockHttpError(422, "no_qr_reason is required when child_qr_present is False");
      }
      if (req.child_qr_payload !== undefined && req.child_qr_payload !== null) {
        throw new MockHttpError(422, "child_qr_payload must be None when child_qr_present is False");
      }
    }
    const stamp = Date.now().toString(36).toUpperCase();
    const hid = `HO-${stamp}`;
    const at = new Date().toISOString();
    const token = `mock-ack-${stamp}`;
    const device = typeof req.device_id === "string" && req.device_id ? req.device_id : null;
    const days = (iso: string) => (Date.now() - new Date(iso).getTime()) / 86_400_000;
    // Suspicious patterns flag the ration for the supervisor: the same child's card "lost" again within 90 days,
    // or one phone giving 5 or more rations without a QR card in 30 days.
    const repeatedLost =
      noQrReason === "CARD_LOST" &&
      mockGiven().some((item) => item.pid === pseudonymId && item.noQrReason === "CARD_LOST" && days(item.at) <= 90);
    const deviceFallbacks =
      !qrPresent && device
        ? mockGiven().filter((item) => item.qrPresent === false && item.awwDevice === device && days(item.at) <= 30).length + 1
        : 0;
    const batch = typeof req.batch_id === "string" && req.batch_id.trim() ? req.batch_id.trim() : null;
    const given: MockGiven = {
      id: hid,
      token,
      pid: pseudonymId,
      at,
      qrPresent,
      noQrReason,
      awc: awcId,
      batch,
      item: itemType,
      awwUser: mockPrincipal(effectiveRole).user_id,
      awwDevice: device,
      flagged: repeatedLost || deviceFallbacks >= 5,
    };
    saveMockGiven([given, ...mockGiven()].slice(0, 30));
    mockHandoverQrState.set(hid, qrPresent);
    setMockActiveOtp({
      purpose: "HANDOVER_CONFIRM",
      refId: hid,
      code: MOCK_HANDOVER_INITIATE.debug_otp ?? "5910",
      requested_by: awcId,
      expires_at: new Date(Date.now() + 900_000).toISOString(),
    });
    const reissue = noQrReason === "CARD_LOST" || noQrReason === "NOT_ISSUED_YET";
    return {
      ...MOCK_HANDOVER_INITIATE,
      ...givenToHandover(given),
      debug_otp: MOCK_HANDOVER_INITIATE.debug_otp,
      handover_id: hid,
      pseudonym_id: pseudonymId,
      awc_id: awcId,
      batch_id: typeof req.batch_id === "string" && req.batch_id.trim() ? req.batch_id.trim() : "THR-DEFAULT",
      item_type: itemType,
      initiated_at: at,
      captured_at_device_utc: at,
      debug_ack_token: token,
      child_qr_present: qrPresent,
      no_qr_reason: qrPresent ? null : noQrReason,
      qr_reissue_recommended: reissue,
      allowed_verification_paths: qrPresent
        ? ["MOTHER_OTP", "ONE_TAP_SMS", "OFFLINE_CANVAS", "ASHA_COSIGN"]
        : ["MOTHER_OTP", "ONE_TAP_SMS", "ASHA_COSIGN"],
    } as T;
  }
  const handoverOtpMatch =
    m === "POST" ? normalized.match(/^\/api\/v1\/handovers\/([^/]+)\/confirm-otp$/) : null;
  if (handoverOtpMatch) {
    const hid = decodeURIComponent(handoverOtpMatch[1]);
    consumeMockActiveOtp("HANDOVER_CONFIRM", hid);
    const given = ackMockGiven(hid, { method: "MOTHER_OTP", ackBy: null, ackDevice: null });
    if (given) return givenToHandover(given) as T;
    return withMockRecords({
      ...MOCK_HANDOVERS[0],
      handover_id: hid,
      status: "VERIFIED_COMPLETED",
      verification_path: "OTP",
    }) as T;
  }
  if (m === "POST" && normalized === "/api/v1/handovers/offline-confirm") {
    const req = mockBody(body);
    const qrPresent = req.child_qr_present !== false;
    const hid = typeof req.handover_id === "string" ? req.handover_id : null;
    const knownQr = hid ? mockHandoverQrState.get(hid) ?? true : true;
    const suppliedQr =
      typeof req.child_qr_payload === "string" && req.child_qr_payload.trim().length > 0;
    if (!qrPresent || (!knownQr && !suppliedQr)) {
      throw new MockHttpError(
        409,
        "Offline canvas confirmation requires scanning the child's unique QR card. Complete this handover via Mother 4-digit OTP, Mother 1-tap SMS link, or ASHA QR Co-Sign.",
      );
    }
    if (suppliedQr) {
      parseMockChildQr(req.child_qr_payload);
    }
    const device = typeof req.device_id === "string" ? req.device_id : null;
    const done = hid ? ackMockGiven(hid, { method: "OFFLINE_CANVAS_LOW_ASSURANCE", ackDevice: device }) : null;
    if (hid) consumeMockActiveOtp("HANDOVER_CONFIRM", hid);
    if (done) return givenToHandover(done) as T;
    return {
      ...MOCK_HANDOVERS[0],
      handover_id: hid ?? MOCK_HANDOVERS[0].handover_id,
      status: "VERIFIED_COMPLETED",
      verification_path: "OFFLINE_CANVAS",
      child_qr_present: true,
      no_qr_reason: null,
      qr_reissue_recommended: false,
      allowed_verification_paths: ["MOTHER_OTP", "ONE_TAP_SMS", "OFFLINE_CANVAS", "ASHA_COSIGN"],
    } as T;
  }
  if (m === "POST" && normalized === "/api/v1/handovers/asha-cosign") {
    // Only an ASHA signed in on her own phone may co-sign; the AWW cannot do it from her session.
    if (effectiveRole !== "ASHA") {
      throw new MockHttpError(403, "Only an ASHA can co-sign a ration hand-over.");
    }
    const req = mockBody(body);
    if (typeof req.handover_id === "string") consumeMockActiveOtp("HANDOVER_CONFIRM", req.handover_id);
    const ashaDevice = typeof req.device_id === "string" && req.device_id ? req.device_id : null;
    const target = mockGiven().find((item) => item.id === req.handover_id);
    if (target?.awwDevice && ashaDevice && target.awwDevice === ashaDevice) {
      throw new MockHttpError(
        409,
        "ASHA co-sign must come from ASHA's own authenticated device, not the initiating AWW's device.",
      );
    }
    const qrPresent = req.child_qr_present !== false;
    const noQrReason = typeof req.no_qr_reason === "string" ? req.no_qr_reason : null;
    if (qrPresent) {
      if (typeof req.child_qr_payload !== "string" || !req.child_qr_payload.trim()) {
        throw new MockHttpError(422, "child_qr_payload is required when child_qr_present is True");
      }
      parseMockChildQr(req.child_qr_payload);
    } else if (!noQrReason) {
      throw new MockHttpError(422, "no_qr_reason is required when child_qr_present is False");
    }
    const ashaUser = mockPrincipal("ASHA").user_id;
    if (target) {
      const done = ackMockGiven(target.id, {
        method: "INDEPENDENT_ASHA_CORROBORATION",
        ackBy: ashaUser,
        ackDevice: ashaDevice,
        ashaUser,
        ashaDevice,
        qrPresent: target.qrPresent === false ? false : qrPresent,
        noQrReason: target.qrPresent === false ? target.noQrReason : qrPresent ? null : noQrReason,
      });
      if (done) return givenToHandover(done) as T;
    }
    const hid = String(req.handover_id ?? MOCK_HANDOVERS[0].handover_id);
    const seedBase = MOCK_HANDOVERS.find((h) => h.handover_id === hid) ?? MOCK_HANDOVERS[0];
    const nowIso = new Date().toISOString();
    const effectiveSeedQr = seedBase.handover_id === hid ? (seedBase.child_qr_present && qrPresent) : qrPresent;
    const effectiveReason = effectiveSeedQr ? null : (seedBase.no_qr_reason ?? noQrReason);
    const updated: HandoverEvent = {
      ...seedBase,
      handover_id: hid,
      status: effectiveSeedQr ? "VERIFIED_COMPLETED" : "FALLBACK_COMPLETED",
      verification_path: "ASHA_COSIGN",
      verified_at: nowIso,
      verified_by_user_id: ashaUser,
      asha_user_id: ashaUser,
      asha_device_id: ashaDevice,
      cosigned_at: nowIso,
      acknowledgement_method: "INDEPENDENT_ASHA_CORROBORATION",
      child_qr_present: effectiveSeedQr,
      no_qr_reason: effectiveReason,
      qr_reissue_recommended:
        !effectiveSeedQr && (effectiveReason === "CARD_LOST" || effectiveReason === "NOT_ISSUED_YET"),
      allowed_verification_paths: effectiveSeedQr
        ? ["MOTHER_OTP", "ONE_TAP_SMS", "OFFLINE_CANVAS", "ASHA_COSIGN"]
        : ["MOTHER_OTP", "ONE_TAP_SMS", "ASHA_COSIGN"],
      ...mockRecords(
        seedBase,
        "DEV-AWW-PHONE",
        "INDEPENDENT_ASHA_CORROBORATION",
        ashaUser,
        ashaDevice,
        nowIso,
      ),
    };
    if (MOCK_HANDOVERS.some((h) => h.handover_id === hid)) {
      mockHandoverOverrides.set(hid, updated);
    }
    return updated as T;
  }
  const ackMatch = normalized.match(/^\/api\/v1\/ack\/([^/]+)$/);
  if (ackMatch && ackMatch[1] !== "status") {
    const given = mockGiven().find((item) => item.token === decodeURIComponent(ackMatch[1]));
    if (m === "GET") {
      if (!given) return MOCK_HANDOVER_ACK_VIEW as T;
      const status = givenToHandover(given).status;
      return {
        ...MOCK_HANDOVER_ACK_VIEW,
        handover_id: given.id,
        initiated_at: given.at,
        status,
        can_respond: status === "PENDING_BENEFICIARY_ACK",
      } as T;
    }
    if (m === "POST") {
      const choice = (mockBody(body) as { choice?: string }).choice === "DISPUTED" ? "DISPUTED" : "CONFIRMED";
      if (given) {
        saveMockGiven(
          mockGiven().map((item) =>
            item.id === given.id
              ? { ...item, ack: choice, method: "ONE_TAP_SMS" as const, ackAt: new Date().toISOString() }
              : item,
          ),
        );
      }
      return {
        ...MOCK_HANDOVER_ACK_SUBMIT,
        handover_id: given?.id ?? MOCK_HANDOVER_ACK_SUBMIT.handover_id,
        status: choice === "DISPUTED" ? "DISPUTED" : "VERIFIED_COMPLETED",
      } as T;
    }
  }

  // Audit & Governance
  if (m === "GET" && normalized === "/api/v1/audit/verify") {
    return MOCK_AUDIT_VERIFY as T;
  }
  if (m === "GET" && normalized === "/api/v1/governance/ndgfp-export") {
    if (queryString.includes("format=csv")) {
      return (
        "# pii_contained: false\n" +
        "block_id,sector_id,village_lgd_code,total_beneficiaries,active_cases,express_lane_cases,sam_cases,mam_cases,recovered_cases,avg_awc_quality_score\n" +
        "GDC-BLK-01,GDC-SEC-01,538401,140,12,<5,<5,8,5,86.5\n"
      ) as T;
    }
    return MOCK_NDGFP_EXPORT as T;
  }

  // Ingestion & Measurements
  if (m === "POST" && normalized === "/api/v1/ingest/poshan-csv") {
    return MOCK_INGESTION_BATCHES[0] as T;
  }
  if (m === "POST" && normalized === "/api/v1/ingest/rch-uwin") {
    return {
      ...MOCK_INGESTION_BATCHES[0],
      batch_id: "BATCH-RCH-20261128-01",
      source_type: "RCH_FHIR",
      evaluations: [MOCK_MATERNAL_EVALUATION, MOCK_BIRTH_EVALUATION],
    } as T;
  }
  if (m === "POST" && normalized === "/api/v1/ingest/register-bulk") {
    return {
      ...MOCK_INGESTION_BATCHES[0],
      batch_id: "BATCH-BULK-20261128-01",
      source_type: "REGISTER_BULK",
    } as T;
  }
  if (m === "GET" && normalized === "/api/v1/ingest/batches") {
    return [...MOCK_INGESTION_BATCHES, ...SAMPLE_UPLOADS] as T;
  }
  if (m === "GET" && /^\/api\/v1\/ingest\/batches\/[^/]+\/receipt$/.test(normalized)) {
    return MOCK_INGESTION_BATCHES[0] as T;
  }
  if (m === "GET" && normalized === "/api/v1/measurements") {
    const qp = new URLSearchParams(queryString);
    const wantedPid = qp.get("pseudonym_id");
    const items = [...mockMeasured(), ...MOCK_MEASUREMENTS, ...sectorExtra(effectiveRole).measurements].filter((item) => {
      if (wantedPid && item.pseudonym_id !== wantedPid) return false;
      if (effectiveRole === "PHC_MO" && !isPhcConsentActive(item.pseudonym_id)) return false;
      return true;
    });
    return { ...MOCK_MEASUREMENT_LIST, items, total: items.length } as T;
  }

  // Quality Guardian
  if (m === "GET" && normalized === "/api/v1/quality/who-lms-bundle") {
    return MOCK_WHO_LMS_BUNDLE as T;
  }
  if (m === "POST" && normalized === "/api/v1/quality/evaluate") {
    return MOCK_QUALITY_EVALUATION as T;
  }
  if (m === "POST" && normalized === "/api/v1/quality/evaluate-batch") {
    return [MOCK_QUALITY_EVALUATION] as T;
  }
  if (m === "GET" && normalized === "/api/v1/quality/awc-scores") {
    return [...MOCK_QUALITY_SCORES, ...sectorExtra(effectiveRole).scores] as T;
  }
  if (m === "GET" && normalized === "/api/v1/quality/scale-drift-alerts") {
    return MOCK_QUALITY_SCORES.filter((q) => q.scale_drift_alert) as T;
  }

  // Clinical
  if (m === "POST" && normalized === "/api/v1/clinical/evaluate") {
    return MOCK_EVALUATIONS[0] as T;
  }
  if (m === "POST" && normalized === "/api/v1/clinical/evaluate-maternal") {
    // The result follows the Hb typed in: below 7 is severe, below 11 is low, 11 and above is normal.
    const req = mockBody(body);
    const hb = typeof req.hb_g_dl === "number" ? req.hb_g_dl : null;
    const severe = hb !== null && hb < 7;
    const low = hb !== null && hb < 11;
    return {
      ...MOCK_MATERNAL_EVALUATION,
      measurement_date: typeof req.visit_date === "string" ? req.visit_date : MOCK_MATERNAL_EVALUATION.measurement_date,
      tier1_flags: severe ? ["PW_SEVERE_ANAEMIA"] : low ? ["PW_ANAEMIA"] : [],
      care_level: severe ? "PW_EXPRESS_PHC" : "PW_ROUTINE_JOINT",
      danger_signs: severe ? ["HB_LT_7"] : [],
      requires_express_lane: severe,
    } as T;
  }
  if (m === "POST" && normalized === "/api/v1/clinical/evaluate-birth") {
    return MOCK_BIRTH_EVALUATION as T;
  }
  if (m === "POST" && normalized === "/api/v1/clinical/appetite-test") {
    return MOCK_APPETITE_TEST as T;
  }
  if (m === "POST" && normalized === "/api/v1/clinical/anc-interventions") {
    const req = mockBody(body);
    const st = getPortalState();
    const target = st.ancAlerts.find(
      (a) => a.anc_id === req.intervention_id || a.pseudonym_id === req.mother_pseudonym_id,
    );
    const action = String(req.action ?? "IV_IRON_SUCROSE") as "IV_IRON_SUCROSE" | "BLOOD_TRANSFUSION" | "FRU_REFERRAL" | "CLINICAL_CLEARANCE";
    const rawClearance = String(req.clearance_status ?? "UNDER_STABILIZATION");
    const clearance = (
      rawClearance === "UNDER_STABILISATION"
        ? "UNDER_STABILIZATION"
        : rawClearance === "FRU_REFERRAL"
          ? "FRU_REFERRED"
          : rawClearance
    ) as "REFERRED" | "UNDER_STABILIZATION" | "STABILIZED" | "FRU_REFERRED" | "CLEARED";
    const note = String(req.clinical_notes ?? req.note ?? "");
    const nowIso = new Date().toISOString();
    const hb = typeof req.hb_g_dl === "number" ? req.hb_g_dl : null;
    const bp = /^(\d{2,3})\/(\d{2,3})$/.exec(String(req.bp_mmhg ?? ""));
    const sys = bp ? Number(bp[1]) : null;
    const dia = bp ? Number(bp[2]) : null;
    const baseBp = target?.bp_mmhg ? /^(\d{2,3})\/(\d{2,3})$/.exec(target.bp_mmhg) : null;
    const baseSys = baseBp ? Number(baseBp[1]) : null;
    const baseDia = baseBp ? Number(baseBp[2]) : null;
    const criticalOrWorsening =
      (hb !== null && hb < 7) ||
      (sys !== null && sys >= 160) ||
      (dia !== null && dia >= 110) ||
      (target && hb !== null && hb < target.hb_g_dl && hb < 7) ||
      (baseSys !== null &&
        baseDia !== null &&
        sys !== null &&
        dia !== null &&
        ((sys > baseSys && sys >= 140) || (dia > baseDia && dia >= 90)));

    let escortCaseId: string | null = null;
    if (target) {
      if (clearance === "STABILIZED") {
        if (hb === null || sys === null || dia === null || note.trim().length < 5) {
          throw new MockHttpError(422, "Updated Hb, BP and clinical notes are required to mark Stabilized.");
        }
        if (criticalOrWorsening) {
          throw new MockHttpError(
            422,
            "ERR_CRITICAL_VITALS_REQUIRE_FRU: Critical or worsening vitals require immediate FRU Referral.",
          );
        }
      }
      if (clearance === "CLEARED") {
        if (criticalOrWorsening) {
          throw new MockHttpError(
            422,
            "ERR_CRITICAL_VITALS_REQUIRE_FRU: Critical or worsening vitals require immediate FRU Referral.",
          );
        }
        const unsafe =
          hb === null ||
          hb < 7 ||
          sys === null ||
          dia === null ||
          sys >= 140 ||
          dia >= 90 ||
          note.trim().length < 5 ||
          req.doctor_confirmed !== true;
        if (unsafe) {
          throw new MockHttpError(
            422,
            "Cannot clear: update Hb and BP to safe values, add notes and confirm.",
          );
        }
      }
      if (
        clearance === "FRU_REFERRED" &&
        (note.trim().length < 5 || String(req.referral_reason ?? "").trim().length < 5)
      ) {
        throw new MockHttpError(422, "FRU referral needs clinical notes and a referral reason.");
      }
      updateAncAlert(target.anc_id, action, note, clearance, "demo-mo-01", {
        hb_g_dl: hb,
        bp_mmhg: sys !== null && dia !== null ? `${sys}/${dia}` : null,
      });
      if (clearance === "FRU_REFERRED") {
        escortCaseId = `CASE-ANC-${target.anc_id}`;
        const existingIdx = mockAddedCases.findIndex((c) => c.case_id === escortCaseId);
        const fruCase: CaseNamedListItem = {
          view: "named",
          case_id: escortCaseId,
          pseudonym_id: target.pseudonym_id,
          awc_id: target.awc_id,
          village_lgd_code: "538401",
          sector_id: "GDC-SEC-01",
          block_id: "GDC-BLK-01",
          phc_id: "PHC-GDC-01",
          status: "REFERRED",
          tier1_primary_flag: "PW_SEVERE_ANAEMIA",
          care_level: "PW_EXPRESS_PHC",
          is_express_lane: true,
          is_overflow_queue: false,
          owner_user_id: "ASHA-GDC-0217",
          owner_role: "ASHA",
          sla_due_at: new Date(Date.now() + 2 * 3600_000).toISOString(),
          escalation_level: 0,
          acknowledged_at: nowIso,
          created_at: nowIso,
          child_name: target.mother_name,
          mother_name: target.mother_name,
          escort_status: "PENDING",
        };
        if (existingIdx >= 0) {
          mockAddedCases = mockAddedCases.map((c, idx) => (idx === existingIdx ? fruCase : c));
        } else {
          mockAddedCases = [fruCase, ...mockAddedCases];
        }
        updateEscortTracking({
          case_id: escortCaseId,
          status: "PENDING",
          notes: `Urgent FRU escort: ${String(req.referral_reason ?? note).trim()}`,
          updated_at: nowIso,
        });
      }
    }
    return {
      intervention_id: target?.anc_id ?? String(req.intervention_id ?? `ANCI-${Date.now()}`),
      mother_pseudonym_id: String(req.mother_pseudonym_id ?? target?.pseudonym_id ?? ""),
      awc_id: target?.awc_id ?? "AWC-GDC-001",
      phc_id: "PHC-GDC-01",
      action,
      clearance_status: clearance,
      doctor_user_id: "demo-mo-01",
      note,
      case_id: escortCaseId,
      escort_alert_dispatched: clearance === "FRU_REFERRED",
      updated_at: nowIso,
    } as T;
  }
  if (m === "POST" && normalized === "/api/v1/clinical/maternal-visits") {
    const req = mockBody(body);
    return {
      anc_visit_id: `ANCV-${Date.now()}`,
      mother_pseudonym_id: String(req.mother_pseudonym_id ?? ""),
      awc_id: String(req.awc_id ?? "AWC-GDC-001"),
      visit_date: String(req.visit_date ?? new Date().toISOString().slice(0, 10)),
      hypertension_flag: false,
      auto_alert_created: false,
      intervention_id: null,
    } as T;
  }

  // ASHA Phase 2 endpoints
  if (m === "GET" && normalized === "/api/v1/asha/visits") {
    const st = getPortalState();
    return st.ashaVisits.map((v) => ({
      asha_visit_id: v.visit_id,
      pseudonym_id: v.pseudonym_id,
      case_id: null,
      awc_id: v.awc_id,
      village_lgd_code: "538401",
      visit_type: v.kind,
      day_offset: v.hbnc_day ?? null,
      due_date: v.due_date,
      status: v.status,
      vitals_json: v.visit_log ? { weight_kg: v.visit_log.weight_kg, temperature_c: v.visit_log.temperature_c } : null,
      breastfeeding_ok: v.visit_log?.breastfeeding_ok ?? null,
      cord_care_ok: v.visit_log?.cord_care_ok ?? null,
      danger_signs_json: v.visit_log?.danger_signs ?? null,
      pnc_danger_signs_json: v.visit_log?.pnc_danger_signs ?? null,
      ifa_adherence: v.visit_log?.ifa_adherence ?? null,
      clinical_flags_json: [],
      urgent_phc_referred: v.visit_log?.urgent_phc_referred ?? false,
      asha_user_id: "demo-asha-01",
      completed_at: v.visit_log?.logged_at ?? null,
    })) as T;
  }
  const ashaCompleteMatch =
    m === "POST" ? normalized.match(/^\/api\/v1\/asha\/visits\/([^/]+)\/complete$/) : null;
  if (ashaCompleteMatch) {
    const vid = decodeURIComponent(ashaCompleteMatch[1]);
    const req = mockBody(body);
    const vitals = (req.vitals as Record<string, unknown> | undefined) ?? {};
    completeAshaVisit(vid, {
      visit_date: new Date().toISOString().slice(0, 10),
      weight_kg: typeof vitals.weight_kg === "number" ? vitals.weight_kg : null,
      temperature_c: typeof vitals.temperature_c === "number" ? vitals.temperature_c : null,
      breastfeeding_ok: typeof req.breastfeeding_ok === "boolean" ? req.breastfeeding_ok : true,
      cord_care_ok: typeof req.cord_care_ok === "boolean" ? req.cord_care_ok : true,
      danger_signs: Array.isArray(req.danger_signs) ? (req.danger_signs as string[]) : [],
      pnc_danger_signs: Array.isArray(req.pnc_danger_signs) ? (req.pnc_danger_signs as string[]) : [],
      ifa_adherence: (req.ifa_adherence === "MISSED_DOSES" ? "MISSED" : (req.ifa_adherence as "REGULAR" | "MISSED" | "NOT_STARTED")) ?? "REGULAR",
      urgent_phc_referred: Boolean(req.urgent_phc_referred),
      logged_at: new Date().toISOString(),
    });
    const updated = getPortalState().ashaVisits.find((v) => v.visit_id === vid);
    return {
      asha_visit_id: vid,
      pseudonym_id: updated?.pseudonym_id ?? null,
      case_id: null,
      awc_id: updated?.awc_id ?? "AWC-GDC-001",
      village_lgd_code: "538401",
      visit_type: updated?.kind ?? "HBNC",
      day_offset: updated?.hbnc_day ?? null,
      due_date: updated?.due_date ?? new Date().toISOString().slice(0, 10),
      status: updated?.status ?? "COMPLETED",
      vitals_json: vitals,
      breastfeeding_ok: typeof req.breastfeeding_ok === "boolean" ? req.breastfeeding_ok : true,
      cord_care_ok: typeof req.cord_care_ok === "boolean" ? req.cord_care_ok : true,
      danger_signs_json: Array.isArray(req.danger_signs) ? req.danger_signs : [],
      pnc_danger_signs_json: Array.isArray(req.pnc_danger_signs) ? req.pnc_danger_signs : [],
      ifa_adherence: String(req.ifa_adherence ?? "REGULAR"),
      clinical_flags_json: [],
      urgent_phc_referred: Boolean(req.urgent_phc_referred),
      asha_user_id: "demo-asha-01",
      completed_at: new Date().toISOString(),
    } as T;
  }
  if (m === "GET" && normalized === "/api/v1/asha/vhsnd") {
    return getPortalState().vhsndDue.map((v) => ({
      mobilization_id: v.id,
      session_month: new Date().toISOString().slice(0, 7),
      awc_id: v.awc_id,
      village_lgd_code: "538401",
      pseudonym_id: v.pseudonym_id,
      due_category: v.category,
      due_detail: v.detail,
      mobilized: v.mobilized,
      mobilized_by: v.mobilized ? "demo-asha-01" : null,
      mobilized_at: v.mobilized ? new Date().toISOString() : null,
    })) as T;
  }
  const vhsndToggleMatch =
    m === "POST" ? normalized.match(/^\/api\/v1\/asha\/vhsnd\/([^/]+)\/toggle$/) : null;
  if (vhsndToggleMatch) {
    const mid = decodeURIComponent(vhsndToggleMatch[1]);
    toggleVhsndMobilized(mid);
    const found = getPortalState().vhsndDue.find((v) => v.id === mid);
    return {
      mobilization_id: mid,
      session_month: new Date().toISOString().slice(0, 7),
      awc_id: found?.awc_id ?? "AWC-GDC-001",
      village_lgd_code: "538401",
      pseudonym_id: found?.pseudonym_id ?? "",
      due_category: found?.category ?? "OVERDUE_WEIGHING",
      due_detail: found?.detail ?? null,
      mobilized: Boolean(found?.mobilized),
      mobilized_by: found?.mobilized ? "demo-asha-01" : null,
      mobilized_at: found?.mobilized ? new Date().toISOString() : null,
    } as T;
  }
  if (m === "GET" && normalized === "/api/v1/asha/flags") {
    return getPortalState().awwFlags.map((f) => ({
      flag_id: f.flag_id,
      flag_type: f.kind,
      awc_id: "AWC-GDC-001",
      village_lgd_code: "538401",
      pseudonym_id: null,
      mother_name: f.mother_name,
      husband_name: f.guardian_name,
      event_date: f.event_date,
      birth_weight_kg: f.birth_weight_kg,
      muac_cm: null,
      notes: f.notes,
      urgent: f.urgent,
      status: "OPEN",
      flagged_by: f.flagged_by,
      acknowledged_by: null,
      acknowledged_at: null,
      created_at: f.created_at,
    })) as T;
  }
  if (m === "POST" && normalized === "/api/v1/asha/flags") {
    const req = mockBody(body);
    const created = addAwwNewCaseFlag({
      kind: (req.flag_type === "HOME_BIRTH" ? "HOME_BIRTH" : "NEW_PREGNANCY"),
      mother_name: String(req.mother_name ?? "—"),
      guardian_name: String(req.husband_name ?? "—"),
      village: String(req.village ?? req.village_lgd_code ?? "538401"),
      event_date: String(req.event_date ?? new Date().toISOString().slice(0, 10)),
      birth_weight_kg: typeof req.birth_weight_kg === "number" ? req.birth_weight_kg : null,
      notes: String(req.notes ?? ""),
      urgent: typeof req.urgent === "boolean" ? req.urgent : Boolean(req.birth_weight_kg && Number(req.birth_weight_kg) < 2.5),
      flagged_by: "demo-asha-01",
    });
    return {
      flag_id: created.flag_id,
      flag_type: created.kind,
      awc_id: "AWC-GDC-001",
      village_lgd_code: "538401",
      pseudonym_id: null,
      mother_name: created.mother_name,
      husband_name: created.guardian_name,
      event_date: created.event_date,
      birth_weight_kg: created.birth_weight_kg,
      muac_cm: null,
      notes: created.notes,
      urgent: created.urgent,
      status: "OPEN",
      flagged_by: created.flagged_by,
      acknowledged_by: null,
      acknowledged_at: null,
      created_at: created.created_at,
    } as T;
  }
  if (m === "POST" && normalized === "/api/v1/asha/muac-screenings") {
    const req = mockBody(body);
    const saved = addCommunityMuac({
      pseudonym_id: String(req.pseudonym_id ?? "PS-GDC-CUSTOM"),
      child_name: String(req.child_name ?? req.pseudonym_id ?? "Child"),
      muac_cm: Number(req.muac_cm ?? 12.0),
      screened_by: "demo-asha-01",
    });
    return {
      screening_id: saved.screening_id,
      pseudonym_id: saved.pseudonym_id,
      awc_id: "AWC-GDC-001",
      village_lgd_code: "538401",
      muac_cm: saved.muac_cm,
      band: saved.band,
      urgent_flag_id: null,
      screened_by: saved.screened_by,
      screened_at: saved.screened_at,
    } as T;
  }
  if (m === "POST" && normalized === "/api/v1/media/upload") {
    const req = mockBody(body);
    return {
      media_id: `MED-MOCK-${Date.now()}`,
      owner_user_id: "demo-user",
      pseudonym_id: req.pseudonym_id ?? null,
      entity_type: String(req.entity_type ?? "VISIT"),
      entity_id: String(req.entity_id ?? "MOCK"),
      purpose: String(req.purpose ?? "VISIT"),
      content_type: "image/jpeg",
      byte_size: 1024,
      sha256: "0".repeat(64),
      gps_lat: null,
      gps_lon: null,
      captured_at: null,
      created_at: new Date().toISOString(),
    } as T;
  }

  // ML Ranker
  if (m === "POST" && normalized === "/api/v1/ml/score") {
    return MOCK_ML_RANK as T;
  }
  if (m === "POST" && normalized === "/api/v1/ml/batch-score") {
    return [MOCK_ML_RANK] as T;
  }
  if (m === "GET" && normalized === "/api/v1/ml/model-info") {
    return MOCK_ML_MODEL_INFO as T;
  }
  if (m === "GET" && normalized === "/api/v1/ml/evaluation-metrics") {
    return {
      model_version: MOCK_ML_MODEL_INFO.model_version,
      mode: MOCK_ML_MODEL_INFO.mode,
      feature_count: MOCK_ML_MODEL_INFO.feature_names.length,
      training_rows: MOCK_ML_MODEL_INFO.training_rows,
      training_seconds: MOCK_ML_MODEL_INFO.training_seconds,
      trained_at: "2026-11-28T11:00:00Z",
      metrics: { deterioration_f1: 0.9311, deterioration_pr_auc: 0.9848 },
    } as T;
  }
  if (m === "POST" && normalized === "/api/v1/ml/toggle-mode") {
    return {
      model_version: MOCK_ML_MODEL_INFO.model_version,
      previous_mode: MOCK_ML_MODEL_INFO.mode,
      mode: "active",
      updated_by: effectiveRole,
      updated_at: "2026-11-28T11:00:00Z",
    } as T;
  }

  // Voice & Webhooks
  if (m === "GET" && normalized === "/api/v1/voice/supported-languages") {
    return [
      { code: "mr", name: "Marathi" },
      { code: "hi", name: "Hindi" },
      { code: "gon", name: "Gondi" },
      { code: "en", name: "English" },
    ] as T;
  }
  if (m === "POST" && normalized === "/api/v1/voice/triage") {
    return { ...MOCK_VOICE_TRIAGE, language: effectiveLocale } as T;
  }
  if (m === "GET" && normalized === "/api/v1/webhooks/templates") {
    return {
      EXPRESS_SAM_REFERRAL: ["en", "gon", "hi", "mr"],
      HANDOVER_BENEFICIARY_ACK: ["en", "gon", "hi", "mr"],
      DPDP_CONSENT_OTP: ["en", "gon", "hi", "mr"],
    } as T;
  }
  if (m === "POST" && normalized === "/api/v1/webhooks/dispatch-safe") {
    return MOCK_DISPATCH_SAFE as T;
  }
  if (m === "POST" && normalized === "/api/v1/webhooks/notifications") {
    return {
      notif_id: "stub-notif-001",
      delivery_status: "DELIVERED",
      sent_at: "2026-11-28T11:00:00Z",
      delivered_at: "2026-11-28T11:01:00Z",
      clicked_at: null,
    } as T;
  }
  if (m === "POST" && normalized === "/api/v1/notifications/flush-digest") {
    const reqBody = mockBody(body);
    const params = new URLSearchParams(queryString);
    const dryRun = Boolean(reqBody.dry_run) || params.get("dry_run") === "true";
    const recipient =
      (typeof reqBody.recipient_user_id === "string" && reqBody.recipient_user_id) ||
      params.get("recipient_user_id");
    const summaries = MOCK_DIGEST_FLUSH.summaries
      .filter((s) => !recipient || s.recipient_user_id === recipient)
      .map((s) => ({
        ...s,
        summary_notif_id: dryRun ? null : s.summary_notif_id,
        delivery_status: dryRun ? "DRY_RUN_PREVIEW" : s.delivery_status,
      }));
    return {
      flushed_groups: summaries.length,
      bundled_notifications_count: summaries.reduce((acc, s) => acc + s.bundled_count, 0),
      summary_messages_sent: dryRun ? 0 : summaries.length,
      dry_run: dryRun,
      summaries,
    } as T;
  }

  // Analytics
  if (m === "GET" && normalized === "/api/v1/analytics/district-summary") {
    return MOCK_DISTRICT_SUMMARY as T;
  }
  if (
    m === "GET" &&
    (normalized === "/api/v1/analytics/supply-forecast" ||
      normalized === "/api/v1/analytics/supply-forecast/suppressed")
  ) {
    return buildMockSupplyForecast() as T;
  }
  if (m === "GET" && normalized === "/api/v1/analytics/nfhs-benchmarks") {
    return {
      district_id: "GDC",
      computed_at: "2026-11-28T11:00:00Z",
      total_children: 6000,
      sam_count: 720,
      mam_count: 1950,
      live_wasting_pct: 29.8,
      live_severe_wasting_pct: 16.4,
      nfhs5_gadchiroli_wasting_pct: 30.0,
      nfhs5_gadchiroli_severe_wasting_pct: 16.5,
      nfhs5_maharashtra_wasting_pct: 25.6,
      nfhs5_maharashtra_severe_wasting_pct: 10.9,
      nfhs5_india_wasting_pct: 19.3,
      nfhs5_india_severe_wasting_pct: 7.7,
      wasting_delta_vs_gadchiroli_pp: -0.2,
      severe_wasting_delta_vs_gadchiroli_pp: -0.1,
    } as T;
  }
  if (m === "GET" && normalized === "/api/v1/analytics/random-audit-sample") {
    const pick = (n: number, awc: string, date: string, whz: number) => ({
      pseudonym_id: `PS-GDC-AUDIT${String(n).padStart(2, "0")}`,
      awc_id: awc,
      village_lgd_code: "538401",
      sector_id: "GDC-SEC-01",
      block_id: "GDC-BLK-01",
      measurement_id: `MEAS-AUDIT-${String(n).padStart(2, "0")}`,
      measurement_date: date,
      whz,
      waz: whz - 0.1,
      haz: whz - 0.2,
      care_level: "ROUTINE_AWC",
      quality_status: "VALID",
    });
    const items = [
      pick(1, "AWC-GDC-001", "2026-11-25", -0.35),
      pick(2, "AWC-GDC-001", "2026-11-20", 0.1),
      pick(3, "AWC-GDC-002", "2026-11-27", -0.6),
      pick(4, "AWC-GDC-004", "2026-11-17", -0.9),
      pick(5, "AWC-GDC-004", "2026-11-14", -0.2),
      pick(6, "AWC-GDC-007", "2026-11-27", -1.1),
      pick(7, "AWC-GDC-007", "2026-11-20", -0.4),
    ];
    return {
      computed_at: "2026-11-28T11:00:00Z",
      requested_sample_size: 10,
      sample_size: items.length,
      criteria: "NORMAL_VALID_UNFLAGGED",
      items,
    } as T;
  }

  if (
    (m === "GET" && normalized === "/api/v1/analytics/cross-portal-dropoffs") ||
    (m === "POST" && normalized === "/api/v1/analytics/cross-portal-dropoffs/reconcile")
  ) {
    const mockConvergence: CrossPortalConvergenceResponse = {
      reference_date: "2026-12-03",
      total_rch_high_risk_events: 12,
      silent_dropoff_count: 2,
      sla_14d_breach_rate_pct: 16.67,
      alerts: [
        {
          pseudonym_id: "PS-GDC-88F79D",
          awc_id: "AWC-GDC-010",
          gap_type: "UNLINKED_HIGH_RISK_PREGNANCY",
          rch_event_type: "RCH_ANC_SEVERE_ANAEMIA",
          rch_event_date: "2026-11-14",
          days_since_rch_event: 19,
          days_overdue_beyond_14d: 5,
          convergence_urgency_score: 79.4,
          referral_dropout_prob: 0.876,
          shap_reasons: [
            "2 prior missed follow-ups",
            "Maternal anaemia risk factor",
            "Long distance to PHC (14.2 km)",
          ],
          assigned_frontline_workflow:
            "ASHA + AWW Joint 14-Day Home Visit, Hb Re-Check & MCP Card Sync",
          sla_window: "Within 48h",
          advisory_only: true,
        },
        {
          pseudonym_id: "PS-GDC-06776E",
          awc_id: "AWC-GDC-009",
          gap_type: "UNLINKED_LBW_PRETERM_NEWBORN",
          rch_event_type: "RCH_DELIVERY_LBW",
          rch_event_date: "2026-11-17",
          days_since_rch_event: 16,
          days_overdue_beyond_14d: 2,
          convergence_urgency_score: 52.8,
          referral_dropout_prob: 0.712,
          shap_reasons: [
            "Low birth weight (<2.5 kg) history",
            "1 prior missed follow-up",
            "High-vulnerability age (0 months)",
          ],
          assigned_frontline_workflow:
            "ASHA + AWW Joint HBNC Home Visit, Thermal/Feeding Check & MCP Card Sync",
          sla_window: "Within 72h",
          advisory_only: true,
        },
      ],
    };
    return mockConvergence as T;
  }

  // Demo Harness
  if (m === "POST" && normalized === "/api/v1/demo/switch-role") {
    const mockSwitch: DemoSwitchRoleResponse = {
      access_token: "mock-jwt-token",
      token_type: "bearer",
      principal: mockPrincipal(effectiveRole),
      now_utc: "2026-11-28T11:00:00+00:00",
    };
    return mockSwitch as T;
  }
  if (m === "POST" && normalized === "/api/v1/demo/time-warp") {
    changeMockCase("CASE-GDC-001", { escalation_level: 2, owner_role: "CDPO" });
    return MOCK_DEMO_TIME_WARP as T;
  }
  if (m === "POST" && normalized === "/api/v1/demo/reset") {
    mockChanges.clear();
    mockTimelines.clear();
    mockAddedCases = [];
    mockHandoverOverrides.clear();
    mockHandoverQrState.clear();
    mockHandoverQrState.set("HO-GDC-001", true);
    mockHandoverQrState.set("HO-GDC-002", false);
    mockTriageState = { ...MOCK_BLOCK_TRIAGE_STATE };
    resetMockStock();
    resetMockActiveOtps();
    try {
      localStorage.removeItem(SPLINK_DONE_KEY);
      localStorage.removeItem(SPLINK_EXTRA_KEY);
    } catch {
      // Ignore storage error in private mode.
    }
    writeMockJson(CONSENT_KEY, defaultConsentsMap());
    resetPortalState();
    return MOCK_DEMO_RESET as T;
  }
  if (m === "GET" && normalized === "/api/v1/demo/mock-sms-outbox") {
    return MOCK_SMS_OUTBOX as T;
  }

  return null;
}

// ---------------------------------------------------------------------------
// A realistic sector for officers: every centre gets its own children, three months of
// measurements, open cases and ration handovers. Only Supervisor, CDPO and DPO see it, so the
// worker and ASHA screens keep their small hand-written sample.
// ---------------------------------------------------------------------------

const SECTOR_ROLES = ["SUPERVISOR", "CDPO", "DPO"];
const SAMPLE_BASE = Date.UTC(2026, 10, 28, 9, 0, 0);
const DAY = 86_400_000;

const CHILD_NAMES = ["Aditya", "Saanvi", "Arjun", "Diya", "Kabir", "Ishita", "Rohan", "Anvi", "Om", "Pari", "Yash", "Kavya", "Dev", "Siya", "Aryan", "Myra", "Shaurya", "Navya", "Reyansh", "Tara"];
const MOTHER_NAMES = ["Sunita", "Rekha", "Lata", "Kavita", "Meena", "Savita", "Anita", "Pooja", "Jyoti", "Vandana", "Sarita", "Asha", "Usha", "Manisha", "Kalpana"];
const SURNAMES = ["Madavi", "Atram", "Kumre", "Usendi", "Pendam", "Gedam", "Korami", "Naitam", "Tekam", "Uikey", "Sidam", "Kodape", "Mesram", "Dhurve", "Wadde"];
const SAMPLE_CENTRES = ["AWC-GDC-002", "AWC-GDC-003", "AWC-GDC-004", "AWC-GDC-005", "AWC-GDC-006", "AWC-GDC-007", "AWC-GDC-008", "AWC-GDC-009", "AWC-GDC-010"];

/** Same numbers every load, so the sample does not change between visits. */
function sampleRandom(seed: number): () => number {
  let state = seed;
  return () => {
    state = (state * 1103515245 + 12345) % 2147483648;
    return state / 2147483648;
  };
}

const iso = (ms: number) => new Date(ms).toISOString().replace(/\.\d{3}Z$/, "Z");
const day = (ms: number) => iso(ms).slice(0, 10);
const round1 = (value: number) => Math.round(value * 10) / 10;
const round2 = (value: number) => Math.round(value * 100) / 100;

function buildSectorSample() {
  const rand = sampleRandom(20261128);
  const cases: CaseNamedListItem[] = [];
  const measurements: MeasurementRecord[] = [];
  const handovers: HandoverEvent[] = [];
  let caseNo = 100;
  let hoNo = 100;
  SAMPLE_CENTRES.forEach((awc, centreIndex) => {
    const code = awc.replace("AWC-", "");
    const count = 6 + Math.floor(rand() * 4);
    for (let child = 0; child < count; child += 1) {
      const pid = `PS-${code.replace("-", "")}-${String(child + 1).padStart(3, "0")}`;
      const surname = SURNAMES[(centreIndex * 3 + child) % SURNAMES.length];
      const name = `${CHILD_NAMES[(centreIndex * 7 + child * 3) % CHILD_NAMES.length]} ${surname}`;
      const mother = `${MOTHER_NAMES[(centreIndex * 5 + child) % MOTHER_NAMES.length]} ${surname}`;
      const roll = rand();
      // About 1 in 10 children SAM, 2 in 10 MAM, the rest normal.
      const kind = roll < 0.1 ? "sam" : roll < 0.3 ? "mam" : "normal";
      const whzNow = kind === "sam" ? -3.1 - rand() * 0.8 : kind === "mam" ? -2.1 - rand() * 0.8 : -1.4 + rand() * 1.8;
      const muacNow = kind === "sam" ? 10.6 + rand() * 0.8 : kind === "mam" ? 11.6 + rand() * 0.8 : 12.7 + rand() * 2;
      const months = 8 + Math.floor(rand() * 40);
      const height = 66 + months * 0.75 + rand() * 4;
      [60, 30, 2].forEach((daysAgo, visit) => {
        const drift = (2 - visit) * (kind === "normal" ? 0.05 : 0.25);
        const whz = round2(whzNow + drift);
        const when = SAMPLE_BASE - daysAgo * DAY - Math.floor(rand() * 4) * DAY;
        measurements.push({
          measurement_id: `MEAS-${code}-${String(child + 1).padStart(3, "0")}-${visit}`,
          pseudonym_id: pid,
          awc_id: awc,
          measurement_date: day(when),
          poshan_sync_timestamp: iso(when + 2 * 3600_000),
          ingested_at: iso(when + 3 * 3600_000),
          weight_kg: round1(6 + months * 0.17 + whz * 0.6 + rand() * 0.4),
          height_cm: round1(height - (2 - visit) * 1.2),
          posture: months < 24 ? "RECUMBENT" : "STANDING",
          muac_cm: round1(muacNow + drift * 0.4),
          oedema_grade: "NONE",
          feeding_difficulty_flag: kind === "sam" && rand() < 0.5,
          whz,
          waz: round2(whz - 0.3 + rand() * 0.4),
          haz: round2(-1.2 + rand() * 1.4),
          baz: round2(whz + 0.1),
          quality_status: "VALID",
          source: "POSHAN_EXPORT",
          client_event_id: null,
          consent_active: rand() < 0.85,
        });
      });
      if (kind !== "normal") {
        caseNo += 1;
        const complicated = kind === "sam" && rand() < 0.4;
        const created = SAMPLE_BASE - Math.floor(rand() * 20) * DAY;
        const status: CaseStatus = complicated
          ? rand() < 0.6
            ? "REFERRED"
            : "IN_NRC_CARE"
          : kind === "sam"
            ? "CONFIRMED_CASE"
            : rand() < 0.5
              ? "FLAGGED"
              : "IN_FOLLOWUP";
        cases.push({
          view: "named",
          case_id: `CASE-GDC-${caseNo}`,
          pseudonym_id: pid,
          awc_id: awc,
          village_lgd_code: String(538401 + centreIndex),
          sector_id: "GDC-SEC-01",
          block_id: "GDC-BLK-01",
          phc_id: "PHC-GDC-01",
          status,
          tier1_primary_flag: complicated ? "SAM_COMPLICATED" : kind === "sam" ? "SAM_UNCOMPLICATED" : "MAM",
          care_level: complicated ? "EXPRESS_LANE_NRC" : kind === "sam" ? "SAM_UNCOMPLICATED_AWC_PHC" : "MAM_SUW_MONITORING",
          is_express_lane: complicated,
          is_overflow_queue: false,
          owner_user_id: complicated ? "MO-PHC-0012" : `AWW-${code}`,
          owner_role: complicated ? "PHC_MO" : "AWW",
          sla_due_at: iso(created + (complicated ? 24 : 16 * 24) * 3600_000),
          escalation_level: complicated ? 1 : 0,
          acknowledged_at: rand() < 0.5 ? iso(created + 2 * 3600_000) : null,
          created_at: iso(created),
          child_name: name,
          mother_name: mother,
        } as CaseNamedListItem);
      }
      // Take-home ration this month and last month.
      [3, 33].forEach((daysAgo) => {
        hoNo += 1;
        const pick = rand();
        const status: HandoverStatus =
          pick < 0.68
            ? "VERIFIED_COMPLETED"
            : pick < 0.8
              ? "PENDING_BENEFICIARY_ACK"
              : pick < 0.87
                ? "FALLBACK_COMPLETED"
                : pick < 0.91
                  ? "VERIFIED_BY_ASHA_COSIGN"
                  : pick < 0.95
                    ? "DISPUTED"
                    : pick < 0.98
                      ? "EXPIRED_UNCONFIRMED"
                      : "FLAGGED_FOR_REVIEW";
        const when = SAMPLE_BASE - daysAgo * DAY - Math.floor(rand() * 3) * DAY;
        const qr = rand() > 0.1;
        const done = !["PENDING_BENEFICIARY_ACK", "DISPUTED", "EXPIRED_UNCONFIRMED"].includes(status);
        handovers.push({
          handover_id: `HO-${code}-${hoNo}`,
          pseudonym_id: pid,
          awc_id: awc,
          aww_user_id: `AWW-${code}`,
          batch_id: `THR-${day(when).slice(2, 7).replace("-", "")}-${String(centreIndex + 2).padStart(2, "0")}`,
          item_type: "THR_ENERGIZED_MIX",
          status,
          verification_path:
            status === "VERIFIED_COMPLETED" ? (rand() < 0.6 ? "MOTHER_OTP" : "ONE_TAP_SMS") : status === "VERIFIED_BY_ASHA_COSIGN" ? "ASHA_COSIGN" : status === "FALLBACK_COMPLETED" ? "OFFLINE_CANVAS" : null,
          audio_played_flag: true,
          captured_at_device_utc: iso(when),
          initiated_at: iso(when),
          verified_at: done ? iso(when + 40 * 60_000) : null,
          verified_by_user_id: done ? (status === "VERIFIED_BY_ASHA_COSIGN" ? `ASHA-${code}` : null) : null,
          child_qr_present: qr,
          no_qr_reason: qr ? null : rand() < 0.5 ? "CARD_FORGOTTEN" : "CARD_LOST",
          qr_reissue_recommended: !qr && rand() < 0.3,
          allowed_verification_paths: ["MOTHER_OTP", "ONE_TAP_SMS", "OFFLINE_CANVAS", "ASHA_COSIGN"],
          flagged_for_review: status === "FLAGGED_FOR_REVIEW",
        });
      });
    }
  });
  const scores: QualityScoreRow[] = SAMPLE_CENTRES.filter((awc) => !MOCK_QUALITY_SCORES.some((row) => row.awc_id === awc)).map((awc, index) => {
    const score = round1(62 + rand() * 34);
    const heaping = score < 72 && rand() < 0.6;
    return {
      awc_id: awc,
      sector_id: "GDC-SEC-01",
      computed_date: "2026-11-28",
      quality_score: score,
      digit_heaping_pct: round1(heaping ? 35 + rand() * 15 : 8 + rand() * 15),
      digit_heaping_alert: heaping,
      scale_drift_alert: score < 68 && index % 2 === 0,
      mean_whz_shift: round2(-0.1 + rand() * 0.3),
      trailing_90d_count: 20 + Math.floor(rand() * 25),
      trailing_30d_count: 7 + Math.floor(rand() * 9),
      valid_rate_pct: round1(score > 80 ? 92 + rand() * 6 : 78 + rand() * 10),
      copy_paste_rate_pct: round1(score < 70 ? 6 + rand() * 8 : rand() * 3),
    };
  });
  // The child behind the "card lost again" warning: rations given without the QR card.
  [5, 36, 64].forEach((daysAgo, index) => {
    const when = SAMPLE_BASE - daysAgo * DAY;
    handovers.push({
      handover_id: `HO-GDC-515-${index + 1}`,
      pseudonym_id: "PS-GDC-515A1C",
      awc_id: "AWC-GDC-001",
      aww_user_id: "AWW-GDC-0142",
      batch_id: `THR-${day(when).slice(2, 7).replace("-", "")}-01`,
      item_type: "THR_ENERGIZED_MIX",
      status: index === 0 ? "FLAGGED_FOR_REVIEW" : "FALLBACK_COMPLETED",
      verification_path: "ASHA_COSIGN",
      audio_played_flag: true,
      captured_at_device_utc: iso(when),
      initiated_at: iso(when),
      verified_at: iso(when + 30 * 60_000),
      verified_by_user_id: "ASHA-GDC-0217",
      child_qr_present: index === 2,
      no_qr_reason: index === 2 ? null : "CARD_LOST",
      qr_reissue_recommended: index === 0,
      allowed_verification_paths: ["MOTHER_OTP", "ONE_TAP_SMS", "OFFLINE_CANVAS", "ASHA_COSIGN"],
      flagged_for_review: index === 0,
    });
  });
  return { cases, measurements, handovers, scores };
}

const SECTOR_SAMPLE = buildSectorSample();

/** Extra records an officer sees on top of the hand-written sample. */
function sectorExtra(role: string) {
  return SECTOR_ROLES.includes(role) ? SECTOR_SAMPLE : { cases: [], measurements: [], handovers: [], scores: [] };
}

/** Past Poshan Tracker uploads, so the upload page has a history. */
const SAMPLE_UPLOADS: IngestionReceipt[] = [
  { ...MOCK_INGESTION_BATCHES[0], batch_id: "BATCH-CSV-20261028-01", total_rows: 134, new_rows: 121, skipped_duplicates: 9, routed_express_lane: 2, routed_splink: 1, row_errors: [{ row_index: 47, error: "Height missing" }, { row_index: 88, error: "Date of birth after measurement date" }], created_at: "2026-10-28T08:10:00Z" },
  { ...MOCK_INGESTION_BATCHES[0], batch_id: "BATCH-CSV-20260929-01", total_rows: 118, new_rows: 115, skipped_duplicates: 3, routed_express_lane: 1, routed_splink: 0, row_errors: [], created_at: "2026-09-29T07:55:00Z" },
];
