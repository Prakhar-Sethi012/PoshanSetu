import type {
  AuditVerifyResult,
  BlockTriageStateResponse,
  CaseDetail,
  CaseListResponse,
  CaseWorklistItem,
  ConsentGrantsPayload,
  ConsentHistoryResponse,
  DemoResetResponse,
  DemoSwitchRoleResponse,
  DemoTimeWarpResponse,
  DistrictSummaryKPI,
  EvaluatedMeasurement,
  FhirBundle,
  HandoverAckViewResponse,
  HandoverEvent,
  HandoverInitiateResponse,
  HandoverKpiResponse,
  HandoverListResponse,
  IngestionReceipt,
  LocaleCode,
  MeasurementListResponse,
  MeasurementRecord,
  MockSmsOutboxResponse,
  NdgfpExportResponse,
  OutboxBatchResponse,
  PhcInboxResponse,
  Principal,
  QualityScoreRow,
  Role,
  SplinkCandidate,
  SplinkQueueResponse,
  SuppressedSupplyForecastRow,
  TokenResponse,
  VoiceTriageResponse,
} from "../types";

export const MOCK_PRINCIPAL: Principal = {
  user_id: "demo-aww-01",
  role: "AWW",
  awc_id: "AWC-GDC-001",
  village_lgd_code: "538401",
  sector_id: "GDC-SEC-01",
  block_id: "GDC-BLK-01",
  phc_id: "PHC-GDC-01",
  district_id: "GDC",
  preferred_locale: "mr",
};

// Storyboard Flows 1-5 + 3 Continuity Hooks
export const MOCK_CASES: CaseWorklistItem[] = [
  {
    case_id: "CASE-GDC-001",
    pseudonym_id: "PS-GDC-104A2B",
    awc_id: "AWC-GDC-001",
    village_lgd_code: "538401",
    sector_id: "GDC-SEC-01",
    block_id: "GDC-BLK-01",
    phc_id: "PHC-GDC-01",
    consent_active: true,
    status: "REFERRED",
    tier1_primary_flag: "SAM_COMPLICATED",
    care_level: "EXPRESS_LANE_NRC",
    is_express_lane: true,
    is_overflow_queue: false,
    owner_user_id: "demo-phc-01",
    owner_role: "PHC_MO",
    sla_due_at: "2026-11-28T12:00:00Z",
    escalation_level: 1,
    acknowledged_at: null,
    created_at: "2026-11-28T09:45:00Z",
    child_name: "Aarav Madavi",
    mother_name: "Sunita Madavi",
  },
  {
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
    owner_user_id: "demo-aww-01",
    owner_role: "AWW",
    sla_due_at: "2026-11-29T12:00:00Z",
    escalation_level: 0,
    acknowledged_at: null,
    created_at: "2026-11-28T09:15:00Z",
    child_name: "Riya Kumoti",
    mother_name: "Meena Kumoti",
  },
  {
    case_id: "CASE-HOOK-NRC-DISCHARGE-001",
    pseudonym_id: "PS-GDC-309D4E",
    awc_id: "AWC-GDC-004",
    village_lgd_code: "538404",
    sector_id: "GDC-SEC-01",
    block_id: "GDC-BLK-01",
    phc_id: "PHC-GDC-02",
    consent_active: true,
    status: "POST_DISCHARGE_FOLLOWUP",
    tier1_primary_flag: "SAM_COMPLICATED",
    care_level: "EXPRESS_LANE_NRC",
    is_express_lane: true,
    is_overflow_queue: false,
    owner_user_id: "demo-aww-01",
    owner_role: "AWW",
    sla_due_at: "2026-12-13T12:00:00Z",
    escalation_level: 0,
    acknowledged_at: "2026-11-28T08:00:00Z",
    created_at: "2026-11-13T10:00:00Z",
    child_name: "Kiran Atram",
    mother_name: "Lata Atram",
  },
  {
    case_id: "CASE-GDC-004",
    pseudonym_id: "PS-GDC-412F9A",
    awc_id: "AWC-GDC-002",
    village_lgd_code: "538402",
    sector_id: "GDC-SEC-01",
    block_id: "GDC-BLK-01",
    phc_id: "PHC-GDC-01",
    consent_active: false,
    status: "FLAGGED",
    tier1_primary_flag: "DAY1_FACILITY_CARE_LBW",
    care_level: "SNCU_FACILITY_REFERRAL",
    is_express_lane: true,
    is_overflow_queue: false,
    owner_user_id: "demo-asha-01",
    owner_role: "ASHA",
    sla_due_at: "2026-11-28T11:30:00Z",
    escalation_level: 0,
    acknowledged_at: null,
    created_at: "2026-11-28T06:00:00Z",
    child_name: "Ananya Gedam",
    mother_name: "Savita Gedam",
  },
];

