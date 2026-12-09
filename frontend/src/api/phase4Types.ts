export type CdpoWatchActionType =
  | "ISSUE_NOTICE"
  | "APPROVE_RATION_OVERRIDE"
  | "ASSIGN_RELIEF_WORKER"
  | "ROUTE_TO_NRC_MO"
  | "PAUSE_AUTO_ROUTING";

export interface CdpoBlockSummary {
  total_awcs: number;
  active_awcs: number;
  active_aww: number;
  active_asha: number;
  active_supervisors: number;
  open_sam_nrc_cases: number;
  open_fraud_alerts: number;
  open_grievances: number;
  pending_pli_incentives: number;
  recent_watch_actions: number;
}

export interface CdpoWatchAction {
  action_id: string;
  block_id: string;
  awc_id: string | null;
  case_id: string | null;
  handover_id: string | null;
  target_user_id: string | null;
  action_type: CdpoWatchActionType;
  reason: string;
  metadata_json: Record<string, unknown>;
  actor_user_id: string;
  created_at: string;
}

export interface CdpoWatchListItem {
  awc_id: string;
  awc_name: string;
  risk_tags: string[];
  recent_watch_actions: CdpoWatchAction[];
}

export interface CdpoWatchActionCreate {
  action_type: CdpoWatchActionType;
  reason: string;
  awc_id?: string | null;
  case_id?: string | null;
  handover_id?: string | null;
  target_user_id?: string | null;
  paused_until?: string | null;
}

export interface IncentiveApprovalItem {
  approval_id: string;
  cycle_month: string;
  block_id: string;
  awc_id: string;
  worker_user_id: string;
  worker_name: string | null;
  worker_role: "AWW" | "ASHA";
  growth_coverage_pct: number;
  home_visit_pct: number;
  eligible: boolean;
  amount_inr: number;
  status: "PENDING" | "APPROVED" | "HELD";
  approved_by: string | null;
  approved_at: string | null;
  notes: string | null;
}

export interface IncentiveDecisionInput {
  status: "APPROVED" | "HELD";
  notes?: string | null;
}

export interface AwcDirectoryItem {
  awc_id: string;
  awc_name: string;
  village_lgd_code: string;
  sector_id: string;
  block_id: string;
  phc_id: string | null;
  district_id: string;
  is_active: boolean;
  active_staff_count?: number;
  created_by?: string | null;
  created_at?: string;
  updated_at?: string;
}

export interface AwcCreateInput {
  awc_id: string;
  awc_name: string;
  village_lgd_code: string;
  sector_id: string;
  phc_id?: string | null;
}

export interface AwcUpdateInput {
  awc_name?: string | null;
  sector_id?: string | null;
  phc_id?: string | null;
  village_lgd_code?: string | null;
  is_active?: boolean | null;
}

export interface CdpoStaffItem {
  user_id: string;
  full_name: string | null;
  mobile: string | null;
  role: "AWW" | "ASHA" | "SUPERVISOR";
  awc_id: string | null;
  village_lgd_code: string | null;
  sector_id: string | null;
  block_id: string | null;
  district_id: string | null;
  is_active: boolean;
}

export interface CdpoStaffCreateInput {
  user_id: string;
  role: "AWW" | "ASHA" | "SUPERVISOR";
  mobile: string;
  full_name?: string | null;
  awc_id?: string | null;
  village_lgd_code?: string | null;
  sector_id?: string | null;
  phc_id?: string | null;
  initial_mpin: string;
}

export interface CdpoStaffUpdateInput {
  awc_id?: string | null;
  village_lgd_code?: string | null;
  sector_id?: string | null;
  full_name?: string | null;
  mobile?: string | null;
  is_active?: boolean | null;
}

export interface CdpoVisitLogItem {
  visit_id: string;
  awc_id: string;
  inspector_user_id: string;
  inspector_name: string | null;
  inspector_role: string;
  visited_at: string;
  score_pct: number;
}

