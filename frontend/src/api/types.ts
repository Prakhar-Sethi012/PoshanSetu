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
  | "PW_HYPERTENSION"
  | "PW_SEVERE_HYPERTENSION"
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

/** Explicit delivery statuses of the QR-first handover flow. PENDING_SYNC is the phone's own state before the server has the record. */
export type HandoverDeliveryStatus =
  | "PENDING_BENEFICIARY_ACK"
  | "PENDING_SYNC"
  | "VERIFIED_COMPLETED"
  | "FALLBACK_COMPLETED"
  | "FLAGGED_FOR_REVIEW"
  | "REJECTED";

export type HandoverStatus =
  | HandoverDeliveryStatus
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

export type LocaleCode = "en" | "mr" | "hi" | "gon";

export type SuppressedCount = number | "<5";

export interface Principal {
  user_id: string;
  role: Role;
  awc_id: string | null;
  village_lgd_code: string | null;
  sector_id: string | null;
  block_id: string | null;
  phc_id: string | null;
  district_id: string | null;
  preferred_locale?: string;
  full_name?: string | null;
  mobile_phone?: string | null;
  address?: string | null;
  abha_masked?: string | null;
}

export interface OfflineVerifierPayload {
  mpin_salt: string;
  verifier_hash: string;
  algorithm: "PBKDF2-HMAC-SHA256";
  iterations: number;
}

export interface TokenResponse {
  access_token: string;
  token_type: "bearer";
  expires_in: number;
  refresh_token: string;
  principal: Principal;
  offline_verifier: OfflineVerifierPayload | null;
}

export interface MlRiskBadge {
  pseudonym_id: string;
  priority_rank_score: number;
  referral_dropout_prob: number;
  shap_reasons: string[];
  model_version: string;
  mode: "shadow_only" | "active" | "off";
  scored_at: string;
}

export interface ProtocolActionItem {
  feature_key: string;
  risk_driver: string;
  action_code: string;
  protocol_action: string;
  responsible_role: string;
  sla_window: string;
  protocol_reference: string;
  advisory_only: true;
}

export interface MlRankResult {
  pseudonym_id: string;
  priority_rank_score: number | null;
  referral_dropout_prob: number | null;
  shap_reasons: string[];
  recommended_protocol_actions: ProtocolActionItem[];
  model_version: string;
  mode: "shadow_only" | "active" | "off" | string;
}

export type ProjectionView = "named" | "pseudonymised" | "phc_consented";

export type SplinkView = "supervisor" | "pseudonymised";

export interface ApiErrorBody {
  code: string;
  detail: unknown;
  request_id: string;
}

export interface ModuleStatusResponse {
  status: "ok";
  module: string;
}

export interface HealthStatusResponse {
  status: "ok" | "degraded";
  now_utc: string;
  env: string;
  db: string;
  redis: string;
}

export interface MlModelInfo {
  model_version: string;
  mode: "shadow_only" | "active" | "off" | string;
  feature_names: string[];
  artifact_exists: boolean;
  training_rows: number | null;
  training_seconds: number | null;
}

export interface MintedBeneficiaryResult {
  pseudonym_id: string;
  created_new: boolean;
}

export interface BeneficiaryDetailNamedResponse {
  view: "named";
  pseudonym_id: string;
  source_child_ref: string;
  awc_id: string;
  village_lgd_code: string;
  sector_id: string;
  block_id: string;
  district_id: string;
  sex: string;
  dob: string;
  migration_status: string;
  school_going_flag: boolean;
  child_name: string;
  mother_name: string;
  guardian_phone: string | null;
}

export interface BeneficiaryDetailPseudonymisedResponse {
  /** CDPO view: zero PII attributes permitted. */
  view: "pseudonymised";
  pseudonym_id: string;
  awc_id: string;
  village_lgd_code: string;
  sector_id: string;
  block_id: string;
  district_id: string;
  sex: string;
  dob_year: number;
  migration_status: string;
  school_going_flag: boolean;
}

export interface BeneficiaryPhcConsentedResponse {
  view: "phc_consented";
  pseudonym_id: string;
  awc_id: string;
  village_lgd_code: string;
  sector_id: string;
  block_id: string;
  sex: string;
  consent_active: boolean;
  child_name: string | null;
  mother_name: string | null;
  guardian_phone: string | null;
  dob: string | null;
  clinical_summary: string | null;
}

export type BeneficiaryDetailResponse =
  | BeneficiaryDetailNamedResponse
  | BeneficiaryDetailPseudonymisedResponse
  | BeneficiaryPhcConsentedResponse;

export interface CaseNamedListItem {
  view: "named";
  case_id: string;
  pseudonym_id: string;
  awc_id: string;
  village_lgd_code: string;
  sector_id: string;
  block_id: string;
  phc_id: string | null;
  status: CaseStatus | string;
  tier1_primary_flag: ClinicalFlag | string;
  care_level: CareLevel | string;
  is_express_lane: boolean;
  is_overflow_queue: boolean;
  owner_user_id: string | null;
  owner_role: Role | string | null;
  sla_due_at: string | null;
  escalation_level: number;
  acknowledged_at: string | null;
  created_at: string;
  child_name: string | null;
  mother_name: string | null;
  admission_weight_kg?: number | null;
  discharge_weight_kg?: number | null;
  target_weight_kg?: number | null;
  nrc_facility_id?: string | null;
  nrc_admission_date?: string | null;
  cmam_regimen_json?: Record<string, unknown> | null;
  triage_appetite_passed?: boolean | null;
  escort_status?: string | null;
  escort_barrier_reason?: string | null;
  counter_referral_note?: string | null;
  counter_referral_feeding_plan?: string | null;
}

