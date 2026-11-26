export type Role =
  | "AWW"
  | "ASHA"
  | "SUPERVISOR"
  | "CDPO"
  | "PHC_MO"
  | "DPO";

export type QualityStatus =
  | "VALID"
  | "FLAGGED_STRUCTURAL"
  | "FLAGGED_BIV"
  | "FLAGGED_LONGITUDINAL";

export type BivRootCause =
  | "SUSPECT_HEIGHT"
  | "SUSPECT_WEIGHT"
  | "SUSPECT_DOB_AGE"
  | "SUSPECT_MULTIPLE";

export type ClinicalFlag =
  | "NORMAL"
  | "MAM"
  | "SAM_UNCOMPLICATED"
  | "SAM_COMPLICATED"
  | "SUW"
  | "MUW"
  | "STUNTED"
  | "FALTERING_WEIGHT_2M"
  | "ACUTE_WHZ_DROP"
  | "STAGNANT_MAM"
  | "DAY1_LBW_WATCHLIST"
  | "DAY1_FACILITY_CARE_LBW"
  | "DAY1_VLBW_URGENT"
  | "DAY1_PRETERM"
  | "PW_ANAEMIA"
  | "PW_SEVERE_ANAEMIA"
  | "PW_POOR_GWG"
  | "POST_DISCHARGE_RELAPSE";

export type CaseStatus =
  | "FLAGGED"
  | "PENDING_REMEASURE"
  | "CONFIRMED_CASE"
  | "REFERRED"
  | "ARRIVED_VERIFIED"
  | "IN_NRC_CARE"
  | "IN_FOLLOWUP"
  | "POST_DISCHARGE_FOLLOWUP"
  | "CLOSED_RECOVERED"
  | "CLOSED_WITH_PROOF"
  | "CLOSED_FALSE_POSITIVE"
  | "CLOSED_MIGRATED_OUT"
  | "CLOSED_DIED";

export type ClosureOutcome =
  | "RECOVERED_AT_AWC"
  | "NRC_DISCHARGED_RECOVERED"
  | "PHC_OUTPATIENT_TREATED"
  | "FAMILY_REFUSED_COUNSELLED"
  | "FALSE_POSITIVE_REMEASURED"
  | "MIGRATED_OUT"
  | "DIED";

export type HandoverStatus =
  | "PENDING_BENEFICIARY_ACK"
  | "VERIFIED_COMPLETED"
  | "VERIFIED_BY_ASHA_COSIGN"
  | "DISPUTED"
  | "EXPIRED_UNCONFIRMED";

export type QrPayloadType = "C" | "B" | "R";

export type ConsentPurpose =
  | "phc_referral_sharing"
  | "abdm_record_sync"
  | "sms_notifications";

export type UrgencyTier = "EXPRESS" | "ROUTINE" | "OTP";

export type EvaluationSourceType = "MEASUREMENT" | "MATERNAL" | "BIRTH";

export type MeasurementSource = "POSHAN_EXPORT" | "REMEASURE" | "REGISTER";

export type CareLevel =
  | "ROUTINE_AWC"
  | "MAM_SUW_MONITORING"
  | "AT_RISK_EARLY_WARNING"
  | "SAM_UNCOMPLICATED_AWC_PHC"
  | "EXPRESS_LANE_NRC"
  | "HBNC_LBW_WATCHLIST"
  | "SNCU_FACILITY_REFERRAL"
  | "PW_ROUTINE_JOINT"
  | "PW_EXPRESS_PHC";

export type LocaleCode = "en" | "mr" | "hi";

export interface Principal {
  user_id: string;
  role: Role;
  awc_id: string | null;
  village_lgd_code: string | null;
  sector_id: string | null;
  block_id: string | null;
  phc_id: string | null;
  district_id: string | null;
  preferred_locale?: LocaleCode;
}

export interface MlRiskBadge {
  pseudonym_id: string;
  priority_rank_score: number;
  referral_dropout_prob: number;
  shap_reasons: string[];
  model_version: string;
  mode: "shadow_only" | "active_ranker";
  scored_at: string;
}

export interface WorklistItem {
  case_id: string;
  pseudonym_id: string;
  awc_id: string;
  village_lgd_code: string;
  sector_id: string;
  block_id: string;
  status: CaseStatus;
  tier1_primary_flag: ClinicalFlag;
  care_level: CareLevel;
  is_express_lane: boolean;
  is_overflow_queue: boolean;
  owner_user_id: string;
  owner_role: Role;
  sla_due_at: string;
  escalation_level: number;
  quality_status: QualityStatus;
  biv_root_cause: BivRootCause | null;
  ml_badge: MlRiskBadge | null;
}