export interface CdpoSyncBatchItem {
  batch_id: string;
  source_type: string;
  total_rows: number;
  new_rows: number;
  skipped_duplicates: number;
  routed_quality_guardian: number;
  routed_splink: number;
  created_at: string;
  awc_id: string | null;
  block_id: string | null;
}

export interface CdpoSyncEventItem {
  event_id?: string;
  client_event_id?: string;
  user_id?: string;
  actor_user_id?: string;
  awc_id?: string;
  event_type?: string;
  status?: string;
  result?: string;
  error_code?: string;
  retryable?: string | boolean;
  created_at?: string;
  received_at?: string;
}

export interface CdpoSyncLogsResponse {
  total_events: number;
  conflict_count: number;
  retryable_count: number;
  recent_batches: CdpoSyncBatchItem[];
  recent_events: CdpoSyncEventItem[];
}

export interface SecurityIncidentItem {
  incident_id: string;
  district_id: string;
  incident_type: "AUDIT_HASH_TAMPER" | "UNAUTHORIZED_ACCESS" | "DATA_INTEGRITY";
  audit_seq_id: number | null;
  expected_hash: string | null;
  actual_hash: string | null;
  severity: string;
  status: "OPEN" | "INVESTIGATING" | "RESOLVED";
  exports_frozen: boolean;
  reported_by: string;
  notes: string | null;
  resolution_notes: string | null;
  resolved_by: string | null;
  created_at: string;
  resolved_at: string | null;
}

export interface SecurityIncidentsResponse {
  incidents: SecurityIncidentItem[];
  exports_frozen: boolean;
}

export interface SecurityIncidentCreateInput {
  incident_type: SecurityIncidentItem["incident_type"];
  audit_seq_id?: number | null;
  expected_hash?: string | null;
  actual_hash?: string | null;
  severity?: string;
  exports_frozen?: boolean;
  notes?: string | null;
}

export interface SecurityIncidentUpdateInput {
  status?: SecurityIncidentItem["status"];
  exports_frozen?: boolean;
  notes?: string | null;
  resolution_notes?: string | null;
}

export interface UipScheduleDefault {
  vaccine_code: string;
  dose_number: number;
  milestone: string;
}

export interface ImmunizationRecordItem {
  immunization_id: string;
  pseudonym_id: string;
  awc_id: string;
  vaccine_code: string;
  dose_number: number;
  due_date: string;
  administered_date: string | null;
  status: "DUE" | "ADMINISTERED" | "MISSED" | "CONTRAINDICATED";
  facility_or_awc_id: string | null;
  batch_number: string | null;
  source: "MANUAL" | "FHIR_RCH" | "UWIN";
  recorded_by: string | null;
  recorded_role: string | null;
  notes: string | null;
  is_overdue: boolean;
}

export interface BeneficiaryImmunizationsResponse {
  pseudonym_id: string;
  records: ImmunizationRecordItem[];
  summary: {
    administered: number;
    due: number;
    overdue: number;
  };
}

export type DueImmunizationItem = ImmunizationRecordItem;

export interface ImmunizationUpsertInput {
  pseudonym_id: string;
  vaccine_code:
    | "BCG"
    | "OPV_0"
    | "HEP_B_BIRTH"
    | "OPV_1"
    | "PENTA_1"
    | "ROTA_1"
    | "IPV_1"
    | "PENTA_2"
    | "ROTA_2"
    | "PENTA_3"
    | "IPV_2"
    | "MR_1"
    | "MR_2"
    | "DPT_BOOSTER"
    | "TD_1"
    | "TD_2";
  dose_number?: number;
  due_date?: string | null;
  status: "ADMINISTERED" | "MISSED" | "CONTRAINDICATED" | "DUE";
  administered_date?: string | null;
  batch_number?: string | null;
  facility_or_awc_id?: string | null;
  notes?: string | null;
}

export type MaternalExitOutcome = "MISCARRIAGE" | "STILLBIRTH" | "MATERNAL_DEATH";

export interface MaternalExitInput {
  outcome: MaternalExitOutcome;
  event_date: string;
  outcome_notes?: string | null;
}

