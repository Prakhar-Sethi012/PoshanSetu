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
import type { DemoSwitchRoleResponse, Principal, Role } from "../../api/types";
import { readJson, removeKey, writeJson } from "../storage";

type SessionKind = "password" | "demo";

/** Only the principal is stored. Tokens stay in memory; the refresh token is an HttpOnly cookie. */
interface StoredSession {
  kind: SessionKind;
  principal: Principal;
}

/** Seeded Gadchiroli scopes for the demo roles. */
const DEMO_SCOPE: Partial<Record<Role, string>> = {
  AWW: "AWC-GDC-001",
  ASHA: "538401",
  SUPERVISOR: "GDC-SEC-01",
  CDPO: "GDC-BLK-01",
  PHC_MO: "PHC-GDC-01",
  DPO: "GDC",
};

export function homePathForRole(role?: Role | null): string {
  switch (role) {
    case "ASHA":
      return "/asha/home";
    case "PHC_MO":
      return "/doctor/inbox";
    default:
      return "/home";
  }
}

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
  if (apiClient.getMode() === "mock") apiClient.setDevRoleHeaders(role);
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

  const start = useCallback((kind: SessionKind, principal: Principal) => {
    const next: StoredSession = { kind, principal };
    sessionRef.current = next;
    writeJson(KEY, next);
    setSession(next);
    return principal;
  }, []);

  const clear = useCallback(() => {
    apiClient.clearSession();
    sessionRef.current = null;
    removeKey(KEY);
    setSession(null);
  }, []);

  useEffect(() => {
    apiClient.setSessionHooks({
      renewDemo: () => {
        const current = sessionRef.current;
        return current?.kind === "demo" ? fetchDemoSession(current.principal.role) : null;
      },
      onRefreshed: (principal) => {
        if (sessionRef.current) start(sessionRef.current.kind, principal);
      },
      // Signs out only when the server rejects the session; a network failure keeps the person in.
      onRefreshFailed: (error) => {
        if (error instanceof ApiError && [401, 403, 404].includes(error.status)) clear();
      },
    });
    let active = true;
    const current = sessionRef.current;
    if (current && apiClient.getMode() === "mock") {
      apiClient.setDevRoleHeaders(current.principal.role);
    }
    void (current ? apiClient.refresh() : Promise.resolve())
      .catch(() => undefined)
      .finally(() => {
        if (active) setReady(true);
      });
    return () => {
      active = false;
      apiClient.setSessionHooks(null);
    };
  }, [clear, start]);

  const login = useCallback(
    async (loginId: string, mpin: string, mockRole: Role) => {
      apiClient.clearSession();
      if (apiClient.getMode() === "mock") apiClient.setDevRoleHeaders(mockRole);
      const res = await apiClient.login(loginId, mpin);
      return start("password", res.principal);
    },
    [start],
  );

  const demoLogin = useCallback(
    async (role: Role) => {
      const res = await fetchDemoSession(role);
      apiClient.clearSession();
      apiClient.setAccessToken(res.access_token);
      return start("demo", res.principal);
    },
    [start],
  );

  const logout = useCallback(async () => {
    try {
      await apiClient.logout();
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
