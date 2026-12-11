import type {
  AccountabilityKpisResponse,
  AwcCreateInput,
  AwcDirectoryItem,
  AwcUpdateInput,
  BeneficiaryImmunizationsResponse,
  CdpoBlockSummary,
  CdpoStaffCreateInput,
  CdpoStaffItem,
  CdpoStaffUpdateInput,
  CdpoSyncLogsResponse,
  CdpoVisitLogItem,
  CdpoWatchAction,
  CdpoWatchActionCreate,
  CdpoWatchListItem,
  DoNowChecklistResponse,
  ImmunizationRecordItem,
  ImmunizationUpsertInput,
  IncentiveApprovalItem,
  MaternalExitInput,
  MaternalExitResponse,
  MaternalTimelineResponse,
  SecurityIncidentCreateInput,
  SecurityIncidentItem,
  SecurityIncidentsResponse,
  SecurityIncidentUpdateInput,
  SystemValidationReportResponse,
  UipScheduleDefault,
} from "../phase4Types";

type JsonRecord = Record<string, unknown>;

const now = new Date();
const today = now.toISOString().slice(0, 10);
const currentMonth = today.slice(0, 7);
const yesterday = new Date(now.getTime() - 86_400_000).toISOString().slice(0, 10);
const nextWeek = new Date(now.getTime() + 7 * 86_400_000).toISOString().slice(0, 10);

const awcs: AwcDirectoryItem[] = [
  {
    awc_id: "AWC-GDC-001",
    awc_name: "Aheri Central AWC",
    village_lgd_code: "538401",
    sector_id: "GDC-SEC-01",
    block_id: "BLK-GDC-01",
    phc_id: "PHC-GDC-01",
    district_id: "GDC",
    is_active: true,
    active_staff_count: 4,
  },
  {
    awc_id: "AWC-GDC-002",
    awc_name: "Aheri Pada AWC",
    village_lgd_code: "538402",
    sector_id: "GDC-SEC-01",
    block_id: "BLK-GDC-01",
    phc_id: "PHC-GDC-01",
    district_id: "GDC",
    is_active: true,
    active_staff_count: 3,
  },
  {
    awc_id: "AWC-GDC-003",
    awc_name: "Mulchera AWC",
    village_lgd_code: "538403",
    sector_id: "GDC-SEC-02",
    block_id: "BLK-GDC-01",
    phc_id: "PHC-GDC-02",
    district_id: "GDC",
    is_active: true,
    active_staff_count: 2,
  },
];

const staff: CdpoStaffItem[] = [
  {
    user_id: "demo-aww-01",
    full_name: "Savita Madavi",
    mobile: "9876500001",
    role: "AWW",
    awc_id: "AWC-GDC-001",
    village_lgd_code: "538401",
    sector_id: "GDC-SEC-01",
    block_id: "BLK-GDC-01",
    district_id: "GDC",
    is_active: true,
  },
  {
    user_id: "demo-asha-01",
    full_name: "Lata Atram",
    mobile: "9876500002",
    role: "ASHA",
    awc_id: "AWC-GDC-002",
    village_lgd_code: "538402",
    sector_id: "GDC-SEC-01",
    block_id: "BLK-GDC-01",
    district_id: "GDC",
    is_active: true,
  },
  {
    user_id: "demo-sup-01",
    full_name: "Ramesh Meshram",
    mobile: "9876500003",
    role: "SUPERVISOR",
    awc_id: "AWC-GDC-003",
    village_lgd_code: "538403",
    sector_id: "GDC-SEC-02",
    block_id: "BLK-GDC-01",
    district_id: "GDC",
    is_active: true,
  },
];

const watchActions: CdpoWatchAction[] = [
  {
    action_id: "PH4-WATCH-AWC-002",
    block_id: "BLK-GDC-01",
    awc_id: "AWC-GDC-002",
    case_id: null,
    handover_id: null,
    target_user_id: null,
    action_type: "ISSUE_NOTICE",
    reason: "Delayed growth monitoring coverage requires a corrective notice.",
    metadata_json: {},
    actor_user_id: "demo-cdpo-01",
    created_at: now.toISOString(),
  },
];

const incentives: IncentiveApprovalItem[] = [
  {
    approval_id: "PH4-PLI-DEMO-AWW",
    cycle_month: currentMonth,
    block_id: "BLK-GDC-01",
    awc_id: "AWC-GDC-001",
    worker_user_id: "demo-aww-01",
    worker_name: "Savita Madavi",
    worker_role: "AWW",
    growth_coverage_pct: 88,
    home_visit_pct: 72,
    eligible: true,
    amount_inr: 500,
    status: "APPROVED",
    approved_by: "demo-cdpo-01",
    approved_at: now.toISOString(),
    notes: "Performance targets met.",
  },
  {
    approval_id: "PH4-PLI-DEMO-ASHA",
    cycle_month: currentMonth,
    block_id: "BLK-GDC-01",
    awc_id: "AWC-GDC-002",
    worker_user_id: "demo-asha-01",
    worker_name: "Lata Atram",
    worker_role: "ASHA",
    growth_coverage_pct: 82,
    home_visit_pct: 54,
    eligible: false,
    amount_inr: 250,
    status: "PENDING",
    approved_by: null,
    approved_at: null,
    notes: null,
  },
];

const incidents: SecurityIncidentItem[] = [
  {
    incident_id: "PH4-INCIDENT-DATA-INTEGRITY-RESOLVED",
    district_id: "GDC",
    incident_type: "DATA_INTEGRITY",
    audit_seq_id: null,
    expected_hash: null,
    actual_hash: null,
    severity: "HIGH",
    status: "RESOLVED",
    exports_frozen: false,
    reported_by: "demo-dpo-01",
    notes: "Historical checksum mismatch was reviewed.",
    resolution_notes: "Source batch was reconciled and integrity verified.",
    resolved_by: "demo-dpo-01",
    created_at: new Date(now.getTime() - 30 * 86_400_000).toISOString(),
    resolved_at: new Date(now.getTime() - 25 * 86_400_000).toISOString(),
  },
  {
    incident_id: "PH4-INCIDENT-ACCESS-REVIEW",
    district_id: "GDC",
    incident_type: "UNAUTHORIZED_ACCESS",
    audit_seq_id: null,
    expected_hash: null,
    actual_hash: null,
    severity: "HIGH",
    status: "INVESTIGATING",
    exports_frozen: false,
    reported_by: "demo-dpo-01",
    notes: "Review of a flagged access event is in progress.",
    resolution_notes: null,
    resolved_by: null,
    created_at: new Date(now.getTime() - 86_400_000).toISOString(),
    resolved_at: null,
  },
];

