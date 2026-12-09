import { getMockFixture } from "./mocks";

/** The sample data was written as if today were this day. */
const SAMPLE_TODAY = Date.UTC(2026, 10, 28);
const SAMPLE_CUTOFF = "2026-12-01";
const DAY_MS = 86_400_000;
const ISO_DATE = /^(\d{4}-\d{2}-\d{2})(.*)$/;

/**
 * Moves the sample data's dates forward by the days since the sample "today", so this month's
 * reports always have records. Dates from December 2026 on (things saved in the app) are left alone.
 */
function shiftSampleDates<T>(value: T): T {
  const days = Math.floor((Date.now() - SAMPLE_TODAY) / DAY_MS);
  if (days <= 0) return value;
  const shift = (item: unknown): unknown => {
    if (typeof item === "string") {
      const match = ISO_DATE.exec(item);
      if (!match || match[1] >= SAMPLE_CUTOFF) return item;
      const moved = new Date(Date.parse(`${match[1]}T00:00:00Z`) + days * DAY_MS).toISOString().slice(0, 10);
      return moved + match[2];
    }
    if (Array.isArray(item)) return item.map(shift);
    if (item && typeof item === "object") {
      return Object.fromEntries(Object.entries(item).map(([key, inner]) => [key, shift(inner)]));
    }
    return item;
  };
  return shift(value) as T;
}
import type { ApiErrorBody, LocaleCode, Principal, Role, TokenResponse } from "./types";

export type ApiMode = "mock" | "live";

export type KnownHttpErrorStatus =
  | 400
  | 401
  | 403
  | 404
  | 409
  | 413
  | 422
  | 429
  | 500
  | 503;

export interface ApiClientConfig {
  mode: ApiMode;
  baseUrl: string;
  jwtToken?: string;
  refreshToken?: string;
  devRole?: Role;
  devScopeId?: string;
  locale?: LocaleCode;
}

export interface ApiErrorOptions {
  message?: string;
  code?: string;
  request_id?: string | null;
  retryAfterSeconds?: number | null;
}

export class ApiError extends Error {
  public readonly status: KnownHttpErrorStatus | number;
  public readonly detail: unknown;
  public readonly path: string;
  public readonly code: string;
  public readonly request_id: string | null;
  public readonly retryAfterSeconds: number | null;

  constructor(
    status: number,
    detail: unknown,
    path: string,
    optionsOrMessage?: string | ApiErrorOptions,
  ) {
    const opts: ApiErrorOptions =
      typeof optionsOrMessage === "string"
        ? { message: optionsOrMessage }
        : (optionsOrMessage ?? {});
    const code = opts.code ?? `HTTP_${status}`;
    const request_id = opts.request_id ?? null;
    const retryAfterSeconds = opts.retryAfterSeconds ?? null;
    const rendered =
      opts.message ??
      `API ${status} [${code}] (${path}): ${
        typeof detail === "string" ? detail : JSON.stringify(detail)
      }`;
    super(rendered);
    this.name = "ApiError";
    this.status = status;
    this.detail = detail;
    this.path = path;
    this.code = code;
    this.request_id = request_id;
    this.retryAfterSeconds = retryAfterSeconds;
  }
}

const isDemoFrontendEnv = (): boolean => import.meta.env.VITE_ENV === "demo";

export const API_MODE: ApiMode =
  import.meta.env.VITE_USE_MOCKS === "true"
    ? "mock"
    : import.meta.env.VITE_USE_MOCKS === "false" ||
        import.meta.env.VITE_API_MODE === "live" ||
        import.meta.env.PROD
      ? "live"
      : "mock";

const DEFAULT_CONFIG: ApiClientConfig = {
  mode: API_MODE,
  // In dev an empty base URL goes through the Vite /api proxy, so the refresh cookie is same-origin.
  baseUrl: (
    import.meta.env.VITE_API_BASE_URL ?? (import.meta.env.DEV ? "" : "http://localhost:8000")
  ).replace(/\/+$/, ""),
  // Stub role headers are mock-only: in live mode a signed-out user must never be treated as an AWW.
  devRole: API_MODE === "mock" ? "AWW" : undefined,
  locale: "mr",
};