export interface CaseDetail {
  case_id: string;
  pseudonym_id: string;
  awc_id: string;
  village_lgd_code: string;
  sector_id: string;
  block_id: string;
  phc_id: string | null;
  status: CaseStatus;
  tier1_primary_flag: ClinicalFlag;
  tier1_flags: ClinicalFlag[];
  care_level: CareLevel;
  danger_signs: string[];
  oedema_grade: string | null;
  appetite_test_passed: boolean | null;
  is_express_lane: boolean;
  is_overflow_queue: boolean;
  owner_user_id: string;
  owner_role: Role;
  sla_due_at: string;
  escalation_level: number;
  acknowledged_at: string | null;
  referral_qr_sig8: string | null;
  arrival_verified_at: string | null;
  buddy_mother_ref: string | null;
  admission_weight_kg: number | null;
  discharge_weight_kg: number | null;
  target_weight_kg: number | null;
  closure_outcome: ClosureOutcome | null;
  closure_proof_json: Record<string, unknown> | null;
  whz: number | null;
  waz: number | null;
  haz: number | null;
  baz: number | null;
  ml_badge: MlRiskBadge | null;
  created_at: string;
  closed_at: string | null;
}

export interface EvaluatedMeasurement {
  pseudonym_id: string;
  awc_id: string;
  village_lgd_code: string;
  source_type: EvaluationSourceType;
  source_record_id: string;
  measurement_id?: string | null;
  measurement_date: string;
  ingested_at: string;
  quality_status: QualityStatus;
  validation_error_codes: string[];
  biv_root_cause: BivRootCause | null;
  whz: number | null;
  waz: number | null;
  haz: number | null;
  baz: number | null;
  tier1_flags: ClinicalFlag[];
  care_level: CareLevel;
  danger_signs: string[];
  oedema_grade: string | null;
  appetite_test_passed: boolean | null;
  requires_express_lane: boolean;
  ml_priority_score: number | null;
  referral_dropout_prob: number | null;
  shap_reasons: string[];
}

export interface MeasurementRecord {
  measurement_id: string;
  pseudonym_id: string;
  awc_id: string;
  measurement_date: string;
  poshan_sync_timestamp: string | null;
  ingested_at: string;
  weight_kg: number;
  height_cm: number | null;
  posture: "RECUMBENT" | "STANDING" | null;
  muac_cm: number | null;
  oedema_grade: string;
  feeding_difficulty_flag: boolean;
  whz: number | null;
  waz: number | null;
  haz: number | null;
  baz: number | null;
  quality_status: QualityStatus;
  source: MeasurementSource;
  client_event_id?: string | null;
}

export interface IngestionReceipt {
  batch_id: string;
  source_type: string;
  uploaded_by: string;
  total_rows: number;
  new_rows: number;
  skipped_duplicates: number;
  routed_quality_guardian: number;
  routed_splink: number;
  row_errors: Array<{ row_number: number; error_code: string; message: string }>;
  created_at: string;
}

export interface QualityScoreRow {
  score_id: string;
  awc_id: string;
  sector_id: string;
  computed_date: string;
  quality_score: number;
  digit_heaping_pct: number;
  digit_heaping_alert: boolean;
  scale_drift_alert: boolean;
  mean_whz_shift: number | null;
}

export interface HandoverEvent {
  handover_id: string;
  pseudonym_id: string;
  awc_id: string;
  aww_user_id: string;
  batch_id: string;
  item_type: string;
  status: HandoverStatus;
  verification_path: string | null;
  audio_played_flag: boolean;
  captured_at_device_utc: string;
  initiated_at: string;
  verified_at: string | null;
  verified_by_user_id: string | null;
}

export interface SplinkCandidate {
  review_id: string;
  left_pseudonym_id: string;
  right_pseudonym_id: string;
  match_probability: number;
  comparison_payload_json: Record<string, unknown>;
  status: "PENDING" | "CONFIRMED_MERGE" | "KEPT_SEPARATE";
  resolved_by: string | null;
  resolved_at: string | null;
}

export interface ConsentGrantsPayload {
  consent_id: string;
  pseudonym_id: string;
  phc_referral_sharing: boolean;
  abdm_record_sync: boolean;
  sms_notifications: boolean;
  channel: "MOTHER_OTP" | "AWW_WITNESSED_OFFLINE";
  notice_version: string;
  locale: LocaleCode;
  status: "ACTIVE" | "REVOKED" | "EXPIRED";
  granted_at: string;
  retention_expires_at: string;
  revoked_at: string | null;
}

export interface FhirBundle {
  resourceType: "Bundle";
  id: string;
  type: string;
  timestamp: string;
  entry: Array<{
    fullUrl?: string;
    resource: Record<string, unknown>;
  }>;
}

export interface AuditVerifyResult {
  valid: boolean;
  checked_rows: number;
  latest_seq_id: number;
  head_row_hash: string;
  broken_at_seq_id: number | null;
  verified_at: string;
}

export interface SupplyForecastRow {
  awc_id: string;
  block_id: string;
  item_type: string;
  active_beneficiary_count: number;
  projected_30d_units: number;
  current_stock_units: number;
  reorder_alert: boolean;
  expiring_batch_id: string | null;
}

export interface BhashiniTranscriptResult {
  transcript_id: string;
  locale: LocaleCode;
  raw_transcript: string;
  translated_en: string | null;
  extracted_fields: Record<string, string | number | boolean | null>;
  confidence: number;
  mock_mode: boolean;
}

export interface SyncOutboxItem {
  client_event_id: string;
  user_id: string;
  event_type: string;
  payload: Record<string, unknown>;
  captured_at_device_utc: string;
  sync_status: "QUEUED" | "APPLIED" | "CONFLICT";
  error_message: string | null;
}
