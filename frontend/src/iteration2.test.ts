import { beforeEach, describe, expect, it, vi } from "vitest";
import { apiClient, ApiError, PoshanApiClient } from "./api/client";
import type { HandoverInitiateResponse } from "./api/types";
import { errorKey, serverErrorDetail } from "./core/errors";
import { flushOutbox, readOutbox, saveEvent } from "./core/outbox";
import { readNumber } from "./core/ui/forms";
import { resources } from "./i18n";
import {
  closeProblem,
  closeProof,
  DANGER_SIGNS,
  dueState,
  flagTone,
  measureProblem,
  weightAgeWarning,
  type CloseForm,
} from "./portals/frontline/people";
import { caseIdFromSlip, dischargeProblem, expiryCode } from "./portals/oversight/shared";

const FORM: CloseForm = { outcome: "", measurementId: "", place: "", date: "", verifier: "", notes: "" };
const OWNER = { role: "AWW", user_id: "test-aww" };

beforeEach(() => {
  const kept = new Map<string, string>();
  vi.stubGlobal("localStorage", {
    getItem: (key: string) => kept.get(key) ?? null,
    setItem: (key: string, value: string) => void kept.set(key, value),
    removeItem: (key: string) => void kept.delete(key),
  });
  vi.restoreAllMocks();
});

describe("numbers", () => {
  it("accepts a comma and rejects values the server would refuse", () => {
    expect(readNumber("6,4", 0.3, 60)).toBe(6.4);
    expect(readNumber(" ", 0.3, 60)).toBeNull();
    expect(readNumber("61", 0.3, 60)).toBeNaN();
    expect(readNumber("abc", 0.3, 60)).toBeNaN();
  });
});

describe("closing a case", () => {
  it("asks for the same proof as the server", () => {
    expect(closeProblem({ ...FORM, outcome: "RECOVERED_AT_AWC" })).toBe("measurement");
    expect(closeProblem({ ...FORM, outcome: "DIED" })).toBe("place");
    const full = { ...FORM, place: "PHC-1", date: "2026-11-20", verifier: "aww-1" };
    expect(closeProblem({ ...full, outcome: "DIED" })).toBeNull();
    expect(closeProblem({ ...full, outcome: "FAMILY_REFUSED_COUNSELLED" })).toBe("notes");
  });

  it("uses a free note only for moving away", () => {
    const full = { ...FORM, place: "Nagpur", date: "2026-11-20", verifier: "aww-1" };
    expect(closeProof({ ...full, outcome: "MIGRATED_OUT" })).toHaveProperty("location_note", "Nagpur");
    expect(closeProof({ ...full, outcome: "DIED" })).toHaveProperty("facility_id", "Nagpur");
    expect(closeProof({ ...FORM, outcome: "RECOVERED_AT_AWC", measurementId: "m1" })).toEqual({
      measurement_id: "m1",
    });
  });
});

describe("work list", () => {
  it("marks due work and dangerous flags", () => {
    const now = new Date(2026, 10, 29, 10, 0);
    expect(dueState(new Date(2026, 10, 29, 9, 0).toISOString(), now)).toBe("overdue");
    expect(dueState(new Date(2026, 10, 29, 23, 0).toISOString(), now)).toBe("today");
    expect(dueState(null, now)).toBe("none");
    expect(flagTone("SAM_COMPLICATED")).toBe("danger");
    expect(flagTone("MAM")).toBe("warn");
  });

  it("has words for every danger sign and error", () => {
    for (const sign of DANGER_SIGNS) expect(resources.en.common.sign).toHaveProperty(sign);
    for (const status of [403, 404, 409, 422, 429, 500, 503]) {
      expect(resources.en.errors).toHaveProperty(errorKey(new ApiError(status, "x", "/")));
    }
  });
});