/** Lets the app follow silent refreshes. Demo sessions have no refresh token, so they renew themselves. */
export interface SessionHooks {
  /** Returns null when the normal refresh token should be used. */
  renewDemo: () => Promise<Pick<TokenResponse, "access_token" | "principal">> | null;
  onRefreshed: (principal: Principal) => void;
  onRefreshFailed: (error: unknown) => void;
}

interface InternalRequestOptions {
  skipAuthRefresh?: boolean;
}

function clearPersistedAuthState(): void {
  if (typeof window === "undefined") return;
  try {
    for (const storage of [window.localStorage, window.sessionStorage]) {
      const keys = Array.from({ length: storage.length }, (_, index) => storage.key(index))
        .filter((key): key is string => key !== null);
      for (const key of keys) {
        const normalized = key.toLowerCase();
        if (
          !normalized.includes("outbox") &&
          /(auth|token|jwt|session|principal|beneficiary)/.test(normalized)
        ) {
          storage.removeItem(key);
        }
      }
    }
  } catch (error) {
    console.warn("Could not clear persisted authentication state", error);
  }
}

/**
 * A stable ID for this phone, sent as X-Device-Id so the server can tell the AWW's phone from the ASHA's.
 * It is kept per signed-in user, so two people sharing one test browser still look like two phones.
 */
export function deviceIdFor(userId: string | null | undefined): string {
  const key = `ps:device-id:${userId ?? "signed-out"}`;
  try {
    const saved = localStorage.getItem(key);
    if (saved) return saved;
    const bytes = crypto.getRandomValues(new Uint8Array(8));
    const id = `DEV-${Array.from(bytes, (part) => part.toString(16).padStart(2, "0")).join("").toUpperCase()}`;
    localStorage.setItem(key, id);
    return id;
  } catch {
    return `DEV-${userId ?? "UNKNOWN"}`;
  }
}

export class PoshanApiClient {
  private config: ApiClientConfig;
  private principal: Principal | null = null;
  private inFlightRefresh: Promise<void> | null = null;
  private sessionHooks: SessionHooks | null = null;
  /** Changes on every sign-out or sign-in, so a late refresh cannot touch a newer session. */
  private sessionEpoch = 0;

  constructor(overrides: Partial<ApiClientConfig> = {}) {
    this.config = { ...DEFAULT_CONFIG, ...overrides };
  }

  public getMode(): ApiMode {
    return this.config.mode;
  }

  public getPrincipal(): Principal | null {
    return this.principal;
  }

  public updateConfig(overrides: Partial<ApiClientConfig>): void {
    this.config = { ...this.config, ...overrides };
  }

  public getAccessToken(): string | undefined {
    return this.config.jwtToken;
  }

  public setAccessToken(jwtToken?: string): void {
    this.config = { ...this.config, jwtToken };
  }

  public setRefreshToken(refreshToken?: string): void {
    this.config = { ...this.config, refreshToken };
  }

  public setDevRoleHeaders(devRole?: Role, devScopeId?: string): void {
    this.config = { ...this.config, devRole, devScopeId };
  }

  public setLocale(locale: LocaleCode): void {
    this.config = { ...this.config, locale };
  }

  public setSessionHooks(hooks: SessionHooks | null): void {
    this.sessionHooks = hooks;
  }

  public clearSession(): void {
    const priorPrincipal = this.principal;
    this.sessionEpoch += 1;
    this.inFlightRefresh = null;
    this.config = {
      ...this.config,
      jwtToken: undefined,
      refreshToken: undefined,
      devRole: undefined,
      devScopeId: undefined,
    };
    this.principal = null;
    clearPersistedAuthState();
    if (typeof window !== "undefined") {
      window.dispatchEvent(new CustomEvent("poshan:session-cleared", {
        detail: priorPrincipal
          ? { role: priorPrincipal.role, user_id: priorPrincipal.user_id }
          : null,
      }));
    }
  }

  public async login(phoneOrLogin: string, mpin: string): Promise<TokenResponse> {
    const tokenRes = await this.executeRequest<TokenResponse>(
      "/api/v1/auth/login",
      {
        method: "POST",
        body: JSON.stringify({ phone_or_login: phoneOrLogin, mpin }),
      },
      { skipAuthRefresh: true },
    );
    this.applyTokenResponse(tokenRes);
    return tokenRes;
  }