const scheduleDefaults: UipScheduleDefault[] = [
  ...["BCG", "OPV_0", "HEP_B_BIRTH"].map((vaccine_code) => ({
    vaccine_code,
    dose_number: 1,
    milestone: "birth",
  })),
  ...["OPV_1", "PENTA_1", "ROTA_1", "IPV_1"].map((vaccine_code) => ({
    vaccine_code,
    dose_number: 1,
    milestone: "6 weeks",
  })),
  ...["PENTA_2", "ROTA_2"].map((vaccine_code) => ({
    vaccine_code,
    dose_number: 2,
    milestone: "10 weeks",
  })),
  ...["PENTA_3", "IPV_2"].map((vaccine_code) => ({
    vaccine_code,
    dose_number: vaccine_code === "IPV_2" ? 2 : 3,
    milestone: "14 weeks",
  })),
  { vaccine_code: "MR_1", dose_number: 1, milestone: "9 months" },
  { vaccine_code: "MR_2", dose_number: 2, milestone: "16–24 months" },
  { vaccine_code: "DPT_BOOSTER", dose_number: 1, milestone: "16–24 months" },
  { vaccine_code: "TD_1", dose_number: 1, milestone: "pregnancy" },
  { vaccine_code: "TD_2", dose_number: 2, milestone: "4 weeks after TD_1" },
];

const immunizationRecords: ImmunizationRecordItem[] = [
  makeImmunization("BEN-GDC-CH-001", "AWC-GDC-001", "BCG", 1, "ADMINISTERED", yesterday, yesterday),
  makeImmunization("BEN-GDC-CH-001", "AWC-GDC-001", "OPV_0", 1, "ADMINISTERED", yesterday, yesterday),
  makeImmunization("BEN-GDC-CH-001", "AWC-GDC-001", "PENTA_1", 1, "ADMINISTERED", yesterday, yesterday),
  makeImmunization("BEN-GDC-CH-001", "AWC-GDC-001", "PENTA_2", 2, "DUE", nextWeek, null),
  makeImmunization("BEN-GDC-CH-001", "AWC-GDC-001", "PENTA_3", 3, "DUE", yesterday, null),
  makeImmunization("BEN-GDC-CH-001", "AWC-GDC-001", "MR_1", 1, "ADMINISTERED", yesterday, yesterday),
  makeImmunization("BEN-GDC-CH-002", "AWC-GDC-001", "BCG", 1, "ADMINISTERED", yesterday, yesterday),
  makeImmunization("BEN-GDC-CH-002", "AWC-GDC-001", "OPV_0", 1, "ADMINISTERED", yesterday, yesterday),
  makeImmunization("BEN-GDC-CH-002", "AWC-GDC-001", "PENTA_1", 1, "ADMINISTERED", yesterday, yesterday),
  makeImmunization("BEN-GDC-CH-002", "AWC-GDC-001", "PENTA_2", 2, "DUE", nextWeek, null),
  makeImmunization("BEN-GDC-CH-002", "AWC-GDC-001", "PENTA_3", 3, "DUE", nextWeek, null),
  makeImmunization("BEN-GDC-CH-002", "AWC-GDC-001", "MR_1", 1, "DUE", nextWeek, null),
  makeImmunization("BEN-GDC-CH-003", "AWC-GDC-001", "BCG", 1, "ADMINISTERED", yesterday, yesterday),
  makeImmunization("BEN-GDC-CH-003", "AWC-GDC-001", "OPV_0", 1, "ADMINISTERED", yesterday, yesterday),
  makeImmunization("BEN-GDC-CH-003", "AWC-GDC-001", "PENTA_1", 1, "ADMINISTERED", yesterday, yesterday),
  makeImmunization("BEN-GDC-CH-003", "AWC-GDC-001", "PENTA_2", 2, "DUE", yesterday, null),
  makeImmunization("BEN-GDC-CH-003", "AWC-GDC-001", "PENTA_3", 3, "DUE", nextWeek, null),
  makeImmunization("BEN-GDC-CH-003", "AWC-GDC-001", "MR_1", 1, "DUE", nextWeek, null),
  makeImmunization("BEN-GDC-MAT-001", "AWC-GDC-002", "TD_1", 1, "ADMINISTERED", yesterday, yesterday),
  makeImmunization("BEN-GDC-MAT-001", "AWC-GDC-002", "TD_2", 2, "DUE", nextWeek, null),
];

const visitLogs: CdpoVisitLogItem[] = [
  {
    visit_id: "PH4-VISIT-001",
    awc_id: "AWC-GDC-002",
    inspector_user_id: "demo-sup-01",
    inspector_name: "Ramesh Meshram",
    inspector_role: "SUPERVISOR",
    visited_at: now.toISOString(),
    score_pct: 68,
  },
];

const syncLogs: CdpoSyncLogsResponse = {
  total_events: 124,
  conflict_count: 2,
  retryable_count: 3,
  recent_batches: [
    {
      batch_id: "BATCH-GDC-001",
      source_type: "POSHAN_EXPORT",
      total_rows: 48,
      new_rows: 46,
      skipped_duplicates: 2,
      routed_quality_guardian: 1,
      routed_splink: 0,
      created_at: now.toISOString(),
      awc_id: "AWC-GDC-001",
      block_id: "BLK-GDC-01",
    },
  ],
  recent_events: [
    {
      event_id: "SYNC-EVENT-001",
      user_id: "demo-aww-01",
      awc_id: "AWC-GDC-001",
      event_type: "MEASUREMENT",
      status: "CONFLICT",
      error_code: "VERSION_CONFLICT",
      retryable: false,
      received_at: now.toISOString(),
    },
  ],
};