export const MOCK_CASE_LIST: CaseListResponse = {
  items: MOCK_CASES,
  total: MOCK_CASES.length,
  limit: 50,
  offset: 0,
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
  ],
  same_day_overflow: [],
  routine_referrals: [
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
      escalation_level: 0,
      acknowledged_at: null,
      consent_active: false,
      child_name: null,
      mother_name: null,
    },
  ],
  shadow_alerts_count: 0,
  daily_cap_used: 1,
  daily_cap_limit: 5,
  batch_triage_active: false,
};

export const MOCK_CASE_DETAIL: CaseDetail = {
  case_id: "CASE-GDC-001",
  pseudonym_id: "PS-GDC-104A2B",
  awc_id: "AWC-GDC-001",
  village_lgd_code: "538401",
  sector_id: "GDC-SEC-01",
  block_id: "GDC-BLK-01",
  phc_id: "PHC-GDC-01",
  consent_active: true,
  status: "REFERRED",
  tier1_primary_flag: "SAM_COMPLICATED",
  care_level: "EXPRESS_LANE_NRC",
  is_express_lane: true,
  is_overflow_queue: false,
  owner_user_id: "demo-phc-01",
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
];

export const MOCK_HANDOVERS: HandoverEvent[] = [
  {
    handover_id: "HO-GDC-001",
    pseudonym_id: "PS-GDC-104A2B",
    awc_id: "AWC-GDC-001",
    aww_user_id: "demo-aww-01",
    batch_id: "THR-2611-01",
    item_type: "THR_ENERGIZED_MIX",
    status: "VERIFIED_BY_ASHA_COSIGN",
    verification_path: "ASHA_COSIGN",
    audio_played_flag: true,
    captured_at_device_utc: "2026-11-28T07:10:00Z",
    initiated_at: "2026-11-28T07:10:00Z",
    verified_at: "2026-11-28T07:14:00Z",
    verified_by_user_id: "demo-asha-01",
  },
];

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
  debug_otp: "591024",
  debug_ack_token: "mock-ack-token-001",
};

