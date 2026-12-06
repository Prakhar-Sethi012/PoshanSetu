import { useState, type FormEvent, type ReactNode } from "react";
import { useTranslation } from "react-i18next";
import { Link, Navigate, useNavigate } from "react-router-dom";
import { apiClient, ApiError } from "../../api/client";
import { phase3Client } from "../../api/phase3Client";
import { readJson, removeKey, writeJson } from "../../core/storage";
import { FieldError, Header, LanguageSelect, Main, Screen } from "../../core/ui/layout";
import { Icon } from "../../core/ui/Icon";
import { normalizeLoginId } from "../entry/loginRules";
import { phoneProblem } from "../frontline/aww/women";

const KEY = "ps:family";

type FamilySession = { phone: string; token?: string; account_id?: string; at: string };

export function familySignedIn(): boolean {
  const session = readJson<FamilySession | null>(KEY, null);
  if (!session) return false;
  if (session.token) {
    apiClient.setAccessToken(session.token);
  }
  return true;
}

export function familyPhone(): string | null {
  return readJson<FamilySession | null>(KEY, null)?.phone ?? null;
}

export function familySignIn(phone: string): void {
  writeJson(KEY, { phone, at: new Date().toISOString() } satisfies FamilySession);
}

/** Changes the family's registered number, keeping the rest of the sign-in. */
export function setFamilyPhone(phone: string): boolean {
  const session = readJson<FamilySession | null>(KEY, null);
  return session ? writeJson(KEY, { ...session, phone }) : false;
}

export function familySignOut(): void {
  removeKey(KEY);
  apiClient.clearSession();
}

/** Family pages that show the family's own records need the family to log in first. */
export function FamilyOnly({ children }: { children: ReactNode }) {
  return familySignedIn() ? <>{children}</> : <Navigate to="/family/login" replace />;
}

/** The family logs in like every other user: registered mobile number and a 4-digit password. */
export function FamilyLoginPage() {
  const { t } = useTranslation(["common", "errors"]);
  const navigate = useNavigate();
  const [phone, setPhone] = useState("");
  const [mpin, setMpin] = useState("");
  const [visible, setVisible] = useState(false);
  const [busy, setBusy] = useState(false);
  const [serverError, setServerError] = useState<string | null>(null);
  const [error, setError] = useState<{ field: "phone" | "mpin"; key: string } | null>(null);
  if (familySignedIn()) return <Navigate to="/family/services" replace />;

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    setError(null);
    setServerError(null);
    if (!phone.trim() || phoneProblem(phone)) return setError({ field: "phone", key: "phone" });
    if (!/^\d{4}$/.test(mpin)) return setError({ field: "mpin", key: "mpin" });
    const normalized = normalizeLoginId(phone);
    setBusy(true);
    try {
      const res = await phase3Client.beneficiaryLogin(normalized, mpin);
      if (
        !writeJson(KEY, {
          phone: normalized,
          token: res.access_token,
          account_id: res.account_id,
          at: new Date().toISOString(),
        })
      ) {
        return setError({ field: "mpin", key: "storage" });
      }
      navigate("/family/services", { replace: true });
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) {
        setServerError("Invalid mobile number or MPIN");
      } else {
        setServerError("Could not sign in. Please try again.");
      }
    } finally {
      setBusy(false);
    }
  };

  const message = (field: "phone" | "mpin") => (error?.field === field ? t(error.key, { ns: "errors" }) : null);

  return (
    <Screen entry>
      <Header title={t("login.title")} backTo="/" action={<LanguageSelect />} />
      <Main>
        <div className="flex min-h-[56px] items-center gap-3 rounded-2xl bg-brand-soft px-4">
          <Icon name="user" />
          <span className="flex-1 font-semibold">{t("roles.beneficiary")}</span>
          <Link to="/" className="tap font-semibold underline">
            {t("login.change")}
          </Link>
        </div>
        <form onSubmit={submit} noValidate className="card flex flex-col gap-5 p-5">
          <div>
            <label htmlFor="family-phone" className="mb-2 block font-semibold">
              {t("family.mobile")}
            </label>
            <input
              id="family-phone"
              className="field"
              inputMode="tel"
              autoComplete="tel"
              maxLength={14}
              value={phone}
              aria-invalid={error?.field === "phone"}
              aria-describedby="family-phone-error"
              onChange={(event) => setPhone(event.target.value.replace(/[^\d+ -]/g, ""))}
            />
            <FieldError id="family-phone-error">{message("phone")}</FieldError>
          </div>
          <div>
            <label htmlFor="family-mpin" className="mb-2 block font-semibold">
              {t("login.password")}
            </label>
            <div className="relative">
              <input
                id="family-mpin"
                className="field pr-16 tracking-[0.5em]"
                type={visible ? "text" : "password"}
                inputMode="numeric"
                autoComplete="current-password"
                maxLength={4}
                value={mpin}
                aria-invalid={error?.field === "mpin"}
                aria-describedby="family-mpin-error"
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
            <FieldError id="family-mpin-error">{message("mpin")}</FieldError>
            <div className="flex justify-end">
              <Link to="/reset-password/family" className="tap font-semibold underline">
                {t("login.forgot")}
              </Link>
            </div>
          </div>
          {serverError && (
            <p role="alert" className="text-sm font-semibold text-danger">
              {serverError}
            </p>
          )}
          <button type="submit" disabled={busy} className="btn-primary disabled:opacity-50">
            {t("login.submit")}
            <Icon name="right" />
          </button>
        </form>
        <Link to="/family/register" className="btn-outline">
          <Icon name="plus" />
          {t("family.new")}
        </Link>
      </Main>
    </Screen>
  );
}