  /** Single-flight: refresh tokens are one-time, so two parallel refreshes would end the session. */
  public refresh(): Promise<void> {
    if (this.inFlightRefresh !== null) {
      return this.inFlightRefresh;
    }
    const epoch = this.sessionEpoch;
    const refreshPromise = this.runRefresh(epoch).finally(() => {
      if (this.inFlightRefresh === refreshPromise) {
        this.inFlightRefresh = null;
      }
    });
    this.inFlightRefresh = refreshPromise;
    return refreshPromise;
  }

  private async runRefresh(epoch: number): Promise<void> {
    const failed = () =>
      new ApiError(401, "Session refresh failed", "/api/v1/auth/refresh", { code: "UNAUTHORIZED" });
    try {
      const demo = this.sessionHooks?.renewDemo();
      const res: Pick<TokenResponse, "access_token" | "principal"> & { refresh_token?: string } = demo
        ? await demo
        : await this.executeRequest<TokenResponse>(
            "/api/v1/auth/refresh",
            {
              method: "POST",
              body: this.config.refreshToken
                ? JSON.stringify({ refresh_token: this.config.refreshToken })
                : undefined,
            },
            { skipAuthRefresh: true },
          );
      if (epoch !== this.sessionEpoch) {
        throw failed();
      }
      this.applyTokenResponse(res);
      this.sessionHooks?.onRefreshed(res.principal);
    } catch (err) {
      if (epoch === this.sessionEpoch) {
        this.clearSession();
        this.sessionHooks?.onRefreshFailed(err);
      }
      throw err instanceof ApiError ? err : failed();
    }
  }

  public async logout(): Promise<{ status: string }> {
    const body = this.config.refreshToken
      ? JSON.stringify({ refresh_token: this.config.refreshToken })
      : undefined;
    try {
      return await this.executeRequest<{ status: string }>(
        "/api/v1/auth/logout",
        {
          method: "POST",
          body,
        },
        { skipAuthRefresh: true },
      );
    } finally {
      this.clearSession();
    }
  }

  private applyTokenResponse(
    res: Pick<TokenResponse, "access_token" | "principal"> & { refresh_token?: string },
  ): void {
    this.config = {
      ...this.config,
      jwtToken: res.access_token,
      refreshToken: res.refresh_token,
    };
    this.principal = res.principal;
  }

  /** This phone's device ID for the signed-in user (also sent as the X-Device-Id header). */
  getDeviceId(): string {
    return deviceIdFor(this.principal?.user_id);
  }

  private buildHeaders(initHeaders?: HeadersInit, body?: BodyInit | null): Headers {
    const headers = new Headers(initHeaders);
    const isFormData = typeof FormData !== "undefined" && body instanceof FormData;

    if (isFormData) {
      headers.delete("Content-Type");
    } else if (!headers.has("Content-Type") && body !== undefined) {
      headers.set("Content-Type", "application/json");
    }

    if (!headers.has("X-Device-Id")) {
      headers.set("X-Device-Id", this.getDeviceId());
    }

    if (this.config.jwtToken) {
      headers.set("Authorization", `Bearer ${this.config.jwtToken}`);
    } else {
      headers.delete("Authorization");
      if (isDemoFrontendEnv() && this.config.devRole) {
        headers.set("X-Dev-Role", this.config.devRole);
        if (this.config.devScopeId) {
          headers.set("X-Dev-Scope-Id", this.config.devScopeId);
        }
      }
    }
    return headers;
  }

