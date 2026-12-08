import { beforeEach, describe, expect, it, vi } from "vitest";
import { PoshanApiClient } from "./api/client";
import {
  addCommunityMuac,
  completeAshaVisit,
  getPortalState,
  resetPortalState,
  saveCounterReferralNote,
  saveDoctorTriage,
  updateAncAlert,
  updateEscortTracking,
} from "./api/mocks/portalState";
import type {
  CaseDetail,
  CaseReferralQrResponse,
  CaseVerifyArrivalResponse,
  HandoverEvent,
  HandoverKpiResponse,
  HandoverListResponse,
  MeasurementListResponse,
  PostDischargeFollowupResponse,
  PostDischargeTimelineResponse,
} from "./api/types";
import { homePathForRole } from "./core/auth/AuthContext";

beforeEach(() => {
  const store = new Map<string, string>();
  vi.stubGlobal("localStorage", {
    getItem: (key: string) => store.get(key) ?? null,
    setItem: (key: string, value: string) => void store.set(key, value),
    removeItem: (key: string) => void store.delete(key),
  });
  resetPortalState();
});

describe("role routing helpers", () => {
  it("routes ASHA to /asha/home and PHC_MO to /doctor/inbox without disturbing existing roles", () => {
    expect(homePathForRole("ASHA")).toBe("/asha/home");
    expect(homePathForRole("PHC_MO")).toBe("/doctor/inbox");
    expect(homePathForRole("AWW")).toBe("/home");
    expect(homePathForRole("SUPERVISOR")).toBe("/home");
    expect(homePathForRole("CDPO")).toBe("/home");
    expect(homePathForRole("DPO")).toBe("/home");
  });
});

