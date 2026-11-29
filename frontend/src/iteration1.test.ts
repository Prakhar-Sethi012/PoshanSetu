import { afterEach, describe, expect, it, vi } from "vitest";
import { ApiError, PoshanApiClient } from "./api/client";
import { MOCK_CASE_LIST, MOCK_HANDOVER_KPI, MOCK_MEASUREMENT_LIST } from "./api/mocks";
import { scopedKey } from "./core/storage";
import { resources } from "./i18n";
import { LANGUAGES, intlLocale, isTranslated } from "./i18n/languages";
import { isMpin, isPhone, normalizeLoginId } from "./portals/entry/loginRules";
import { EMPTY_DAY, markAll, setMark, summarize } from "./portals/frontline/aww/dailyTrack";
import { summarizeWork } from "./portals/frontline/aww/dashboardSummary";
import { ageInMonths, childCategory, shiftDay } from "./portals/frontline/aww/dates";

function keysOf(value: unknown, prefix = ""): string[] {
  if (typeof value !== "object" || value === null) return [prefix];
  return Object.entries(value).flatMap(([key, child]) =>
    keysOf(child, prefix ? `${prefix}.${key}` : key),
  );
}

describe("translations", () => {
  for (const ns of ["common", "clinical", "consent", "errors"] as const) {
    it(`${ns} has the same keys in English, Marathi and Hindi`, () => {
      const english = keysOf(resources.en[ns]).sort();
      expect(keysOf(resources.mr[ns]).sort()).toEqual(english);
      expect(keysOf(resources.hi[ns]).sort()).toEqual(english);
    });
  }

  it("every key written in the screens exists", () => {
    const known = new Set([...keysOf(resources.en.common), ...keysOf(resources.en.errors)]);
    const sources = import.meta.glob("./**/*.tsx", { query: "?raw", import: "default", eager: true });
    const missing = Object.values(sources as Record<string, string>)
      .flatMap((code) => [...code.matchAll(/\bt\(\s*"([^"]+)"/g)].map((match) => match[1]))
      .filter((key) => !known.has(key));
    expect(missing).toEqual([]);
  });

  it("lists 24 languages and falls back to English formatting", () => {
    expect(new Set(LANGUAGES.map((item) => item.code)).size).toBe(24);
    expect(isTranslated("ta")).toBe(false);
    expect(intlLocale("ta")).toBe("en-IN-u-nu-latn");
    expect(intlLocale("mr")).toBe("mr-IN-u-nu-latn");
  });
});

describe("login rules", () => {
  it("cleans phone numbers but keeps user IDs", () => {
    expect(normalizeLoginId(" +91 98765 43210 ")).toBe("9876543210");
    expect(normalizeLoginId(" aww-gdc-001 ")).toBe("aww-gdc-001");
    expect(isPhone("98765")).toBe(false);
  });

  it("accepts exactly four digits", () => {
    expect(isMpin("1234")).toBe(true);
    expect(["123", "12345", "12a4", ""].some(isMpin)).toBe(false);
  });
});

describe("child age groups", () => {
  it("changes group on the exact birthday month", () => {
    expect(childCategory("2026-05-30", "2026-11-29")).toBe("infant");
    expect(childCategory("2026-05-29", "2026-11-29")).toBe("toddler");
    expect(childCategory("2023-11-29", "2026-11-29")).toBe("preschool");
    expect(childCategory("2020-11-30", "2026-11-29")).toBe("preschool");
    expect(childCategory("2020-11-29", "2026-11-29")).toBeNull();
  });

  it("rejects future and empty dates", () => {
    expect(childCategory("2026-11-30", "2026-11-29")).toBeNull();
    expect(childCategory("", "2026-11-29")).toBeNull();
    expect(ageInMonths("2026-11-30", "2026-11-29")).toBe(-1);
  });

  it("moves across month ends", () => {
    expect(shiftDay("2026-12-01", -1)).toBe("2026-11-30");
    expect(shiftDay("2028-02-28", 1)).toBe("2028-02-29");
  });
});

describe("daily track", () => {
  it("counts yes, no and left, and clears on a second tap", () => {
    let day = setMark(EMPTY_DAY, "attendance", "a", "yes");
    day = setMark(day, "attendance", "b", "no");
    expect(summarize(day, "attendance", ["a", "b", "c"])).toEqual({ yes: 1, no: 1, left: 1, total: 3 });
    day = setMark(day, "attendance", "b", "no");
    expect(summarize(day, "attendance", ["a", "b", "c"]).left).toBe(2);
    expect(EMPTY_DAY.attendance).toEqual({});
  });

  it("marking all snacks leaves attendance alone", () => {
    const day = markAll(EMPTY_DAY, "snack", ["a", "b"]);
    expect(summarize(day, "snack", ["a", "b"]).yes).toBe(2);
    expect(summarize(day, "attendance", ["a", "b"]).yes).toBe(0);
  });
});

describe("dashboard counts", () => {
  it("ignores closed cases and keeps waiting hand-overs out of confirmed", () => {
    const cases = {
      ...MOCK_CASE_LIST,
      items: [
        ...MOCK_CASE_LIST.items,
        { ...MOCK_CASE_LIST.items[0], case_id: "X", status: "CLOSED_RECOVERED" as const },
      ],
    };
    const work = summarizeWork(cases, MOCK_HANDOVER_KPI, MOCK_MEASUREMENT_LIST, "2026-11");
    expect(work.urgent).toBe(MOCK_CASE_LIST.items.filter((item) => item.is_express_lane).length);
    expect(work.verified).toBe(MOCK_HANDOVER_KPI.verified_deliveries);
    expect(work.pending).toBe(MOCK_HANDOVER_KPI.pending_ack);
  });
});

describe("session safety", () => {
  afterEach(() => vi.unstubAllGlobals());

  const json = (status: number, body: unknown) =>
    new Response(JSON.stringify(body), {
      status,
      headers: { "content-type": "application/json" },
    });

  it("keys phone storage by role and user", () => {
    expect(scopedKey({ role: "AWW", user_id: "u1" }, "x")).not.toBe(
      scopedKey({ role: "ASHA", user_id: "u1" }, "x"),
    );
  });

  it("refreshes once for parallel 401s, then retries each call", async () => {
    let fresh = false;
    vi.stubGlobal("fetch", vi.fn(async () => (fresh ? json(200, { ok: 1 }) : json(401, { detail: "expired" }))));
    const client = new PoshanApiClient({ mode: "live", baseUrl: "" });
    const refresh = vi.fn(async () => {
      await Promise.resolve();
      fresh = true;
      return true;
    });
    client.setRefreshHandler(refresh);
    await Promise.all([client.get("/api/v1/cases"), client.get("/api/v1/handovers/kpi")]);
    expect(refresh).toHaveBeenCalledTimes(1);
  });

  it("does not loop when the retry is also rejected, or on a wrong password", async () => {
    const fetchMock = vi.fn(async () => json(401, { detail: "no" }));
    vi.stubGlobal("fetch", fetchMock);
    const client = new PoshanApiClient({ mode: "live", baseUrl: "" });
    const refresh = vi.fn(async () => true);
    client.setRefreshHandler(refresh);
    await expect(client.get("/api/v1/cases")).rejects.toBeInstanceOf(ApiError);
    expect(fetchMock).toHaveBeenCalledTimes(2);
    await expect(client.post("/api/v1/auth/login", {})).rejects.toBeInstanceOf(ApiError);
    expect(refresh).toHaveBeenCalledTimes(1);
  });

  it("sends no stub role header when signed out in live mode", async () => {
    const fetchMock = vi.fn(async (_url: string, _init: RequestInit) => json(200, {}));
    vi.stubGlobal("fetch", fetchMock);
    const client = new PoshanApiClient({ mode: "live", baseUrl: "", devRole: undefined });
    await client.get("/api/v1/cases");
    expect(new Headers(fetchMock.mock.calls[0][1].headers).has("X-Dev-Role")).toBe(false);
  });
});
