import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { useNavigate } from "react-router-dom";
import { apiClient } from "../../../api/client";
import type { CaseListResponse } from "../../../api/types";
import { useAuth, usePrincipal } from "../../../core/auth/AuthContext";
import { familyPhone, setFamilyPhone } from "../../citizen/FamilyLogin";
import { readJson, scopedKey, writeJson } from "../../../core/storage";
import { Icon } from "../../../core/ui/Icon";
import { FieldError, Header, LanguageSelect, Main, Screen } from "../../../core/ui/layout";
import { LoadView, useLoad } from "../../../core/ui/request";
import { useToast } from "../../../core/ui/Toast";
import { normalizeLoginId } from "../../entry/loginRules";
import { matchesTab, namesOf } from "../people";
import { abhaProblem, phoneProblem } from "./women";

/** Pages copied from the Stitch project "EXTRA": child's Aadhaar & ABHA, update mobile number, update address. */

type Owner = { role: string; user_id: string };

/** The same record the Profile page reads, so a change here shows on the profile. */
function readProfileRecord(owner: Owner): Record<string, unknown> {
  return readJson<Record<string, unknown>>(scopedKey(owner, "profile"), {});
}

function saveProfilePart(owner: Owner, part: Record<string, unknown>): boolean {
  return writeJson(scopedKey(owner, "profile"), { ...readProfileRecord(owner), ...part });
}

function goBack(navigate: ReturnType<typeof useNavigate>) {
  if (window.history.length > 1) navigate(-1);
  else navigate("/profile", { replace: true });
}