export const MOCK_HANDOVER_KPI: HandoverKpiResponse = {
  verified_deliveries: 14,
  pending_ack: 3,
  disputed: 1,
  expired_unconfirmed: 0,
  total_handovers: 18,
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

export const MOCK_SPLINK_CANDIDATES: SplinkCandidate[] = [
  {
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
    status: "PENDING",
    resolved_by: null,
    resolved_at: null,
    left_child_name: "Rohan Veladi",
    left_mother_name: "Suman Veladi",
    left_dob: "2025-05-10",
    right_child_name: "Rohan Veladi",
    right_mother_name: "Suman Veladi",
    right_dob: "2025-05-12",
  },
];

export const MOCK_SPLINK_QUEUE: SplinkQueueResponse = {
  items: MOCK_SPLINK_CANDIDATES,
  total: MOCK_SPLINK_CANDIDATES.length,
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
  total_children: 9000,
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
    f75_f100_packets_30d: 120,
    ifa_tablets_30d: 210,
    current_rutf_stock: 350,
    current_ifa_stock: 77,
    rutf_days_of_stock: 10.0,
    ifa_days_of_stock: 11.0,
    rutf_stockout_alert: true,
    ifa_stockout_alert: true,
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
];

export const MOCK_MEASUREMENT_LIST: MeasurementListResponse = {
  items: MOCK_MEASUREMENTS,
  total: MOCK_MEASUREMENTS.length,
  limit: 50,
  offset: 0,
};

export const MOCK_BLOCK_TRIAGE_STATE: BlockTriageStateResponse = {
  block_id: "GDC-BLK-01",
  shadow_mode_until: null,
  batch_triage_active: false,
  batch_triage_expires_at: null,
  toggled_by: "demo-cdpo-01",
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
      recipient_user_id: "demo-phc-01",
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

function mockPrincipal(role: Role, locale?: LocaleCode): Principal {
  return {
    ...MOCK_PRINCIPAL,
    user_id: `demo-${role.toLowerCase()}-01`,
    role,
    preferred_locale: locale ?? MOCK_PRINCIPAL.preferred_locale,
  };
}

function mockToken(role: Role, locale?: LocaleCode): TokenResponse {
  return {
    access_token: "mock-jwt-token",
    token_type: "bearer",
    expires_in: 900,
    refresh_token: "mock-refresh-token",
    principal: mockPrincipal(role, locale),
    offline_verifier: null,
  };
}

export function getMockFixture<T>(
  path: string,
  role?: Role,
  locale?: LocaleCode,
  init?: RequestInit,
): T | null {
  const [rawPath, queryString = ""] = path.split("?");
  const normalized = rawPath.replace(/\/+$/, "") || "/";

  const body: Record<string, unknown> =
    typeof init?.body === "string" ? (JSON.parse(init.body) as Record<string, unknown>) : {};

  if (normalized === "/api/v1/auth/login" || normalized === "/api/v1/auth/refresh") {
    return mockToken(role ?? "AWW", locale) as T;
  }
  if (normalized === "/api/v1/auth/logout") return { status: "logged_out" } as T;
  if (normalized === "/api/v1/identity/mint") {
    const suffix = String(body.source_child_ref ?? "").slice(-6).toUpperCase().padStart(6, "0");
    return { pseudonym_id: `PS-GDC-${suffix}`, created_new: true } as T;
  }
  if (normalized === "/api/v1/auth/me") {
    return {
      ...MOCK_PRINCIPAL,
      role: role ?? MOCK_PRINCIPAL.role,
      preferred_locale: locale ?? MOCK_PRINCIPAL.preferred_locale,
    } as T;
  }
  if (normalized === "/api/v1/cases") return MOCK_CASE_LIST as T;
  if (normalized === "/api/v1/phc/inbox") return MOCK_PHC_INBOX as T;
  if (normalized.startsWith("/api/v1/cases/")) return MOCK_CASE_DETAIL as T;
  if (normalized === "/api/v1/ingest/batches") return MOCK_INGESTION_BATCHES as T;
  if (normalized === "/api/v1/measurements") return MOCK_MEASUREMENT_LIST as T;
  if (normalized === "/api/v1/quality/awc-scores") return MOCK_QUALITY_SCORES as T;
  if (normalized === "/api/v1/quality/scale-drift-alerts") {
    return MOCK_QUALITY_SCORES.filter((q) => q.scale_drift_alert) as T;
  }
  if (normalized === "/api/v1/handovers") return MOCK_HANDOVER_LIST as T;
  if (normalized === "/api/v1/handovers/kpi") return MOCK_HANDOVER_KPI as T;
  if (normalized === "/api/v1/handovers/initiate") return MOCK_HANDOVER_INITIATE as T;
  if (normalized.startsWith("/api/v1/ack/")) return MOCK_HANDOVER_ACK_VIEW as T;
  if (normalized === "/api/v1/splink/queue") return MOCK_SPLINK_QUEUE as T;
  if (normalized.startsWith("/api/v1/consent/")) return MOCK_CONSENT_HISTORY as T;
  if (normalized.startsWith("/api/v1/fhir/")) return MOCK_FHIR_BUNDLE as T;
  if (normalized === "/api/v1/audit/verify") return MOCK_AUDIT_VERIFY as T;
  if (normalized === "/api/v1/analytics/district-summary") return MOCK_DISTRICT_SUMMARY as T;
  if (
    normalized === "/api/v1/analytics/supply-forecast" ||
    normalized === "/api/v1/analytics/supply-forecast/suppressed"
  ) {
    return MOCK_SUPPLY_FORECAST as T;
  }
  if (normalized === "/api/v1/governance/ndgfp-export") {
    if (queryString.includes("format=csv")) {
      return (
        "# pii_contained: false\n" +
        "block_id,sector_id,village_lgd_code,total_beneficiaries,active_cases,express_lane_cases,sam_cases,mam_cases,recovered_cases,avg_awc_quality_score\n" +
        "GDC-BLK-01,GDC-SEC-01,538401,140,12,<5,<5,8,5,86.5\n"
      ) as T;
    }
    return MOCK_NDGFP_EXPORT as T;
  }
  if (normalized === "/api/v1/voice/triage") {
    return {
      ...MOCK_VOICE_TRIAGE,
      language: locale ?? MOCK_VOICE_TRIAGE.language,
    } as T;
  }
  if (normalized === "/api/v1/sync/outbox") return MOCK_SYNC_OUTBOX_RESPONSE as T;
  if (normalized === "/api/v1/cdpo/shadow-mode" || normalized === "/api/v1/cdpo/batch-triage") {
    return MOCK_BLOCK_TRIAGE_STATE as T;
  }
  if (normalized === "/api/v1/demo/switch-role") {
    const mockSwitch: DemoSwitchRoleResponse = {
      access_token: "mock-jwt-token",
      token_type: "bearer",
      principal: mockPrincipal((body.role as Role | undefined) ?? role ?? MOCK_PRINCIPAL.role),
      now_utc: "2026-11-28T11:00:00+00:00",
    };
    return mockSwitch as T;
  }
  if (normalized === "/api/v1/demo/time-warp") return MOCK_DEMO_TIME_WARP as T;
  if (normalized === "/api/v1/demo/reset") return MOCK_DEMO_RESET as T;
  if (normalized === "/api/v1/demo/mock-sms-outbox") return MOCK_SMS_OUTBOX as T;
  return null;
}
