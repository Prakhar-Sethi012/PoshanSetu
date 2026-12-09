import { apiClient } from "./client";
import type {
  ActiveOtpItem,
  AdolescentAssessmentCreateRequest,
  AdolescentAssessmentResponse,
  AdolescentRegisterRequest,
  AwwRegistrationRequestItem,
  BeneficiaryAuthResponse,
  BeneficiaryDashboardResponse,
  BeneficiaryProfileResponse,
  CategoryChangeItem,
  CentreScorecardItem,
  CentreStatusRequest,
  CentreStatusResponse,
  CentreWorkerItem,
  DailyTrackBatchRequest,
  DailyTrackResponse,
  FamilyRegistrationResponse,
  FraudAlertItem,
  GrievanceTicketResponse,
  HomeVisitCreateRequest,
  HomeVisitResponse,
  KycStatusResponse,
  MigrateBeneficiaryResponse,
  MoveToLactatingResponse,
  NomineeResponse,
  OtpChallengeResponse,
  StockCountResponse,
  StockItemType,
  StockLedgerEntryResponse,
  StockOrderResponse,
  StockSummaryResponse,
  SupervisionVisitResponse,
  TenureRecordItem,
  WomanAdolescentRecord,
  WomanRegisterRequest,
  WorkerTaskResponse,
} from "./phase3Types";

function qs(params: Record<string, string | boolean | number | undefined | null>): string {
  const sp = new URLSearchParams();
  for (const [k, v] of Object.entries(params)) {
    if (v !== undefined && v !== null && v !== "") {
      sp.set(k, String(v));
    }
  }
  const str = sp.toString();
  return str ? `?${str}` : "";
}

function patch<T>(path: string, body: unknown): Promise<T> {
  return apiClient.request<T>(path, {
    method: "PATCH",
    body: JSON.stringify(body),
  });
}

function del<T>(path: string): Promise<T> {
  return apiClient.request<T>(path, { method: "DELETE" });
}