/** Child's Aadhaar & ABHA Details. Only the last 4 Aadhaar digits are kept on the phone. */
export function ChildIdsPage() {
  const { t } = useTranslation(["common", "errors"]);
  const principal = usePrincipal();
  const navigate = useNavigate();
  const toast = useToast();
  const [chosen, setChosen] = useState<string | null>(null);
  const [aadhaar, setAadhaar] = useState("");
  const [showAadhaar, setShowAadhaar] = useState(false);
  const [abha, setAbha] = useState("");
  const [agree, setAgree] = useState(false);
  const [problem, setProblem] = useState<"child" | "aadhaar" | "abha" | "agree" | null>(null);
  const [result, reload] = useLoad(`${principal.user_id}:child-ids`, async () => {
    const cases = await apiClient.get<CaseListResponse>("/api/v1/cases?limit=200");
    const seen = new Map<string, string>();
    for (const item of cases.items.filter((row) => matchesTab(row, "all"))) {
      if (!seen.has(item.pseudonym_id)) seen.set(item.pseudonym_id, namesOf(item).name);
    }
    return [...seen.entries()].map(([pid, name]) => ({ pid, name }));
  });

  const save = () => {
    if (!chosen) return setProblem("child");
    const digits = aadhaar.replace(/\s/g, "");
    if (digits && !/^\d{12}$/.test(digits)) return setProblem("aadhaar");
    if (abhaProblem(abha)) return setProblem("abha");
    if (!agree) return setProblem("agree");
    setProblem(null);
    const key = scopedKey(principal, "child-ids");
    const saved = readJson<Record<string, unknown>>(key, {});
    const ok = writeJson(key, {
      ...saved,
      [chosen ?? "unknown"]: {
        aadhaar_last4: digits ? digits.slice(-4) : null,
        abha: abha.replace(/[\s-]/g, "") || null,
        consent: true,
        saved_at: new Date().toISOString(),
      },
    });
    if (!ok) return toast(t("storage", { ns: "errors" }));
    toast(t("extra.child_saved"));
    goBack(navigate);
  };

  const message =
    problem === "child"
      ? t("extra.select_child")
      : problem === "aadhaar"
        ? t("extra.aadhaar_error")
        : problem === "abha"
          ? t("abha", { ns: "errors" })
          : problem === "agree"
            ? t("extra.agree_error")
            : null;

  return (
    <Screen nav>
      <Header title={t("extra.child_ids_title")} backTo="/profile" action={<LanguageSelect />} />
      <Main>
        <aside className="flex items-start gap-3 rounded-xl bg-brand-soft p-3 text-ink">
          <Icon name="help" size={20} />
          <p className="text-sm">{t("extra.child_ids_info")}</p>
        </aside>

        <section className="card flex flex-col gap-2 p-4">
          <span className="text-sm font-bold uppercase text-muted">{t("extra.select_child")}</span>
          <LoadView result={result} reload={reload}>
            {(children) => (
              <div className="grid grid-cols-2 gap-2" role="radiogroup" aria-label={t("extra.select_child")}>
                {children.map((child) => (
                  <button
                    key={child.pid}
                    type="button"
                    role="radio"
                    aria-checked={chosen === child.pid}
                    className={`flex min-h-[48px] items-center justify-center gap-1.5 rounded-xl border-2 px-3 text-sm font-bold ${
                      chosen === child.pid ? "border-brand-dark bg-brand-soft text-ink" : "border-line bg-card text-ink"
                    }`}
                    onClick={() => setChosen(child.pid)}
                  >
                    {chosen === child.pid && <Icon name="check" size={18} />}
                    <span className="truncate">{child.name}</span>
                  </button>
                ))}
              </div>
            )}
          </LoadView>
        </section>

        <form className="card flex flex-col gap-4 p-4" onSubmit={(event) => event.preventDefault()} noValidate>
          <label className="flex flex-col gap-1.5">
            <span className="font-semibold">{t("extra.child_aadhaar")}</span>
            <span className="flex items-center rounded-xl border-2 border-line bg-card pl-3 focus-within:border-brand-dark">
              <input
                type={showAadhaar ? "text" : "password"}
                inputMode="numeric"
                maxLength={14}
                placeholder="XXXX XXXX 1234"
                autoComplete="off"
                className="min-h-[48px] w-full border-0 bg-transparent font-mono focus:outline-none"
                value={aadhaar}
                onChange={(event) => setAadhaar(event.target.value.replace(/[^\d ]/g, ""))}
              />
              <button
                type="button"
                className="tap text-muted"
                aria-label={t(showAadhaar ? "extra.hide_aadhaar" : "extra.show_aadhaar")}
                onClick={() => setShowAadhaar(!showAadhaar)}
              >
                <Icon name="eye" size={20} />
              </button>
            </span>
          </label>

          <label className="flex flex-col gap-1.5">
            <span className="font-semibold">{t("extra.child_abha")}</span>
            <input
              type="text"
              inputMode="numeric"
              maxLength={17}
              placeholder="91-XXXX-XXXX-XXXX"
              className="field font-mono"
              value={abha}
              onChange={(event) => setAbha(event.target.value.replace(/[^\d -]/g, ""))}
            />
            <span className="text-sm text-muted">{t("extra.abha_helper")}</span>
          </label>

          <label className="flex min-h-[48px] cursor-pointer items-start gap-3 py-1">
            <input
              type="checkbox"
              className="mt-0.5 h-5 w-5 accent-[var(--brand-dark)]"
              checked={agree}
              onChange={(event) => setAgree(event.target.checked)}
            />
            <span className="text-sm">{t("extra.agree")}</span>
          </label>
        </form>

        <FieldError id="child-ids-error">{message}</FieldError>
        <div className="mt-auto flex flex-col gap-3 pt-2">
          <button type="button" className="btn-primary" onClick={save}>
            {t("extra.save_child")}
          </button>
          <button type="button" className="btn-outline" onClick={() => goBack(navigate)}>
            {t("ui.cancel")}
          </button>
        </div>
      </Main>
    </Screen>
  );
}