export interface CasePseudonymisedListItem {
  /** CDPO list item: zero PII attributes permitted. */
  view: "pseudonymised";
  case_id: string;
  pseudonym_id: string;
  awc_id: string;
  village_lgd_code: string;
  sector_id: string;
  block_id: string;
  phc_id: string | null;
  status: CaseStatus | string;
  tier1_primary_flag: ClinicalFlag | string;
  care_level: CareLevel | string;
  is_express_lane: boolean;
  is_overflow_queue: boolean;
  owner_user_id: string | null;
  owner_role: Role | string | null;
  sla_due_at: string | null;
  escalation_level: number;
  acknowledged_at: string | null;
  created_at: string;
}

export interface CasePhcConsentedListItem {
  view: "phc_consented";
  case_id: string;
  pseudonym_id: string;
  awc_id: string;
  phc_id: string | null;
  consent_active: boolean;
  dpdp_consent_status?: string | null;
  status: CaseStatus | "REDACTED" | string;
  tier1_primary_flag: ClinicalFlag | "REDACTED" | string;
  care_level: CareLevel | "REDACTED" | string;
  is_express_lane: boolean;
  is_overflow_queue: boolean;
  owner_role: Role | string | null;
  sla_due_at: string | null;
  escalation_level: number;
  acknowledged_at: string | null;
  created_at: string;
  child_name: string | null;
  mother_name: string | null;
  admission_weight_kg?: number | null;
  discharge_weight_kg?: number | null;
  target_weight_kg?: number | null;
  nrc_facility_id?: string | null;
  nrc_admission_date?: string | null;
  cmam_regimen_json?: Record<string, unknown> | null;
  triage_appetite_passed?: boolean | null;
  escort_status?: string | null;
  escort_barrier_reason?: string | null;
  counter_referral_note?: string | null;
  counter_referral_feeding_plan?: string | null;
}

export type CaseWorklistItem =
  | CaseNamedListItem
  | CasePseudonymisedListItem
  | CasePhcConsentedListItem;

export type WorklistItem = CaseWorklistItem;

export interface CaseListResponse {
  items: CaseWorklistItem[];
  total: number;
  limit: number;
  offset: number;
  next_cursor?: string | null;
}

export interface CaseNamedResponse {
  view: "named";
  case_id: string;
  pseudonym_id: string;
  awc_id: string;
  village_lgd_code: string;
  sector_id: string;
  block_id: string;
  phc_id: string | null;
  status: CaseStatus | string;
  tier1_primary_flag: ClinicalFlag | string;
  care_level: CareLevel | string;
  is_express_lane: boolean;
  is_overflow_queue: boolean;
  owner_user_id: string | null;
  owner_role: Role | string | null;
  sla_due_at: string | null;
  escalation_level: number;
  acknowledged_at: string | null;
  child_name: string | null;
  mother_name: string | null;
  admission_weight_kg: number | null;
  discharge_weight_kg: number | null;
  target_weight_kg: number | null;
  nrc_facility_id?: string | null;
  nrc_admission_date?: string | null;
  cmam_regimen_json?: Record<string, unknown> | null;
  cmam_next_followup_at?: string | null;
  triage_appetite_passed?: boolean | null;
  escort_status?: string | null;
  escort_barrier_reason?: string | null;
  escort_notes?: string | null;
  counter_referral_note?: string | null;
  counter_referral_feeding_plan?: string | null;
  counter_referral_signed_by?: string | null;
  counter_referral_signed_at?: string | null;
  closure_outcome: ClosureOutcome | string | null;
  closed_at: string | null;
  idempotent_replay: boolean;
}

export interface CasePseudonymisedResponse {
  /** CDPO view: zero PII fields permitted. */
  view: "pseudonymised";
  case_id: string;
  pseudonym_id: string;
  awc_id: string;
  village_lgd_code: string;
  sector_id: string;
  block_id: string;
  phc_id: string | null;
  status: CaseStatus | string;
  tier1_primary_flag: ClinicalFlag | string;
  care_level: CareLevel | string;
  is_express_lane: boolean;
  is_overflow_queue: boolean;
  owner_user_id: string | null;
  owner_role: Role | string | null;
  sla_due_at: string | null;
  escalation_level: number;
  acknowledged_at: string | null;
  closure_outcome: ClosureOutcome | string | null;
  closed_at: string | null;
  idempotent_replay: boolean;
}

export interface CasePhcConsentedResponse {
  view: "phc_consented";
  case_id: string;
  pseudonym_id: string;
  awc_id: string;
  phc_id: string | null;
  consent_active: boolean;
  dpdp_consent_status?: string | null;
  status: CaseStatus | "REDACTED" | string;
  tier1_primary_flag: ClinicalFlag | "REDACTED" | string;
  care_level: CareLevel | "REDACTED" | string;
  is_express_lane: boolean;
  is_overflow_queue: boolean;
  sla_due_at: string | null;
  escalation_level: number;
  acknowledged_at: string | null;
  child_name: string | null;
  mother_name: string | null;
  admission_weight_kg: number | null;
  discharge_weight_kg: number | null;
  target_weight_kg: number | null;
  nrc_facility_id?: string | null;
  nrc_admission_date?: string | null;
  cmam_regimen_json?: Record<string, unknown> | null;
  cmam_next_followup_at?: string | null;
  triage_appetite_passed?: boolean | null;
  escort_status?: string | null;
  escort_barrier_reason?: string | null;
  escort_notes?: string | null;
  counter_referral_note?: string | null;
  counter_referral_feeding_plan?: string | null;
  counter_referral_signed_by?: string | null;
  counter_referral_signed_at?: string | null;
  closure_outcome: ClosureOutcome | string | null;
  closed_at: string | null;
  idempotent_replay: boolean;
}