  private async executeRequest<T>(
    path: string,
    init: RequestInit = {},
    internalOpts: InternalRequestOptions = {},
  ): Promise<T> {
    const method = (init.method ?? "GET").toUpperCase();
    if (this.config.mode === "mock") {
      let fixture: T | null = null;
      try {
        fixture = getMockFixture<T>(
          path,
          method,
          this.config.devRole,
          this.config.locale,
          init.body,
        );
      } catch (err) {
        if (
          err &&
          typeof err === "object" &&
          "status" in err &&
          typeof (err as { status: unknown }).status === "number" &&
          "detail" in err
        ) {
          const mockErr = err as { status: number; detail: unknown };
          throw new ApiError(mockErr.status, mockErr.detail, path);
        }
        throw err;
      }
      if (fixture !== null) {
        return shiftSampleDates(fixture);
      }
      throw new ApiError(404, `No mock fixture registered for ${method} ${path}`, path, {
        code: "NOT_FOUND",
      });
    }

    const normalizedPath = path.split("?")[0].replace(/\/+$/, "") || "/";
    const isAuthLifecyclePath =
      normalizedPath === "/api/v1/auth/login" ||
      normalizedPath === "/api/v1/auth/refresh" ||
      // Demo renewal runs inside a refresh, so refreshing again here would wait on itself.
      normalizedPath === "/api/v1/demo/switch-role";

    const url = `${this.config.baseUrl.replace(/\/$/, "")}${path}`;
    const response = await fetch(url, {
      ...init,
      headers: this.buildHeaders(init.headers, init.body),
      credentials: "include",
    });

    if (
      response.status === 401 &&
      !internalOpts.skipAuthRefresh &&
      !isAuthLifecyclePath
    ) {
      await this.refresh();
      const retried = await fetch(url, {
        ...init,
        headers: this.buildHeaders(init.headers, init.body),
        credentials: "include",
      });
      return this.parseResponse<T>(retried, path);
    }

    return this.parseResponse<T>(response, path);
  }

  private async parseResponse<T>(response: Response, path: string): Promise<T> {
    if (!response.ok) {
      const rawText = await response.text();
      let detail: unknown = rawText;
      let code: string | undefined;
      let requestId: string | null = response.headers.get("X-Request-ID");

      if (rawText) {
        try {
          const parsed = JSON.parse(rawText) as Partial<ApiErrorBody>;
          if (typeof parsed.code === "string") {
            code = parsed.code;
          }
          if (typeof parsed.request_id === "string") {
            requestId = parsed.request_id;
          }
          detail = parsed.detail !== undefined ? parsed.detail : parsed;
        } catch {
          detail = rawText;
        }
      }

      const retryRaw = response.headers.get("Retry-After");
      const retryParsed = retryRaw ? Number.parseInt(retryRaw, 10) : Number.NaN;
      const retryAfterSeconds = Number.isFinite(retryParsed) ? retryParsed : null;

      throw new ApiError(response.status, detail, path, {
        code,
        request_id: requestId,
        retryAfterSeconds,
      });
    }

    if (response.status === 204) {
      return undefined as T;
    }

    const contentType = (response.headers.get("content-type") ?? "").toLowerCase();
    if (contentType.includes("text/csv") || contentType.includes("text/plain")) {
      return (await response.text()) as T;
    }
    if (
      contentType.includes("application/json") ||
      contentType.includes("application/fhir+json")
    ) {
      return (await response.json()) as T;
    }

    const fallbackText = await response.text();
    if (!fallbackText) {
      return undefined as T;
    }
    try {
      return JSON.parse(fallbackText) as T;
    } catch {
      return fallbackText as T;
    }
  }

  public request<T>(path: string, init: RequestInit = {}): Promise<T> {
    return this.executeRequest<T>(path, init);
  }

  public get<T>(path: string, init: Omit<RequestInit, "method" | "body"> = {}): Promise<T> {
    return this.request<T>(path, { ...init, method: "GET" });
  }

  public post<T>(
    path: string,
    body?: unknown,
    init: Omit<RequestInit, "method" | "body"> = {},
  ): Promise<T> {
    let serializedBody: BodyInit | undefined;
    if (body instanceof FormData || typeof body === "string" || body instanceof Blob) {
      serializedBody = body;
    } else if (body !== undefined) {
      serializedBody = JSON.stringify(body);
    }
    return this.request<T>(path, {
      ...init,
      method: "POST",
      body: serializedBody,
    });
  }

  public uploadFormData<T>(
    path: string,
    formData: FormData,
    init: Omit<RequestInit, "method" | "body"> = {},
  ): Promise<T> {
    return this.request<T>(path, {
      ...init,
      method: "POST",
      body: formData,
    });
  }

  public async downloadCsv(
    path: string,
    init: Omit<RequestInit, "method"> = {},
  ): Promise<string> {
    return this.request<string>(path, { ...init, method: "GET" });
  }
}

export const apiClient = new PoshanApiClient();
