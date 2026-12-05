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
