import { useState, type FormEvent } from "react";
import { useTranslation } from "react-i18next";
import { Link, Navigate, useNavigate, useParams } from "react-router-dom";
import { ApiError, apiClient } from "../../api/client";
import type { Principal, Role } from "../../api/types";
import { useAuth } from "../../core/auth/AuthContext";
import { errorKey } from "../../core/errors";
import { Icon } from "../../core/ui/Icon";
import { FieldError, Header, Helpline, LanguageSelect, Main, Screen } from "../../core/ui/layout";
import { isMpin, normalizeLoginId } from "./loginRules";

const PERSONA_ROLE: Record<string, Role> = { worker: "AWW", supervisor: "SUPERVISOR" };

export default function LoginPage() {
  const { t } = useTranslation(["common", "errors"]);
  const { persona = "" } = useParams();
  const navigate = useNavigate();
  const { login, demoLogin } = useAuth();
  const [loginId, setLoginId] = useState("");
  const [mpin, setMpin] = useState("");
  const [visible, setVisible] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<{ field: "id" | "mpin" | "form"; key: string } | null>(null);

  const role = PERSONA_ROLE[persona];
  if (!role) return <Navigate to="/" replace />;

  const isMock = apiClient.getMode() === "mock";
  const showDemoLogin = !isMock && import.meta.env.VITE_ENV === "demo";

  const run = async (signIn: () => Promise<Principal>) => {
    setBusy(true);
    setError(null);
    try {
      await signIn();
      navigate("/home", { replace: true });
    } catch (err) {
      const wrong = err instanceof ApiError && [401, 404, 422].includes(err.status);
      setError({ field: "form", key: wrong ? "bad_login" : errorKey(err) });
      setBusy(false);
    }
  };

  const submit = (event: FormEvent) => {
    event.preventDefault();
    const id = normalizeLoginId(loginId);
    if (!id) return setError({ field: "id", key: "login_id" });
    if (!isMpin(mpin)) return setError({ field: "mpin", key: "mpin" });
    void run(() => login(id, mpin, role));
  };

  const message = (field: "id" | "mpin" | "form") =>
    error?.field === field ? t(error.key, { ns: "errors" }) : null;

  return (
    <Screen>
      <Header title={t("login.title")} backTo="/" action={<LanguageSelect />} />
      <Main>
        <div className="flex min-h-[56px] items-center gap-3 rounded-2xl bg-brand-soft px-4">
          <Icon name="user" />
          <span className="flex-1 font-semibold">{t(`roles.${persona}`)}</span>
          <Link to="/" className="tap font-semibold underline">
            {t("login.change")}
          </Link>
        </div>

        <form onSubmit={submit} noValidate className="card flex flex-col gap-5 p-5">
          <div>
            <label htmlFor="login-id" className="mb-2 block font-semibold">
              {t("login.id")}
            </label>
            <input
              id="login-id"
              className="field"
              autoComplete="username"
              autoCapitalize="none"
              value={loginId}
              aria-invalid={error?.field === "id"}
              aria-describedby="login-id-error"
              onChange={(event) => setLoginId(event.target.value)}
            />
            <FieldError id="login-id-error">{message("id")}</FieldError>
          </div>

          <div>
            <label htmlFor="login-mpin" className="mb-2 block font-semibold">
              {t("login.password")}
            </label>
            <div className="relative">
              <input
                id="login-mpin"
                className="field pr-16 tracking-[0.5em]"
                type={visible ? "text" : "password"}
                inputMode="numeric"
                autoComplete="current-password"
                maxLength={4}
                value={mpin}
                aria-invalid={error?.field === "mpin"}
                aria-describedby="login-mpin-error"
                onChange={(event) => setMpin(event.target.value.replace(/\D/g, ""))}
              />
              <button
                type="button"
                className="tap absolute right-1 top-1 rounded-full"
                aria-label={t(visible ? "login.hide" : "login.show")}
                aria-pressed={visible}
                onClick={() => setVisible((v) => !v)}
              >
                <Icon name="eye" />
              </button>
            </div>
            <FieldError id="login-mpin-error">{message("mpin")}</FieldError>
            <div className="flex justify-end">
              <Link to={`/reset-password/${persona}`} className="tap font-semibold underline">
                {t("login.forgot")}
              </Link>
            </div>
          </div>

          <FieldError id="login-form-error">{message("form")}</FieldError>
          <button type="submit" className="btn-primary" disabled={busy}>
            {t(busy ? "ui.loading" : "login.submit")}
            {!busy && <Icon name="right" />}
          </button>
          {isMock && <p className="text-center text-sm text-muted">{t("login.mock_hint")}</p>}
          {showDemoLogin && (
            <button
              type="button"
              className="btn-outline"
              disabled={busy}
              onClick={() => void run(() => demoLogin(role))}
            >
              {t("login.demo_button")}
            </button>
          )}
        </form>
        <Link
          to={`/help?topic=login&from=${encodeURIComponent(`/login/${persona}`)}`}
          className="btn-outline"
        >
          <Icon name="help" />
          {t("login.need_help")}
        </Link>
        <Helpline />
      </Main>
    </Screen>
  );
}