export const phase3Client = {
  // AWW Daily Ops, Home Visits, Women & Adolescents
  getCentreStatus(date?: string, awcId?: string) {
    return apiClient.get<CentreStatusResponse | null>(
      `/api/v1/aww/centre-status${qs({ date, awc_id: awcId })}`,
    );
  },
  saveCentreStatus(payload: CentreStatusRequest) {
    return apiClient.post<CentreStatusResponse>("/api/v1/aww/centre-status", payload);
  },
  getDailyTrack(date?: string, awcId?: string) {
    return apiClient.get<DailyTrackResponse>(
      `/api/v1/aww/daily-track${qs({ date, awc_id: awcId })}`,
    );
  },
  saveDailyTrack(payload: DailyTrackBatchRequest) {
    return apiClient.post<DailyTrackResponse>("/api/v1/aww/daily-track", payload);
  },
  getHomeVisits(params?: { pseudonym_id?: string; case_id?: string; awc_id?: string }) {
    return apiClient.get<HomeVisitResponse[]>(
      `/api/v1/aww/home-visits${qs(params ?? {})}`,
    );
  },
  saveHomeVisit(payload: HomeVisitCreateRequest) {
    return apiClient.post<HomeVisitResponse>("/api/v1/aww/home-visits", payload);
  },
  listWomen(category?: string, awcId?: string) {
    return apiClient.get<WomanAdolescentRecord[]>(
      `/api/v1/aww/women${qs({ category, awc_id: awcId })}`,
    );
  },
  registerWoman(payload: WomanRegisterRequest) {
    return apiClient.post<WomanAdolescentRecord>("/api/v1/aww/women", payload);
  },
  registerAdolescent(payload: AdolescentRegisterRequest) {
    return apiClient.post<WomanAdolescentRecord>("/api/v1/aww/adolescents", payload);
  },
  saveAdolescentAssessment(pseudonymId: string, payload: AdolescentAssessmentCreateRequest) {
    return apiClient.post<AdolescentAssessmentResponse>(
      `/api/v1/aww/adolescents/${encodeURIComponent(pseudonymId)}/assessments`,
      payload,
    );
  },
  getRegistrationRequests(status = "PENDING", awcId?: string) {
    return apiClient.get<AwwRegistrationRequestItem[]>(
      `/api/v1/aww/registration-requests${qs({ status, awc_id: awcId })}`,
    );
  },
  approveRegistrationRequest(requestId: string, reviewNotes?: string) {
    return apiClient.post<AwwRegistrationRequestItem>(
      `/api/v1/aww/registration-requests/${encodeURIComponent(requestId)}/approve`,
      { review_notes: reviewNotes ?? null },
    );
  },
  rejectRegistrationRequest(requestId: string, reviewNotes?: string) {
    return apiClient.post<AwwRegistrationRequestItem>(
      `/api/v1/aww/registration-requests/${encodeURIComponent(requestId)}/reject`,
      { review_notes: reviewNotes ?? null },
    );
  },

  // Beneficiary Lifecycle Transitions
  moveToLactating(
    pseudonymId: string,
    payload: {
      delivery_date?: string;
      baby_name?: string;
      baby_sex?: "M" | "F";
      birth_weight_kg?: number;
      outcome_notes?: string;
    },
  ) {
    return apiClient.post<MoveToLactatingResponse>(
      `/api/v1/identity/beneficiaries/${encodeURIComponent(pseudonymId)}/move-to-lactating`,
      payload,
    );
  },
  migrateBeneficiary(
    pseudonymId: string,
    payload: {
      direction: "OUT" | "IN";
      target_awc_id?: string;
      destination_notes?: string;
    },
  ) {
    return apiClient.post<MigrateBeneficiaryResponse>(
      `/api/v1/identity/beneficiaries/${encodeURIComponent(pseudonymId)}/migrate`,
      payload,
    );
  },
  getCategoryChanges() {
    return apiClient.get<CategoryChangeItem[]>("/api/v1/identity/beneficiaries/category-changes");
  },
  getTenureList() {
    return apiClient.get<TenureRecordItem[]>("/api/v1/identity/beneficiaries/tenure");
  },

  // Stock Ledger & Orders
  getStockSummary(awcId?: string) {
    return apiClient.get<StockSummaryResponse>(`/api/v1/stock/summary${qs({ awc_id: awcId })}`);
  },
  recordStockIntake(payload: {
    item_type: StockItemType;
    quantity: number;
    batch_id?: string;
    notes?: string;
    awc_id?: string;
  }) {
    return apiClient.post<StockLedgerEntryResponse>("/api/v1/stock/intake", payload);
  },
  recordStockCount(payload: {
    item_type: StockItemType;
    counted_qty: number;
    notes?: string;
    awc_id?: string;
  }) {
    return apiClient.post<StockCountResponse>("/api/v1/stock/count", payload);
  },
  createStockOrder(payload: {
    item_type: StockItemType;
    requested_qty: number;
    notes?: string;
    awc_id?: string;
  }) {
    return apiClient.post<StockOrderResponse>("/api/v1/stock/orders", payload);
  },
  receiveStockOrder(
    orderId: string,
    payload: { received_qty: number; batch_id?: string; notes?: string },
  ) {
    return apiClient.post<StockOrderResponse>(
      `/api/v1/stock/orders/${encodeURIComponent(orderId)}/receive`,
      payload,
    );
  },

  // Beneficiary Citizen Portal
  async beneficiaryLogin(phone: string, mpin: string): Promise<BeneficiaryAuthResponse> {
    const res = await apiClient.post<BeneficiaryAuthResponse>("/api/v1/beneficiary/auth/login", {
      phone,
      mpin,
    });
    apiClient.setAccessToken(res.access_token);
    return res;
  },
  async beneficiaryRegisterAccount(payload: {
    phone: string;
    mpin: string;
    otp: string;
    preferred_locale?: "en" | "mr" | "hi";
  }): Promise<BeneficiaryAuthResponse> {
    const res = await apiClient.post<BeneficiaryAuthResponse>(
      "/api/v1/beneficiary/auth/register-account",
      payload,
    );
    apiClient.setAccessToken(res.access_token);
    return res;
  },
  getBeneficiaryMe() {
    return apiClient.get<BeneficiaryProfileResponse>("/api/v1/beneficiary/me");
  },
  updateBeneficiaryMe(payload: { preferred_locale?: "en" | "mr" | "hi"; sms_prefs?: Record<string, boolean> }) {
    return patch<BeneficiaryProfileResponse>("/api/v1/beneficiary/me", payload);
  },
  getBeneficiaryDashboard() {
    return apiClient.get<BeneficiaryDashboardResponse>("/api/v1/beneficiary/dashboard");
  },
  getActiveOtps() {
    return apiClient.get<ActiveOtpItem[]>("/api/v1/beneficiary/active-otp");
  },
  initiateRegisterRequestOtp(phone: string) {
    return apiClient.post<OtpChallengeResponse>(
      "/api/v1/beneficiary/register-request/initiate-otp",
      { phone },
    );
  },
  submitRegisterRequest(payload: Record<string, unknown>) {
    return apiClient.post<FamilyRegistrationResponse>("/api/v1/beneficiary/register-request", payload);
  },
  listRegisterRequests() {
    return apiClient.get<FamilyRegistrationResponse[]>("/api/v1/beneficiary/register-requests");
  },
  getBeneficiaryKyc() {
    return apiClient.get<KycStatusResponse>("/api/v1/beneficiary/kyc");
  },
  initiateKycOtp(payload: { id_type: "AADHAAR" | "ABHA"; id_number: string; pseudonym_id?: string }) {
    return apiClient.post<OtpChallengeResponse>("/api/v1/beneficiary/kyc/initiate-otp", payload);
  },
  verifyKycOtp(payload: { id_type: "AADHAAR" | "ABHA"; id_number: string; otp: string; pseudonym_id?: string }) {
    return apiClient.post<KycStatusResponse>("/api/v1/beneficiary/kyc/verify", payload);
  },
  enrollFrs(payload: { frs_media_id: string; biometric_consent_given: boolean; pseudonym_id?: string }) {
    return apiClient.post<KycStatusResponse>("/api/v1/beneficiary/kyc/frs", payload);
  },
  listNominees() {
    return apiClient.get<NomineeResponse[]>("/api/v1/beneficiary/nominees");
  },
  addNominee(payload: { nominee_name: string; nominee_phone: string; relation: string; pseudonym_id?: string }) {
    return apiClient.post<NomineeResponse>("/api/v1/beneficiary/nominees", payload);
  },
  deleteNominee(nomineeId: string) {
    return del<{ status: string; nominee_id: string }>(
      `/api/v1/beneficiary/nominees/${encodeURIComponent(nomineeId)}`,
    );
  },
  listBeneficiaryGrievances() {
    return apiClient.get<GrievanceTicketResponse[]>("/api/v1/beneficiary/grievances");
  },
  submitGrievance(payload: {
    category: string;
    description: string;
    pseudonym_id?: string;
    awc_id?: string;
    photo_media_id?: string;
    sms_updates?: boolean;
  }) {
    return apiClient.post<GrievanceTicketResponse>("/api/v1/beneficiary/grievances", payload);
  },
  getSmsPrefs() {
    return apiClient.get<Record<string, boolean>>("/api/v1/beneficiary/sms-prefs");
  },
  updateSmsPrefs(payload: Record<string, boolean>) {
    return patch<Record<string, boolean>>("/api/v1/beneficiary/sms-prefs", payload);
  },
  requestDpdpErase(pseudonymId: string, reason?: string) {
    return apiClient.post<Record<string, unknown>>("/api/v1/beneficiary/dpdp-erase", {
      pseudonym_id: pseudonymId,
      reason: reason ?? "Citizen self-service DPDP erasure",
    });
  },

  // Oversight & Server-Side Centre Scorecards
  listCentreVisits(awcId?: string, month?: string) {
    return apiClient.get<SupervisionVisitResponse[]>(
      `/api/v1/oversight/centre-visits${qs({ awc_id: awcId, month })}`,
    );
  },
  saveCentreVisit(payload: {
    awc_id: string;
    checklist_json: Record<string, boolean>;
    score_pct?: number;
    audit_remeasures_json?: Array<Record<string, unknown>>;
    photo_media_id?: string;
    gps_lat?: number;
    gps_lon?: number;
    notes?: string;
  }) {
    return apiClient.post<SupervisionVisitResponse>("/api/v1/oversight/centre-visits", payload);
  },
  listCentreWorkers(awcId?: string) {
    return apiClient.get<CentreWorkerItem[]>(
      `/api/v1/oversight/centre-workers${qs({ awc_id: awcId })}`,
    );
  },
  listWorkerTasks(awcId?: string, done?: boolean) {
    return apiClient.get<WorkerTaskResponse[]>(
      `/api/v1/oversight/worker-tasks${qs({ awc_id: awcId, done })}`,
    );
  },
  createWorkerTask(payload: {
    awc_id: string;
    to_role: "AWW" | "ASHA";
    to_user_id?: string;
    case_id?: string;
    note_text: string;
    due_date?: string;
  }) {
    return apiClient.post<WorkerTaskResponse>("/api/v1/oversight/worker-tasks", payload);
  },
  markWorkerTaskDone(taskId: string) {
    return apiClient.post<WorkerTaskResponse>(
      `/api/v1/oversight/worker-tasks/${encodeURIComponent(taskId)}/done`,
      {},
    );
  },
  listFraudAlerts(status = "OPEN", awcId?: string) {
    return apiClient.get<FraudAlertItem[]>(
      `/api/v1/oversight/fraud-alerts${qs({ status, awc_id: awcId })}`,
    );
  },
  resolveFraudAlert(
    alertId: string,
    payload: {
      resolution_how: "VERIFIED_IN_PERSON" | "ASSIGNED_TO_WORKER";
      resolution_note: string;
      photo_object_id?: string;
      to_user_id?: string;
      to_role?: "AWW" | "ASHA";
      due_date?: string;
    },
  ) {
    return apiClient.post<FraudAlertItem>(
      `/api/v1/oversight/fraud-alerts/${encodeURIComponent(alertId)}/resolve`,
      payload,
    );
  },
  listOversightGrievances(status?: string, awcId?: string) {
    return apiClient.get<GrievanceTicketResponse[]>(
      `/api/v1/oversight/grievances${qs({ status, awc_id: awcId })}`,
    );
  },
  updateOversightGrievance(
    ticketId: string,
    payload: { status?: "OPEN" | "IN_PROGRESS" | "RESOLVED"; assigned_to_user_id?: string; resolution_notes?: string },
  ) {
    return patch<GrievanceTicketResponse>(
      `/api/v1/oversight/grievances/${encodeURIComponent(ticketId)}`,
      payload,
    );
  },
  getCentreScorecards(month?: string, awcId?: string) {
    return apiClient.get<CentreScorecardItem[]>(
      `/api/v1/analytics/centre-scorecards${qs({ month, awc_id: awcId })}`,
    );
  },
};
