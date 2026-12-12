export interface CentreStatusResponse {
  status_id: string;
  awc_id: string;
  session_date: string;
  is_open: boolean;
  photo_media_id?: string | null;
  gps_lat?: number | null;
  gps_lon?: number | null;
  recorded_by: string;
  recorded_at: string;
}

export interface CentreStatusRequest {
  session_date?: string;
  is_open: boolean;
  photo_media_id: string;
  gps_lat?: number | null;
  gps_lon?: number | null;
}

export interface DailyTrackChildRow {
  pseudonym_id: string;
  child_name: string;
  dob: string;
  sex: string;
  attendance: boolean;
  morning_snack: boolean;
  hot_cooked_meal: boolean;
  verified_by?: string | null;
  updated_at?: string | null;
}

export interface DailyTrackResponse {
  date: string;
  awc_id: string;
  is_centre_open: boolean;
  is_past_locked: boolean;
  children: DailyTrackChildRow[];
}

export interface DailyTrackBatchRequest {
  track_date?: string;
  items: Array<{
    pseudonym_id: string;
    verified_by: "CARD" | "PARENT";
    qr_payload?: string;
    attendance: boolean;
    morning_snack: boolean;
    hot_cooked_meal: boolean;
  }>;
}

export interface HomeVisitResponse {
  visit_id: string;
  case_id?: string | null;
  pseudonym_id: string;
  awc_id: string;
  actor_user_id: string;
  visited_at: string;
  checklist_json: Record<string, boolean>;
  photo_media_id?: string | null;
  gps_lat?: number | null;
  gps_lon?: number | null;
  notes?: string | null;
  created_at: string;
}

export interface HomeVisitCreateRequest {
  pseudonym_id: string;
  case_id?: string | null;
  visited_at?: string;
  checklist_json: Record<string, boolean>;
  weight_kg?: number | null;
  photo_media_id?: string | null;
  gps_lat?: number | null;
  gps_lon?: number | null;
  notes?: string | null;
}

export interface WomanAdolescentRecord {
  pseudonym_id: string;
  category: "PREGNANT" | "LACTATING" | "ADOLESCENT" | string;
  full_name: string;
  dob: string;
  awc_id: string;
  village_lgd_code: string;
  status: string;
  school_going_flag: boolean;
  gestational_week?: number | null;
  hb_g_dl?: number | null;
  edd_date?: string | null;
  lmp_date?: string | null;
  maternal_status?: string | null;
  latest_bmi?: number | null;
  latest_assessed_date?: string | null;
}

export interface WomanRegisterRequest {
  full_name: string;
  husband_or_guardian_name?: string;
  dob: string;
  category: "PREGNANT" | "LACTATING";
  guardian_phone?: string;
  village_lgd_code?: string;
  rch_ref_id?: string;
  lmp_date?: string;
  edd_date?: string;
  gestational_week?: number;
  hb_g_dl?: number;
  anc_weight_kg?: number;
  ifa_compliant?: boolean;
}

export interface AdolescentRegisterRequest {
  full_name: string;
  guardian_name?: string;
  dob: string;
  guardian_phone?: string;
  village_lgd_code?: string;
  school_going_flag?: boolean;
}

export interface AdolescentAssessmentCreateRequest {
  assessed_date?: string;
  weight_kg: number;
  height_cm: number;
  hb_g_dl?: number;
  ifa_tablets_given?: number;
  school_going_flag?: boolean;
}

export interface AdolescentAssessmentResponse {
  assessment_id: string;
  pseudonym_id: string;
  awc_id: string;
  assessed_date: string;
  weight_kg: number;
  height_cm: number;
  bmi: number;
  hb_g_dl?: number | null;
  ifa_tablets_given: number;
  school_going_flag: boolean;
  severe_anaemia_flag: boolean;
  recorded_by: string;
  created_at: string;
}

export interface AwwRegistrationRequestItem {
  request_id: string;
  account_id?: string | null;
  awc_id: string;
  category: string;
  beneficiary_name: string;
  guardian_name?: string | null;
  phone: string;
  phone_last4: string;
  payload_json: Record<string, unknown>;
  status: string;
  review_notes?: string | null;
  created_pseudonym_id?: string | null;
  created_at: string;
  reviewed_at?: string | null;
}

