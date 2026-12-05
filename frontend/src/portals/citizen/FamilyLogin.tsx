import { useState, type FormEvent, type ReactNode } from "react";
import { useTranslation } from "react-i18next";
import { Link, Navigate, useNavigate } from "react-router-dom";
import { apiClient } from "../../api/client";
import { readJson, removeKey, writeJson } from "../../core/storage";
import { FieldError, Header, LanguageSelect, Main, Screen } from "../../core/ui/layout";
import { Icon } from "../../core/ui/Icon";
import { normalizeLoginId } from "../entry/loginRules";
import { phoneProblem } from "../frontline/aww/women";

const KEY = "ps:family";

export function familySignedIn(): boolean {
  return readJson<{ phone: string } | null>(KEY, null) !== null;
}

/** The family's children. Sample families have two; a real login would get them from the server. */
const SAMPLE_CHILDREN = [
  { pid: "PS-GDC-104A2B", name: "Aarav Madavi" },
  { pid: "PS-GDC-818D4F", name: "Tara Madavi" },
];

type FamilySession = { phone: string; at: string; children?: Array<{ pid: string; name: string }> };

export function familySignIn(phone: string): boolean {
  return writeJson(KEY, { phone, at: new Date().toISOString(), children: SAMPLE_CHILDREN });
}

export function familyPhone(): string | null {
  return readJson<FamilySession | null>(KEY, null)?.phone ?? null;
}

export function familyChildren(): Array<{ pid: string; name: string }> {
  return readJson<FamilySession | null>(KEY, null)?.children ?? SAMPLE_CHILDREN;
}

export function familySignOut(): void {
  removeKey(KEY);
}

/** Family pages that show the family's own records need the family to log in first. */
export function FamilyOnly({ children }: { children: ReactNode }) {
  return familySignedIn() ? <>{children}</> : <Navigate to="/family/login" replace />;
}

const DEMO_PHONE = "9876543210";

/** The family logs in like every other user: registered mobile number and a 4-digit password. */
export function FamilyLoginPage() {
  const { t } = useTranslation(["common", "errors"]);
  const navigate = useNavigate();
  const [phone, setPhone] = useState("");
  const [mpin, setMpin] = useState("");
  const [visible, setVisible] = useState(false);
  const [error, setError] = useState<{ field: "phone" | "mpin"; key: string } | null>(null);
  if (familySignedIn()) return <Navigate to="/family/services" replace />;
  const showDemoLogin = apiClient.getMode() === "mock" || import.meta.env.VITE_ENV === "demo";

  const enter = (number: string) => {
    if (!familySignIn(number)) return setError({ field: "mpin", key: "storage" });
    navigate("/family/services", { replace: true });
  };

  const submit = (event: FormEvent) => {
    event.preventDefault();
    setError(null);
    if (!phone.trim() || phoneProblem(phone)) return setError({ field: "phone", key: "phone" });
    if (!/^\d{4}$/.test(mpin)) return setError({ field: "mpin", key: "mpin" });
    enter(normalizeLoginId(phone));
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
          <button type="submit" className="btn-primary">
            {t("login.submit")}
            <Icon name="right" />
          </button>
          {showDemoLogin && (
            <button type="button" className="btn-outline" onClick={() => enter(DEMO_PHONE)}>
              {t("login.demo_button")}
            </button>
          )}
        </form>
        <Link to="/family/register" className="btn-outline">
          <Icon name="plus" />
          {t("family.new")}
        </Link>
        <Link to={`/help?topic=family&from=${encodeURIComponent("/family/login")}`} className="btn-outline">
          <Icon name="help" />
          {t("login.need_help")}
        </Link>
      </Main>
    </Screen>
  );
}