/** Update Mobile Number: new number, then a 6-digit OTP sent to it. */
export function UpdateMobilePage() {
  const { t } = useTranslation(["common", "errors"]);
  // Staff use their profile; a family (no staff login) changes the number on its own sign-in.
  const { principal } = useAuth();
  const navigate = useNavigate();
  const toast = useToast();
  const [livePhone, setLivePhone] = useState<string | null>(null);
  useEffect(() => {
    if (apiClient.getMode() !== "live") return;
    let active = true;
    const req = principal
      ? apiClient.get<{ mobile_phone?: string | null }>("/api/v1/auth/me")
      : apiClient.get<{ mobile_phone?: string | null }>("/api/v1/beneficiary/me");
    void req
      .then((res) => {
        if (active && res.mobile_phone) setLivePhone(res.mobile_phone);
      })
      .catch(() => null);
    return () => {
      active = false;
    };
  }, [principal]);
  const fallbackStored = principal
    ? (principal.mobile_phone ?? readProfileRecord(principal).mobile)
    : familyPhone()?.replace(/^\+?91/, "");
  const current = String(livePhone ?? fallbackStored ?? (apiClient.getMode() === "live" ? "" : "9876543210"))
    .replace(/\D/g, "")
    .slice(-10);
  const [mobile, setMobile] = useState("");
  const [sent, setSent] = useState(false);
  const [wait, setWait] = useState(0);
  const [otp, setOtp] = useState(["", "", "", "", "", ""]);
  const [problem, setProblem] = useState<"phone" | "otp" | "send" | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (wait <= 0) return;
    const timer = window.setTimeout(() => setWait(wait - 1), 1000);
    return () => window.clearTimeout(timer);
  }, [wait]);

  const send = async () => {
    if (!mobile.trim() || phoneProblem(mobile)) return setProblem("phone");
    setProblem(null);
    const cleanPhone = normalizeLoginId(mobile);
    if (apiClient.getMode() === "live") {
      setBusy(true);
      try {
        if (principal) {
          await apiClient.post("/api/v1/auth/me/mobile/initiate", { new_mobile_phone: cleanPhone });
        } else {
          await apiClient.post("/api/v1/beneficiary/me/mobile/initiate", { new_phone: cleanPhone });
        }
      } catch {
        setBusy(false);
        return setProblem("phone");
      }
      setBusy(false);
    }
    setSent(true);
    setWait(45);
    toast(t("extra.otp_sent", { phone: cleanPhone }));
  };

  const setDigit = (index: number, value: string) => {
    const digit = value.replace(/\D/g, "").slice(-1);
    const next = [...otp];
    next[index] = digit;
    setOtp(next);
    if (digit) (document.getElementById(`otp-${index + 1}`) as HTMLInputElement | null)?.focus();
  };

  const verify = async () => {
    if (!sent) return setProblem("send");
    const otpCode = otp.join("");
    if (otpCode.length !== 6) return setProblem("otp");
    const cleanPhone = normalizeLoginId(mobile);
    if (apiClient.getMode() === "live") {
      setBusy(true);
      try {
        if (principal) {
          await apiClient.post("/api/v1/auth/me/mobile/verify", {
            new_mobile_phone: cleanPhone,
            otp: otpCode,
          });
        } else {
          await apiClient.post("/api/v1/beneficiary/me/mobile/verify", {
            new_phone: cleanPhone,
            otp: otpCode,
          });
        }
      } catch {
        setBusy(false);
        return setProblem("otp");
      }
      setBusy(false);
    }
    const saved = principal ? saveProfilePart(principal, { mobile: cleanPhone }) : setFamilyPhone(cleanPhone);
    if (!saved && apiClient.getMode() !== "live") return toast(t("storage", { ns: "errors" }));
    toast(t("extra.mobile_saved"));
    goBack(navigate);
  };

  const shown = current ? `+91 ${current.slice(0, 5)} ${current.slice(5)}` : "—";
  const message =
    problem === "phone"
      ? t("phone", { ns: "errors" })
      : problem === "otp"
        ? t("extra.otp_error")
        : problem === "send"
          ? t("extra.send_first")
          : null;

  return (
    <Screen nav={Boolean(principal)}>
      <Header title={t("extra.mobile_title")} backTo={principal ? "/profile" : "/family/profile"} action={<LanguageSelect />} />
      <Main>
        <section className="card flex items-center justify-between gap-3 p-4">
          <span className="flex min-w-0 items-center gap-3">
            <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-brand-soft">
              <Icon name="phone" size={20} />
            </span>
            <span className="flex flex-col">
              <span className="text-sm font-bold uppercase text-muted">{t("extra.registered_number")}</span>
              <span className="font-mono font-semibold tabular-nums">{shown}</span>
            </span>
          </span>
          <span className="shrink-0 rounded-full bg-brand-soft px-2.5 py-1 text-sm font-bold">{t("extra.current")}</span>
        </section>

        <form className="card flex flex-col gap-4 p-4" onSubmit={(event) => event.preventDefault()} noValidate>
          <label className="flex flex-col gap-1.5">
            <span className="font-semibold">{t("extra.new_mobile")}</span>
            <span className="flex min-h-[48px] items-center gap-2 rounded-xl border-2 border-line bg-card px-3 focus-within:border-brand-dark">
              <span className="select-none font-mono text-muted">+91</span>
              <input
                type="tel"
                inputMode="numeric"
                maxLength={10}
                placeholder="98765 00000"
                className="w-full border-0 bg-transparent font-mono focus:outline-none"
                value={mobile}
                onChange={(event) => setMobile(event.target.value.replace(/\D/g, ""))}
              />
            </span>
          </label>

          <button type="button" className="btn-primary" disabled={busy || (sent && wait > 0)} onClick={() => void send()}>
            {t("extra.send_otp")}
          </button>

          <div className="flex flex-col gap-2 border-t border-line pt-3">
            <span className="font-semibold">{t("extra.enter_otp")}</span>
            <div className="grid grid-cols-6 gap-2" role="group" aria-label={t("extra.enter_otp")}>
              {otp.map((digit, index) => (
                <input
                  key={index}
                  id={`otp-${index}`}
                  type="text"
                  inputMode="numeric"
                  maxLength={1}
                  aria-label={`${t("extra.otp_digit")} ${index + 1}`}
                  disabled={!sent}
                  className="min-h-[48px] w-full rounded-xl border-2 border-line bg-card text-center font-mono text-lg focus:border-brand-dark focus:outline-none disabled:opacity-50"
                  value={digit}
                  onChange={(event) => setDigit(index, event.target.value)}
                />
              ))}
            </div>
            <div className="flex items-center justify-between pt-1">
              <span className="text-sm text-muted">{t("extra.no_code")}</span>
              {sent && wait > 0 ? (
                <span className="text-sm font-bold tabular-nums">
                  {t("extra.resend_in", { time: `0:${String(wait).padStart(2, "0")}` })}
                </span>
              ) : (
                <button type="button" className="tap text-sm font-bold underline" disabled={busy || !sent} onClick={() => void send()}>
                  {t("extra.resend")}
                </button>
              )}
            </div>
          </div>
        </form>

        <FieldError id="mobile-error">{message}</FieldError>
        <div className="mt-auto flex flex-col gap-3 pt-2">
          <button type="button" className="btn-primary" disabled={busy || !sent || otp.join("").length !== 6} onClick={() => void verify()}>
            {t("extra.verify_update")}
          </button>
          <button type="button" className="btn-outline" onClick={() => goBack(navigate)}>
            {t("ui.cancel")}
          </button>
        </div>
      </Main>
    </Screen>
  );
}

