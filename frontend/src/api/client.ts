import { getMockFixture } from "./mocks";
import type { LocaleCode, Role } from "./types";

export type ApiMode = "mock" | "live";

export interface ApiClientConfig {
  mode: ApiMode;
  baseUrl: string;
  jwtToken?: string;
  devRole?: Role;
  devScopeId?: string;
  locale?: LocaleCode;
}

export class ApiError extends Error {
  public readonly status: number;
  public readonly detail: unknown;
  public readonly path: string;

  constructor(status: number, detail: unknown, path: string, message?: string) {
    const rendered =
      message ??
      `API ${status} (${path}): ${typeof detail === "string" ? detail : JSON.stringify(detail)}`;
    super(rendered);
    this.name = "ApiError";
    this.status = status;
    this.detail = detail;
    this.path = path;
  }
}

const API_MODE: ApiMode = import.meta.env.VITE_API_MODE === "live" ? "live" : "mock";

/** Endpoints where a 401 is the answer itself, so a silent refresh must not be attempted. */
const NO_REFRESH_PATHS = ["/api/v1/auth/login", "/api/v1/auth/refresh", "/api/v1/auth/logout"];

const DEFAULT_CONFIG: ApiClientConfig = {
  mode: API_MODE,
  // In dev an empty base URL goes through the Vite /api proxy, so the refresh cookie is same-origin.
  baseUrl: import.meta.env.VITE_API_BASE_URL ?? (import.meta.env.DEV ? "" : "http://localhost:8000"),
  // Stub role headers are mock-only: in live mode a signed-out user must never be treated as an AWW.
  devRole: API_MODE === "mock" ? "AWW" : undefined,
  locale: "mr",
};

export class PoshanApiClient {
  private config: ApiClientConfig;
  private refreshHandler: (() => Promise<boolean>) | null = null;
  private refreshInFlight: Promise<boolean> | null = null;

  constructor(overrides: Partial<ApiClientConfig> = {}) {
    this.config = { ...DEFAULT_CONFIG, ...overrides };
  }

  public getMode(): ApiMode {
    return this.config.mode;
  }

  public updateConfig(overrides: Partial<ApiClientConfig>): void {
    this.config = { ...this.config, ...overrides };
  }

  public setAccessToken(jwtToken?: string): void {
    this.config = { ...this.config, jwtToken };
  }

  public setDevRoleHeaders(devRole?: Role, devScopeId?: string): void {
    this.config = { ...this.config, devRole, devScopeId };
  }

  public setLocale(locale: LocaleCode): void {
    this.config = { ...this.config, locale };
  }

  /** The handler must resolve true when a new access token is in place. */
  public setRefreshHandler(handler: (() => Promise<boolean>) | null): void {
    this.refreshHandler = handler;
  }

  /** Single-flight: refresh tokens are one-time, so two parallel refreshes would revoke the session. */
  public refresh(): Promise<boolean> {
    if (!this.refreshHandler) return Promise.resolve(false);
    this.refreshInFlight ??= this.refreshHandler().finally(() => {
      this.refreshInFlight = null;
    });
    return this.refreshInFlight;
  }

  public async request<T>(path: string, init: RequestInit = {}): Promise<T> {
    try {
      return await this.send<T>(path, init);
    } catch (error) {
      const expired = error instanceof ApiError && error.status === 401;
      if (!expired || NO_REFRESH_PATHS.includes(path) || !(await this.refresh())) throw error;
      return this.send<T>(path, init);
    }
  }

  private async send<T>(path: string, init: RequestInit): Promise<T> {
    if (this.config.mode === "mock") {
      const fixture = getMockFixture<T>(path, this.config.devRole, this.config.locale, init);
      if (fixture !== null) {
        return fixture;
      }
      throw new ApiError(404, `No mock fixture registered for path: ${path}`, path);
    }

    const headers = new Headers(init.headers);
    const isFormData = typeof FormData !== "undefined" && init.body instanceof FormData;

    if (isFormData) {
      headers.delete("Content-Type");
    } else if (!headers.has("Content-Type") && init.body !== undefined) {
      headers.set("Content-Type", "application/json");
    }

    if (this.config.jwtToken) {
      headers.set("Authorization", `Bearer ${this.config.jwtToken}`);
    } else if (this.config.devRole) {
      headers.set("X-Dev-Role", this.config.devRole);
      if (this.config.devScopeId) {
        headers.set("X-Dev-Scope-Id", this.config.devScopeId);
      }
    }

    const url = `${this.config.baseUrl.replace(/\/$/, "")}${path}`;
    const response = await fetch(url, {
      ...init,
      headers,
      credentials: "include",
    });

    if (!response.ok) {
      const rawText = await response.text();
      let detail: unknown = rawText;
      if (rawText) {
        try {
          const parsed = JSON.parse(rawText) as { detail?: unknown };
          detail = parsed.detail !== undefined ? parsed.detail : parsed;
        } catch {
          detail = rawText;
        }
      }
      throw new ApiError(response.status, detail, path);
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
