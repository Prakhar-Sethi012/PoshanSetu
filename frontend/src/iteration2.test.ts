import { beforeEach, describe, expect, it, vi } from "vitest";
import { apiClient, ApiError } from "./api/client";
import { errorKey } from "./core/errors";
import { flushOutbox, readOutbox, saveEvent } from "./core/outbox";
import { readNumber } from "./core/ui/forms";
import { resources } from "./i18n";
import {
  closeProblem,
  closeProof,
  DANGER_SIGNS,
  dueState,
  flagTone,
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