export interface MoveToLactatingResponse {
  mother_pseudonym_id: string;
  beneficiary_type: string;
  lactating_since: string;
  baby_pseudonym_id?: string | null;
  maternal_status: string;
}

export interface MigrateBeneficiaryResponse {
  pseudonym_id: string;
  direction: "OUT" | "IN";
  awc_id: string;
  migration_status: string;
}

export interface CategoryChangeItem {
  pseudonym_id: string;
  awc_id: string;
  dob: string;
  age_months: number;
  current_band: string;
  upcoming_band: string;
  days_to_transition: number;
}

export interface TenureRecordItem {
  pseudonym_id: string;
  awc_id: string;
  beneficiary_type: string;
  status: string;
  migration_status: string;
  dob: string;
  age_months: number;
  reason: string;
}

export type StockItemType = "RUTF" | "IFA" | "THR" | "F75_F100" | "ORS_ZINC";

export interface StockLedgerEntryResponse {
  entry_id: string;
  scope_type: string;
  scope_id: string;
  item_type: StockItemType | string;
  txn_type: string;
  delta_units: number;
  balance_after: number;
  ref_handover_id?: string | null;
  batch_id?: string | null;
  notes?: string | null;
  recorded_by: string;
  recorded_at: string;
}

export interface StockCountResponse {
  entry: StockLedgerEntryResponse;
  prior_balance: number;
  discrepancy: number;
  warning?: string | null;
}

export interface StockOrderResponse {
  order_id: string;
  scope_type: string;
  scope_id: string;
  item_type: StockItemType | string;
  requested_qty: number;
  received_qty: number;
  status: "ORDERED" | "PARTIAL" | "RECEIVED" | string;
  ordered_by: string;
  received_by?: string | null;
  notes?: string | null;
  ordered_at: string;
  received_at?: string | null;
  short_qty: number;
  warning?: string | null;
}

export interface LowStockAlert {
  item_type: string;
  display_name?: string | null;
  balance: number;
  threshold: number;
}

export interface StockSummaryResponse {
  scope_type: string;
  scope_id: string;
  scope_name?: string | null;
  balances: Record<string, number>;
  low_stock_alerts: LowStockAlert[];
  recent_entries: StockLedgerEntryResponse[];
  open_orders: StockOrderResponse[];
}

export interface HouseholdMemberSummary {
  link_id: string;
  pseudonym_id: string;
  relation: string;
  category: string;
  full_name?: string | null;
  awc_id?: string | null;
  awc_name?: string | null;
  worker_name?: string | null;
  worker_role?: string | null;
  dob?: string | null;
  sex?: string | null;
  qr_payload?: string | null;
}

export interface BeneficiaryAuthResponse {
  access_token: string;
  token_type: "bearer";
  expires_in: number;
  account_id: string;
  phone_last4: string;
  mobile_phone?: string | null;
  preferred_locale: string;
  sms_prefs: Record<string, boolean>;
  members: HouseholdMemberSummary[];
}

export interface BeneficiaryProfileResponse {
  account_id: string;
  phone_last4: string;
  mobile_phone?: string | null;
  preferred_locale: string;
  sms_prefs: Record<string, boolean>;
  members: HouseholdMemberSummary[];
  member_count: number;
  max_members: number;
  primary_awc_id?: string | null;
  primary_awc_name?: string | null;
  primary_worker_name?: string | null;
}

export interface MemberDashboardCard {
  pseudonym_id: string;
  full_name: string;
  awc_id: string;
  awc_name?: string | null;
  worker_name?: string | null;
  worker_role?: string | null;
  category: string;
  relation: string;
  dob: string;
  sex: string;
  qr_payload?: string | null;
  latest_measurement?: Record<string, unknown> | null;
  recent_measurements?: Array<Record<string, unknown>>;
  recent_cases: Array<Record<string, unknown>>;
  post_discharge_tasks: Array<Record<string, unknown>>;
  recent_handovers: Array<Record<string, unknown>>;
  maternal_profile?: Record<string, unknown> | null;
  recent_anc_visits: Array<Record<string, unknown>>;
  birth_records: Array<Record<string, unknown>>;
  daily_track_summary?: Record<string, number> | null;
  latest_adolescent_assessment?: Record<string, unknown> | null;
}