describe("officer rules", () => {
  it("reads the case from a referral slip only", () => {
    expect(caseIdFromSlip(" PS:R:CASE-1:PS-2:A1B2C3D4 ")).toBe("CASE-1");
    expect(caseIdFromSlip("PS:C:PS-2:AWC-1:A1B2C3D4")).toBeNull();
    expect(caseIdFromSlip("PS:R::PS-2:A1B2C3D4")).toBeNull();
  });

  it("checks discharge weights like the server", () => {
    expect(dischargeProblem(null, 7, null)).toBe("admission");
    expect(dischargeProblem(6.8, 6.5, null)).toBe("discharge");
    expect(dischargeProblem(6.8, 7.9, 7)).toBe("target");
    expect(dischargeProblem(6.8, 6.8, null)).toBeNull();
    expect(dischargeProblem(6.8, 7.9, 8)).toBeNull();
  });

  it("accepts packets for this month or later", () => {
    const now = new Date(2026, 10, 29);
    expect(expiryCode("2026-11", now)).toBe("2611");
    expect(expiryCode("2027-06", now)).toBe("2706");
    expect(expiryCode("2026-10", now)).toBeNull();
    expect(expiryCode("2027-13", now)).toBeNull();
  });
});

describe("saved on phone", () => {
  const post = (answer: () => Promise<unknown>) =>
    vi.spyOn(apiClient, "post").mockImplementation(answer as never);

  it("keeps the record when there is no internet, then sends it", async () => {
    post(() => Promise.reject(new TypeError("offline")));
    expect(await saveEvent(OWNER, "MEASUREMENT_REMEASURE", { weight_kg: 7 }, "Child")).toBe("waiting");
    expect(readOutbox(OWNER)[0].payload).toEqual({ weight_kg: 7 });

    post(() => Promise.resolve({ results: [] }));
    await flushOutbox(OWNER);
    expect(readOutbox(OWNER)[0]).toMatchObject({ state: "sent", payload: {} });
  });

  it("keeps a refused record as a problem", async () => {
    post(() => Promise.reject(new ApiError(422, "bad", "/")));
    expect(await saveEvent(OWNER, "MEASUREMENT_REMEASURE", { weight_kg: 7 }, "Child")).toBe("problem");
    expect(readOutbox(OWNER)[0].payload).toEqual({ weight_kg: 7 });
  });

  it("does not send a finished record twice", async () => {
    const sent = post(() => Promise.resolve({ results: [] }));
    await saveEvent(OWNER, "MEASUREMENT_REMEASURE", {}, "Child");
    await flushOutbox(OWNER, true);
    expect(sent).toHaveBeenCalledTimes(1);
  });

  it("says no when the phone cannot keep it", async () => {
    vi.stubGlobal("localStorage", {
      getItem: () => null,
      setItem: () => {
        throw new Error("full");
      },
    });
    expect(await saveEvent(OWNER, "MEASUREMENT_REMEASURE", {}, "Child")).toBeNull();
  });
});

