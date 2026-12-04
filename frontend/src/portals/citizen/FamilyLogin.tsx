import { useState, type FormEvent, type ReactNode } from "react";
import { useTranslation } from "react-i18next";
import { Link, Navigate, useNavigate } from "react-router-dom";
import beneficiaryArt from "../../assets/art/role-beneficiary.jpg";
import { readJson, writeJson } from "../../core/storage";
import { FieldError, Header, LanguageSelect, Main, Screen } from "../../core/ui/layout";
import { Icon } from "../../core/ui/Icon";
import { normalizeLoginId } from "../entry/loginRules";
import { phoneProblem } from "../frontline/aww/women";

const KEY = "ps:family";

export function familySignedIn(): boolean {
  return readJson<{ phone: string } | null>(KEY, null) !== null;
}

export function familySignIn(phone: string): boolean {
  return writeJson(KEY, { phone, at: new Date().toISOString() });
}

/** Family pages that show the family's own records need the family to log in first. */
export function FamilyOnly({ children }: { children: ReactNode }) {
  return familySignedIn() ? <>{children}</> : <Navigate to="/family/login" replace />;
}

/** The family logs in with their registered mobile number and the OTP sent to it. */
export function FamilyLoginPage() {
  const { t } = useTranslation(["common", "errors"]);
  const navigate = useNavigate();
  const [phone, setPhone] = useState("");
  const [sent, setSent] = useState(false);
  const [otp, setOtp] = useState("");
  const [error, setError] = useState<{ field: "phone" | "otp"; key: string } | null>(null);
  if (familySignedIn()) return <Navigate to="/family/services" replace />;

  const submit = (event: FormEvent) => {
    event.preventDefault();
    setError(null);
    if (!sent) {
      if (!phone.trim() || phoneProblem(phone)) return setError({ field: "phone", key: "phone" });
      setSent(true);
      return;
    }
    if (!/^\d{4}$/.test(otp)) return setError({ field: "otp", key: "mpin" });
    if (!familySignIn(normalizeLoginId(phone))) return setError({ field: "otp", key: "storage" });
    navigate("/family/services", { replace: true });
  };

  const message = (field: "phone" | "otp") => (error?.field === field ? t(error.key, { ns: "errors" }) : null);

  return (
    <Screen>
      <Header title={t("family.login_title")} backTo="/" action={<LanguageSelect />} />
      <Main>
        <div className="flex min-h-[72px] items-center gap-3 rounded-2xl bg-brand-soft px-4">
          <img src={beneficiaryArt} alt="" className="h-14 w-14 rounded-full bg-white object-cover" />
          <span className="flex-1 font-semibold">{t("roles.beneficiary")}</span>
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
              disabled={sent}
              value={phone}
              onChange={(event) => setPhone(event.target.value.replace(/[^\d+ -]/g, ""))}
            />
            <FieldError id="family-phone-error">{message("phone")}</FieldError>
            {sent && (
              <button
                type="button"
                className="tap font-semibold underline"
                onClick={() => {
                  setSent(false);
                  setOtp("");
                }}
              >
                {t("family.change")}
              </button>
            )}
          </div>
          {sent && (
            <div>
              <p className="mb-2 text-sm text-muted">{t("family.otp_sent", { phone: normalizeLoginId(phone) })}</p>
              <label htmlFor="family-otp" className="mb-2 block font-semibold">
                {t("family.otp")}
              </label>
              <input
                id="family-otp"
                className="field tracking-[0.5em]"
                inputMode="numeric"
                autoComplete="one-time-code"
                maxLength={4}
                value={otp}
                onChange={(event) => setOtp(event.target.value.replace(/\D/g, ""))}
              />
              <FieldError id="family-otp-error">{message("otp")}</FieldError>
            </div>
          )}
          <button type="submit" className="btn-primary">
            {t(sent ? "login.submit" : "family.send")}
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
