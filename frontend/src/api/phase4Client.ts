import { apiClient } from "./client";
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
  DueImmunizationItem,
  ImmunizationRecordItem,
  ImmunizationUpsertInput,
  IncentiveApprovalItem,
  IncentiveDecisionInput,
  MaternalExitInput,
  MaternalExitResponse,
  MaternalTimelineResponse,
  SecurityIncidentCreateInput,
  SecurityIncidentItem,
  SecurityIncidentsResponse,
  SecurityIncidentUpdateInput,
  SystemValidationReportResponse,
  UipScheduleDefault,
} from "./phase4Types";

type QueryValue = string | boolean | number | undefined | null;

function qs(params: Record<string, QueryValue>): string {
  const search = new URLSearchParams();
  for (const [key, value] of Object.entries(params)) {
    if (value !== undefined && value !== null && value !== "") {
      search.set(key, String(value));
    }
  }
  const encoded = search.toString();
  return encoded ? `?${encoded}` : "";
}

export function getCdpoBlockSummary(month: string): Promise<CdpoBlockSummary> {
  return apiClient.get<CdpoBlockSummary>(`/api/v1/cdpo/block-summary${qs({ month })}`);
}

export function getCdpoWatchList(): Promise<CdpoWatchListItem[]> {
  return apiClient.get<CdpoWatchListItem[]>("/api/v1/cdpo/watch-list");
}

export function listCdpoWatchActions(params: {
  awc_id?: string;
  action_type?: CdpoWatchAction["action_type"];
  days?: number;
} = {}): Promise<CdpoWatchAction[]> {
  return apiClient.get<CdpoWatchAction[]>(`/api/v1/cdpo/watch-actions${qs(params)}`);
}

export function createCdpoWatchAction(
  input: CdpoWatchActionCreate,
): Promise<CdpoWatchAction> {
  return apiClient.post<CdpoWatchAction>("/api/v1/cdpo/watch-actions", input);
}

export function computeCdpoIncentives(
  month?: string,
): Promise<{ cycle_month: string; computed_workers: number }> {
  return apiClient.post<{ cycle_month: string; computed_workers: number }>(
    `/api/v1/cdpo/incentives/compute${qs({ month })}`,
  );
}

export function listCdpoIncentives(params: {
  month?: string;
  status?: IncentiveApprovalItem["status"];
} = {}): Promise<IncentiveApprovalItem[]> {
  return apiClient.get<IncentiveApprovalItem[]>(`/api/v1/cdpo/incentives${qs(params)}`);
}

export function decideCdpoIncentive(
  approvalId: string,
  input: IncentiveDecisionInput,
): Promise<IncentiveApprovalItem> {
  return apiClient.post<IncentiveApprovalItem>(
    `/api/v1/cdpo/incentives/${encodeURIComponent(approvalId)}/decision`,
    input,
  );
}

export function listCdpoAwcs(): Promise<AwcDirectoryItem[]> {
  return apiClient.get<AwcDirectoryItem[]>("/api/v1/cdpo/awcs");
}

export function createCdpoAwc(input: AwcCreateInput): Promise<AwcDirectoryItem> {
  return apiClient.post<AwcDirectoryItem>("/api/v1/cdpo/awcs", input);
}

export function updateCdpoAwc(
  awcId: string,
  input: AwcUpdateInput,
): Promise<AwcDirectoryItem> {
  return apiClient.request<AwcDirectoryItem>(
    `/api/v1/cdpo/awcs/${encodeURIComponent(awcId)}`,
    { method: "PATCH", body: JSON.stringify(input) },
  );
}

export function listCdpoStaff(params: {
  role?: CdpoStaffItem["role"];
  awc_id?: string;
  active_only?: boolean;
} = {}): Promise<CdpoStaffItem[]> {
  return apiClient.get<CdpoStaffItem[]>(`/api/v1/cdpo/staff${qs(params)}`);
}

export function createCdpoStaff(input: CdpoStaffCreateInput): Promise<CdpoStaffItem> {
  return apiClient.post<CdpoStaffItem>("/api/v1/cdpo/staff", input);
}

export function updateCdpoStaff(
  userId: string,
  input: CdpoStaffUpdateInput,
): Promise<CdpoStaffItem> {
  return apiClient.request<CdpoStaffItem>(
    `/api/v1/cdpo/staff/${encodeURIComponent(userId)}`,
    { method: "PATCH", body: JSON.stringify(input) },
  );
}