export interface BeneficiaryDashboardResponse {
  account_id: string;
  member_count: number;
  members: MemberDashboardCard[];
}

export interface OtpChallengeResponse {
  otp_sent: boolean;
  expires_in_seconds: number;
  debug_otp?: string | null;
}

export interface FamilyRegistrationResponse {
  request_id: string;
  account_id?: string | null;
  awc_id: string;
  category: string;
  phone_last4: string;
  status: string;
  review_notes?: string | null;
  created_pseudonym_id?: string | null;
  created_at: string;
  reviewed_at?: string | null;
}

export interface NomineeResponse {
  nominee_id: string;
  account_id: string;
  pseudonym_id?: string | null;
  nominee_name: string;
  nominee_phone_last4: string;
  relation: string;
  verified_at?: string | null;
  is_active: boolean;
  created_at: string;
}

export interface KycStatusResponse {
  account_id: string;
  id_type?: string | null;
  id_last4?: string | null;
  ekyc_verified_at?: string | null;
  frs_media_id?: string | null;
  frs_enrolled_at?: string | null;
  biometric_consent_given: boolean;
  nominees: NomineeResponse[];
}

export interface GrievanceTicketResponse {
  ticket_id: string;
  account_id?: string | null;
  pseudonym_id?: string | null;
  awc_id: string;
  sector_id?: string | null;
  category: string;
  description: string;
  photo_media_id?: string | null;
  sms_updates: boolean;
  status: "OPEN" | "IN_PROGRESS" | "RESOLVED" | string;
  assigned_to_user_id?: string | null;
  resolution_notes?: string | null;
  timeline_json: Array<Record<string, unknown>>;
  created_at: string;
  resolved_at?: string | null;
}

export interface SupervisionVisitResponse {
  visit_id: string;
  awc_id: string;
  sector_id?: string | null;
  block_id?: string | null;
  inspector_user_id: string;
  inspector_role: string;
  visited_at: string;
  checklist_json: Record<string, boolean>;
  score_pct: number;
  audit_remeasures_json?: Array<Record<string, unknown>> | null;
  photo_media_id?: string | null;
  gps_lat?: number | null;
  gps_lon?: number | null;
  notes?: string | null;
  created_at: string;
}

export interface CentreWorkerItem {
  user_id: string;
  full_name?: string | null;
  role: string;
  awc_id?: string | null;
  village_lgd_code?: string | null;
}

export interface WorkerTaskResponse {
  task_id: string;
  awc_id: string;
  from_user_id: string;
  from_role: string;
  to_user_id?: string | null;
  to_role: string;
  case_id?: string | null;
  note_text: string;
  due_date?: string | null;
  done: boolean;
  done_by?: string | null;
  done_at?: string | null;
  created_at: string;
}

export interface FraudAlertItem {
  alert_id: string;
  handover_id?: string | null;
  aww_user_id: string;
  pseudonym_id?: string | null;
  awc_id: string;
  indicator_code: string;
  severity: string;
  details_json?: Record<string, unknown> | null;
  status: string;
  resolved_by?: string | null;
  resolution_how?: string | null;
  resolution_note?: string | null;
  photo_object_id?: string | null;
  created_at: string;
  resolved_at?: string | null;
}

export interface CentreScorecardItem {
  awc_id: string;
  sector_id: string;
  block_id: string;
  month: string;
  measured_count: number;
  valid_count: number;
  flagged_count: number;
  sam_count: number;
  mam_count: number;
  open_cases: number;
  referred_cases: number;
  in_nrc_cases: number;
  discharged_cases: number;
  closed_cases: number;
  total_handovers: number;
  confirmed_count: number;
  disputed_count: number;
  flagged_for_review_count: number;
  fallback_completed_count: number;
  quality_score: number;
  visited_this_month: boolean;
  last_visit_score_pct?: number | null;
  open_grievances_count: number;
  open_fraud_alerts_count: number;
  trend: Array<{
    month: string;
    measured_count: number;
    confirmed_rations: number;
    sam_count: number;
  }>;
}

export interface ActiveOtpItem {
  purpose: string;
  code: string;
  requested_by: string;
  expires_at: string;
}
