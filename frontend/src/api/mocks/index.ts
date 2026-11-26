import type {
  AuditVerifyResult,
  BhashiniTranscriptResult,
  CaseDetail,
  ConsentGrantsPayload,
  EvaluatedMeasurement,
  FhirBundle,
  HandoverEvent,
  IngestionReceipt,
  LocaleCode,
  MeasurementRecord,
  Principal,
  QualityScoreRow,
  Role,
  SplinkCandidate,
  SupplyForecastRow,
  SyncOutboxItem,
  WorklistItem,
} from "../types";

export const MOCK_PRINCIPAL: Principal = {
  user_id: "stub-aww-01",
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
export const MOCK_WORKLIST: WorklistItem[] = [
  {
    case_id: "CASE-GDC-001",
    pseudonym_id: "PS-GDC-104A2B",
    awc_id: "AWC-GDC-001",
    village_lgd_code: "538401",
    sector_id: "GDC-SEC-01",
    block_id: "GDC-BLK-01",
    status: "REFERRED",
    tier1_primary_flag: "SAM_COMPLICATED",
    care_level: "EXPRESS_LANE_NRC",
    is_express_lane: true,
    is_overflow_queue: false,
    owner_user_id: "mo-phc-gdc-01",
    owner_role: "PHC_MO",
    sla_due_at: "2026-11-27T12:00:00Z",
    escalation_level: 1,
    quality_status: "VALID",
    biv_root_cause: null,
    ml_badge: {
      pseudonym_id: "PS-GDC-104A2B",
      priority_rank_score: 0.94,
      referral_dropout_prob: 0.68,
      shap_reasons: ["distance_to_phc_km:+0.29", "prior_missed_thr:+0.18"],
      model_version: "lgbm-gdc-v1",
      mode: "shadow_only",
      scored_at: "2026-11-26T10:00:00Z",
    },
  },
  {
    case_id: "CASE-GDC-002",
    pseudonym_id: "PS-GDC-208C1F",
    awc_id: "AWC-GDC-001",
    village_lgd_code: "538401",
    sector_id: "GDC-SEC-01",
    block_id: "GDC-BLK-01",
    status: "PENDING_REMEASURE",
    tier1_primary_flag: "NORMAL",
    care_level: "ROUTINE_AWC",
    is_express_lane: false,
    is_overflow_queue: false,
    owner_user_id: "stub-aww-01",
    owner_role: "AWW",
    sla_due_at: "2026-11-28T12:00:00Z",
    escalation_level: 0,
    quality_status: "FLAGGED_BIV",
    biv_root_cause: "SUSPECT_HEIGHT",
    ml_badge: null,
  },
  {
    case_id: "CASE-GDC-003",
    pseudonym_id: "PS-GDC-309D4E",
    awc_id: "AWC-GDC-004",
    village_lgd_code: "538404",
    sector_id: "GDC-SEC-01",
    block_id: "GDC-BLK-01",
    status: "IN_NRC_CARE",
    tier1_primary_flag: "SAM_COMPLICATED",
    care_level: "EXPRESS_LANE_NRC",
    is_express_lane: true,
    is_overflow_queue: false,
    owner_user_id: "mo-phc-gdc-01",
    owner_role: "PHC_MO",
    sla_due_at: "2026-12-03T12:00:00Z",
    escalation_level: 0,
    quality_status: "VALID",
    biv_root_cause: null,
    ml_badge: null,
  },
  {
    case_id: "CASE-GDC-004",
    pseudonym_id: "PS-GDC-412F9A",
    awc_id: "AWC-GDC-002",
    village_lgd_code: "538402",
    sector_id: "GDC-SEC-01",
    block_id: "GDC-BLK-01",
    status: "FLAGGED",
    tier1_primary_flag: "DAY1_FACILITY_CARE_LBW",
    care_level: "SNCU_FACILITY_REFERRAL",
    is_express_lane: true,
    is_overflow_queue: false,
    owner_user_id: "asha-gdc-538402",
    owner_role: "ASHA",
    sla_due_at: "2026-11-27T06:00:00Z",
    escalation_level: 0,
    quality_status: "VALID",
    biv_root_cause: null,
    ml_badge: null,
  },
];

export const MOCK_CASE_DETAIL: CaseDetail = {
  case_id: "CASE-GDC-001",
  pseudonym_id: "PS-GDC-104A2B",
  awc_id: "AWC-GDC-001",
  village_lgd_code: "538401",
  sector_id: "GDC-SEC-01",
  block_id: "GDC-BLK-01",
  phc_id: "PHC-GDC-01",
  status: "REFERRED",
  tier1_primary_flag: "SAM_COMPLICATED",
  tier1_flags: ["SAM_COMPLICATED", "SUW", "ACUTE_WHZ_DROP"],
  care_level: "EXPRESS_LANE_NRC",
  danger_signs: ["FAILED_APPETITE_TEST", "LETHARGY"],
  oedema_grade: "NONE",
  appetite_test_passed: false,
  is_express_lane: true,
  is_overflow_queue: false,
  owner_user_id: "mo-phc-gdc-01",
  owner_role: "PHC_MO",
  sla_due_at: "2026-11-27T12:00:00Z",
  escalation_level: 1,
  acknowledged_at: "2026-11-26T11:15:00Z",
  referral_qr_sig8: "A9F3C812",
  arrival_verified_at: null,
  buddy_mother_ref: "BM-GDC-09",
  admission_weight_kg: null,
  discharge_weight_kg: null,
  target_weight_kg: 7.4,
  closure_outcome: null,
  closure_proof_json: null,
  whz: -3.48,
  waz: -3.21,
  haz: -1.94,
  baz: -3.35,
  ml_badge: MOCK_WORKLIST[0].ml_badge,
  created_at: "2026-11-26T09:45:00Z",
  closed_at: null,
};

export const MOCK_INGESTION_RECEIPT: IngestionReceipt = {
  batch_id: "BATCH-PT-20261126-01",
  source_type: "POSHAN_TRACKER_XLSX",
  uploaded_by: "sup-gdc-sec01",
  total_rows: 120,
  new_rows: 108,
  skipped_duplicates: 6,
  routed_quality_guardian: 4,
  routed_splink: 2,
  row_errors: [],
  created_at: "2026-11-26T08:30:00Z",
};

export const MOCK_QUALITY_SCORES: QualityScoreRow[] = [
  {
    score_id: "QS-AWC-001-20261126",
    awc_id: "AWC-GDC-001",
    sector_id: "GDC-SEC-01",
    computed_date: "2026-11-26",
    quality_score: 91.5,
    digit_heaping_pct: 12.0,
    digit_heaping_alert: false,
    scale_drift_alert: false,
    mean_whz_shift: -0.08,
  },
  {
    score_id: "QS-AWC-007-20261126",
    awc_id: "AWC-GDC-007",
    sector_id: "GDC-SEC-01",
    computed_date: "2026-11-26",
    quality_score: 64.2,
    digit_heaping_pct: 48.5,
    digit_heaping_alert: true,
    scale_drift_alert: true,
    mean_whz_shift: 0.44,
  },
];

export const MOCK_HANDOVERS: HandoverEvent[] = [
  {
    handover_id: "HO-GDC-001",
    pseudonym_id: "PS-GDC-104A2B",
    awc_id: "AWC-GDC-001",
    aww_user_id: "stub-aww-01",
    batch_id: "THR-2611-01",
    item_type: "THR_ENERGIZED_MIX",
    status: "VERIFIED_BY_ASHA_COSIGN",
    verification_path: "ASHA_COSIGN",
    audio_played_flag: true,
    captured_at_device_utc: "2026-11-26T07:10:00Z",
    initiated_at: "2026-11-26T07:10:00Z",
    verified_at: "2026-11-26T07:14:00Z",
    verified_by_user_id: "asha-gdc-538401",
  },
];

export const MOCK_SPLINK_CANDIDATES: SplinkCandidate[] = [
  {
    review_id: "SPL-GDC-001",
    left_pseudonym_id: "PS-GDC-512B01",
    right_pseudonym_id: "PS-GDC-887E11",
    match_probability: 0.87,
    comparison_payload_json: {
      village_match: true,
      phonetic_surname_jaro: 0.92,
      dob_year_match: true,
      phone_last4_match: true,
    },
    status: "PENDING",
    resolved_by: null,
    resolved_at: null,
  },
];

export const MOCK_CONSENT_GRANTS: ConsentGrantsPayload = {
  consent_id: "CNS-GDC-001",
  pseudonym_id: "PS-GDC-104A2B",
  phc_referral_sharing: true,
  abdm_record_sync: false,
  sms_notifications: true,
  channel: "MOTHER_OTP",
  notice_version: "dpdp-v1.0-mr",
  locale: "mr",
  status: "ACTIVE",
  granted_at: "2026-11-20T10:00:00Z",
  retention_expires_at: "2031-11-20T10:00:00Z",
  revoked_at: null,
};

export const MOCK_FHIR_BUNDLE: FhirBundle = {
  resourceType: "Bundle",
  id: "rch-uwin-bundle-gdc-001",
  type: "collection",
  timestamp: "2026-11-26T09:00:00Z",
  entry: [
    {
      fullUrl: "urn:uuid:patient-ps-gdc-412f9a",
      resource: {
        resourceType: "Observation",
        code: { text: "Birth weight" },
        valueQuantity: { value: 1.72, unit: "kg" },
      },
    },
  ],
};

export const MOCK_AUDIT_VERIFY: AuditVerifyResult = {
  valid: true,
  checked_rows: 42,
  latest_seq_id: 42,
  head_row_hash: "8f3c9d104b7e2a661f51e0e2a8c9b4d71934f019d2b3c4a5e6f708192a3b4c5d",
  broken_at_seq_id: null,
  verified_at: "2026-11-26T14:00:00Z",
};

export const MOCK_SUPPLY_FORECAST: SupplyForecastRow[] = [
  {
    awc_id: "AWC-GDC-001",
    block_id: "GDC-BLK-01",
    item_type: "THR_ENERGIZED_MIX",
    active_beneficiary_count: 34,
    projected_30d_units: 68,
    current_stock_units: 24,
    reorder_alert: true,
    expiring_batch_id: "THR-2612-01",
  },
];

export const MOCK_BHASHINI_RESULT: BhashiniTranscriptResult = {
  transcript_id: "BH-MOCK-001",
  locale: "mr",
  raw_transcript: "बाळाचे वजन सात किलो दोनशे ग्रॅम आहे आणि भूक नाही.",
  translated_en: "Child weight is 7.2 kg and appetite is absent.",
  extracted_fields: {
    weight_kg: 7.2,
    appetite_test_passed: false,
    feeding_difficulty_flag: true,
  },
  confidence: 0.92,
  mock_mode: true,
};

export const MOCK_SYNC_OUTBOX: SyncOutboxItem[] = [
  {
    client_event_id: "01936a1f-4c2d-7a80-b123-9f01e2d3c4b5",
    user_id: "stub-aww-01",
    event_type: "HANDOVER_ACK",
    payload: { handover_id: "HO-GDC-001", status: "VERIFIED_BY_ASHA_COSIGN" },
    captured_at_device_utc: "2026-11-26T07:14:00Z",
    sync_status: "APPLIED",
    error_message: null,
  },
];

export const MOCK_MEASUREMENTS: MeasurementRecord[] = [
  {
    measurement_id: "MEAS-GDC-001",
    pseudonym_id: "PS-GDC-104A2B",
    awc_id: "AWC-GDC-001",
    measurement_date: "2026-11-26",
    poshan_sync_timestamp: "2026-11-26T08:00:00Z",
    ingested_at: "2026-11-26T08:30:00Z",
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
  },
  {
    measurement_id: "MEAS-GDC-002",
    pseudonym_id: "PS-GDC-208C1F",
    awc_id: "AWC-GDC-001",
    measurement_date: "2026-11-26",
    poshan_sync_timestamp: null,
    ingested_at: "2026-11-26T09:15:00Z",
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
  },
];

export const MOCK_EVALUATIONS: EvaluatedMeasurement[] = [
  {
    pseudonym_id: "PS-GDC-104A2B",
    awc_id: "AWC-GDC-001",
    village_lgd_code: "538401",
    source_type: "MEASUREMENT",
    source_record_id: "MEAS-GDC-001",
    measurement_id: "MEAS-GDC-001",
    measurement_date: "2026-11-26",
    ingested_at: "2026-11-26T08:30:00Z",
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
    ml_priority_score: 0.94,
    referral_dropout_prob: 0.68,
    shap_reasons: ["distance_to_phc_km:+0.29", "prior_missed_thr:+0.18"],
  },
];

export function getMockFixture<T>(path: string, role?: Role, locale?: LocaleCode): T | null {
  const normalized = path.split("?")[0];
  if (normalized === "/api/v1/auth/me") {
    return {
      ...MOCK_PRINCIPAL,
      role: role ?? MOCK_PRINCIPAL.role,
      preferred_locale: locale ?? MOCK_PRINCIPAL.preferred_locale,
    } as T;
  }
  if (normalized === "/api/v1/cases/worklist") return MOCK_WORKLIST as T;
  if (normalized.startsWith("/api/v1/cases/")) return MOCK_CASE_DETAIL as T;
  if (normalized === "/api/v1/ingest/receipts") return MOCK_INGESTION_RECEIPT as T;
  if (normalized === "/api/v1/measurements") return MOCK_MEASUREMENTS as T;
  if (normalized === "/api/v1/clinical/evaluations") return MOCK_EVALUATIONS as T;
  if (normalized === "/api/v1/quality/scores") return MOCK_QUALITY_SCORES as T;
  if (normalized === "/api/v1/handovers") return MOCK_HANDOVERS as T;
  if (normalized === "/api/v1/splink/queue") return MOCK_SPLINK_CANDIDATES as T;
  if (normalized.startsWith("/api/v1/consent/")) return MOCK_CONSENT_GRANTS as T;
  if (normalized.startsWith("/api/v1/fhir/")) return MOCK_FHIR_BUNDLE as T;
  if (normalized === "/api/v1/audit/verify") return MOCK_AUDIT_VERIFY as T;
  if (normalized === "/api/v1/analytics/supply-forecast") return MOCK_SUPPLY_FORECAST as T;
  if (normalized === "/api/v1/voice/transcribe") return MOCK_BHASHINI_RESULT as T;
  if (normalized === "/api/v1/sync/outbox") return MOCK_SYNC_OUTBOX as T;
  return null;
}
