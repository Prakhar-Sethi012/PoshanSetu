import { useTranslation } from "react-i18next";
import { Navigate, useNavigate } from "react-router-dom";
import { apiClient } from "../../api/client";
import type { Role } from "../../api/types";
import { useAuth } from "../../core/auth/AuthContext";
import { FieldError, Header, LanguageSelect, Main, Screen } from "../../core/ui/layout";
import { useSubmit } from "../../core/ui/request";
import { familySignIn } from "../citizen/FamilyLogin";

/** The three users on the front page; the beneficiary is signed in to the family pages. */
const USERS: Array<{ role: Role | null; key: string }> = [
  { role: "AWW", key: "roles.AWW" },
  { role: "SUPERVISOR", key: "roles.SUPERVISOR" },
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
      <Header title={t("demo.title")} backTo={principal ? "/home" : "/"} action={<LanguageSelect />} />
      <Main>
        <section className="card p-4">
          <h2 className="mb-2 font-bold">{t("demo.role")}</h2>
          <div className="flex flex-col gap-2">
            {USERS.map((user) => (
              <button
                key={user.key}
                type="button"
                aria-pressed={user.role !== null && principal?.role === user.role}
                disabled={submit.busy}
                className={`min-h-[56px] rounded-xl border-2 px-3 text-lg font-semibold ${
                  user.role !== null && principal?.role === user.role
                    ? "border-brand-dark bg-brand-dark text-white"
                    : "border-line"
                }`}
                onClick={() => {
                  const role = user.role;
                  if (role === null) {
                    familySignIn("9876501234");
                    return navigate("/family/services");
                  }
                  void submit.run(async () => {
                    await demoLogin(role);
                    navigate("/home");
                  });
                }}
              >
                {t(user.key)}
              </button>
            ))}
          </div>
        </section>
        <FieldError id="demo-error">{submit.error}</FieldError>
      </Main>
    </Screen>
  );
}