export type CaseDetail =
  | CaseNamedResponse
  | CasePseudonymisedResponse
  | CasePhcConsentedResponse;

export interface PhcInboxItem {
  case_id: string;
  pseudonym_id: string;
  awc_id: string;
  phc_id: string | null;
  status: CaseStatus | "REDACTED";
  tier1_primary_flag: ClinicalFlag | "REDACTED";
  care_level: CareLevel | "REDACTED";
  is_express_lane: boolean;
  is_overflow_queue: boolean;
  sla_due_at: string;
  escalation_level: number;
  acknowledged_at: string | null;
  consent_active: boolean | null;
  child_name: string | null;
  mother_name: string | null;
}

export interface PhcInboxResponse {
  express_lane: PhcInboxItem[];
  same_day_overflow: PhcInboxItem[];
  routine_referrals: PhcInboxItem[];
  shadow_alerts_count: number;
  daily_cap_used: number;
  daily_cap_limit: number;
  batch_triage_active: boolean;
  shadow_mode_until?: string | null;
  shadow_mode_active?: boolean;
}

export interface BlockTriageStateResponse {
  block_id: string;
  shadow_mode_until: string | null;
  batch_triage_active: boolean;
  batch_triage_expires_at: string | null;
  toggled_by: string | null;
  reason?: string | null;
  updated_at: string;
}

export interface CaseEscalationAckResponse {
  case_id: string;
  pseudonym_id: string;
  status: string;
  escalation_level: number;
  owner_role: string;
  acknowledged_at: string | null;
  escalation_acknowledged_at: string;
  escalation_acknowledged_by: string;
  event_type: string;
  admin_actions: string[];
  idempotent_replay: boolean;
}

export type CaseWatchActionType = "NUDGE_SUPERVISOR" | "NUDGE_PHC" | "LOG_WATCH_ACTION";

export interface CaseWatchActionRequest {
  action_type: CaseWatchActionType;
  notes: string;
  transition_key?: string | null;
}

export interface CaseWatchActionResponse {
  event_id: string;
  case_id: string;
  action_type: CaseWatchActionType;
  notes: string;
  actor_id: string;
  actor_role: string;
  sla_due_at: string;
  acknowledged_at: string | null;
  logged_at: string;
  idempotent_replay: boolean;
}

export interface CaseReferralQrResponse {
  case_id: string;
  pseudonym_id: string;
  status: string;
  qr_sig8: string;
  qr_payload: string;
}

export interface CaseVerifyArrivalResponse {
  case_id: string;
  pseudonym_id: string;
  status: string;
  referral_qr_sig8: string;
  arrival_verified_at: string;
  arrival_latency_hours: number;
  idempotent_replay: boolean;
}

export interface PostDischargeTaskItem {
  task_id: string;
  case_id: string;
  pseudonym_id: string;
  awc_id: string;
  day_offset: number;
  due_at: string;
  status: string;
  completed_measurement_id: string | null;
  escalated_at: string | null;
}

export interface PostDischargeMeasurementItem {
  measurement_id: string;
  measurement_date: string;
  weight_kg: number;
  whz: number | null;
  oedema_grade: string;
  quality_status: QualityStatus | string;
  source: MeasurementSource | string;
}

export interface PostDischargeTimelineResponse {
  case_id: string;
  pseudonym_id: string;
  status: string;
  admission_weight_kg: number | null;
  discharge_weight_kg: number | null;
  target_weight_kg: number | null;
  counter_referral_note?: string | null;
  counter_referral_feeding_plan?: string | null;
  counter_referral_signed_by?: string | null;
  counter_referral_signed_at?: string | null;
  tasks: PostDischargeTaskItem[];
  measurements: PostDischargeMeasurementItem[];
}