describe("single child QR handover mocks", () => {
  it("supports Yes path and blocks No-QR solo offline canvas with 409", async () => {
    const mockClient = new PoshanApiClient({ mode: "mock", baseUrl: "", devRole: "AWW" });

    // Forged / non-PS:C QR returns 400 ApiError
    await expect(
      mockClient.post("/api/v1/handovers/initiate", {
        pseudonym_id: "PS-GDC-104A2B",
        awc_id: "AWC-GDC-001",
        item_type: "THR_ENERGIZED_MIX",
        child_qr_present: true,
        child_qr_payload: "PS:B:BTH-1:MIX:2706:DEADBEEF",
      }),
    ).rejects.toMatchObject({ status: 400 });

    // No-QR initiates cleanly with OFFLINE_CANVAS excluded & reissue recommended
    const noQr = await mockClient.post<HandoverInitiateResponse>("/api/v1/handovers/initiate", {
      pseudonym_id: "PS-GDC-104A2B",
      awc_id: "AWC-GDC-001",
      item_type: "THR_ENERGIZED_MIX",
      child_qr_present: false,
      no_qr_reason: "CARD_LOST",
    });
    expect(noQr.child_qr_present).toBe(false);
    expect(noQr.qr_reissue_recommended).toBe(true);
    expect(noQr.allowed_verification_paths).not.toContain("OFFLINE_CANVAS");

    // Offline confirm without Child QR -> 409 Conflict
    await expect(
      mockClient.post("/api/v1/handovers/offline-confirm", {
        handover_id: noQr.handover_id,
        child_qr_present: true,
        signature_hash: "sig12345678",
        audio_played_flag: true,
      }),
    ).rejects.toMatchObject({ status: 409 });

    // The AWW cannot co-sign from her own session: 403
    await expect(
      mockClient.post("/api/v1/handovers/asha-cosign", {
        handover_id: noQr.handover_id,
        child_qr_present: false,
        no_qr_reason: "CARD_LOST",
      }),
    ).rejects.toMatchObject({ status: 403 });

    // ASHA co-sign without Child QR, from ASHA's own login, completes as a fallback
    const ashaClient = new PoshanApiClient({ mode: "mock", baseUrl: "", devRole: "ASHA" });
    const cosign = await ashaClient.post<HandoverInitiateResponse>("/api/v1/handovers/asha-cosign", {
      handover_id: noQr.handover_id,
      child_qr_present: false,
      no_qr_reason: "CARD_LOST",
      device_id: "DEV-ASHA-PHONE",
    });
    expect(cosign.status).toBe("FALLBACK_COMPLETED");
    expect(cosign.child_qr_present).toBe(false);
    // Stock leaving the centre and the family's receipt stay separate records
    expect(cosign.stock_movement_record?.event_type).toBe("INVENTORY_STOCK_DEDUCTED");
    expect(cosign.beneficiary_ack_record?.acknowledgement_method).toBe("INDEPENDENT_ASHA_CORROBORATION");
    expect(cosign.beneficiary_ack_record?.assurance_level).toBe("MEDIUM_ASHA_CORROBORATION");
  });

  it("rejects ASHA co-sign from the AWW's own phone with 409", async () => {
    const aww = new PoshanApiClient({ mode: "mock", baseUrl: "", devRole: "AWW" });
    const asha = new PoshanApiClient({ mode: "mock", baseUrl: "", devRole: "ASHA" });
    const started = await aww.post<HandoverInitiateResponse>("/api/v1/handovers/initiate", {
      pseudonym_id: "PS-GDC-208C1F",
      awc_id: "AWC-GDC-001",
      item_type: "THR_ENERGIZED_MIX",
      child_qr_present: false,
      no_qr_reason: "CARD_FORGOTTEN",
      device_id: "DEV-SHARED",
    });
    expect(started.beneficiary_ack_record?.acknowledged).toBe(false);
    await expect(
      asha.post("/api/v1/handovers/asha-cosign", {
        handover_id: started.handover_id,
        child_qr_present: false,
        no_qr_reason: "CARD_FORGOTTEN",
        device_id: "DEV-SHARED",
      }),
    ).rejects.toMatchObject({ status: 409 });
  });
});

describe("measurement plausibility & warnings", () => {
  it("allows extreme plausible SAM weight with amber warning while blocking typos and swapped H/W", () => {
    expect(measureProblem(17, 4.0, 70, 10.5)).toBeNull();
    expect(weightAgeWarning(17, 4.0)).toMatch(/Unusually low weight/);
    expect(weightAgeWarning(17, 10.2)).toBeNull();

    expect(measureProblem(17, 1.0, 70, null)?.field).toBe("weight");
    expect(measureProblem(17, 7800, 70, null)?.field).toBe("weight");
    expect(measureProblem(17, 70, 12, null)?.field).toBe("weight");
    expect(measureProblem(4, 5.5, 62, 12.0)?.field).toBe("arm");
  });

  it("extracts specific 400, 403, and 422 server details while filtering boilerplate", () => {
    expect(serverErrorDetail(new ApiError(400, "Unknown awc_id 'AWC-SB1-001'", "/api/v1/identity/mint"))).toBe(
      "Unknown awc_id 'AWC-SB1-001'",
    );
    expect(serverErrorDetail(new ApiError(400, "Bad Request", "/api/v1/identity/mint"))).toBeNull();
    expect(serverErrorDetail(new ApiError(422, "Child dob must be within 0 to 72 months", "/api/v1/identity/mint"))).toBe(
      "Child dob must be within 0 to 72 months",
    );
  });
});