const maternalExits = new Map<string, MaternalExitResponse>();
const staffMpinResetCounts = new Map<string, number>();
let nextId = 1;

function makeImmunization(
  pseudonym_id: string,
  awc_id: string,
  vaccine_code: string,
  dose_number: number,
  status: ImmunizationRecordItem["status"],
  due_date: string,
  administered_date: string | null,
): ImmunizationRecordItem {
  return {
    immunization_id: `PH4-IMM-${pseudonym_id}-${vaccine_code}`,
    pseudonym_id,
    awc_id,
    vaccine_code,
    dose_number,
    due_date,
    administered_date,
    status,
    facility_or_awc_id: awc_id,
    batch_number: status === "ADMINISTERED" ? "GDC-DEMO-24" : null,
    source: "MANUAL",
    recorded_by: "demo-aww-01",
    recorded_role: "AWW",
    notes: null,
    is_overdue: status === "DUE" && due_date < today,
  };
}

function asRecord(value: unknown): JsonRecord {
  if (typeof value === "string") {
    try {
      const parsed: unknown = JSON.parse(value);
      return parsed !== null && typeof parsed === "object" ? (parsed as JsonRecord) : {};
    } catch {
      return {};
    }
  }
  return value !== null && typeof value === "object" ? (value as JsonRecord) : {};
}

function queryParams(query: string): URLSearchParams {
  return new URLSearchParams(query.startsWith("?") ? query.slice(1) : query);
}

function queryMatches(query: URLSearchParams, key: string, value: string): boolean {
  const requested = query.get(key);
  return requested === null || requested === value;
}

function currentFreezeState(): boolean {
  return incidents.some((incident) => incident.status !== "RESOLVED" && incident.exports_frozen);
}

function ensureIncentives(month: string): void {
  if (incentives.some((item) => item.cycle_month === month)) return;
  for (const worker of staff.filter((item) => item.is_active && (item.role === "AWW" || item.role === "ASHA"))) {
    incentives.push({
      approval_id: `PH4-PLI-${month}-${worker.user_id}`,
      cycle_month: month,
      block_id: "BLK-GDC-01",
      awc_id: worker.awc_id ?? "AWC-GDC-001",
      worker_user_id: worker.user_id,
      worker_name: worker.full_name,
      worker_role: worker.role as "AWW" | "ASHA",
      growth_coverage_pct: 86,
      home_visit_pct: 68,
      eligible: true,
      amount_inr: worker.role === "AWW" ? 500 : 250,
      status: "PENDING",
      approved_by: null,
      approved_at: null,
      notes: null,
    });
  }
}

