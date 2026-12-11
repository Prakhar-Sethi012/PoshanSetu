import type {
  ActiveOtpItem,
  AwwRegistrationRequestItem,
  BeneficiaryAuthResponse,
  BeneficiaryDashboardResponse,
  BeneficiaryProfileResponse,
  CentreScorecardItem,
  CentreStatusResponse,
  CentreWorkerItem,
  DailyTrackResponse,
  FamilyRegistrationResponse,
  FraudAlertItem,
  GrievanceTicketResponse,
  HomeVisitResponse,
  KycStatusResponse,
  NomineeResponse,
  StockOrderResponse,
  StockSummaryResponse,
  SupervisionVisitResponse,
  WomanAdolescentRecord,
  WorkerTaskResponse,
} from "../phase3Types";

const todayIso = () => new Date().toISOString().slice(0, 10);
const nowIso = () => new Date().toISOString();

interface MockActiveOtpEntry extends ActiveOtpItem {
  refId: string;
}

let mockActiveOtps: MockActiveOtpEntry[] = [];

export function setMockActiveOtp(entry: MockActiveOtpEntry): void {
  mockActiveOtps = [
    entry,
    ...mockActiveOtps.filter(
      (item) => !(item.purpose === entry.purpose && item.refId === entry.refId),
    ),
  ];
}

export function consumeMockActiveOtp(purpose: string, refId?: string): void {
  mockActiveOtps = mockActiveOtps.filter((item) => {
    if (item.purpose !== purpose) return true;
    if (refId && item.refId !== refId) return true;
    return false;
  });
}

export function resetMockActiveOtps(): void {
  mockActiveOtps = [];
}

let mockCentreStatus: CentreStatusResponse | null = {
  status_id: "AST-MOCK-01",
  awc_id: "AWC-GDC-001",
  session_date: todayIso(),
  is_open: true,
  photo_media_id: "MED-MOCK-OPEN",
  gps_lat: 20.184,
  gps_lon: 80.003,
  recorded_by: "demo-aww-01",
  recorded_at: nowIso(),
};

const mockDailyChildren: DailyTrackResponse["children"] = [
  {
    pseudonym_id: "PS-GDC-C01",
    child_name: "Aarav Meshram",
    dob: "2022-04-12",
    sex: "M",
    attendance: true,
    morning_snack: true,
    hot_cooked_meal: false,
    verified_by: "PARENT",
    updated_at: nowIso(),
  },
  {
    pseudonym_id: "PS-GDC-C02",
    child_name: "Diya Madavi",
    dob: "2021-11-05",
    sex: "F",
    attendance: false,
    morning_snack: false,
    hot_cooked_meal: false,
    verified_by: null,
    updated_at: null,
  },
];

const mockHomeVisits: HomeVisitResponse[] = [
  {
    visit_id: "HV-MOCK-01",
    pseudonym_id: "PS-GDC-C01",
    awc_id: "AWC-GDC-001",
    actor_user_id: "demo-aww-01",
    visited_at: nowIso(),
    checklist_json: {
      feeding_counselled: true,
      hygiene_checked: true,
      danger_signs_checked: true,
      followup_agreed: true,
    },
    notes: "Mother counselled on energy-dense complementary feeding.",
    created_at: nowIso(),
  },
];

const mockWomen: WomanAdolescentRecord[] = [
  {
    pseudonym_id: "PS-GDC-W01",
    category: "PREGNANT",
    full_name: "Savita Kumari",
    dob: "1998-06-15",
    awc_id: "AWC-GDC-001",
    village_lgd_code: "538401",
    status: "ACTIVE",
    school_going_flag: false,
    gestational_week: 26,
    hb_g_dl: 9.2,
    edd_date: "2027-03-15",
    maternal_status: "PREGNANT",
  },
  {
    pseudonym_id: "PS-GDC-A01",
    category: "ADOLESCENT",
    full_name: "Priya Meshram",
    dob: "2011-08-20",
    awc_id: "AWC-GDC-001",
    village_lgd_code: "538401",
    status: "ACTIVE",
    school_going_flag: true,
    hb_g_dl: 10.4,
    latest_bmi: 18.4,
    latest_assessed_date: todayIso(),
  },
];