describe("ASHA and PHC_MO reactive mock workflows", () => {
  it("updates PS-GDC-208C1F co-sign state and decrements pending KPI count", async () => {
    const asha = new PoshanApiClient({ mode: "mock", baseUrl: "", devRole: "ASHA" });
    await asha.post("/api/v1/demo/reset", {});

    const kpiBefore = await asha.get<HandoverKpiResponse>("/api/v1/handovers/kpi");
    const pendingBefore = await asha.get<HandoverListResponse>(
      "/api/v1/handovers?status=PENDING_BENEFICIARY_ACK&limit=50",
    );
    const target = pendingBefore.items.find((h) => h.pseudonym_id === "PS-GDC-208C1F");
    expect(target).toBeDefined();
    expect(target?.child_qr_present).toBe(false);

    const signed = await asha.post<HandoverEvent>("/api/v1/handovers/asha-cosign", {
      handover_id: target!.handover_id,
      child_qr_present: false,
      no_qr_reason: "CARD_LOST",
      device_id: "DEV-ASHA-01",
    });
    expect(signed.status).toBe("FALLBACK_COMPLETED");
    expect(signed.acknowledgement_method).toBe("INDEPENDENT_ASHA_CORROBORATION");

    const pendingAfter = await asha.get<HandoverListResponse>(
      "/api/v1/handovers?status=PENDING_BENEFICIARY_ACK&limit=50",
    );
    expect(pendingAfter.items.some((h) => h.pseudonym_id === "PS-GDC-208C1F")).toBe(false);

    const kpiAfter = await asha.get<HandoverKpiResponse>("/api/v1/handovers/kpi");
    expect(kpiAfter.pending_ack).toBe(kpiBefore.pending_ack - 1);
    expect(kpiAfter.verified_deliveries).toBe(kpiBefore.verified_deliveries + 1);
  });

  it("verifies slip A1B2C3D4, admits & discharges from NRC, and spawns Day 15/30/45/60 tasks", async () => {
    const doctor = new PoshanApiClient({ mode: "mock", baseUrl: "", devRole: "PHC_MO" });
    const asha = new PoshanApiClient({ mode: "mock", baseUrl: "", devRole: "ASHA" });
    await doctor.post("/api/v1/demo/reset", {});

    const qr = await doctor.get<CaseReferralQrResponse>("/api/v1/cases/CASE-GDC-001/referral-qr");
    expect(qr.qr_sig8).toBe("A1B2C3D4");

    const arrived = await doctor.post<CaseVerifyArrivalResponse>(
      "/api/v1/cases/CASE-GDC-001/verify-arrival",
      { sig8: "A1B2C3D4", transition_key: "arr-1" },
    );
    expect(arrived.status).toBe("ARRIVED_VERIFIED");

    const admitted = await doctor.post<CaseDetail>("/api/v1/cases/CASE-GDC-001/transition", {
      to_status: "IN_NRC_CARE",
      admission_weight_kg: 6.4,
      transition_key: "adm-1",
    });
    expect(admitted.status).toBe("IN_NRC_CARE");

    const discharged = await doctor.post<CaseDetail>("/api/v1/cases/CASE-GDC-001/discharge", {
      admission_weight_kg: 6.4,
      discharge_weight_kg: 7.1,
      target_weight_kg: 7.5,
      notes: "F-100 catch-up + Day 15-60 home watch",
      transition_key: "dis-1",
    });
    expect(discharged.status).toBe("POST_DISCHARGE_FOLLOWUP");

    const timeline = await asha.get<PostDischargeTimelineResponse>(
      "/api/v1/cases/CASE-GDC-001/post-discharge-timeline",
    );
    expect(timeline.tasks.map((t) => t.day_offset)).toEqual([15, 30, 45, 60]);
    expect(timeline.tasks.every((t) => t.status === "SCHEDULED")).toBe(true);

    const followup = await asha.post<PostDischargeFollowupResponse>(
      "/api/v1/cases/CASE-GDC-001/post-discharge-followup",
      { day_offset: 15, weight_kg: 7.25, oedema_grade: "NONE", danger_signs: [] },
    );
    expect(followup.task.status).toBe("COMPLETED");
  });

  it("enforces DPDP consent redaction and live toggling on Doctor case & measurements", async () => {
    const doctor = new PoshanApiClient({ mode: "mock", baseUrl: "", devRole: "PHC_MO" });
    await doctor.post("/api/v1/demo/reset", {});

    const revokedCase = await doctor.get<CaseDetail>("/api/v1/cases/CASE-GDC-009");
    expect(revokedCase.status).toBe("REDACTED");
    const hiddenGrowth = await doctor.get<MeasurementListResponse>(
      "/api/v1/measurements?pseudonym_id=PS-GDC-904R1V",
    );
    expect(hiddenGrowth.items).toHaveLength(0);

    // Granting consent reveals case details & historical growth for PHC Doctor
    await doctor.post("/api/v1/consent/offline-witness", {
      pseudonym_id: "PS-GDC-904R1V",
      phc_referral_sharing: true,
      abdm_record_sync: false,
      sms_notifications: true,
      locale: "en",
      notice_version: "DPDP-2025-v1",
      verbal_affirmation: true,
    });
    const revealedCase = await doctor.get<CaseDetail>("/api/v1/cases/CASE-GDC-009");
    expect(revealedCase.status).toBe("REFERRED");
    const revealedGrowth = await doctor.get<MeasurementListResponse>(
      "/api/v1/measurements?pseudonym_id=PS-GDC-904R1V",
    );
    expect(revealedGrowth.items.length).toBeGreaterThan(0);
  });

  it("tracks portal state mutations cleanly across ASHA and Doctor micro-actions", () => {
    updateEscortTracking({
      case_id: "CASE-GDC-001",
      status: "DELAYED",
      barrier_reason: "TRANSPORT_UNAVAILABLE",
      updated_at: "2026-12-05T06:00:00Z",
    });
    expect(getPortalState().escorts["CASE-GDC-001"].status).toBe("DELAYED");

    const muac = addCommunityMuac({
      pseudonym_id: "PS-GDC-515A1C",
      child_name: "Om Kumre",
      muac_cm: 11.1,
      screened_by: "demo-asha-01",
    });
    expect(muac.band).toBe("RED");
    expect(muac.urgent_aww_flag_raised).toBe(true);

    completeAshaVisit("HBNC-GDC-001", {
      visit_date: "2026-12-05",
      weight_kg: 1.9,
      temperature_c: 36.7,
      breastfeeding_ok: true,
      cord_care_ok: true,
      danger_signs: [],
      pnc_danger_signs: [],
      ifa_adherence: "REGULAR",
      urgent_phc_referred: false,
      logged_at: "2026-12-05T06:05:00Z",
    });
    expect(getPortalState().ashaVisits[0].status).toBe("COMPLETED");

    saveDoctorTriage({
      case_id: "CASE-GDC-001",
      pseudonym_id: "PS-GDC-104A2B",
      complications: [],
      oedema_grade: "NONE",
      appetite_test: "PASS",
      current_weight_kg: 6.4,
      disposition: "OUTPATIENT_CMAM",
      triaged_by: "demo-mo-01",
      triaged_at: "2026-12-05T06:10:00Z",
    });
    saveCounterReferralNote({
      case_id: "CASE-GDC-001",
      pseudonym_id: "PS-GDC-104A2B",
      discharge_weight_kg: 7.2,
      target_weight_kg: 7.5,
      feeding_instructions: "RUTF + home diet",
      care_note: "Review in 15 days",
      signed_by: "Dr. Anil Kumre",
      signed_at: "2026-12-05T06:15:00Z",
    });
    updateAncAlert("ANC-GDC-001", "IV_IRON_SUCROSE", "200mg IV Iron", "STABILIZED", "demo-mo-01");
    expect(getPortalState().ancAlerts[0].status).toBe("STABILIZED");
    expect(getPortalState().counterReferrals["CASE-GDC-001"].signed_by).toBe("Dr. Anil Kumre");
  });
});