export interface PostDischargeFollowupResponse {
  task: PostDischargeTaskItem;
  case_status: string;
  tier1_primary_flag: string;
  relapse_detected: boolean;
  routed_to_express_lane: boolean;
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

export interface MeasurementHistoryItem {
  measurement_id: string;
  pseudonym_id: string;
  awc_id: string;
  measurement_date: string;
  poshan_sync_timestamp: string | null;
  ingested_at: string;
  weight_kg: number | null;
  height_cm: number | null;
  posture: "RECUMBENT" | "STANDING" | string | null;
  muac_cm: number | null;
  oedema_grade: string | null;
  feeding_difficulty_flag: boolean;
  whz: number | null;
  waz: number | null;
  haz: number | null;
  baz: number | null;
  quality_status: QualityStatus;
  source: MeasurementSource;
  client_event_id?: string | null;
  consent_active?: boolean | null;
}

export type MeasurementRecord = MeasurementHistoryItem;

export interface MeasurementListResponse {
  items: MeasurementHistoryItem[];
  total: number;
  limit: number;
  offset: number;
  next_cursor?: string | null;
}

export interface QualityZScoreSummary {
  whz: number | null;
  waz: number | null;
  haz: number | null;
  baz: number | null;
  age_days: number;
  adjusted_lenhei_cm: number | null;
  posture_adjusted: boolean;
  out_of_bounds: string[];
}

/**
 * Response from POST /api/v1/quality/evaluate.
 * Note: Unit traps / BIV / structural flags return HTTP 200 with
 * `quality_status !== "VALID"` (`FLAGGED_*`) — UI must branch on `quality_status`.
 */
export interface QualityEvaluationResult {
  quality_status: QualityStatus;
  validation_error_codes: string[];
  biv_root_cause: BivRootCause | null;
  biv_action_hint: string | null;
  longitudinal_flags: string[];
  zscores: QualityZScoreSummary | null;
}

export interface AppetiteTestResponse {
  required_min_dose_g: number;
  passed: boolean;
  age_months_used?: number;
}

export interface PhcAncAlertHistoryItem {
  intervention_id: string;
  action: string;
  clearance_status: string;
  doctor_user_id: string | null;
  note: string | null;
  updated_at: string;
}

export interface PhcAncAlertItem {
  intervention_id: string | null;
  mother_pseudonym_id: string;
  awc_id: string;
  phc_id: string;
  gestational_week: number | null;
  hb_g_dl: number | null;
  bp_mmhg: string | null;
  hypertension_flag: boolean;
  action: string;
  clearance_status: string;
  doctor_user_id: string | null;
  note: string | null;
  updated_at: string | null;
  history: PhcAncAlertHistoryItem[];
}

export interface AncInterventionResponse {
  intervention_id: string;
  mother_pseudonym_id: string;
  awc_id: string;
  phc_id: string;
  action: string;
  clearance_status: string;
  doctor_user_id: string | null;
  note: string | null;
  updated_at: string;
}

export interface AshaVisitApiItem {
  asha_visit_id: string;
  pseudonym_id: string | null;
  case_id: string | null;
  awc_id: string;
  village_lgd_code: string;
  visit_type: "HBNC" | "HIGH_RISK_ANC" | string;
  day_offset: number | null;
  due_date: string;
  status: "DUE" | "COMPLETED" | "REFERRED_PHC" | string;
  vitals_json: Record<string, unknown> | null;
  breastfeeding_ok: boolean | null;
  cord_care_ok: boolean | null;
  danger_signs_json: string[] | null;
  pnc_danger_signs_json: string[] | null;
  ifa_adherence: string | null;
  clinical_flags_json: string[] | null;
  urgent_phc_referred: boolean;
  asha_user_id: string | null;
  completed_at: string | null;
}

export interface VhsndItemApi {
  mobilization_id: string;
  session_month: string;
  awc_id: string;
  village_lgd_code: string;
  pseudonym_id: string;
  due_category: string;
  due_detail: string | null;
  mobilized: boolean;
  mobilized_by: string | null;
  mobilized_at: string | null;
}

export interface FrontlineFlagApi {
  flag_id: string;
  flag_type: string;
  awc_id: string;
  village_lgd_code: string;
  pseudonym_id: string | null;
  mother_name: string | null;
  husband_name: string | null;
  event_date: string;
  birth_weight_kg: number | null;
  muac_cm: number | null;
  notes: string | null;
  urgent: boolean;
  status: string;
  flagged_by: string;
  acknowledged_by: string | null;
  acknowledged_at: string | null;
  created_at: string;
}

export interface CommunityMuacApi {
  screening_id: string;
  pseudonym_id: string;
  awc_id: string;
  village_lgd_code: string;
  muac_cm: number;
  band: "RED" | "AMBER" | "GREEN" | string;
  urgent_flag_id: string | null;
  screened_by: string;
  screened_at: string;
}

export type NotificationDeliveryStatus =
  | "MOCK_SENT"
  | "SENT"
  | "DELIVERED"
  | "FAILED"
  | "CLICKED"
  | "DIGEST_QUEUED"
  | "DIGEST_SENT";

export interface DispatchSafeResponse {
  notif_id: string;
  pseudonym_id: string;
  rendered_body: string;
  delivery_status: NotificationDeliveryStatus | string;
  template_code?: string;
  language?: LocaleCode;
  urgency?: UrgencyTier | "OVERFLOW_DIGEST" | "DIGEST_SUMMARY" | string;
  dispatched_at?: string | null;
}

export interface DigestGroupSummary {
  recipient_user_id: string | null;
  recipient_role: string | null;
  channel: string;
  locale: string;
  overflow_count: number;
  routine_count: number;
  bundled_count: number;
  pseudonym_ids: string[];
  summary_notif_id: string | null;
  delivery_status: string;
  rendered_summary: string;
}

export interface DigestFlushResponse {
  flushed_groups: number;
  bundled_notifications_count: number;
  summary_messages_sent: number;
  dry_run: boolean;
  summaries: DigestGroupSummary[];
}

export interface NotificationWebhookRequest {
  notif_id: string;
  event: "SENT" | "DELIVERED" | "FAILED" | "CLICKED";
  event_timestamp?: string | null;
}

export interface NotificationWebhookResponse {
  notif_id: string;
  delivery_status: "SENT" | "DELIVERED" | "FAILED" | "CLICKED";
  sent_at: string | null;
  delivered_at: string | null;
  clicked_at: string | null;
}

export interface WhoLmsBundleResponse {
  version: string;
  boys: Record<string, unknown>;
  girls: Record<string, unknown>;
}

export interface IngestionReceipt {
  batch_id: string;
  source_type: "POSHAN_CSV" | "POSHAN_EXPORT" | "RCH_CSV" | "RCH_FHIR" | "REGISTER_BULK";
  total_rows: number;
  new_rows: number;
  skipped_duplicates: number;
  routed_quality_guardian: number;
  routed_clinical_valid: number;
  routed_express_lane: number;
  routed_splink: number;
  row_errors: Array<{ row_index: number; error: string }>;
  evaluations: EvaluatedMeasurement[];
  created_at: string;
}

export interface QualityScoreRow {
  awc_id: string;
  sector_id: string;
  computed_date: string;
  quality_score: number;
  digit_heaping_pct: number;
  digit_heaping_alert: boolean;
  scale_drift_alert: boolean;
  mean_whz_shift: number | null;
  trailing_90d_count: number;
  trailing_30d_count: number;
  valid_rate_pct: number;
  copy_paste_rate_pct: number;
}

export type NoQrReason = "CARD_FORGOTTEN" | "CARD_LOST" | "NOT_ISSUED_YET";

export type AcknowledgementMethod =
  | "PENDING"
  | "MOTHER_OTP"
  | "ONE_TAP_SMS"
  | "OFFLINE_CANVAS_LOW_ASSURANCE"
  | "INDEPENDENT_ASHA_CORROBORATION";

export type AcknowledgementAssuranceLevel =
  | "NONE"
  | "LOW_OFFLINE_CANVAS"
  | "MEDIUM_ASHA_CORROBORATION"
  | "HIGH_MOTHER_OTP"
  | "HIGH_ONE_TAP_SMS";

/** Inventory leaves the centre: recorded at initiation, separate from the family's receipt. */
export interface StockMovementRecord {
  event_type: "INVENTORY_STOCK_DEDUCTED";
  handover_id: string;
  awc_id: string;
  batch_id: string | null;
  item_type: string;
  deducted_by_user_id: string;
  device_id: string | null;
  deducted_at: string;
}

/** The family's receipt (or ASHA's independent corroboration), recorded separately from stock. */
export interface BeneficiaryAckRecord {
  event_type: "BENEFICIARY_ACKNOWLEDGEMENT";
  acknowledged: boolean;
  acknowledgement_method: AcknowledgementMethod;
  assurance_level: AcknowledgementAssuranceLevel;
  verified_by_user_id: string | null;
  device_id: string | null;
  acknowledged_at: string | null;
}

export type AntiCollusionIndicatorCode =
  | "QR_LESS_RATE_EXCEEDED"
  | "MONTH_OVER_MONTH_SURGE"
  | "REPEATED_CARD_LOST"
  | "SAME_DEVICE_FALLBACK_CONCENTRATION"
  | "UNUSUAL_ASHA_COSIGN_PAIRING";

export interface AntiCollusionIndicator {
  indicator: AntiCollusionIndicatorCode;
  severity: "HIGH" | "MEDIUM";
  action: "SUPERVISOR_ALERT" | "ANOMALY_ALERT" | "INVESTIGATE_BENEFICIARY" | "DEVICE_RISK_FLAG" | "SUPERVISOR_REVIEW" | string;
  detail?: string | null;
  subject_id?: string | null;
  value?: number | null;
}

export interface HandoverInitiateRequest {
  pseudonym_id: string;
  awc_id: string;
  item_type: string;
  child_qr_present: boolean;
  child_qr_payload?: string | null;
  no_qr_reason?: NoQrReason | null;
  batch_id?: string | null;
  device_id?: string | null;
  audio_played_flag?: boolean;
  captured_at_device_utc?: string | null;
}

export interface HandoverOfflineConfirmRequest {
  handover_id?: string | null;
  child_qr_present?: boolean;
  child_qr_payload?: string | null;
  pseudonym_id?: string | null;
  awc_id?: string | null;
  batch_id?: string | null;
  item_type?: string | null;
  signature_hash?: string | null;
  signature_payload_b64?: string | null;
  device_id?: string | null;
  audio_played_flag: boolean;
  captured_at_device_utc?: string | null;
}

export interface HandoverAshaCosignRequest {
  handover_id: string;
  child_qr_present: boolean;
  child_qr_payload?: string | null;
  no_qr_reason?: NoQrReason | null;
  device_id?: string | null;
  notes?: string | null;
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
  child_qr_present: boolean;
  no_qr_reason: NoQrReason | string | null;
  qr_reissue_recommended: boolean;
  allowed_verification_paths: string[];
  flagged_for_review?: boolean;
  aww_device_id?: string | null;
  asha_user_id?: string | null;
  asha_device_id?: string | null;
  cosigned_at?: string | null;
  acknowledgement_method?: AcknowledgementMethod | null;
  stock_movement_record?: StockMovementRecord | null;
  beneficiary_ack_record?: BeneficiaryAckRecord | null;
}

export type HandoverListItem = HandoverEvent;

export interface HandoverInitiateResponse extends HandoverEvent {
  debug_otp: string | null;
  debug_ack_token: string | null;
}

export interface HandoverKpiResponse {
  verified_deliveries: number;
  pending_ack: number;
  disputed: number;
  expired_unconfirmed: number;
  total_handovers: number;
  no_qr_handovers: number;
  no_qr_rate_pct: number;
  no_qr_anomaly_alert: boolean;
  flagged_for_review_count?: number;
  fallback_completed_count?: number;
  low_assurance_canvas_count?: number;
  anti_collusion_indicators?: AntiCollusionIndicator[];
}

export interface HandoverListResponse {
  items: HandoverEvent[];
  total: number;
  limit: number;
  offset: number;
}

export interface HandoverAckViewResponse {
  handover_id: string;
  awc_id: string;
  batch_id: string;
  item_type: string;
  status: HandoverStatus | string;
  initiated_at: string;
  can_respond: boolean;
}

export interface HandoverAckSubmitResponse {
  handover_id: string;
  status: HandoverStatus | string;
  verification_path: string;
  verified_at: string;
}

export interface QrBatchSignResponse {
  batch_id: string;
  awc_id: string;
  item_type: string;
  exp_yymm: string;
  qr_sig8: string;
  qr_payload: string;
  issued_by: string;
  created_at: string;
}

export interface QrChildCardSignResponse {
  pseudonym_id: string;
  awc_id: string;
  qr_sig8: string;
  qr_payload: string;
}

export type QrSignResponse = QrBatchSignResponse | QrChildCardSignResponse;

export interface QrVerifyResponse {
  valid: boolean;
  qr_type: QrPayloadType | string;
  sig8: string;
  pseudonym_id: string | null;
  awc_id: string | null;
  batch_id: string | null;
  item_type: string | null;
  exp_yymm: string | null;
  case_id: string | null;
}

export interface SplinkRecordSummary {
  awc_id?: string | null;
  awc_name?: string | null;
  measurement_count?: number;
  handover_count?: number;
  active_case_count?: number;
  consent_verified?: boolean;
  rch_linked?: boolean;
  registered_at?: string | null;
  last_visit_at?: string | null;
}

export interface SplinkQueueSupervisorItem {
  view: "supervisor";
  review_id: string;
  left_pseudonym_id: string;
  right_pseudonym_id: string;
  match_probability: number;
  comparison_scores: Record<string, unknown>;
  match_reasons?: string[];
  status: "PENDING" | "CONFIRMED_MERGE" | "KEPT_SEPARATE";
  resolved_by: string | null;
  resolved_at: string | null;
  left_child_name: string | null;
  left_mother_name: string | null;
  left_dob: string | null;
  right_child_name: string | null;
  right_mother_name: string | null;
  right_dob: string | null;
  left_summary?: SplinkRecordSummary | null;
  right_summary?: SplinkRecordSummary | null;
}

export interface SplinkQueuePseudonymisedItem {
  /** CDPO view: zero PII attributes permitted. */
  view: "pseudonymised";
  review_id: string;
  left_pseudonym_id: string;
  right_pseudonym_id: string;
  match_probability: number;
  comparison_scores: Record<string, unknown>;
  match_reasons?: string[];
  status: "PENDING" | "CONFIRMED_MERGE" | "KEPT_SEPARATE";
  resolved_by: string | null;
  resolved_at: string | null;
  left_summary?: SplinkRecordSummary | null;
  right_summary?: SplinkRecordSummary | null;
}

export type SplinkQueueItem =
  | SplinkQueueSupervisorItem
  | SplinkQueuePseudonymisedItem;

export type SplinkCandidate = SplinkQueueItem;

export interface SplinkQueueResponse {
  items: SplinkQueueItem[];
  total: number;
}

export interface SplinkRunResponse {
  records_evaluated: number;
  auto_merged_count: number;
  queued_for_review_count: number;
  mother_child_links_created: number;
  auto_merged: Array<{
    canonical_pseudonym_id: string;
    merged_pseudonym_id: string;
    match_probability: number;
  }>;
  queued_reviews: Array<{
    review_id: string;
    left_pseudonym_id: string;
    right_pseudonym_id: string;
    match_probability: number;
    status: string;
  }>;
  mother_child_links: Array<{
    link_id: string;
    mother_pseudonym_id: string;
    child_pseudonym_id: string;
    link_method: string;
    match_probability: number | null;
  }>;
}

export interface SplinkResolveResponse {
  review_id: string;
  left_pseudonym_id: string;
  right_pseudonym_id: string;
  status: string;
  /** Surviving canonical beneficiary pseudonym_id retained after merge (null when KEPT_SEPARATE). */
  canonical_pseudonym_id: string | null;
  /**
   * Retired duplicate beneficiary pseudonym_id that was merged into canonical_pseudonym_id.
   * IMPORTANT: Do NOT confuse with canonical_pseudonym_id — this record is retired/merged away.
   */
  merged_duplicate_pseudonym_id: string | null;
  resolved_by: string;
  resolved_at: string;
}

export interface InitiateOtpResponse {
  pseudonym_id: string;
  expires_in_seconds: number;
  notif_id: string;
  debug_otp: string | null;
}

export interface ConsentGrantsPayload {
  consent_id: string;
  pseudonym_id: string;
  phc_referral_sharing: boolean;
  abdm_record_sync: boolean;
  sms_notifications: boolean;
  channel: string;
  notice_version: string;
  locale: LocaleCode | string;
  status: "ACTIVE" | "REVOKED" | "EXPIRED";
  granted_at: string;
  retention_expires_at: string;
  revoked_at: string | null;
  witness_name?: string | null;
  aww_user_id?: string | null;
}

export interface ConsentHistoryResponse {
  pseudonym_id: string;
  active_consent: ConsentGrantsPayload | null;
  history: ConsentGrantsPayload[];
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
  verified: boolean;
  records_checked: number;
  latest_seq_id: number | null;
  head_hash: string | null;
  tampered_at_seq: number | null;
  expected_hash: string | null;
  actual_hash: string | null;
}

export interface DistrictSummaryKPI {
  computed_at: string;
  district_id: string;
  total_children: number;
  total_measurements: number;
  valid_measurements: number;
  biv_flagged_count: number;
  sam_count: number;
  mam_count: number;
  wasting_pct: number;
  severe_wasting_pct: number;
  express_lane_count: number;
  lbw_watchlist_count: number;
  pw_severe_anaemia_count: number;
  mean_awc_quality_score: number;
  scale_drift_alerts: number;
  digit_heaping_alerts: number;
}

export interface SupplyItemSnapshot {
  item_code: string;
  display_name: string;
  in_stock: number;
  min_threshold: number;
  target_stock: SuppressedCount;
  on_order_qty: number;
  recommended_order_qty: SuppressedCount;
  is_low_stock: boolean;
}

export interface BlockSupplyForecast {
  block_id: string;
  block_name: string;
  uncomplicated_sam_count: number;
  complicated_sam_count: number;
  anaemic_pw_count: number;
  rutf_sachets_30d: number;
  f75_f100_packets_30d: number;
  ifa_tablets_30d: number;
  current_rutf_stock: number;
  current_ifa_stock: number;
  rutf_days_of_stock: number;
  ifa_days_of_stock: number;
  rutf_stockout_alert: boolean;
  ifa_stockout_alert: boolean;
  weekly_thr_packets: number;
  weekly_ifa_doses: number;
  weekly_ors_zinc_kits: number;
  nrc_bed_utilization_pct: number;
  items?: SupplyItemSnapshot[];
  low_stock_items_count?: number;
}

export interface SuppressedSupplyForecastRow
  extends Omit<
    BlockSupplyForecast,
    | "uncomplicated_sam_count"
    | "complicated_sam_count"
    | "anaemic_pw_count"
    | "rutf_sachets_30d"
    | "f75_f100_packets_30d"
    | "ifa_tablets_30d"
    | "current_rutf_stock"
    | "current_ifa_stock"
    | "rutf_days_of_stock"
    | "ifa_days_of_stock"
    | "weekly_thr_packets"
    | "weekly_ifa_doses"
    | "weekly_ors_zinc_kits"
    | "nrc_bed_utilization_pct"
  > {
  uncomplicated_sam_count: SuppressedCount;
  complicated_sam_count: SuppressedCount;
  anaemic_pw_count: SuppressedCount;
  rutf_sachets_30d: SuppressedCount;
  f75_f100_packets_30d: SuppressedCount;
  ifa_tablets_30d: SuppressedCount;
  current_rutf_stock: SuppressedCount;
  current_ifa_stock: SuppressedCount;
  rutf_days_of_stock: SuppressedCount;
  ifa_days_of_stock: SuppressedCount;
  weekly_thr_packets: SuppressedCount;
  weekly_ifa_doses: SuppressedCount;
  weekly_ors_zinc_kits: SuppressedCount;
  nrc_bed_utilization_pct: SuppressedCount;
}

export type SupplyForecastRow = SuppressedSupplyForecastRow;

export interface MlEvaluationMetricsResponse {
  model_version: string;
  mode: "off" | "shadow_only" | "active";
  feature_count: number;
  training_rows: number | null;
  training_seconds: number | null;
  trained_at: string | null;
  metrics: Record<string, number>;
}

export interface MlToggleModeRequest {
  mode: "off" | "shadow_only" | "active";
}

export interface MlToggleModeResponse {
  model_version: string;
  previous_mode: "off" | "shadow_only" | "active";
  mode: "off" | "shadow_only" | "active";
  updated_by: string;
  updated_at: string;
}

export interface NfhsBenchmarksResponse {
  district_id: string;
  computed_at: string;
  total_children: number;
  sam_count: number;
  mam_count: number;
  live_wasting_pct: number;
  live_severe_wasting_pct: number;
  nfhs5_gadchiroli_wasting_pct: number;
  nfhs5_gadchiroli_severe_wasting_pct: number;
  nfhs5_maharashtra_wasting_pct: number;
  nfhs5_maharashtra_severe_wasting_pct: number;
  nfhs5_india_wasting_pct: number;
  nfhs5_india_severe_wasting_pct: number;
  wasting_delta_vs_gadchiroli_pp: number;
  severe_wasting_delta_vs_gadchiroli_pp: number;
}

export interface RandomAuditSampleItem {
  pseudonym_id: string;
  awc_id: string;
  village_lgd_code: string;
  sector_id: string;
  block_id: string;
  measurement_id: string;
  measurement_date: string;
  whz: number | null;
  waz: number | null;
  haz: number | null;
  care_level: string;
  quality_status: QualityStatus;
}

export interface RandomAuditSampleResponse {
  computed_at: string;
  requested_sample_size: number;
  sample_size: number;
  criteria: string;
  items: RandomAuditSampleItem[];
}

export interface NdgfpMetadata {
  policy_framework: string;
  dataset_version: string;
  lgd_scope: string;
  suppression_rule: string;
  avg_awc_quality_score: number | null;
  generated_at_utc: string;
  pii_contained: boolean;
}

export interface NdgfpExportRow {
  block_id: string;
  sector_id: string;
  village_lgd_code: string;
  total_beneficiaries: SuppressedCount;
  active_cases: SuppressedCount;
  express_lane_cases: SuppressedCount;
  sam_cases: SuppressedCount;
  mam_cases: SuppressedCount;
  recovered_cases: SuppressedCount;
  avg_awc_quality_score: number | null;
}

export interface NdgfpExportResponse {
  metadata: NdgfpMetadata;
  rows: NdgfpExportRow[];
}

export interface VoiceTriageResponse {
  pseudonym_id: string;
  language: LocaleCode;
  mode: "bhashini_live" | "offline_fallback";
  normalized_english_text: string;
  extracted_measurements: Record<string, unknown>;
  extracted_danger_signs: string[];
  spoken_guidance_text: string;
  audio_base64: string | null;
}

export type BhashiniTranscriptResult = VoiceTriageResponse;

export interface SyncOutboxItem {
  client_event_id: string;
  event_type:
    | "CONSENT_OFFLINE_WITNESS"
    | "HANDOVER_OFFLINE_CONFIRM"
    | "MEASUREMENT_REMEASURE"
    | "CASE_CLOSURE_PROOF";
  captured_at_device_utc: string;
  payload: Record<string, unknown>;
}

export interface OutboxEventResult {
  client_event_id: string;
  status: "APPLIED" | "DUPLICATE_SKIPPED" | "CONFLICT";
  detail: string;
}

export interface OutboxBatchResponse {
  results: OutboxEventResult[];
}

export interface DemoSwitchRoleResponse {
  access_token: string;
  token_type: "bearer";
  principal: Principal;
  now_utc: string;
}

export interface DemoTimeWarpResponse {
  previous_now_utc: string;
  new_now_utc: string;
  offset_seconds: number;
  triggered_escalations: Array<Record<string, unknown>>;
  overdue_post_discharge_tasks: Array<Record<string, unknown>>;
  expired_handovers: number;
  flagged_awws: Array<Record<string, unknown>>;
}

export interface DemoResetResponse {
  status: string;
  now_utc: string;
  offset_seconds: number;
  seed_hook_invoked: boolean;
}

export interface MockSmsOutboxMessage {
  notif_id: string;
  recipient_user_id: string | null;
  beneficiary_pseudonym_id: string | null;
  channel: string;
  template_key: string;
  locale: string;
  urgency: UrgencyTier | string;
  rendered_body: string;
  masked_body?: string;
  otp_code?: string | null;
  delivery_status: string;
  created_at: string | null;
}

export interface MockSmsOutboxResponse {
  module: string;
  status: string;
  messages: MockSmsOutboxMessage[];
}

export type RchEventType =
  | "RCH_ANC_SEVERE_ANAEMIA"
  | "RCH_ANC_HIGH_RISK"
  | "RCH_DELIVERY_LBW"
  | "RCH_DELIVERY_PRETERM";

export interface RchSharedEvent {
  pseudonym_id: string;
  awc_id: string;
  event_type: RchEventType;
  event_date: string;
  hb_g_dl?: number | null;
  birth_weight_kg?: number | null;
  gestational_weeks?: number | null;
  prior_missed_followups?: number;
  is_migrant_flag?: number;
  distance_to_phc_km?: number;
}

export interface AwcVisitRecord {
  pseudonym_id: string;
  awc_id: string;
  visit_date: string;
  visit_type: string;
}

export interface CrossPortalDropoffAlert {
  pseudonym_id: string;
  awc_id: string;
  gap_type: "UNLINKED_HIGH_RISK_PREGNANCY" | "UNLINKED_LBW_PRETERM_NEWBORN";
  rch_event_type: string;
  rch_event_date: string;
  days_since_rch_event: number;
  days_overdue_beyond_14d: number;
  convergence_urgency_score: number;
  referral_dropout_prob: number;
  shap_reasons: string[];
  assigned_frontline_workflow: string;
  sla_window: string;
  advisory_only: true;
}

export interface CrossPortalConvergenceResponse {
  reference_date: string;
  total_rch_high_risk_events: number;
  silent_dropoff_count: number;
  sla_14d_breach_rate_pct: number;
  alerts: CrossPortalDropoffAlert[];
}

export interface AncInterventionHistoryItem {
  intervention_id: string;
  action: string;
  clearance_status: string;
  doctor_user_id: string | null;
  note: string | null;
  updated_at: string;
}

export interface PhcAncAlertItem {
  intervention_id: string | null;
  mother_pseudonym_id: string;
  awc_id: string;
  phc_id: string;
  gestational_week: number | null;
  hb_g_dl: number | null;
  bp_mmhg: string | null;
  hypertension_flag: boolean;
  action: string;
  clearance_status: string;
  doctor_user_id: string | null;
  note: string | null;
  updated_at: string | null;
  history: AncInterventionHistoryItem[];
}

export interface AncInterventionResponse {
  intervention_id: string;
  mother_pseudonym_id: string;
  awc_id: string;
  phc_id: string;
  action: string;
  clearance_status: string;
  doctor_user_id: string | null;
  note: string | null;
  updated_at: string;
}

export interface AshaVisitApiItem {
  asha_visit_id: string;
  pseudonym_id: string | null;
  case_id: string | null;
  awc_id: string;
  village_lgd_code: string;
  visit_type: string;
  day_offset: number | null;
  due_date: string;
  status: string;
  vitals_json: Record<string, unknown> | null;
  breastfeeding_ok: boolean | null;
  cord_care_ok: boolean | null;
  danger_signs_json: string[] | null;
  pnc_danger_signs_json: string[] | null;
  ifa_adherence: string | null;
  clinical_flags_json: string[] | null;
  urgent_phc_referred: boolean;
  asha_user_id: string | null;
  completed_at: string | null;
}

export interface VhsndItemApi {
  mobilization_id: string;
  session_month: string;
  awc_id: string;
  village_lgd_code: string;
  pseudonym_id: string;
  due_category: string;
  due_detail: string | null;
  mobilized: boolean;
  mobilized_by: string | null;
  mobilized_at: string | null;
}

export interface FrontlineFlagApi {
  flag_id: string;
  flag_type: string;
  awc_id: string;
  village_lgd_code: string;
  pseudonym_id: string | null;
  mother_name: string | null;
  husband_name: string | null;
  event_date: string;
  birth_weight_kg: number | null;
  muac_cm: number | null;
  notes: string | null;
  urgent: boolean;
  status: string;
  flagged_by: string;
  acknowledged_by: string | null;
  acknowledged_at: string | null;
  created_at: string;
}

export interface CommunityMuacApi {
  screening_id: string;
  pseudonym_id: string;
  awc_id: string;
  village_lgd_code: string;
  muac_cm: number;
  band: string;
  urgent_flag_id: string | null;
  screened_by: string;
  screened_at: string;
}