interface AddressParts {
  house: string;
  village: string;
  block: string;
  district: string;
  pin: string;
  migration: boolean;
}

const DEFAULT_ADDRESS: AddressParts = {
  house: "Ward 4, Chamorshi Rd",
  village: "Gadchiroli",
  block: "Chamorshi",
  district: "Gadchiroli",
  pin: "442605",
  migration: false,
};

/** Update Address: house, village, block, district, PIN and a seasonal-migration choice. */
export function UpdateAddressPage() {
  const { t } = useTranslation(["common", "errors"]);
  const principal = usePrincipal();
  const navigate = useNavigate();
  const toast = useToast();
  const saved = readProfileRecord(principal).address_parts as Partial<AddressParts> | undefined;
  const [form, setForm] = useState<AddressParts>({ ...DEFAULT_ADDRESS, ...saved });
  const [problem, setProblem] = useState<keyof AddressParts | null>(null);
  const set = (key: keyof AddressParts) => (event: { target: { value: string } }) =>
    setForm({ ...form, [key]: event.target.value });

  const save = () => {
    for (const key of ["house", "village", "block", "district"] as const) {
      if (form[key].trim().length < 2) return setProblem(key);
    }
    if (!/^[1-9]\d{5}$/.test(form.pin)) return setProblem("pin");
    setProblem(null);
    const address = `${form.house.trim()}, ${form.village.trim()}, ${form.block.trim()}, ${form.district.trim()} ${form.pin}`;
    if (!saveProfilePart(principal, { address, address_parts: form })) return toast(t("storage", { ns: "errors" }));
    toast(t("extra.address_saved"));
    goBack(navigate);
  };

  const error = (key: keyof AddressParts) =>
    problem === key ? (
      <span role="alert" className="font-semibold text-danger">
        {t(key === "pin" ? "extra.pin_error" : "extra.required")}
      </span>
    ) : null;

  const field = (key: "house" | "village" | "block" | "district", label: string) => (
    <label className="flex flex-col gap-1.5">
      <span className="font-semibold">{label}</span>
      <input type="text" className="field" value={form[key]} onChange={set(key)} />
      {error(key)}
    </label>
  );

  return (
    <Screen nav>
      <Header title={t("extra.address_title")} backTo="/profile" action={<LanguageSelect />} />
      <Main>
        <form className="card flex flex-col gap-4 p-4" onSubmit={(event) => event.preventDefault()} noValidate>
          {field("house", t("extra.house"))}
          {field("village", t("extra.village"))}
          <div className="grid grid-cols-2 gap-3">
            {field("block", t("extra.block"))}
            {field("district", t("extra.district"))}
          </div>
          <label className="flex flex-col gap-1.5">
            <span className="font-semibold">{t("extra.pin")}</span>
            <input
              type="text"
              inputMode="numeric"
              maxLength={6}
              className="field font-mono tabular-nums"
              value={form.pin}
              onChange={(event) => setForm({ ...form, pin: event.target.value.replace(/\D/g, "") })}
            />
            {error("pin")}
          </label>

          <div className="flex flex-col gap-2 border-t border-line pt-3">
            <span className="flex flex-col gap-0.5">
              <span className="font-semibold">{t("extra.migration")}</span>
              <span className="text-sm text-muted">{t("extra.migration_sub")}</span>
            </span>
            <div className="grid grid-cols-2 gap-2 rounded-xl border border-line bg-canvas p-1" role="radiogroup" aria-label={t("extra.migration")}>
              {([false, true] as const).map((value) => (
                <button
                  key={String(value)}
                  type="button"
                  role="radio"
                  aria-checked={form.migration === value}
                  className={`min-h-[48px] rounded-lg font-bold transition-colors ${
                    form.migration === value ? "bg-brand-dark text-white" : "bg-card text-muted"
                  }`}
                  onClick={() => setForm({ ...form, migration: value })}
                >
                  {t(value ? "ui.yes" : "ui.no")}
                </button>
              ))}
            </div>
          </div>
        </form>

        <div className="mt-auto flex flex-col gap-3 pt-2">
          <button type="button" className="btn-primary" onClick={save}>
            {t("extra.save_address")}
          </button>
          <button type="button" className="btn-outline" onClick={() => goBack(navigate)}>
            {t("ui.cancel")}
          </button>
        </div>
      </Main>
    </Screen>
  );
}