export interface MaternalExitResponse {
  mother_pseudonym_id: string;
  status: MaternalExitOutcome;
  event_date: string;
  delivery_date: string | null;
  miscarriage_date: string | null;
  beneficiary_status: string;
  cancelled_followups: number;
}

export interface AccountabilityKpisResponse {
  window_days: number;
  scope_level: string;
  computed_at: string;
  total_cases: number;
  acknowledged_count: number;
  ack_rate_pct: number;
  avg_time_to_action_hours: number;
  median_time_to_action_hours: number;
  referred_total: number;
  arrivals_verified: number;
  referral_arrival_rate_pct: number;
  overdue_unacted_count: number;
  sla_escalation_compliance_pct: number;
}

export interface SystemValidationReportResponse {
  available: boolean;
  generated_at?: string;
  detail?: string;
  ingestion?: {
    valid_ingestion_rate_pct: number;
    malformed_isolation_rate_pct: number;
  };
  deduplication?: {
    duplicate_precision_pct: number;
    duplicate_recall_pct: number;
  };
  clinical_early_warning?: {
    risk_sensitivity_pct: number;
    false_positive_rate_pct: number;
    avg_early_warning_lead_time_days: number;
    avg_alert_latency_ms: number;
    p95_alert_latency_ms: number;
  };
}

export interface MaternalRiskWatch {
  has_maternal_risk: boolean;
  maternal_anaemia_flag: boolean;
  maternal_flags: string[];
  watch_badge: string | null;
  shap_reason: string | null;
}

export interface HbncScheduleItem {
  day: number;
  due_date: string;
  status: "COMPLETED" | "DUE" | "OVERDUE" | "UPCOMING";
}

export interface MaternalTimelineResponse {
  mother_pseudonym_id: string;
  display_label: string;
  awc_id: string;
  block_id: string;
  stage_1_pregnancy_care: {
    gestational_week: number | null;
    lmp_date: string | null;
    edd_date: string | null;
    hb_g_dl: number | null;
    hb_status: "GREEN" | "AMBER" | "RED" | "UNKNOWN";
    poor_weight_gain: boolean;
    ifa_compliant: boolean | null;
    thr_handover_count: number;
    thr_handover_dates: string[];
    missed_anc_alert: {
      active: boolean;
      case_id: string | null;
      days_since_last_anc: number;
      threshold_days: number;
    };
  };
  stage_2_pre_delivery_watch: {
    delivery_due_soon: boolean;
    days_to_edd: number | null;
    high_risk_delivery_prep: boolean;
    prep_actions: {
      institutional_delivery_plan: boolean;
      ambulance_108_readiness: boolean;
    };
  };
  stage_3_delivery_bridge: {
    delivered: boolean;
    delivery_date: string | null;
    birth_weight_kg: number | null;
    gestational_age_weeks: number | null;
    hospital_id: string | null;
    child_pseudonym_id: string | null;
    day1_classification: string | null;
  };
  stage_4_postpartum_joint: {
    postpartum_day: number | null;
    in_hbnc_window: boolean;
    hbnc_schedule: HbncScheduleItem[];
    muac_blocked_under_6m: boolean;
    baby_feeding_difficulty: boolean;
    baby_oedema_grade: string;
    baby_latest_weight_kg: number | null;
    lactating_thr_handover_count: number;
    postpartum_ifa_calcium_status: string;
    transitioned_to_0_59m_growth: boolean;
  };
}

export type DoNowLayer = "PROTOCOL" | "AI_BARRIER";

export interface DoNowChecklistItem {
  id: string;
  layer: DoNowLayer;
  badge_label: string;
  title: string;
  instruction: string;
  priority: "HIGH" | "MEDIUM";
  completed: boolean;
}

export interface DoNowChecklistResponse {
  pseudonym_id: string;
  case_id: string | null;
  condition_summary: string;
  dropout_risk_pct: number | null;
  items: DoNowChecklistItem[];
}
