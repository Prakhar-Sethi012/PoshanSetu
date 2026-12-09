import { useEffect, useState, type FormEvent, type ReactNode } from "react";
import { useTranslation } from "react-i18next";
import { useNavigate, useParams } from "react-router-dom";
import { apiClient, ApiError } from "../../api/client";
import { Icon } from "../../core/ui/Icon";
import {
  FieldError,
  Header,
  LanguageSelect,
  Main,
  Screen,
} from "../../core/ui/layout";
import { useToast } from "../../core/ui/Toast";
import { isMpin, isPhone, normalizeLoginId } from "./loginRules";

const RESEND_SECONDS = 30;
const STEPS = ["reset.step_mobile", "reset.step_otp", "reset.step_password"];

const newOtp = () => String(Math.floor(100000 + Math.random() * 900000));

export default function ResetPasswordPage() {
  const { t } = useTranslation(["common", "errors"]);
  const { persona = "worker" } = useParams();
  const navigate = useNavigate();
  const toast = useToast();
  const [step, setStep] = useState(0);
  const [phone, setPhone] = useState("");
  const [sentOtp, setSentOtp] = useState("");
  const [otp, setOtp] = useState("");
  const [password, setPassword] = useState("");
  const [again, setAgain] = useState("");
  const [seconds, setSeconds] = useState(0);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const loginPath = persona === "family" ? "/family/login" : `/login/${persona}`;
  const useLiveAuthReset = apiClient.getMode() === "live" && persona !== "family";

  useEffect(() => {
    if (seconds <= 0) return;
    const timer = window.setTimeout(() => setSeconds((s) => s - 1), 1000);
    return () => window.clearTimeout(timer);
  }, [seconds]);

  const sendOtp = async (): Promise<boolean> => {
    if (useLiveAuthReset) {
      setBusy(true);
      try {
        await apiClient.post("/api/v1/auth/forgot-mpin/initiate", {
          phone_or_login: normalizeLoginId(phone),
        });
      } catch (err) {
        setError(err instanceof ApiError && err.status === 429 ? "unknown" : "phone");
        setBusy(false);
        return false;
      }
      setBusy(false);
    }
    setSentOtp(newOtp());
    setOtp("");
    setError(null);
    setSeconds(RESEND_SECONDS);
    return true;
  };

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    setError(null);
    if (step === 0) {
      if (!isPhone(phone)) return setError("phone");
      if (await sendOtp()) setStep(1);
    } else if (step === 1) {
      if (!sentOtp || !/^\d{6}$/.test(otp)) return setError("otp");
      setStep(2);
    } else {
      if (!isMpin(password)) return setError("mpin");
      if (password !== again) return setError("mismatch");
      if (useLiveAuthReset) {
        setBusy(true);
        try {
          await apiClient.post("/api/v1/auth/reset-mpin", {
            phone_or_login: normalizeLoginId(phone),
            otp,
            new_mpin: password,
          });
        } catch {
          setBusy(false);
          setError("otp");
          setStep(1);
          return;
        }
        setBusy(false);
      }
      toast(t("reset.done"));
      navigate(loginPath, { replace: true });
    }
  };

  const digits = (value: string) => value.replace(/\D/g, "");
  const shownPhone = `+91 ${normalizeLoginId(phone)}`;

  const numberField = (
    id: string,
    label: string,
    value: string,
    onChange: (value: string) => void,
    maxLength: number,
    secret = false,
  ): ReactNode => (
    <div>
      <label htmlFor={id} className="mb-2 block font-semibold">
        {label}
      </label>
      <input
        id={id}
        className="field tracking-[0.3em]"
        type={secret ? "password" : "text"}
        inputMode="numeric"
        autoComplete={secret ? "new-password" : "off"}
        maxLength={maxLength}
        value={value}
        onChange={(event) => onChange(digits(event.target.value))}
      />
    </div>
  );

  return (
    <Screen entry>
      <Header title={t("reset.title")} backTo={loginPath} action={<LanguageSelect />}>
        <ol className="mt-3 grid grid-cols-3 gap-2 text-center text-sm">
          {STEPS.map((key, index) => (
            <li key={key} aria-current={index === step ? "step" : undefined}>
              <span
                className={`mx-auto mb-1 flex h-8 w-8 items-center justify-center rounded-full border-2 border-white font-bold ${
                  index <= step ? "bg-white text-black" : ""
                }`}
              >
                {index < step ? <Icon name="check" size={18} /> : index + 1}
              </span>
              {t(key)}
            </li>
          ))}
        </ol>
      </Header>
      <Main>
        {step > 0 && (
          <div className="card flex min-h-[56px] items-center gap-3 px-4">
            <span className="text-ok">
              <Icon name="check" />
            </span>
            <span className="flex-1 font-semibold">{shownPhone}</span>
            <button
              type="button"
              className="tap font-semibold underline"
              onClick={() => {
                setStep(0);
                setError(null);
              }}
            >
              {t("reset.edit")}
            </button>
          </div>
        )}
        <form onSubmit={(e) => void submit(e)} noValidate className="card flex flex-col gap-4 p-5">
          {step === 0 && (
            <div>
              <label htmlFor="reset-phone" className="mb-2 block font-semibold">
                {t("reset.mobile")}
              </label>
              <input
                id="reset-phone"
                className="field"
                inputMode="tel"
                autoComplete="tel-national"
                value={phone}
                onChange={(event) => setPhone(event.target.value)}
              />
            </div>
          )}
          {step === 1 && (
            <>
              {numberField("reset-otp", t("reset.enter_otp"), otp, setOtp, 6)}
              {seconds > 0 ? (
                <p className="text-muted">
                  {t("reset.resend_in", { time: `00:${String(seconds).padStart(2, "0")}` })}
                </p>
              ) : (
                <button type="button" className="btn-outline" disabled={busy} onClick={() => void sendOtp()}>
                  {t("reset.resend")}
                </button>
              )}
            </>
          )}
          {step === 2 && (
            <>
              {numberField("reset-new", t("reset.new_password"), password, setPassword, 4, true)}
              {numberField("reset-again", t("reset.confirm_password"), again, setAgain, 4, true)}
            </>
          )}
          <FieldError id="reset-error">{error && t(error, { ns: "errors" })}</FieldError>
          <button type="submit" className="btn-primary" disabled={busy}>
            {t(["reset.send_otp", "reset.verify", "reset.save"][step])}
          </button>
        </form>
      </Main>
    </Screen>
  );
}