const mockRegRequests: AwwRegistrationRequestItem[] = [
  {
    request_id: "FREQ-MOCK-01",
    account_id: "ACC-DEMO-GDC-01",
    awc_id: "AWC-GDC-001",
    category: "CHILD_6M_3Y",
    beneficiary_name: "Rohan Gedam",
    guardian_name: "Kavita Gedam",
    phone: "9876543210",
    phone_last4: "3210",
    payload_json: { dob: "2025-05-10", sex: "M" },
    status: "PENDING",
    created_at: nowIso(),
  },
];

export const MOCK_LOW_STOCK_THRESHOLDS: Record<string, number> = {
  RUTF: 20,
  IFA: 50,
  THR: 15,
  F75_F100: 10,
  ORS_ZINC: 25,
};

export const MOCK_STOCK_DISPLAY_NAMES: Record<string, string> = {
  RUTF: "RUTF sachets",
  IFA: "IFA tablets",
  THR: "THR packets",
  F75_F100: "Hospital milk packets (F-75, F-100)",
  ORS_ZINC: "ORS + Zinc kits",
};

const mockStockBalances: Record<string, number> = {
  RUTF: 4,
  IFA: 35,
  THR: 80,
  F75_F100: 18,
  ORS_ZINC: 35,
};

const mockStockOrders: StockOrderResponse[] = [
  {
    order_id: "ORD-MOCK-01",
    scope_type: "AWC",
    scope_id: "AWC-GDC-001",
    item_type: "RUTF",
    requested_qty: 50,
    received_qty: 0,
    status: "ORDERED",
    ordered_by: "demo-aww-01",
    ordered_at: nowIso(),
    short_qty: 50,
  },
];

export function getMockStockState(): {
  balances: Record<string, number>;
  openOrders: StockOrderResponse[];
} {
  return {
    balances: { ...mockStockBalances },
    openOrders: mockStockOrders.filter((o) => o.status !== "RECEIVED"),
  };
}

export function resetMockStock(): void {
  Object.assign(mockStockBalances, { RUTF: 4, IFA: 35, THR: 80, F75_F100: 18, ORS_ZINC: 35 });
  mockStockOrders.splice(0, mockStockOrders.length, {
    order_id: "ORD-MOCK-01",
    scope_type: "AWC",
    scope_id: "AWC-GDC-001",
    item_type: "RUTF",
    requested_qty: 50,
    received_qty: 0,
    status: "ORDERED",
    ordered_by: "demo-aww-01",
    ordered_at: nowIso(),
    short_qty: 50,
  });
}

const mockNominees: NomineeResponse[] = [
  {
    nominee_id: "NOM-MOCK-01",
    account_id: "ACC-DEMO-GDC-01",
    nominee_name: "Kamala Devi",
    nominee_phone_last4: "1122",
    relation: "Grandmother",
    verified_at: nowIso(),
    is_active: true,
    created_at: nowIso(),
  },
];

const mockGrievances: GrievanceTicketResponse[] = [
  {
    ticket_id: "GRV-MOCK-01",
    account_id: "ACC-DEMO-GDC-01",
    awc_id: "AWC-GDC-001",
    sector_id: "GDC-SEC-01",
    category: "THR_SHORTAGE",
    description: "THR packet for this month has not been received yet.",
    sms_updates: true,
    status: "OPEN",
    timeline_json: [{ event: "SUBMITTED", at: nowIso(), by: "ACC-DEMO-GDC-01" }],
    created_at: nowIso(),
  },
];

const mockVisits: SupervisionVisitResponse[] = [
  {
    visit_id: "SUPV-MOCK-01",
    awc_id: "AWC-GDC-001",
    sector_id: "GDC-SEC-01",
    block_id: "GDC-BLK-01",
    inspector_user_id: "demo-sup-01",
    inspector_role: "SUPERVISOR",
    visited_at: nowIso(),
    checklist_json: { scale_calibrated: true, thr_register_updated: true },
    score_pct: 88,
    notes: "Routine sector inspection",
    created_at: nowIso(),
  },
];

const mockTasks: WorkerTaskResponse[] = [
  {
    task_id: "TSK-MOCK-01",
    awc_id: "AWC-GDC-001",
    from_user_id: "demo-sup-01",
    from_role: "SUPERVISOR",
    to_user_id: "demo-aww-01",
    to_role: "AWW",
    note_text: "Complete physical THR stock count before Friday",
    due_date: todayIso(),
    done: false,
    created_at: nowIso(),
  },
];

