import { useTranslation } from "react-i18next";
import { Navigate, useNavigate } from "react-router-dom";
import { apiClient } from "../../api/client";
import type { Role } from "../../api/types";
import { homePathForRole, useAuth } from "../../core/auth/AuthContext";
import { FieldError, Header, LanguageSelect, Main, Screen } from "../../core/ui/layout";
import { useSubmit } from "../../core/ui/request";
import { familySignIn } from "../citizen/FamilyLogin";

/** Quick login personas: frontline workers, PHC Doctor, supervisor, and family beneficiary. */
const USERS: Array<{ role: Role | null; key: string; demoId?: string }> = [
  { role: "AWW", key: "roles.AWW", demoId: "demo-aww-01" },
  { role: "ASHA", key: "roles.ASHA", demoId: "demo-asha-01" },
  { role: "PHC_MO", key: "roles.doctor", demoId: "demo-mo-01" },
  { role: "SUPERVISOR", key: "roles.SUPERVISOR", demoId: "demo-sup-01" },
  { role: null, key: "roles.beneficiary" },
];

/** Never available in a real deployment. */
export function isDemo(): boolean {
  return apiClient.getMode() === "mock" || import.meta.env.VITE_ENV === "demo";
}

export default function DemoPage() {
  if (!isDemo()) return <Navigate to="/" replace />;
  return <Demo />;
}

function Demo() {
  const { t } = useTranslation("common");
  const { principal, demoLogin } = useAuth();
  const navigate = useNavigate();
  const submit = useSubmit();

  return (
    <Screen>
      <Header
        title={t("demo.title")}
        backTo={principal ? homePathForRole(principal.role) : "/"}
        action={<LanguageSelect />}
      />
      <Main>
        <section className="card p-4">
          <h2 className="mb-2 font-bold">{t("demo.role")}</h2>
          <div className="flex flex-col gap-2">
            {USERS.map((user) => {
              const active = user.role !== null && principal?.role === user.role;
              return (
                <button
                  key={user.key}
                  type="button"
                  aria-pressed={active}
                  disabled={submit.busy}
                  className={`flex min-h-[56px] items-center justify-between gap-2 rounded-xl border-2 px-4 text-left text-lg font-semibold ${
                    active ? "border-brand-dark bg-brand-dark text-white" : "border-line"
                  }`}
                  onClick={() => {
                    const role = user.role;
                    if (role === null) {
                      familySignIn("9876501234");
                      return navigate("/family/services");
                    }
                    void submit.run(async () => {
                      const signed = await demoLogin(role);
                      navigate(homePathForRole(signed.role));
                    });
                  }}
                >
                  <span>{t(user.key)}</span>
                  {user.demoId && (
                    <span
                      className={`rounded-full px-2.5 py-0.5 text-xs font-bold ${
                        active ? "bg-white/20 text-white" : "bg-brand-soft text-brand-dark"
                      }`}
                    >
                      {user.demoId}
                    </span>
                  )}
                </button>
              );
            })}
          </div>
        </section>
        <FieldError id="demo-error">{submit.error}</FieldError>
      </Main>
    </Screen>
  );
}