describe("Batch 1 oversight frontend contracts", () => {
  it("prevents CDPO clinical clock hijack and enforces governance reason + stock/splink contracts", async () => {
    const cdpo = new PoshanApiClient({ mode: "mock", baseUrl: "", devRole: "CDPO" });
    const sup = new PoshanApiClient({ mode: "mock", baseUrl: "", devRole: "SUPERVISOR" });
    await cdpo.post("/api/v1/demo/reset", {});

    // CDPO gets 403 on clinical /acknowledge
    await expect(
      cdpo.post("/api/v1/cases/CASE-GDC-004/acknowledge", {}),
    ).rejects.toMatchObject({ status: 403 });

    // Non-escalated case returns 409 on /acknowledge-escalation; L2 returns 200 without setting acknowledged_at
    await expect(
      cdpo.post("/api/v1/cases/CASE-GDC-001/acknowledge-escalation", {}),
    ).rejects.toMatchObject({ status: 409 });

    const escAck = await cdpo.post<{ acknowledged_at: string | null; admin_actions: string[] }>(
      "/api/v1/cases/CASE-GDC-004/acknowledge-escalation",
      {},
    );
    expect(escAck.acknowledged_at).toBeNull();
    expect(escAck.admin_actions).toEqual(["Nudge Supervisor/PHC", "Log Watch Action"]);

    // Watch action requires non-empty notes
    await expect(
      cdpo.post("/api/v1/cases/CASE-GDC-004/watch-action", {
        action_type: "NUDGE_PHC",
        notes: "   ",
      }),
    ).rejects.toMatchObject({ status: 422 });

    const watch = await sup.post<{ action_type: string; acknowledged_at: string | null }>(
      "/api/v1/cases/CASE-GDC-001/watch-action",
      { action_type: "LOG_WATCH_ACTION", notes: "Following up with AWC worker" },
    );
    expect(watch.action_type).toBe("LOG_WATCH_ACTION");
    expect(watch.acknowledged_at).toBeNull();

    // Quiet Mode & Group Mode require 5+ non-whitespace reason chars
    await expect(
      cdpo.post("/api/v1/cdpo/shadow-mode", { enabled: true, duration_days: 14, reason: "a b " }),
    ).rejects.toMatchObject({ status: 422 });
    await expect(
      cdpo.post("/api/v1/cdpo/batch-triage", { active: true, duration_hours: 24 }),
    ).rejects.toMatchObject({ status: 422 });

    const quietOn = await cdpo.post<{ reason?: string | null; shadow_mode_until: string | null }>(
      "/api/v1/cdpo/shadow-mode",
      { enabled: true, duration_days: 14, reason: "Diarrhea camp in Sector 2" },
    );
    expect(quietOn.reason).toBe("Diarrhea camp in Sector 2");
    expect(quietOn.shadow_mode_until).not.toBeNull();

    // Splink queue provides non-empty match_reasons for both Supervisor and CDPO
    const supSplink = await sup.get<{ items: Array<{ match_reasons?: string[] }> }>("/api/v1/splink/queue");
    const cdpoSplink = await cdpo.get<{ items: Array<{ match_reasons?: string[] }> }>("/api/v1/splink/queue");
    expect((supSplink.items[0].match_reasons ?? []).length).toBeGreaterThan(0);
    expect((cdpoSplink.items[0].match_reasons ?? []).length).toBeGreaterThan(0);

    // Supply forecast & stock summary single source of truth
    const fc = await sup.get<Array<{
      items?: Array<{
        item_code: string;
        display_name: string;
        in_stock: number;
        min_threshold: number;
        on_order_qty: number;
        is_low_stock: boolean;
      }>;
      low_stock_items_count?: number;
    }>>("/api/v1/analytics/supply-forecast");
    const gdcItems = fc[0].items ?? [];
    const f75 = gdcItems.find((i) => i.item_code === "F75_F100");
    const rutf = gdcItems.find((i) => i.item_code === "RUTF");
    expect(f75?.display_name).toBe("Hospital milk packets (F-75, F-100)");
    expect(f75?.in_stock).toBe(18);
    expect(f75?.min_threshold).toBe(10);
    expect(f75?.is_low_stock).toBe(false);
    expect(rutf?.on_order_qty).toBe(50);
    expect(rutf?.is_low_stock).toBe(true);
    expect(fc[0].low_stock_items_count).toBe(gdcItems.filter((i) => i.is_low_stock).length);

    // Count update syncs across stock/summary and supply-forecast
    await cdpo.post("/api/v1/stock/count", { item_type: "RUTF", counted_qty: 20 });
    const fcAfter = await sup.get<typeof fc>("/api/v1/analytics/supply-forecast");
    const rutfAfter = (fcAfter[0].items ?? []).find((i) => i.item_code === "RUTF");
    expect(rutfAfter?.in_stock).toBe(20);
    expect(rutfAfter?.is_low_stock).toBe(false);
  });

  it("keeps Splink Find again queue synced and persists CDPO AWC assignment and watch action mutations", async () => {
    const cdpo = new PoshanApiClient({ mode: "mock", baseUrl: "", devRole: "CDPO" });
    await cdpo.post("/api/v1/demo/reset", {});

    // 1. Initial Splink queue has >= 2 pending pairs with match_reasons and zero-PII record summaries
    const sup = new PoshanApiClient({ mode: "mock", baseUrl: "", devRole: "SUPERVISOR" });
    const initialQueue = await cdpo.get<{
      items: Array<Record<string, unknown> & {
        review_id: string;
        view: string;
        match_reasons?: string[];
        left_summary?: { awc_id?: string | null; measurement_count?: number; consent_verified?: boolean } | null;
        right_summary?: { awc_id?: string | null; measurement_count?: number; consent_verified?: boolean } | null;
      }>;
    }>("/api/v1/splink/queue?status=PENDING");
    expect(initialQueue.items.length).toBeGreaterThanOrEqual(2);
    expect((initialQueue.items[1].match_reasons ?? []).length).toBeGreaterThan(0);
    expect(initialQueue.items[0].view).toBe("pseudonymised");
    expect(initialQueue.items[0]).not.toHaveProperty("left_child_name");
    expect(initialQueue.items[0]).not.toHaveProperty("left_mother_name");
    expect(initialQueue.items[0].left_summary?.awc_id).toBe("AWC-GDC-001");
    expect(initialQueue.items[0].left_summary?.measurement_count).toBeGreaterThan(
      initialQueue.items[0].right_summary?.measurement_count ?? 0,
    );
    const supQueue = await sup.get<typeof initialQueue>("/api/v1/splink/queue?status=PENDING");
    expect(supQueue.items[0].view).toBe("supervisor");
    expect(supQueue.items[0].left_summary?.consent_verified).toBe(true);

    // Resolve all initial pairs, then run Find again — queued count must match visible queue
    for (const pair of initialQueue.items) {
      await cdpo.post(`/api/v1/splink/${encodeURIComponent(pair.review_id)}/resolve`, {
        decision: "KEPT_SEPARATE",
        canonical_pseudonym_id: null,
      });
    }
    const runRes = await cdpo.post<{ queued_for_review_count: number }>("/api/v1/splink/run", {
      include_mother_child: true,
    });
    const refreshedQueue = await cdpo.get<{ items: Array<{ review_id: string }> }>(
      "/api/v1/splink/queue?status=PENDING",
    );
    expect(runRes.queued_for_review_count).toBeGreaterThan(0);
    expect(refreshedQueue.items.length).toBe(runRes.queued_for_review_count);

    // 2. AWC assignment & deactivation mutate state, return fresh refs, and update active_awcs
    const awcsBefore = await cdpo.get<Array<{ awc_id: string; sector_id: string; phc_id: string | null; is_active: boolean }>>(
      "/api/v1/cdpo/awcs",
    );
    const summaryBefore = await cdpo.get<{ active_awcs: number }>("/api/v1/cdpo/block-summary?month=2026-12");
    await cdpo.request("/api/v1/cdpo/awcs/AWC-GDC-001", {
      method: "PATCH",
      body: JSON.stringify({ sector_id: "GDC-SEC-02", phc_id: "PHC-GDC-02" }),
    });
    await cdpo.request("/api/v1/cdpo/awcs/AWC-GDC-001", {
      method: "PATCH",
      body: JSON.stringify({ is_active: false }),
    });
    const awcsAfter = await cdpo.get<typeof awcsBefore>("/api/v1/cdpo/awcs");
    const summaryAfter = await cdpo.get<{ active_awcs: number }>("/api/v1/cdpo/block-summary?month=2026-12");
    expect(awcsAfter).not.toBe(awcsBefore);
    const updatedAwc = awcsAfter.find((a) => a.awc_id === "AWC-GDC-001");
    expect(updatedAwc?.sector_id).toBe("GDC-SEC-02");
    expect(updatedAwc?.phc_id).toBe("PHC-GDC-02");
    expect(updatedAwc?.is_active).toBe(false);
    expect(summaryAfter.active_awcs).toBe(summaryBefore.active_awcs - 1);

    // Reactivate back so shared module mock array stays clean
    await cdpo.request("/api/v1/cdpo/awcs/AWC-GDC-001", {
      method: "PATCH",
      body: JSON.stringify({ is_active: true, sector_id: "GDC-SEC-01", phc_id: "PHC-GDC-01" }),
    });

    // 3. Watch action logs immediately to watch-actions
    const createdAction = await cdpo.post<{
      action_id: string;
      action_type: string;
      awc_id: string | null;
      reason: string;
    }>("/api/v1/cdpo/watch-actions", {
      action_type: "ROUTE_TO_NRC_MO",
      awc_id: "AWC-GDC-002",
      reason: "Nudge supervisor for weight check follow-up",
    });
    expect(createdAction.action_type).toBe("ROUTE_TO_NRC_MO");
    expect(createdAction.awc_id).toBe("AWC-GDC-002");
    expect(createdAction.reason).toBe("Nudge supervisor for weight check follow-up");
    const actionsLog = await cdpo.get<Array<{ action_id: string }>>("/api/v1/cdpo/watch-actions");
    expect(actionsLog.some((a) => a.action_id === createdAction.action_id)).toBe(true);
  });
});