const mockFraudAlerts: FraudAlertItem[] = [
  {
    alert_id: "FRD-MOCK-01",
    aww_user_id: "demo-aww-01",
    awc_id: "AWC-GDC-001",
    indicator_code: "FALLBACK_SPIKE",
    severity: "MEDIUM",
    details_json: { fallback_pct: 42 },
    status: "OPEN",
    created_at: nowIso(),
  },
];

let mockSmsPrefs: Record<string, boolean> = {
  complaint_updates: true,
  ration_reminders: true,
  vaccine_reminders: true,
  checkup_reminders: true,
};

let mockLocale = "en";

function parseBody(body: unknown): Record<string, unknown> {
  if (!body) return {};
  if (typeof body === "object") return body as Record<string, unknown>;
  if (typeof body === "string") {
    try {
      return JSON.parse(body) as Record<string, unknown>;
    } catch {
      return {};
    }
  }
  return {};
}

export function handlePhase3Mock(
  method: string,
  normalized: string,
  body?: unknown,
  queryString = "",
): unknown | undefined {
  const m = method.toUpperCase();
  const b = parseBody(body);
  const qp = new URLSearchParams(queryString);

  // AWW endpoints
  if (m === "GET" && normalized === "/api/v1/aww/centre-status") {
    return mockCentreStatus;
  }
  if (m === "POST" && normalized === "/api/v1/aww/centre-status") {
    mockCentreStatus = {
      status_id: `AST-${Date.now()}`,
      awc_id: "AWC-GDC-001",
      session_date: String(b.session_date ?? todayIso()),
      is_open: Boolean(b.is_open ?? true),
      photo_media_id: String(b.photo_media_id ?? "MED-MOCK"),
      gps_lat: (b.gps_lat as number) ?? null,
      gps_lon: (b.gps_lon as number) ?? null,
      recorded_by: "demo-aww-01",
      recorded_at: nowIso(),
    };
    return mockCentreStatus;
  }
  if (m === "GET" && normalized === "/api/v1/aww/daily-track") {
    return {
      date: qp.get("date") ?? todayIso(),
      awc_id: qp.get("awc_id") ?? "AWC-GDC-001",
      is_centre_open: Boolean(mockCentreStatus?.is_open),
      is_past_locked: false,
      children: mockDailyChildren,
    } satisfies DailyTrackResponse;
  }
  if (m === "POST" && normalized === "/api/v1/aww/daily-track") {
    const items = (b.items as Array<Record<string, unknown>>) ?? [];
    for (const it of items) {
      const target = mockDailyChildren.find((c) => c.pseudonym_id === it.pseudonym_id);
      if (target) {
        target.attendance = Boolean(it.attendance);
        target.morning_snack = Boolean(it.morning_snack);
        target.hot_cooked_meal = Boolean(it.hot_cooked_meal);
        target.verified_by = String(it.verified_by ?? "PARENT");
        target.updated_at = nowIso();
      }
    }
    return {
      date: String(b.track_date ?? todayIso()),
      awc_id: "AWC-GDC-001",
      is_centre_open: true,
      is_past_locked: false,
      children: mockDailyChildren,
    };
  }
  if (m === "GET" && normalized === "/api/v1/aww/home-visits") {
    return mockHomeVisits;
  }
  if (m === "POST" && normalized === "/api/v1/aww/home-visits") {
    const hv: HomeVisitResponse = {
      visit_id: `HV-${Date.now()}`,
      case_id: (b.case_id as string) ?? null,
      pseudonym_id: String(b.pseudonym_id ?? "PS-GDC-C01"),
      awc_id: "AWC-GDC-001",
      actor_user_id: "demo-aww-01",
      visited_at: nowIso(),
      checklist_json: (b.checklist_json as Record<string, boolean>) ?? {},
      notes: (b.notes as string) ?? null,
      created_at: nowIso(),
    };
    mockHomeVisits.unshift(hv);
    return hv;
  }
  if (m === "GET" && normalized === "/api/v1/aww/women") {
    const cat = qp.get("category");
    return cat ? mockWomen.filter((w) => w.category === cat) : mockWomen;
  }
  if (m === "POST" && normalized === "/api/v1/aww/women") {
    const rec: WomanAdolescentRecord = {
      pseudonym_id: `PS-GDC-W${mockWomen.length + 1}`,
      category: String(b.category ?? "PREGNANT"),
      full_name: String(b.full_name ?? "New Woman"),
      dob: String(b.dob ?? "1999-01-01"),
      awc_id: "AWC-GDC-001",
      village_lgd_code: "538401",
      status: "ACTIVE",
      school_going_flag: false,
      gestational_week: (b.gestational_week as number) ?? null,
      hb_g_dl: (b.hb_g_dl as number) ?? null,
    };
    mockWomen.unshift(rec);
    return rec;
  }
  if (m === "POST" && normalized === "/api/v1/aww/adolescents") {
    const rec: WomanAdolescentRecord = {
      pseudonym_id: `PS-GDC-A${mockWomen.length + 1}`,
      category: "ADOLESCENT",
      full_name: String(b.full_name ?? "Adolescent Girl"),
      dob: String(b.dob ?? "2011-05-10"),
      awc_id: "AWC-GDC-001",
      village_lgd_code: "538401",
      status: "ACTIVE",
      school_going_flag: Boolean(b.school_going_flag ?? true),
    };
    mockWomen.unshift(rec);
    return rec;
  }
  if (m === "POST" && /^\/api\/v1\/aww\/adolescents\/[^/]+\/assessments$/.test(normalized)) {
    const w = Number(b.weight_kg ?? 42);
    const h = Number(b.height_cm ?? 150);
    const hb = b.hb_g_dl !== undefined ? Number(b.hb_g_dl) : null;
    return {
      assessment_id: `ADOLA-${Date.now()}`,
      pseudonym_id: normalized.split("/")[4],
      awc_id: "AWC-GDC-001",
      assessed_date: todayIso(),
      weight_kg: w,
      height_cm: h,
      bmi: Number((w / (h / 100) ** 2).toFixed(2)),
      hb_g_dl: hb,
      ifa_tablets_given: Number(b.ifa_tablets_given ?? 0),
      school_going_flag: Boolean(b.school_going_flag ?? true),
      severe_anaemia_flag: hb !== null && hb < 7.0,
      recorded_by: "demo-aww-01",
      created_at: nowIso(),
    };
  }
  if (m === "GET" && normalized === "/api/v1/aww/registration-requests") {
    const st = qp.get("status");
    return st ? mockRegRequests.filter((r) => r.status === st) : mockRegRequests;
  }
  if (m === "POST" && /^\/api\/v1\/aww\/registration-requests\/[^/]+\/(approve|reject)$/.test(normalized)) {
    const parts = normalized.split("/");
    const reqId = parts[4];
    const action = parts[5];
    const row = mockRegRequests.find((r) => r.request_id === reqId);
    if (row) {
      row.status = action === "approve" ? "APPROVED" : "REJECTED";
      row.reviewed_at = nowIso();
      if (action === "approve") row.created_pseudonym_id = `PS-GDC-${Date.now().toString().slice(-4)}`;
    }
    return row ?? mockRegRequests[0];
  }

  // Lifecycle endpoints
  if (m === "POST" && /^\/api\/v1\/identity\/beneficiaries\/[^/]+\/move-to-lactating$/.test(normalized)) {
    return {
      mother_pseudonym_id: normalized.split("/")[4],
      beneficiary_type: "LACTATING",
      lactating_since: String(b.delivery_date ?? todayIso()),
      baby_pseudonym_id: b.baby_name ? `PS-GDC-NB${Date.now().toString().slice(-3)}` : null,
      maternal_status: "LACTATING",
    };
  }
  if (m === "POST" && /^\/api\/v1\/identity\/beneficiaries\/[^/]+\/migrate$/.test(normalized)) {
    return {
      pseudonym_id: normalized.split("/")[4],
      direction: String(b.direction ?? "OUT"),
      awc_id: String(b.target_awc_id ?? "AWC-GDC-001"),
      migration_status: b.direction === "OUT" ? "MIGRATED_OUT" : "ACTIVE",
    };
  }
  if (m === "GET" && normalized === "/api/v1/identity/beneficiaries/category-changes") {
    return [
      {
        pseudonym_id: "PS-GDC-C01",
        awc_id: "AWC-GDC-001",
        dob: "2023-12-10",
        age_months: 35,
        current_band: "6m-3y",
        upcoming_band: "3-6y",
        days_to_transition: 12,
      },
    ];
  }
  if (m === "GET" && normalized === "/api/v1/identity/beneficiaries/tenure") {
    return [];
  }

  // Stock endpoints
  if (m === "GET" && normalized === "/api/v1/stock/summary") {
    const reqAwc = qp.get("awc_id");
    return {
      scope_type: reqAwc ? "AWC" : "BLOCK",
      scope_id: reqAwc ?? "GDC-BLK-01",
      scope_name: reqAwc ? reqAwc : "Aheri Block",
      balances: { ...mockStockBalances },
      low_stock_alerts: Object.entries(mockStockBalances)
        .filter(([item_type, bal]) => bal < (MOCK_LOW_STOCK_THRESHOLDS[item_type] ?? 20))
        .map(([item_type, balance]) => ({
          item_type,
          display_name: MOCK_STOCK_DISPLAY_NAMES[item_type] ?? item_type,
          balance,
          threshold: MOCK_LOW_STOCK_THRESHOLDS[item_type] ?? 20,
        })),
      recent_entries: [],
      open_orders: mockStockOrders.filter((o) => o.status !== "RECEIVED"),
    } satisfies StockSummaryResponse;
  }
  if (m === "POST" && normalized === "/api/v1/stock/intake") {
    const it = String(b.item_type ?? "RUTF");
    const qty = Number(b.quantity ?? 0);
    mockStockBalances[it] = (mockStockBalances[it] ?? 0) + qty;
    return {
      entry_id: `STK-${Date.now()}`,
      scope_type: "AWC",
      scope_id: "AWC-GDC-001",
      item_type: it,
      txn_type: "RECEIVE",
      delta_units: qty,
      balance_after: mockStockBalances[it],
      recorded_by: "demo-aww-01",
      recorded_at: nowIso(),
    };
  }
  if (m === "POST" && normalized === "/api/v1/stock/count") {
    const it = String(b.item_type ?? "RUTF");
    const counted = Number(b.counted_qty ?? 0);
    const prior = mockStockBalances[it] ?? 0;
    const disc = counted - prior;
    mockStockBalances[it] = counted;
    return {
      entry: {
        entry_id: `STK-${Date.now()}`,
        scope_type: "AWC",
        scope_id: "AWC-GDC-001",
        item_type: it,
        txn_type: "COUNT",
        delta_units: disc,
        balance_after: counted,
        recorded_by: "demo-aww-01",
        recorded_at: nowIso(),
      },
      prior_balance: prior,
      discrepancy: disc,
      warning: disc !== 0 ? `Physical count discrepancy of ${disc} units` : null,
    };
  }
  if (m === "POST" && normalized === "/api/v1/stock/orders") {
    const ord: StockOrderResponse = {
      order_id: `ORD-${Date.now()}`,
      scope_type: "AWC",
      scope_id: "AWC-GDC-001",
      item_type: String(b.item_type ?? "RUTF"),
      requested_qty: Number(b.requested_qty ?? 20),
      received_qty: 0,
      status: "ORDERED",
      ordered_by: "demo-aww-01",
      ordered_at: nowIso(),
      short_qty: Number(b.requested_qty ?? 20),
    };
    mockStockOrders.unshift(ord);
    return ord;
  }
  if (m === "POST" && /^\/api\/v1\/stock\/orders\/[^/]+\/receive$/.test(normalized)) {
    const oid = normalized.split("/")[4];
    const ord = mockStockOrders.find((o) => o.order_id === oid) ?? mockStockOrders[0];
    const rcv = Number(b.received_qty ?? ord.requested_qty);
    ord.received_qty += rcv;
    ord.status = ord.received_qty >= ord.requested_qty ? "RECEIVED" : "PARTIAL";
    ord.short_qty = Math.max(0, ord.requested_qty - ord.received_qty);
    mockStockBalances[ord.item_type] = (mockStockBalances[ord.item_type] ?? 0) + rcv;
    return ord;
  }

  // Beneficiary endpoints
  if (m === "POST" && (normalized === "/api/v1/beneficiary/auth/login" || normalized === "/api/v1/beneficiary/auth/register-account")) {
    return {
      access_token: "mock-beneficiary-jwt",
      token_type: "bearer",
      expires_in: 900,
      account_id: "ACC-DEMO-GDC-01",
      phone_last4: "3210",
      preferred_locale: mockLocale,
      sms_prefs: { ...mockSmsPrefs },
      members: [
        {
          link_id: "HM-MOCK-01",
          pseudonym_id: "PS-GDC-C01",
          relation: "CHILD",
          category: "CHILD",
          full_name: "Aarav Meshram",
          awc_id: "AWC-GDC-001",
          dob: "2024-04-12",
          sex: "M",
        },
      ],
    } satisfies BeneficiaryAuthResponse;
  }
  if (m === "GET" && normalized === "/api/v1/beneficiary/me") {
    return {
      account_id: "ACC-DEMO-GDC-01",
      phone_last4: "3210",
      preferred_locale: mockLocale,
      sms_prefs: { ...mockSmsPrefs },
      members: [
        {
          link_id: "HM-MOCK-01",
          pseudonym_id: "PS-GDC-C01",
          relation: "CHILD",
          category: "CHILD",
          full_name: "Aarav Meshram",
          awc_id: "AWC-GDC-001",
          dob: "2024-04-12",
          sex: "M",
        },
      ],
      member_count: 1,
      max_members: 5,
    } satisfies BeneficiaryProfileResponse;
  }
  if (m === "PATCH" && normalized === "/api/v1/beneficiary/me") {
    if (b.preferred_locale) mockLocale = String(b.preferred_locale);
    if (b.sms_prefs) mockSmsPrefs = { ...mockSmsPrefs, ...(b.sms_prefs as Record<string, boolean>) };
    return handlePhase3Mock("GET", "/api/v1/beneficiary/me");
  }
  if (m === "GET" && normalized === "/api/v1/beneficiary/active-otp") {
    const nowMs = Date.now();
    mockActiveOtps = mockActiveOtps.filter(
      (item) => new Date(item.expires_at).getTime() > nowMs,
    );
    return mockActiveOtps.map(({ purpose, code, requested_by, expires_at }) => ({
      purpose,
      code,
      requested_by,
      expires_at,
    }));
  }
  if (m === "GET" && normalized === "/api/v1/beneficiary/dashboard") {
    return {
      account_id: "ACC-DEMO-GDC-01",
      member_count: 1,
      members: [
        {
          pseudonym_id: "PS-GDC-C01",
          full_name: "Aarav Meshram",
          awc_id: "AWC-GDC-001",
          category: "CHILD",
          relation: "CHILD",
          dob: "2024-04-12",
          sex: "M",
          latest_measurement: { weight_kg: 11.2, height_cm: 82.5, whz: -1.1, measurement_date: todayIso() },
          recent_cases: [],
          post_discharge_tasks: [],
          recent_handovers: [{ handover_id: "HO-MOCK-01", item_type: "THR", status: "VERIFIED_COMPLETED", initiated_at: nowIso() }],
          recent_anc_visits: [],
          birth_records: [],
        },
      ],
    } satisfies BeneficiaryDashboardResponse;
  }
  if (m === "POST" && (normalized === "/api/v1/beneficiary/register-request/initiate-otp" || normalized === "/api/v1/beneficiary/kyc/initiate-otp")) {
    return { otp_sent: true, expires_in_seconds: 900, debug_otp: "123456" };
  }
  if (m === "POST" && normalized === "/api/v1/beneficiary/register-request") {
    const req: FamilyRegistrationResponse = {
      request_id: `FREQ-${Date.now()}`,
      account_id: "ACC-DEMO-GDC-01",
      awc_id: String(b.awc_id ?? "AWC-GDC-001"),
      category: String(b.category ?? "CHILD_6M_3Y"),
      phone_last4: "3210",
      status: "PENDING",
      created_at: nowIso(),
    };
    return req;
  }
  if (m === "GET" && normalized === "/api/v1/beneficiary/register-requests") {
    return mockRegRequests.map((r) => ({
      request_id: r.request_id,
      account_id: r.account_id,
      awc_id: r.awc_id,
      category: r.category,
      phone_last4: r.phone_last4,
      status: r.status,
      review_notes: r.review_notes,
      created_pseudonym_id: r.created_pseudonym_id,
      created_at: r.created_at,
      reviewed_at: r.reviewed_at,
    }));
  }
  if (m === "GET" && normalized === "/api/v1/beneficiary/kyc") {
    return {
      account_id: "ACC-DEMO-GDC-01",
      id_type: "ABHA",
      id_last4: "9876",
      ekyc_verified_at: nowIso(),
      frs_enrolled_at: nowIso(),
      biometric_consent_given: true,
      nominees: mockNominees.filter((n) => n.is_active),
    } satisfies KycStatusResponse;
  }
  if (m === "POST" && (normalized === "/api/v1/beneficiary/kyc/verify" || normalized === "/api/v1/beneficiary/kyc/frs")) {
    return handlePhase3Mock("GET", "/api/v1/beneficiary/kyc");
  }
  if (m === "GET" && normalized === "/api/v1/beneficiary/nominees") {
    return mockNominees.filter((n) => n.is_active);
  }
  if (m === "POST" && normalized === "/api/v1/beneficiary/nominees") {
    const nom: NomineeResponse = {
      nominee_id: `NOM-${Date.now()}`,
      account_id: "ACC-DEMO-GDC-01",
      nominee_name: String(b.nominee_name ?? "Nominee"),
      nominee_phone_last4: String(b.nominee_phone ?? "0000").slice(-4),
      relation: String(b.relation ?? "FAMILY"),
      verified_at: nowIso(),
      is_active: true,
      created_at: nowIso(),
    };
    mockNominees.unshift(nom);
    return nom;
  }
  if (m === "DELETE" && /^\/api\/v1\/beneficiary\/nominees\/[^/]+$/.test(normalized)) {
    const nid = normalized.split("/")[4];
    const nom = mockNominees.find((n) => n.nominee_id === nid);
    if (nom) nom.is_active = false;
    return { status: "deactivated", nominee_id: nid };
  }
  if (m === "GET" && normalized === "/api/v1/beneficiary/grievances") {
    return mockGrievances;
  }
  if (m === "POST" && normalized === "/api/v1/beneficiary/grievances") {
    const t: GrievanceTicketResponse = {
      ticket_id: `GRV-${Date.now()}`,
      account_id: "ACC-DEMO-GDC-01",
      awc_id: String(b.awc_id ?? "AWC-GDC-001"),
      category: String(b.category ?? "OTHER"),
      description: String(b.description ?? ""),
      sms_updates: Boolean(b.sms_updates ?? true),
      status: "OPEN",
      timeline_json: [{ event: "SUBMITTED", at: nowIso(), by: "ACC-DEMO-GDC-01" }],
      created_at: nowIso(),
    };
    mockGrievances.unshift(t);
    return t;
  }
  if (m === "GET" && normalized === "/api/v1/beneficiary/sms-prefs") {
    return { ...mockSmsPrefs };
  }
  if (m === "PATCH" && normalized === "/api/v1/beneficiary/sms-prefs") {
    mockSmsPrefs = { ...mockSmsPrefs, ...(b as Record<string, boolean>) };
    return { ...mockSmsPrefs };
  }

  // Oversight & Scorecards
  if (m === "GET" && normalized === "/api/v1/oversight/centre-visits") {
    return mockVisits;
  }
  if (m === "POST" && normalized === "/api/v1/oversight/centre-visits") {
    const v: SupervisionVisitResponse = {
      visit_id: `SUPV-${Date.now()}`,
      awc_id: String(b.awc_id ?? "AWC-GDC-001"),
      sector_id: "GDC-SEC-01",
      block_id: "GDC-BLK-01",
      inspector_user_id: "demo-sup-01",
      inspector_role: "SUPERVISOR",
      visited_at: nowIso(),
      checklist_json: (b.checklist_json as Record<string, boolean>) ?? {},
      score_pct: Number(b.score_pct ?? 90),
      notes: (b.notes as string) ?? null,
      created_at: nowIso(),
    };
    mockVisits.unshift(v);
    return v;
  }
  if (m === "GET" && normalized === "/api/v1/oversight/centre-workers") {
    return [
      { user_id: "demo-aww-01", full_name: "Sunita Gawde", role: "AWW", awc_id: "AWC-GDC-001", village_lgd_code: "538401" },
      { user_id: "demo-asha-01", full_name: "Meena Madavi", role: "ASHA", awc_id: "AWC-GDC-001", village_lgd_code: "538401" },
    ] satisfies CentreWorkerItem[];
  }
  if (m === "GET" && normalized === "/api/v1/oversight/worker-tasks") {
    return mockTasks;
  }
  if (m === "POST" && normalized === "/api/v1/oversight/worker-tasks") {
    const t: WorkerTaskResponse = {
      task_id: `TSK-${Date.now()}`,
      awc_id: String(b.awc_id ?? "AWC-GDC-001"),
      from_user_id: "demo-sup-01",
      from_role: "SUPERVISOR",
      to_user_id: (b.to_user_id as string) ?? null,
      to_role: String(b.to_role ?? "AWW"),
      case_id: (b.case_id as string) ?? null,
      note_text: String(b.note_text ?? ""),
      due_date: (b.due_date as string) ?? null,
      done: false,
      created_at: nowIso(),
    };
    mockTasks.unshift(t);
    return t;
  }
  if (m === "POST" && /^\/api\/v1\/oversight\/worker-tasks\/[^/]+\/done$/.test(normalized)) {
    const tid = normalized.split("/")[4];
    const t = mockTasks.find((x) => x.task_id === tid) ?? mockTasks[0];
    t.done = true;
    t.done_by = "demo-aww-01";
    t.done_at = nowIso();
    return t;
  }
  if (m === "GET" && normalized === "/api/v1/oversight/fraud-alerts") {
    const st = qp.get("status");
    return st ? mockFraudAlerts.filter((a) => a.status === st) : mockFraudAlerts;
  }
  if (m === "POST" && /^\/api\/v1\/oversight\/fraud-alerts\/[^/]+\/resolve$/.test(normalized)) {
    const aid = normalized.split("/")[4];
    const a = mockFraudAlerts.find((x) => x.alert_id === aid) ?? mockFraudAlerts[0];
    a.resolution_how = String(b.resolution_how ?? "VERIFIED_IN_PERSON");
    a.resolution_note = String(b.resolution_note ?? "");
    a.status = a.resolution_note.startsWith("[Escalate to CDPO]")
      ? "ESCALATED"
      : "RESOLVED";
    a.resolved_at = nowIso();
    return a;
  }
  if (m === "GET" && normalized === "/api/v1/oversight/grievances") {
    return mockGrievances;
  }
  if (m === "PATCH" && /^\/api\/v1\/oversight\/grievances\/[^/]+$/.test(normalized)) {
    const tid = normalized.split("/")[4];
    const g = mockGrievances.find((x) => x.ticket_id === tid) ?? mockGrievances[0];
    if (b.status) g.status = String(b.status);
    if (b.assigned_to_user_id !== undefined) {
      g.assigned_to_user_id = b.assigned_to_user_id ? String(b.assigned_to_user_id) : null;
    }
    if (b.resolution_notes) g.resolution_notes = String(b.resolution_notes);
    if (g.status === "RESOLVED") g.resolved_at = nowIso();
    g.timeline_json.push({
      event: `STATUS_${g.status}`,
      status: g.status,
      assigned_to_user_id: g.assigned_to_user_id,
      note: b.resolution_notes,
      at: nowIso(),
    });
    return g;
  }
  if (m === "GET" && normalized === "/api/v1/analytics/centre-scorecards") {
    return [
      {
        awc_id: "AWC-GDC-001",
        sector_id: "GDC-SEC-01",
        block_id: "GDC-BLK-01",
        month: qp.get("month") ?? todayIso().slice(0, 7),
        measured_count: 42,
        valid_count: 39,
        flagged_count: 3,
        sam_count: 4,
        mam_count: 9,
        open_cases: 5,
        referred_cases: 2,
        in_nrc_cases: 1,
        discharged_cases: 1,
        closed_cases: 8,
        total_handovers: 38,
        confirmed_count: 34,
        disputed_count: 1,
        flagged_for_review_count: 2,
        fallback_completed_count: 3,
        quality_score: 92.9,
        visited_this_month: true,
        last_visit_score_pct: 88,
        open_grievances_count: 1,
        open_fraud_alerts_count: 1,
        trend: [
          { month: "2026-10", measured_count: 38, confirmed_rations: 31, sam_count: 5 },
          { month: "2026-11", measured_count: 40, confirmed_rations: 33, sam_count: 4 },
          { month: "2026-12", measured_count: 42, confirmed_rations: 34, sam_count: 4 },
        ],
      },
    ] satisfies CentreScorecardItem[];
  }

  return undefined;
}
