import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useRef,
  useState,
  type ReactNode,
} from "react";
import { ApiError, apiClient } from "../../api/client";
import type { DemoSwitchRoleResponse, Principal, Role, TokenResponse } from "../../api/types";
import { readJson, removeKey, writeJson } from "../storage";

type SessionKind = "password" | "demo";

/** Only the principal is stored. Tokens stay in memory; the refresh token is an HttpOnly cookie. */
interface StoredSession {
  kind: SessionKind;
  principal: Principal;
}

/** Seeded scopes: the backend's own demo defaults do not match the seeded Gadchiroli data. */
const DEMO_SCOPE: Partial<Record<Role, string>> = {
  AWW: "AWC-GDC-001",
  ASHA: "538401",
  SUPERVISOR: "GDC-SEC-01",
  CDPO: "GDC-BLK-01",
};

const KEY = "ps:session";

interface AuthValue {
  principal: Principal | null;
  ready: boolean;
  login: (loginId: string, mpin: string, mockRole: Role) => Promise<Principal>;
  demoLogin: (role: Role) => Promise<Principal>;
  logout: () => Promise<void>;
}

const AuthContext = createContext<AuthValue | null>(null);

function fetchDemoSession(role: Role): Promise<DemoSwitchRoleResponse> {
  return apiClient.post<DemoSwitchRoleResponse>("/api/v1/demo/switch-role", {
    role,
    scope_id: DEMO_SCOPE[role],
  });
}

export function AuthProvider({ children }: { children: ReactNode }) {
  const [session, setSession] = useState<StoredSession | null>(() =>
    readJson<StoredSession | null>(KEY, null),
  );
  const [ready, setReady] = useState(false);
  const sessionRef = useRef(session);

  const start = useCallback((kind: SessionKind, token: string, principal: Principal) => {
    const next: StoredSession = { kind, principal };
    apiClient.setAccessToken(token);
    sessionRef.current = next;
    writeJson(KEY, next);
    setSession(next);
    return principal;
  }, []);

  const clear = useCallback(() => {
    apiClient.setAccessToken(undefined);
    sessionRef.current = null;
    removeKey(KEY);
    setSession(null);
  }, []);

  /** Signs out only when the server rejects the session; a network failure keeps the person in. */
  const renew = useCallback(async (): Promise<boolean> => {
    const current = sessionRef.current;
    if (!current) return false;
    const { kind, principal } = current;
    try {
      if (apiClient.getMode() === "mock") apiClient.setDevRoleHeaders(principal.role);
      const res =
        kind === "demo"
          ? await fetchDemoSession(principal.role)
          : await apiClient.post<TokenResponse>("/api/v1/auth/refresh");
      if (sessionRef.current !== current) return false; // Signed out while waiting.
      start(kind, res.access_token, res.principal);
      return true;
    } catch (error) {
      const rejected = error instanceof ApiError && [401, 403, 404].includes(error.status);
      if (rejected && sessionRef.current === current) clear();
      return false;
    }
  }, [clear, start]);

  useEffect(() => {
    apiClient.setRefreshHandler(renew);
    let active = true;
    void apiClient.refresh().finally(() => {
      if (active) setReady(true);
    });
    return () => {
      active = false;
      apiClient.setRefreshHandler(null);
    };
  }, [renew]);

  const login = useCallback(
    async (loginId: string, mpin: string, mockRole: Role) => {
      apiClient.setAccessToken(undefined);
      if (apiClient.getMode() === "mock") apiClient.setDevRoleHeaders(mockRole);
      const res = await apiClient.post<TokenResponse>("/api/v1/auth/login", {
        phone_or_login: loginId,
        mpin,
      });
      return start("password", res.access_token, res.principal);
    },
    [start],
  );

  const demoLogin = useCallback(
    async (role: Role) => {
      const res = await fetchDemoSession(role);
      return start("demo", res.access_token, res.principal);
    },
    [start],
  );

  const logout = useCallback(async () => {
    try {
      await apiClient.post("/api/v1/auth/logout");
    } catch {
      // Signing out on this phone must work even with no network.
    }
    clear();
  }, [clear]);

  const value = useMemo<AuthValue>(
    () => ({ principal: session?.principal ?? null, ready, login, demoLogin, logout }),
    [session, ready, login, demoLogin, logout],
  );
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthValue {
  const value = useContext(AuthContext);
  if (!value) throw new Error("useAuth must be used inside AuthProvider");
  return value;
}

/** For pages behind RequireAuth, where a principal always exists. */
export function usePrincipal(): Principal {
  const { principal } = useAuth();
  if (!principal) throw new Error("usePrincipal needs a signed-in user");
  return principal;
}