export function resetCdpoStaffMpin(
  userId: string,
  newMpin: string,
): Promise<{ user_id: string; status: "RESET" }> {
  return apiClient.post<{ user_id: string; status: "RESET" }>(
    `/api/v1/cdpo/staff/${encodeURIComponent(userId)}/reset-mpin`,
    { new_mpin: newMpin },
  );
}

export function listCdpoVisitLogs(params: {
  month?: string;
  awc_id?: string;
} = {}): Promise<CdpoVisitLogItem[]> {
  return apiClient.get<CdpoVisitLogItem[]>(`/api/v1/cdpo/visit-logs${qs(params)}`);
}

export function listCdpoSyncLogs(params: {
  awc_id?: string;
  limit?: number;
} = {}): Promise<CdpoSyncLogsResponse> {
  return apiClient.get<CdpoSyncLogsResponse>(`/api/v1/cdpo/sync-logs${qs(params)}`);
}

export function listSecurityIncidents(
  status?: SecurityIncidentItem["status"],
): Promise<SecurityIncidentsResponse> {
  return apiClient.get<SecurityIncidentsResponse>(
    `/api/v1/governance/incidents${qs({ status })}`,
  );
}

export function createSecurityIncident(
  input: SecurityIncidentCreateInput,
): Promise<SecurityIncidentItem> {
  return apiClient.post<SecurityIncidentItem>("/api/v1/governance/incidents", input);
}

export function updateSecurityIncident(
  incidentId: string,
  input: SecurityIncidentUpdateInput,
): Promise<SecurityIncidentItem> {
  return apiClient.request<SecurityIncidentItem>(
    `/api/v1/governance/incidents/${encodeURIComponent(incidentId)}`,
    { method: "PATCH", body: JSON.stringify(input) },
  );
}

export function getImmunizationScheduleDefaults(): Promise<UipScheduleDefault[]> {
  return apiClient.get<UipScheduleDefault[]>("/api/v1/immunizations/schedule-defaults");
}

export function seedImmunizationSchedule(
  pseudonymId: string,
): Promise<{ pseudonym_id: string; created_records: number }> {
  return apiClient.post<{ pseudonym_id: string; created_records: number }>(
    `/api/v1/immunizations/beneficiaries/${encodeURIComponent(pseudonymId)}/seed-schedule`,
  );
}

export function getBeneficiaryImmunizations(
  pseudonymId: string,
): Promise<BeneficiaryImmunizationsResponse> {
  return apiClient.get<BeneficiaryImmunizationsResponse>(
    `/api/v1/immunizations/beneficiaries/${encodeURIComponent(pseudonymId)}`,
  );
}

export function listDueImmunizations(params: {
  awc_id?: string;
  days_ahead?: number;
} = {}): Promise<DueImmunizationItem[]> {
  return apiClient.get<DueImmunizationItem[]>(`/api/v1/immunizations/due${qs(params)}`);
}

export function upsertImmunizationRecord(
  input: ImmunizationUpsertInput,
): Promise<ImmunizationRecordItem> {
  return apiClient.post<ImmunizationRecordItem>("/api/v1/immunizations/records", input);
}

export function recordMaternalExit(
  motherPseudonymId: string,
  input: MaternalExitInput,
): Promise<MaternalExitResponse> {
  return apiClient.post<MaternalExitResponse>(
    `/api/v1/clinical/maternal/${encodeURIComponent(motherPseudonymId)}/exit`,
    input,
  );
}

export function getAccountabilityKpis(days = 30): Promise<AccountabilityKpisResponse> {
  return apiClient.get<AccountabilityKpisResponse>(
    `/api/v1/analytics/accountability-kpis${qs({ days })}`,
  );
}

export function getSystemValidationReport(): Promise<SystemValidationReportResponse> {
  return apiClient.get<SystemValidationReportResponse>("/api/v1/governance/validation-report");
}

export function getMaternalTimeline(
  pseudonymId: string,
  byChild = false,
): Promise<MaternalTimelineResponse> {
  return apiClient.get<MaternalTimelineResponse>(
    `/api/v1/clinical/maternal/${encodeURIComponent(pseudonymId)}/timeline${qs({
      by_child: byChild ? true : undefined,
    })}`,
  );
}

export function getDoNowChecklist(
  idOrPseudonym: string,
  byBeneficiary = false,
): Promise<DoNowChecklistResponse> {
  const encoded = encodeURIComponent(idOrPseudonym);
  const endpoint = byBeneficiary
    ? `/api/v1/clinical/beneficiaries/${encoded}/do-now-checklist`
    : `/api/v1/clinical/cases/${encoded}/do-now-checklist`;
  return apiClient.get<DoNowChecklistResponse>(endpoint);
}