export function handlePhase4Mock(
  method: string,
  path: string,
  body: unknown,
  query: string,
): unknown | undefined {
  const m = method.toUpperCase();
  const params = queryParams(query);
  const data = asRecord(body);
  const cdpoPrefix = "/api/v1/cdpo";

  if (m === "GET" && path === `${cdpoPrefix}/block-summary`) {
    const result: CdpoBlockSummary = {
      total_awcs: awcs.length,
      active_awcs: awcs.filter((item) => item.is_active).length,
      active_aww: staff.filter((item) => item.role === "AWW" && item.is_active).length,
      active_asha: staff.filter((item) => item.role === "ASHA" && item.is_active).length,
      active_supervisors: staff.filter((item) => item.role === "SUPERVISOR" && item.is_active).length,
      open_sam_nrc_cases: 4,
      open_fraud_alerts: 2,
      open_grievances: 3,
      pending_pli_incentives: incentives.filter((item) => item.status === "PENDING").length,
      recent_watch_actions: watchActions.length,
    };
    return result;
  }
  if (m === "GET" && path === `${cdpoPrefix}/watch-list`) {
    const result: CdpoWatchListItem[] = [
      {
        awc_id: "AWC-GDC-002",
        awc_name: "Aheri Pada AWC",
        risk_tags: ["LOW_SUPERVISION_SCORE", "OPEN_FRAUD_ALERT"],
        recent_watch_actions: watchActions.filter((item) => item.awc_id === "AWC-GDC-002"),
      },
      {
        awc_id: "AWC-GDC-003",
        awc_name: "Mulchera AWC",
        risk_tags: ["OVERDUE_ESCALATED_CASE"],
        recent_watch_actions: watchActions.filter((item) => item.awc_id === "AWC-GDC-003"),
      },
    ];
    return result;
  }
  if (path === `${cdpoPrefix}/watch-actions` && m === "GET") {
    const daysParam = Number(params.get("days") ?? "0");
    const cutoffMs = daysParam > 0 ? Date.now() - daysParam * 86_400_000 : 0;
    return watchActions
      .filter((action) => queryMatches(params, "awc_id", action.awc_id ?? ""))
      .filter((action) => queryMatches(params, "action_type", action.action_type))
      .filter((action) => !cutoffMs || new Date(action.created_at).getTime() >= cutoffMs)
      .sort((left, right) => right.created_at.localeCompare(left.created_at));
  }
  if (path === `${cdpoPrefix}/watch-actions` && m === "POST") {
    const input = data as unknown as CdpoWatchActionCreate;
    const action: CdpoWatchAction = {
      action_id: `PH4-WATCH-${nextId++}`,
      block_id: "BLK-GDC-01",
      awc_id: input.awc_id ?? null,
      case_id: input.case_id ?? null,
      handover_id: input.handover_id ?? null,
      target_user_id: input.target_user_id ?? null,
      action_type: input.action_type,
      reason: input.reason,
      metadata_json: input.paused_until ? { paused_until: input.paused_until } : {},
      actor_user_id: "demo-cdpo-01",
      created_at: new Date().toISOString(),
    };
    watchActions.unshift(action);
    return action;
  }
  if (path === `${cdpoPrefix}/incentives/compute` && m === "POST") {
    const month = params.get("month") ?? currentMonth;
    ensureIncentives(month);
    return { cycle_month: month, computed_workers: staff.filter((item) => item.is_active).length };
  }
  if (path === `${cdpoPrefix}/incentives` && m === "GET") {
    const month = params.get("month") ?? currentMonth;
    ensureIncentives(month);
    return incentives
      .filter((item) => item.cycle_month === month)
      .filter((item) => queryMatches(params, "status", item.status));
  }
  const decisionMatch = path.match(/^\/api\/v1\/cdpo\/incentives\/([^/]+)\/decision$/);
  if (decisionMatch && m === "POST") {
    const item = incentives.find((approval) => approval.approval_id === decodeURIComponent(decisionMatch[1]));
    if (!item) return undefined;
    item.status = data.status as IncentiveApprovalItem["status"];
    item.approved_by = "demo-cdpo-01";
    item.approved_at = new Date().toISOString();
    item.notes = typeof data.notes === "string" ? data.notes : null;
    return item;
  }
  if (path === `${cdpoPrefix}/awcs` && m === "GET") return awcs.map((item) => ({ ...item }));
  if (path === `${cdpoPrefix}/awcs` && m === "POST") {
    const input = data as unknown as AwcCreateInput;
    const awc: AwcDirectoryItem = {
      ...input,
      phc_id: input.phc_id ?? null,
      block_id: "BLK-GDC-01",
      district_id: "GDC",
      is_active: true,
      active_staff_count: 0,
    };
    awcs.push(awc);
    return awc;
  }
  const awcMatch = path.match(/^\/api\/v1\/cdpo\/awcs\/([^/]+)$/);
  if (awcMatch && m === "PATCH") {
    const awc = awcs.find((item) => item.awc_id === decodeURIComponent(awcMatch[1]));
    if (!awc) return undefined;
    Object.assign(awc, data as AwcUpdateInput);
    return { ...awc };
  }
  if (path === `${cdpoPrefix}/staff` && m === "GET") {
    return staff
      .filter((item) => queryMatches(params, "role", item.role))
      .filter((item) => queryMatches(params, "awc_id", item.awc_id ?? ""))
      .filter((item) => params.get("active_only") === "false" || item.is_active)
      .map((item) => ({ ...item }));
  }
  if (path === `${cdpoPrefix}/staff` && m === "POST") {
    const input = data as unknown as CdpoStaffCreateInput;
    const newStaff: CdpoStaffItem = {
      user_id: input.user_id,
      full_name: input.full_name ?? null,
      mobile: input.mobile,
      role: input.role,
      awc_id: input.awc_id ?? null,
      village_lgd_code: input.village_lgd_code ?? null,
      sector_id: input.sector_id ?? null,
      block_id: "BLK-GDC-01",
      district_id: "GDC",
      is_active: true,
    };
    staff.push(newStaff);
    staffMpinResetCounts.set(newStaff.user_id, 0);
    return newStaff;
  }
  const resetMpinMatch = path.match(/^\/api\/v1\/cdpo\/staff\/([^/]+)\/reset-mpin$/);
  if (resetMpinMatch && m === "POST") {
    const userId = decodeURIComponent(resetMpinMatch[1]);
    if (!staff.some((item) => item.user_id === userId)) return undefined;
    staffMpinResetCounts.set(userId, (staffMpinResetCounts.get(userId) ?? 0) + 1);
    return { user_id: userId, status: "RESET" as const };
  }
  const staffMatch = path.match(/^\/api\/v1\/cdpo\/staff\/([^/]+)$/);
  if (staffMatch && m === "PATCH") {
    const user = staff.find((item) => item.user_id === decodeURIComponent(staffMatch[1]));
    if (!user) return undefined;
    Object.assign(user, data as CdpoStaffUpdateInput);
    return { ...user };
  }
  if (path === `${cdpoPrefix}/visit-logs` && m === "GET") {
    return visitLogs
      .filter((item) => queryMatches(params, "awc_id", item.awc_id))
      .filter((item) => queryMatches(params, "month", item.visited_at.slice(0, 7)));
  }
  if (path === `${cdpoPrefix}/sync-logs` && m === "GET") {
    const limit = Number(params.get("limit") ?? 50);
    return {
      ...syncLogs,
      recent_batches: syncLogs.recent_batches
        .filter((item) => queryMatches(params, "awc_id", item.awc_id ?? ""))
        .slice(0, limit),
      recent_events: syncLogs.recent_events
        .filter((item) => queryMatches(params, "awc_id", item.awc_id ?? ""))
        .slice(0, limit),
    } satisfies CdpoSyncLogsResponse;
  }

  if (path === "/api/v1/governance/incidents" && m === "GET") {
    const response: SecurityIncidentsResponse = {
      incidents: incidents.filter((incident) => queryMatches(params, "status", incident.status)),
      exports_frozen: currentFreezeState(),
    };
    return response;
  }
  if (path === "/api/v1/governance/incidents" && m === "POST") {
    const input = data as unknown as SecurityIncidentCreateInput;
    const incident: SecurityIncidentItem = {
      incident_id: `PH4-INCIDENT-${nextId++}`,
      district_id: "GDC",
      incident_type: input.incident_type,
      audit_seq_id: input.audit_seq_id ?? null,
      expected_hash: input.expected_hash ?? null,
      actual_hash: input.actual_hash ?? null,
      severity: input.severity ?? "CRITICAL",
      status: "OPEN",
      exports_frozen: input.exports_frozen ?? false,
      reported_by: "demo-dpo-01",
      notes: input.notes ?? null,
      resolution_notes: null,
      resolved_by: null,
      created_at: new Date().toISOString(),
      resolved_at: null,
    };
    incidents.unshift(incident);
    return incident;
  }
  const incidentMatch = path.match(/^\/api\/v1\/governance\/incidents\/([^/]+)$/);
  if (incidentMatch && m === "PATCH") {
    const incident = incidents.find((item) => item.incident_id === decodeURIComponent(incidentMatch[1]));
    if (!incident) return undefined;
    const input = data as SecurityIncidentUpdateInput;
    Object.assign(incident, input);
    if (incident.status === "RESOLVED") {
      incident.resolved_by = "demo-dpo-01";
      incident.resolved_at = new Date().toISOString();
      if (input.exports_frozen === undefined) incident.exports_frozen = false;
    }
    return incident;
  }

  if (path === "/api/v1/immunizations/schedule-defaults" && m === "GET") {
    return scheduleDefaults;
  }
  const seedScheduleMatch = path.match(/^\/api\/v1\/immunizations\/beneficiaries\/([^/]+)\/seed-schedule$/);
  if (seedScheduleMatch && m === "POST") {
    const pseudonymId = decodeURIComponent(seedScheduleMatch[1]);
    let created = 0;
    const schedule = pseudonymId.includes("MAT")
      ? scheduleDefaults.filter((item) => item.vaccine_code.startsWith("TD_"))
      : scheduleDefaults.filter((item) => !item.vaccine_code.startsWith("TD_"));
    for (const milestone of schedule) {
      if (immunizationRecords.some((item) => item.pseudonym_id === pseudonymId && item.vaccine_code === milestone.vaccine_code && item.dose_number === milestone.dose_number)) {
        continue;
      }
      immunizationRecords.push(
        makeImmunization(pseudonymId, "AWC-GDC-001", milestone.vaccine_code, milestone.dose_number, "DUE", nextWeek, null),
      );
      created += 1;
    }
    return { pseudonym_id: pseudonymId, created_records: created };
  }
  const beneficiaryImmunizationMatch = path.match(/^\/api\/v1\/immunizations\/beneficiaries\/([^/]+)$/);
  if (beneficiaryImmunizationMatch && m === "GET") {
    const pseudonymId = decodeURIComponent(beneficiaryImmunizationMatch[1]);
    const records = immunizationRecords
      .filter((item) => item.pseudonym_id === pseudonymId)
      .sort((left, right) => left.due_date.localeCompare(right.due_date));
    const overdue = records.filter((item) => item.status === "DUE" && item.due_date < today).length;
    const response: BeneficiaryImmunizationsResponse = {
      pseudonym_id: pseudonymId,
      records,
      summary: {
        administered: records.filter((item) => item.status === "ADMINISTERED").length,
        due: records.filter((item) => item.status === "DUE").length,
        overdue,
      },
    };
    return response;
  }
  if (path === "/api/v1/immunizations/due" && m === "GET") {
    const limit = new Date(now.getTime() + Number(params.get("days_ahead") ?? 14) * 86_400_000)
      .toISOString()
      .slice(0, 10);
    return immunizationRecords.filter(
      (item) =>
        item.status === "DUE" &&
        item.due_date <= limit &&
        queryMatches(params, "awc_id", item.awc_id),
    );
  }
  if (path === "/api/v1/immunizations/records" && m === "POST") {
    const input = data as unknown as ImmunizationUpsertInput;
    const existing = immunizationRecords.find(
      (item) =>
        item.pseudonym_id === input.pseudonym_id &&
        item.vaccine_code === input.vaccine_code &&
        item.dose_number === (input.dose_number ?? 1),
    );
    const record = existing ?? makeImmunization(
      input.pseudonym_id,
      input.facility_or_awc_id ?? "AWC-GDC-001",
      input.vaccine_code,
      input.dose_number ?? 1,
      input.status,
      input.due_date ?? today,
      input.administered_date ?? null,
    );
    Object.assign(record, {
      status: input.status,
      due_date: input.due_date ?? record.due_date,
      administered_date: input.administered_date ?? (input.status === "ADMINISTERED" ? today : null),
      batch_number: input.batch_number ?? null,
      facility_or_awc_id: input.facility_or_awc_id ?? record.awc_id,
      notes: input.notes ?? null,
      is_overdue: input.status === "DUE" && (input.due_date ?? record.due_date) < today,
    });
    if (!existing) immunizationRecords.push(record);
    return record;
  }

  const maternalExitMatch = path.match(/^\/api\/v1\/clinical\/maternal\/([^/]+)\/exit$/);
  if (maternalExitMatch && m === "POST") {
    const motherId = decodeURIComponent(maternalExitMatch[1]);
    const input = data as unknown as MaternalExitInput;
    const previous = maternalExits.get(motherId);
    const response: MaternalExitResponse = {
      mother_pseudonym_id: motherId,
      status: input.outcome,
      event_date: input.event_date,
      delivery_date: input.outcome === "STILLBIRTH" ? input.event_date : previous?.delivery_date ?? null,
      miscarriage_date: input.outcome === "MISCARRIAGE" ? input.event_date : previous?.miscarriage_date ?? null,
      beneficiary_status: input.outcome === "MATERNAL_DEATH" ? "DECEASED" : "ACTIVE",
      cancelled_followups: input.outcome === "MATERNAL_DEATH" ? 2 : 0,
    };
    maternalExits.set(motherId, response);
    return response;
  }

  if (path === "/api/v1/analytics/accountability-kpis" && m === "GET") {
    const days = Number(params.get("days") ?? "30");
    return {
      window_days: Number.isFinite(days) ? days : 30,
      scope_level: "DPO",
      computed_at: now.toISOString(),
      total_cases: 28,
      acknowledged_count: 25,
      ack_rate_pct: 89.3,
      avg_time_to_action_hours: 3.4,
      median_time_to_action_hours: 2.1,
      referred_total: 12,
      arrivals_verified: 10,
      referral_arrival_rate_pct: 83.3,
      overdue_unacted_count: 1,
      sla_escalation_compliance_pct: 91.7,
    } satisfies AccountabilityKpisResponse;
  }

  if (path === "/api/v1/governance/validation-report" && m === "GET") {
    return {
      available: true,
      generated_at: now.toISOString(),
      ingestion: {
        valid_ingestion_rate_pct: 100.0,
        malformed_isolation_rate_pct: 100.0,
      },
      deduplication: {
        duplicate_precision_pct: 100.0,
        duplicate_recall_pct: 96.7,
      },
      clinical_early_warning: {
        risk_sensitivity_pct: 100.0,
        false_positive_rate_pct: 0.0,
        avg_early_warning_lead_time_days: 60.0,
        avg_alert_latency_ms: 0.42,
        p95_alert_latency_ms: 0.85,
      },
    } satisfies SystemValidationReportResponse;
  }
  if (path.match(/^\/api\/v1\/clinical\/maternal\/[^/]+\/timeline$/) && m === "GET") {
    const motherId = path.split("/")[5] || "GDC-PW-DEMO-SEV66";
    const deliveryDate = new Date(now.getTime() - 10 * 86_400_000).toISOString().slice(0, 10);
    return {
      mother_pseudonym_id: motherId,
      display_label: `Beneficiary ${motherId}`,
      awc_id: "AWC-GDC-001",
      block_id: "BLK-GDC-01",
      stage_1_pregnancy_care: {
        gestational_week: 39,
        lmp_date: new Date(now.getTime() - 283 * 86_400_000).toISOString().slice(0, 10),
        edd_date: deliveryDate,
        hb_g_dl: 6.6,
        hb_status: "RED",
        poor_weight_gain: false,
        ifa_compliant: true,
        thr_handover_count: 6,
        thr_handover_dates: [yesterday],
        missed_anc_alert: {
          active: false,
          case_id: null,
          days_since_last_anc: 10,
          threshold_days: 15,
        },
      },
      stage_2_pre_delivery_watch: {
        delivery_due_soon: false,
        days_to_edd: -10,
        high_risk_delivery_prep: true,
        prep_actions: {
          institutional_delivery_plan: true,
          ambulance_108_readiness: true,
        },
      },
      stage_3_delivery_bridge: {
        delivered: true,
        delivery_date: deliveryDate,
        birth_weight_kg: 2.55,
        gestational_age_weeks: 39,
        hospital_id: "PHC-GDC-01",
        child_pseudonym_id: "GDC-CH-DEMO-NB255",
        day1_classification: "NORMAL_BIRTH_WEIGHT",
      },
      stage_4_postpartum_joint: {
        postpartum_day: 10,
        in_hbnc_window: true,
        hbnc_schedule: [
          { day: 1, due_date: deliveryDate, status: "COMPLETED" },
          { day: 3, due_date: new Date(now.getTime() - 7 * 86_400_000).toISOString().slice(0, 10), status: "COMPLETED" },
          { day: 7, due_date: new Date(now.getTime() - 3 * 86_400_000).toISOString().slice(0, 10), status: "COMPLETED" },
          { day: 14, due_date: new Date(now.getTime() + 4 * 86_400_000).toISOString().slice(0, 10), status: "UPCOMING" },
          { day: 21, due_date: new Date(now.getTime() + 11 * 86_400_000).toISOString().slice(0, 10), status: "UPCOMING" },
          { day: 28, due_date: new Date(now.getTime() + 18 * 86_400_000).toISOString().slice(0, 10), status: "UPCOMING" },
          { day: 42, due_date: new Date(now.getTime() + 32 * 86_400_000).toISOString().slice(0, 10), status: "UPCOMING" },
        ],
        muac_blocked_under_6m: true,
        baby_feeding_difficulty: false,
        baby_oedema_grade: "NONE",
        baby_latest_weight_kg: 2.55,
        lactating_thr_handover_count: 1,
        postpartum_ifa_calcium_status: "ACTIVE",
        transitioned_to_0_59m_growth: false,
      },
    } satisfies MaternalTimelineResponse;
  }

  const doNowCaseMatch =
    m === "GET" ? path.match(/^\/api\/v1\/clinical\/cases\/([^/]+)\/do-now-checklist$/) : null;
  const doNowBenMatch =
    m === "GET"
      ? path.match(/^\/api\/v1\/clinical\/beneficiaries\/([^/]+)\/do-now-checklist$/)
      : null;
  if (doNowCaseMatch || doNowBenMatch) {
    const rawId = decodeURIComponent((doNowCaseMatch?.[1] ?? doNowBenMatch?.[1] ?? "").trim());
    const upper = rawId.toUpperCase();

    if (upper.includes("009") || upper.includes("904R1V") || upper.includes("SAM-UNCOMPLICATED") || upper === "SAM") {
      return {
        pseudonym_id: doNowBenMatch ? rawId : "PS-GDC-904R1V",
        case_id: doNowCaseMatch ? rawId : "CASE-GDC-009",
        condition_summary: "SAM_UNCOMPLICATED · REFERRED",
        dropout_risk_pct: 64.0,
        items: [
          {
            id: "proto-sam-supervisor-reweigh",
            layer: "PROTOCOL",
            badge_label: "Govt Protocol",
            title: "Confirm same-day Supervisor re-weighing",
            instruction: "Verify weight/height with Supervisor today before routine PHC referral.",
            priority: "HIGH",
            completed: false,
          },
          {
            id: "proto-sam-appetite-75",
            layer: "PROTOCOL",
            badge_label: "Govt Protocol",
            title: "Run weight-based Appetite Test (75% pass rule)",
            instruction:
              "Offer RUTF by weight (15g if <5kg -> pass >=11.25g; 30g if 5–9.9kg -> pass >=22.5g; 45g if >=10kg -> pass >=33.75g) and start AWC SNP.",
            priority: "HIGH",
            completed: false,
          },
          {
            id: "ai-transport-escort",
            layer: "AI_BARRIER",
            badge_label: "AI Priority Tip",
            title: "Arrange transport/escort & verify referral slip",
            instruction:
              "High PHC distance detected — confirm 108/transport plan and printed referral slip with family.",
            priority: "HIGH",
            completed: false,
          },
          {
            id: "ai-buddy-mother",
            layer: "AI_BARRIER",
            badge_label: "AI Priority Tip",
            title: "Pair household with Buddy Mother",
            instruction:
              "Prior missed visits detected — assign a nearby Buddy Mother for weekly home check-ins.",
            priority: "HIGH",
            completed: false,
          },
        ],
      } satisfies DoNowChecklistResponse;
    }

    if (upper.includes("001") && !upper.includes("DISCHARGE") && !upper.includes("PW")) {
      return {
        pseudonym_id: doNowBenMatch ? rawId : "PS-GDC-104A2B",
        case_id: doNowCaseMatch ? rawId : "CASE-GDC-001",
        condition_summary: "SAM_COMPLICATED · DIARRHOEA/VOMITING",
        dropout_risk_pct: 78.5,
        items: [
          {
            id: "proto-ors-zinc-kit",
            layer: "PROTOCOL",
            badge_label: "Govt Protocol",
            title: "Provide ORS-Zinc kit & check dehydration",
            instruction: "Check sunken eyes, skin pinch, and dry mouth; start ORS immediately.",
            priority: "HIGH",
            completed: false,
          },
          {
            id: "proto-ors-post-stool",
            layer: "PROTOCOL",
            badge_label: "Govt Protocol",
            title: "Counsel mother on post-stool ORS dosing",
            instruction: "Explain giving ORS sips after every loose stool and continuing feeding.",
            priority: "HIGH",
            completed: false,
          },
          {
            id: "proto-sam-appetite-75",
            layer: "PROTOCOL",
            badge_label: "Govt Protocol",
            title: "Verify immediate PHC/NRC doctor escort",
            instruction: "Escort child to PHC/NRC today for complicated SAM dehydration management.",
            priority: "HIGH",
            completed: false,
          },
          {
            id: "ai-transport-escort",
            layer: "AI_BARRIER",
            badge_label: "AI Priority Tip",
            title: "Arrange transport/escort & verify referral slip",
            instruction:
              "High PHC distance detected — confirm 108/transport plan and printed referral slip with family.",
            priority: "HIGH",
            completed: false,
          },
          {
            id: "ai-printed-offline",
            layer: "AI_BARRIER",
            badge_label: "AI Priority Tip",
            title: "Use printed slip & offline/ASHA co-sign",
            instruction:
              "No household phone — issue printed slip and use offline canvas or ASHA co-sign verification.",
            priority: "MEDIUM",
            completed: false,
          },
        ],
      } satisfies DoNowChecklistResponse;
    }

    if (upper.includes("DIARRHOEA") || upper.includes("DIARRHEA")) {
      return {
        pseudonym_id: doNowBenMatch ? rawId : "PS-GDC-104A2B",
        case_id: doNowCaseMatch ? rawId : "CASE-GDC-001",
        condition_summary: "DIARRHOEA_DANGER_SIGN · REFERRED",
        dropout_risk_pct: 76.0,
        items: [
          {
            id: "proto-ors-zinc-kit",
            layer: "PROTOCOL",
            badge_label: "Govt Protocol",
            title: "Provide ORS-Zinc kit & check dehydration",
            instruction: "Check sunken eyes, skin pinch, and dry mouth; start ORS immediately.",
            priority: "HIGH",
            completed: false,
          },
          {
            id: "proto-ors-post-stool",
            layer: "PROTOCOL",
            badge_label: "Govt Protocol",
            title: "Counsel mother on post-stool ORS dosing",
            instruction: "Explain giving ORS sips after every loose stool and continuing feeding.",
            priority: "HIGH",
            completed: false,
          },
          {
            id: "ai-transport-escort",
            layer: "AI_BARRIER",
            badge_label: "AI Priority Tip",
            title: "Arrange transport/escort & verify referral slip",
            instruction:
              "High PHC distance detected — confirm 108/transport plan and printed referral slip with family.",
            priority: "HIGH",
            completed: false,
          },
        ],
      } satisfies DoNowChecklistResponse;
    }

    if (
      upper.includes("008") ||
      upper.includes("818D4F") ||
      upper.includes("DISCHARGE") ||
      upper.includes("309D4E")
    ) {
      return {
        pseudonym_id: doNowBenMatch ? rawId : "PS-GDC-818D4F",
        case_id: doNowCaseMatch ? rawId : "CASE-GDC-008",
        condition_summary: "POST_DISCHARGE_FOLLOWUP · 60-DAY WATCH",
        dropout_risk_pct: 52.0,
        items: [
          {
            id: "proto-post-discharge-weight",
            layer: "PROTOCOL",
            badge_label: "Govt Protocol",
            title: "Compare today's weight vs NRC discharge weight",
            instruction:
              "Weigh child now; any drop below discharge weight triggers immediate relapse referral.",
            priority: "HIGH",
            completed: false,
          },
          {
            id: "proto-post-discharge-rutf",
            layer: "PROTOCOL",
            badge_label: "Govt Protocol",
            title: "Verify RUTF continuation & oedema check",
            instruction:
              "Confirm prescribed RUTF sachets are consumed and feet have zero pedal oedema.",
            priority: "HIGH",
            completed: false,
          },
          {
            id: "ai-migration-qr",
            layer: "AI_BARRIER",
            badge_label: "AI Priority Tip",
            title: "Lock seasonal migration contact & Child QR",
            instruction:
              "Monsoon/migration risk — verify next month's destination, phone contact, and Child Nutrition QR card.",
            priority: "HIGH",
            completed: false,
          },
          {
            id: "ai-buddy-mother",
            layer: "AI_BARRIER",
            badge_label: "AI Priority Tip",
            title: "Pair household with Buddy Mother",
            instruction:
              "Prior missed visits detected — assign a nearby Buddy Mother for weekly home check-ins.",
            priority: "HIGH",
            completed: false,
          },
        ],
      } satisfies DoNowChecklistResponse;
    }

    if (upper.includes("004") || upper.includes("412F9A") || upper.includes("LBW") || upper.includes("INFANT")) {
      return {
        pseudonym_id: doNowBenMatch ? rawId : "PS-GDC-412F9A",
        case_id: doNowCaseMatch ? rawId : "CASE-GDC-004",
        condition_summary: "DAY1_FACILITY_CARE_LBW · INFANT <6M",
        dropout_risk_pct: 71.0,
        items: [
          {
            id: "proto-infant-weight-oedema",
            layer: "PROTOCOL",
            badge_label: "Govt Protocol",
            title: "Weight & oedema check only (MUAC blocked <6m)",
            instruction:
              "Record unclothed weight and check bilateral pedal oedema; do not measure MUAC under 6 months.",
            priority: "HIGH",
            completed: false,
          },
          {
            id: "proto-infant-latch-feeds",
            layer: "PROTOCOL",
            badge_label: "Govt Protocol",
            title: "Verify breastfeeding latch & 8+ feeds/day",
            instruction:
              "Observe positioning/attachment and confirm exclusive breastfeeding without water or top-feeds.",
            priority: "HIGH",
            completed: false,
          },
          {
            id: "ai-maternal-watch",
            layer: "AI_BARRIER",
            badge_label: "AI Priority Tip",
            title: "Extra early-growth & breastfeeding watch",
            instruction:
              "Mother had severe anaemia in pregnancy — monitor early weight gain and exclusive breastfeeding closely.",
            priority: "HIGH",
            completed: false,
          },
          {
            id: "ai-transport-escort",
            layer: "AI_BARRIER",
            badge_label: "AI Priority Tip",
            title: "Arrange transport/escort & verify referral slip",
            instruction:
              "High PHC distance detected — confirm 108/transport plan and printed referral slip with family.",
            priority: "HIGH",
            completed: false,
          },
        ],
      } satisfies DoNowChecklistResponse;
    }

    if (
      upper.includes("PW") ||
      upper.includes("PREGNANT") ||
      upper.includes("WOMAN") ||
      upper.includes("ANC") ||
      upper.includes("M-")
    ) {
      return {
        pseudonym_id: doNowBenMatch ? rawId : "GDC-PW-DEMO-HR01",
        case_id: doNowCaseMatch ? rawId : "CASE-GDC-PW-001",
        condition_summary: "PW_SEVERE_ANAEMIA · HIGH-RISK ANC",
        dropout_risk_pct: 66.0,
        items: [
          {
            id: "proto-pw-ifa-stock",
            layer: "PROTOCOL",
            badge_label: "Govt Protocol",
            title: "Verify IFA tablet stock & daily intake",
            instruction: "Count remaining IFA tablets and check for side-effects or missed doses.",
            priority: "HIGH",
            completed: false,
          },
          {
            id: "proto-pw-anc-hb",
            layer: "PROTOCOL",
            badge_label: "Govt Protocol",
            title: "Book next PHC ANC checkup & Hb test",
            instruction: "Confirm transport and next ANC visit date with ANM/PHC.",
            priority: "HIGH",
            completed: false,
          },
          {
            id: "ai-transport-escort",
            layer: "AI_BARRIER",
            badge_label: "AI Priority Tip",
            title: "Arrange transport/escort & verify referral slip",
            instruction:
              "High PHC distance detected — confirm 108/transport plan and printed referral slip with family.",
            priority: "HIGH",
            completed: false,
          },
          {
            id: "ai-printed-offline",
            layer: "AI_BARRIER",
            badge_label: "AI Priority Tip",
            title: "Use printed slip & offline/ASHA co-sign",
            instruction:
              "No household phone — issue printed slip and use offline canvas or ASHA co-sign verification.",
            priority: "MEDIUM",
            completed: false,
          },
        ],
      } satisfies DoNowChecklistResponse;
    }

    if (
      upper.includes("005") ||
      upper.includes("006") ||
      upper.includes("007") ||
      upper.includes("515A1C") ||
      upper.includes("616B2D") ||
      upper.includes("717C3E") ||
      upper.includes("MAM") ||
      upper.includes("FALTER")
    ) {
      return {
        pseudonym_id: doNowBenMatch ? rawId : "PS-GDC-515A1C",
        case_id: doNowCaseMatch ? rawId : "CASE-GDC-005",
        condition_summary: "MAM · FALTERING_WEIGHT_2M",
        dropout_risk_pct: 41.0,
        items: [
          {
            id: "proto-mam-diet-recall",
            layer: "PROTOCOL",
            badge_label: "Govt Protocol",
            title: "7-day dietary recall (meals + oil/protein)",
            instruction: "Check daily meal frequency and addition of oil, dal, eggs, or local protein.",
            priority: "MEDIUM",
            completed: false,
          },
          {
            id: "proto-mam-reweigh-7d",
            layer: "PROTOCOL",
            badge_label: "Govt Protocol",
            title: "Lock 7-day centre re-weighing date",
            instruction:
              "Schedule and record next weight check at the Anganwadi centre within 7 days.",
            priority: "MEDIUM",
            completed: false,
          },
          {
            id: "ai-buddy-mother",
            layer: "AI_BARRIER",
            badge_label: "AI Priority Tip",
            title: "Pair household with Buddy Mother",
            instruction:
              "Prior missed visits detected — assign a nearby Buddy Mother for weekly home check-ins.",
            priority: "HIGH",
            completed: false,
          },
        ],
      } satisfies DoNowChecklistResponse;
    }

    return {
      pseudonym_id: doNowBenMatch ? rawId : "PS-GDC-208C1F",
      case_id: doNowCaseMatch ? rawId : rawId || "CASE-GDC-002",
      condition_summary: "ROUTINE_GROWTH_WATCH · IN_FOLLOWUP",
      dropout_risk_pct: 22.0,
      items: [
        {
          id: "proto-routine-growth",
          layer: "PROTOCOL",
          badge_label: "Govt Protocol",
          title: "Routine growth & dietary diversity check",
          instruction: "Verify monthly weight/height entry and age-appropriate home feeding.",
          priority: "MEDIUM",
          completed: false,
        },
        {
          id: "ai-printed-offline",
          layer: "AI_BARRIER",
          badge_label: "AI Priority Tip",
          title: "Use printed slip & offline/ASHA co-sign",
          instruction:
            "No household phone — issue printed slip and use offline canvas or ASHA co-sign verification.",
          priority: "MEDIUM",
          completed: false,
        },
      ],
    } satisfies DoNowChecklistResponse;
  }

  return undefined;
}
