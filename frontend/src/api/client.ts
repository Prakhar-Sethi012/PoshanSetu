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

const DEFAULT_CONFIG: ApiClientConfig = {
  mode: (import.meta.env.VITE_API_MODE as ApiMode) === "live" ? "live" : "mock",
  baseUrl: import.meta.env.VITE_API_BASE_URL || "http://localhost:8000",
  devRole: "AWW",
  devScopeId: "GDC-BLK-01",
  locale: "mr",
};

export class PoshanApiClient {
  private config: ApiClientConfig;

  constructor(overrides: Partial<ApiClientConfig> = {}) {
    this.config = { ...DEFAULT_CONFIG, ...overrides };
  }

  public getMode(): ApiMode {
    return this.config.mode;
  }

  public updateConfig(overrides: Partial<ApiClientConfig>): void {
    this.config = { ...this.config, ...overrides };
  }

  public async request<T>(path: string, init: RequestInit = {}): Promise<T> {
    if (this.config.mode === "mock") {
      const fixture = getMockFixture<T>(path, this.config.devRole, this.config.locale);
      if (fixture !== null) {
        return fixture;
      }
      throw new Error(`No mock fixture registered for path: ${path}`);
    }

    const headers = new Headers(init.headers);
    headers.set("Content-Type", "application/json");
    if (this.config.jwtToken) {
      headers.set("Authorization", `Bearer ${this.config.jwtToken}`);
    } else if (this.config.devRole) {
      headers.set("X-Dev-Role", this.config.devRole);
      if (this.config.devScopeId) {
        headers.set("X-Dev-Scope-Id", this.config.devScopeId);
      }
    }

    const url = `${this.config.baseUrl.replace(/\/$/, "")}${path}`;
    const response = await fetch(url, { ...init, headers });
    if (!response.ok) {
      const detail = await response.text();
      throw new Error(`API ${response.status}: ${detail}`);
    }
    return (await response.json()) as T;
  }
}

export const apiClient = new PoshanApiClient();
