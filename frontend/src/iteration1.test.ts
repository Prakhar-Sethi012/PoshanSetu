import { afterEach, describe, expect, it, vi } from "vitest";
import { ApiError, PoshanApiClient, type SessionHooks } from "./api/client";
import {
  MOCK_CASE_LIST,
  MOCK_HANDOVER_KPI,
  MOCK_MEASUREMENT_LIST,
  MOCK_PRINCIPAL,
} from "./api/mocks";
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

  it("lists the 3 app languages and falls back to English formatting", () => {
    expect(LANGUAGES.map((item) => item.code)).toEqual(["mr", "hi", "en"]);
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

  const principal = { ...MOCK_PRINCIPAL };
  const token = { access_token: "new", refresh_token: "r2", principal };
  const makeClient = (renewDemo: SessionHooks["renewDemo"] = () => null) => {
    const client = new PoshanApiClient({ mode: "live", baseUrl: "" });
    const session = { renewDemo, onRefreshed: vi.fn(), onRefreshFailed: vi.fn() };
    client.setSessionHooks(session);
    return { client, session };
  };
  const refreshCalls = (calls: unknown[][]) =>
    calls.filter(([url]) => url === "/api/v1/auth/refresh").length;

  it("refreshes once for parallel 401s, then retries each call", async () => {
    let fresh = false;
    const fetchMock = vi.fn(async (url: string) => {
      if (url === "/api/v1/auth/refresh") {
        fresh = true;
        return json(200, token);
      }
      return fresh ? json(200, { ok: 1 }) : json(401, { detail: "expired" });
    });
    vi.stubGlobal("fetch", fetchMock);
    const { client, session } = makeClient();
    const results = await Promise.all([client.get("/api/v1/cases"), client.get("/api/v1/handovers/kpi")]);
    expect(results).toEqual([{ ok: 1 }, { ok: 1 }]);
    expect(refreshCalls(fetchMock.mock.calls)).toBe(1);
    expect(session.onRefreshed).toHaveBeenCalledTimes(1);
  });

  it("renews a demo session without the refresh endpoint", async () => {
    const fetchMock = vi.fn(async (_url: string, init: RequestInit) =>
      new Headers(init.headers).get("Authorization") === "Bearer new"
        ? json(200, { ok: 1 })
        : json(401, { detail: "expired" }),
    );
    vi.stubGlobal("fetch", fetchMock);
    const { client } = makeClient(() => Promise.resolve(token));
    expect(await client.get("/api/v1/cases")).toEqual({ ok: 1 });
    expect(refreshCalls(fetchMock.mock.calls)).toBe(0);
  });

  it("does not wait on itself when demo renewal is rejected", async () => {
    vi.stubGlobal("fetch", vi.fn(async () => json(401, { detail: "no" })));
    const { client, session } = makeClient(() => client.post("/api/v1/demo/switch-role", {}));
    await expect(client.get("/api/v1/cases")).rejects.toBeInstanceOf(ApiError);
    expect(session.onRefreshFailed).toHaveBeenCalledTimes(1);
  });

  it("reports a network failure during refresh as it is, not as a rejected session", async () => {
    vi.stubGlobal("fetch", vi.fn(async (url: string) => {
      if (url === "/api/v1/auth/refresh") throw new TypeError("offline");
      return json(401, { detail: "expired" });
    }));
    const { client, session } = makeClient();
    await expect(client.get("/api/v1/cases")).rejects.toThrow();
    expect(session.onRefreshFailed.mock.calls[0][0]).toBeInstanceOf(TypeError);
  });

  it("ignores a refresh that finishes after signing out", async () => {
    let finish: (response: Response) => void = () => undefined;
    vi.stubGlobal("fetch", vi.fn(() => new Promise<Response>((resolve) => (finish = resolve))));
    const { client, session } = makeClient();
    const pending = client.refresh();
    client.clearSession();
    finish(json(200, token));
    await expect(pending).rejects.toBeInstanceOf(ApiError);
    expect(client.getPrincipal()).toBeNull();
    expect(session.onRefreshed).not.toHaveBeenCalled();
    expect(session.onRefreshFailed).not.toHaveBeenCalled();
  });

  it("does not loop when the retry is also rejected, or on a wrong password", async () => {
    const fetchMock = vi.fn(async (url: string) =>
      url === "/api/v1/auth/refresh" ? json(200, token) : json(401, { detail: "no" }),
    );
    vi.stubGlobal("fetch", fetchMock);
    const { client } = makeClient();
    await expect(client.get("/api/v1/cases")).rejects.toBeInstanceOf(ApiError);
    expect(fetchMock).toHaveBeenCalledTimes(3);
    await expect(client.login("u", "0000")).rejects.toBeInstanceOf(ApiError);
    expect(refreshCalls(fetchMock.mock.calls)).toBe(1);
  });

  it("sends no stub role header when signed out in live mode", async () => {
    const fetchMock = vi.fn(async (_url: string, _init: RequestInit) => json(200, {}));
    vi.stubGlobal("fetch", fetchMock);
    const client = new PoshanApiClient({ mode: "live", baseUrl: "", devRole: undefined });
    await client.get("/api/v1/cases");
    expect(new Headers(fetchMock.mock.calls[0][1].headers).has("X-Dev-Role")).toBe(false);
  });
});
