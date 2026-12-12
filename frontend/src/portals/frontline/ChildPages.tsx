import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { Link, useLocation, useNavigate, useParams } from "react-router-dom";
import { apiClient } from "../../api/client";
import type {
  BeneficiaryDetailNamedResponse,
  BeneficiaryDetailResponse,
  CaseListResponse,
  ConsentHistoryResponse,
  MeasurementHistoryItem,
  MeasurementListResponse,
  QrChildCardSignResponse,
} from "../../api/types";
import { GrowthTrajectoryCard } from "../../components/GrowthTrajectoryCard";
import { ImmunizationSummaryCard } from "./UipSchedulePage";
import { usePrincipal } from "../../core/auth/AuthContext";
import { useSettings } from "../../core/settings/SettingsContext";
import { downloadQrPdf, QrImage } from "../../core/ui/capture";
import { Notice, PersonCard, Row, Tag, TextField } from "../../core/ui/forms";
import { Icon, type IconName } from "../../core/ui/Icon";
import { FieldError, Header, LanguageSelect, Main, Screen } from "../../core/ui/layout";
import { LoadView, useLoad } from "../../core/ui/request";
import { useToast } from "../../core/ui/Toast";
import { intlLocale } from "../../i18n/languages";
import { ageInMonths, toDateKey } from "./aww/dates";
import { flagTone, personName } from "./people";

export function useChildId(): { pid: string; path: string } {
  const { pid = "" } = useParams();
  return { pid, path: encodeURIComponent(pid) };
}

export async function fetchChild(path: string): Promise<BeneficiaryDetailNamedResponse> {
  const child = await apiClient.get<BeneficiaryDetailResponse>(`/api/v1/identity/beneficiaries/${path}`);
  if (child.view !== "named") throw new Error("This role cannot see the child's details.");
  return child;
}

export function useDateText() {
  const { language } = useSettings();
  return (value: string | null | undefined) => {
    if (!value) return "—";
    // A plain date must not move to the previous day in another time zone.
    const date = value.length === 10 ? new Date(`${value}T00:00:00`) : new Date(value);
    return new Intl.DateTimeFormat(intlLocale(language), {
      day: "numeric",
      month: "short",
      year: "numeric",
    }).format(date);
  };
}

export function useDateTimeText() {
  const { language } = useSettings();
  return (value: string | null | undefined) => {
    if (!value) return "—";
    const date = value.length === 10 ? new Date(`${value}T00:00:00`) : new Date(value);
    return new Intl.DateTimeFormat(intlLocale(language), {
      day: "numeric",
      month: "short",
      year: "numeric",
      hour: "numeric",
      minute: "2-digit",
    }).format(date);
  };
}

const QUALITY_FLAG_REASON: Record<string, string> = {
  FLAGGED_LONGITUDINAL: "Failed height/weight trend check",
  FLAGGED_BIV: "WHO BIV outlier",
  FLAGGED_STRUCTURAL: "Outside valid physiological bounds",
};

export function GrowthTable({ items }: { items: MeasurementHistoryItem[] }) {
  const { t } = useTranslation("common");
  const dateText = useDateText();
  if (items.length === 0) return <p>{t("person.no_growth")}</p>;
  return (
    <table className="w-full text-center text-sm">
      <thead className="text-muted">
        <tr>
          <th className="py-2 text-left font-semibold">{t("person.date")}</th>
          <th className="font-semibold">{t("measure.weight_short")}</th>
          <th className="font-semibold">{t("measure.height_short")}</th>
          <th className="font-semibold">{t("measure.arm_short")}</th>
        </tr>
      </thead>
      <tbody>
        {[...items]
          .sort((a, b) => b.measurement_date.localeCompare(a.measurement_date))
          .slice(0, 6)
          .map((item) => {
            const flagged = item.quality_status !== "VALID";
            const cellClass = flagged ? "line-through text-muted" : "";
            return (
              <tr key={item.measurement_id} className={`border-t border-line ${flagged ? "bg-amber-50/50" : ""}`}>
                <td className="py-3 text-left">
                  <span className="block">{dateText(item.measurement_date)}</span>
                  {flagged && (
                    <span className="mt-1 inline-flex flex-col items-start gap-0.5">
                      <Tag tone={item.quality_status === "FLAGGED_BIV" ? "danger" : "warn"}>
                        Flagged · Not counted
                      </Tag>
                      <span className="text-xs text-muted">
                        {QUALITY_FLAG_REASON[item.quality_status] ?? item.quality_status}
                      </span>
                    </span>
                  )}
                </td>
                <td className={cellClass}>{item.weight_kg ?? "—"}</td>
                <td className={cellClass}>{item.height_cm ?? "—"}</td>
                <td className={cellClass}>{item.muac_cm ?? "—"}</td>
              </tr>
            );
          })}
      </tbody>
    </table>
  );
}

export function ChildProfilePage() {
  const { t } = useTranslation("common");
  const { pid, path } = useChildId();
  const toast = useToast();
  const dateText = useDateText();
  const { language } = useSettings();
  const { role } = usePrincipal();
  const shortWeekday = (value: string) => {
    const date = value.length === 10 ? new Date(`${value}T00:00:00`) : new Date(value);
    return new Intl.DateTimeFormat(intlLocale(language), { weekday: "short" }).format(date);
  };
  const [menu, setMenu] = useState(false);
  const { state } = useLocation() as { state: { from?: string } | null };
  const [result, reload] = useLoad(pid, async () => {
    const query = `pseudonym_id=${path}`;
    const [child, cases, growth, consent] = await Promise.all([
      fetchChild(path),
      apiClient.get<CaseListResponse>(`/api/v1/cases?${query}`),
      apiClient.get<MeasurementListResponse>(`/api/v1/measurements?${query}`),
      apiClient.get<ConsentHistoryResponse>(`/api/v1/consent/${path}`),
    ]);
    return { child, cases, growth, consent };
  });
  useEffect(() => {
    const refresh = () => reload();
    window.addEventListener("poshan:measurement-saved", refresh);
    window.addEventListener("poshan:home-visit-saved", refresh);
    window.addEventListener("poshan:outbox-synced", refresh);
    return () => {
      window.removeEventListener("poshan:measurement-saved", refresh);
      window.removeEventListener("poshan:home-visit-saved", refresh);
      window.removeEventListener("poshan:outbox-synced", refresh);
    };
  }, [reload]);
  const base = `/child/${path}`;

  const soon = () => {
    setMenu(false);
    toast(t("ui.coming_soon"));
  };

  return (
    <Screen nav>
      <Header
        title={t("person.child")}
        backTo={state?.from ?? (role === "ASHA" ? "/asha/home" : "/beneficiaries")}
        action={
          <button
            type="button"
            className="tap"
            aria-label={t("ben.more", { name: t("person.child") })}
            aria-expanded={menu}
            onClick={() => setMenu(!menu)}
          >
            <Icon name="dots" />
          </button>
        }
      />
      {menu && (
        <div className="mx-4 mt-2 rounded-xl border border-line bg-card shadow-lg">
          <button type="button" className="min-h-[48px] w-full px-4 text-left" onClick={soon}>
            {t("person.edit")}
          </button>
          <button
            type="button"
            className="min-h-[48px] w-full border-t border-line px-4 text-left text-danger"
            onClick={soon}
          >
            {t("person.delete")}
          </button>
          <Link to={`${base}/abha`} className="flex min-h-[48px] items-center border-t border-line px-4">
            {t("abha.title")}
          </Link>
          <Link to={`${base}/verify`} className="flex min-h-[48px] items-center border-t border-line px-4">
            {t("verify.title")}
          </Link>
        </div>
      )}
      <Main>
        <LoadView result={result} reload={reload}>
          {({ child, cases, growth, consent }) => {
            const open = cases.items.filter(
              (item) =>
                item.pseudonym_id === pid &&
                !item.status.startsWith("CLOSED_") &&
                item.tier1_primary_flag !== "NORMAL",
            );
            const months = ageInMonths(child.dob, toDateKey(new Date()));
            const age =
              months < 24
                ? t("measure.months", { count: months })
                : t("daily.age", { years: Math.floor(months / 12) });
            const childGrowthItems = growth.items.filter((item) => item.pseudonym_id === pid);
            return (
              <>
                <PersonCard
                  name={personName(child)}
                  sub={
                    <>
                      {t("person.mother", { name: child.mother_name })}
                      <br />
                      {t(child.sex === "F" ? "add.girl" : "add.boy")}, {age}
                    </>
                  }
                 
                />
                <section className="card px-4 py-1">
                  <Row
                    label="Verification"
                    value={
                      <Tag tone={readVerifiedChild(pid) ? "ok" : "warn"}>
                        {readVerifiedChild(pid) ? "Verified" : "Unverified"}
                      </Tag>
                    }
                  />
                  <Row label={t("add.dob")} value={dateText(child.dob)} />
                  <Row label={t("person.phone")} value={child.guardian_phone ?? "—"} />
                  <Row label={t("add.lives")} value={t(`add.${child.migration_status}`)} />
                  <Row
                    label={t("add.school")}
                    value={t(child.school_going_flag ? "ui.yes" : "ui.no")}
                  />
                </section>
                <section className="card p-4">
                  <h2 className="mb-2 font-bold">{t("person.cases")}</h2>
                  {open.length === 0 && <p>{t("person.no_cases")}</p>}
                  {open.map((item) => (
                    <Link
                      key={item.case_id}
                      to={`/cases/${encodeURIComponent(item.case_id)}`}
                      className="flex min-h-[52px] items-center justify-between gap-2"
                    >
                      <span className="min-w-0 flex-1">
                        <Tag tone={flagTone(item.tier1_primary_flag)}>
                          {t(`flag.${item.tier1_primary_flag}`)}
                        </Tag>
                        {item.status === "POST_DISCHARGE_FOLLOWUP" && item.sla_due_at && (
                          <span className="mt-1 block text-xs text-muted">
                            {dateText(item.sla_due_at)} · {shortWeekday(item.sla_due_at)}
                          </span>
                        )}
                      </span>
                      <Icon name="right" size={20} />
                    </Link>
                  ))}
                </section>
                <section className="card p-4">
                  <h2 className="mb-2 font-bold">{t("person.growth")}</h2>
                  <GrowthTrajectoryCard items={childGrowthItems} ageMonths={months} />
                  <GrowthTable items={childGrowthItems} />
                </section>
                <ImmunizationSummaryCard
                  pseudonymId={pid}
                  dob={child.dob}
                  schedulePath={`/children/${path}/immunizations`}
                />
                <Link to={`${base}/consent`} className="card flex min-h-[60px] items-center gap-3 px-4">
                  <span className="flex-1 font-bold">{t("consent.title")}</span>
                  <Tag tone={consent.active_consent ? "ok" : "grey"}>
                    {t(consent.active_consent ? "consent.given" : "consent.not_given")}
                  </Tag>
                  <Icon name="right" size={20} />
                </Link>
                <div className="grid grid-cols-2 gap-2">
                  {role === "AWW" && (
                    <Link to={`${base}/measure`} className="btn-primary">
                      <Icon name="scale" />
                      {t("measure.title")}
                    </Link>
                  )}
                  {role === "AWW" && <Go to={`/ration?child=${path}`} icon="box" label={t("ration.title")} />}
                  <Go to={`${base}/card`} icon="qr" label={t("card.title")} />
                </div>
              </>
            );
          }}
        </LoadView>
      </Main>
    </Screen>
  );
}

function Go({ to, icon, label }: { to: string; icon: IconName; label: string }) {
  return (
    <Link to={to} className="btn-outline min-h-[56px]">
      <Icon name={icon} size={20} />
      {label}
    </Link>
  );
}

export function ChildCardPage() {
  const { t } = useTranslation("common");
  const { pid, path } = useChildId();
  const toast = useToast();
  const [result, reload] = useLoad(pid, async () => {
    const [child, qr] = await Promise.all([
      fetchChild(path),
      apiClient.post<QrChildCardSignResponse>("/api/v1/qr/sign-child-card", { pseudonym_id: pid }),
    ]);
    return { child, qr };
  });

  return (
    <Screen nav>
      <Header title={t("card.title")} backTo={`/child/${path}`} action={<LanguageSelect />} />
      <Main>
        <LoadView result={result} reload={reload}>
          {({ child, qr }) => (
            <>
              <PersonCard
                name={personName(child)}
                sub={t("person.mother", { name: child.mother_name })}
               
              />
              <section className="card flex flex-col items-center gap-3 p-5 text-center">
                <QrImage text={qr.qr_payload} alt={t("card.title")} />
                <p>
                  <span className="block text-sm text-muted">{t("card.id")}</span>
                  <span className="text-lg font-bold">{qr.pseudonym_id}</span>
                </p>
              </section>
              <button
                type="button"
                className="btn-primary"
                onClick={() =>
                  void downloadQrPdf(
                    `${qr.pseudonym_id}.pdf`,
                    "PoshanSetu Child Card",
                    [qr.pseudonym_id, qr.awc_id],
                    qr.qr_payload,
                  ).catch(() => toast(t("card.failed")))
                }
              >
                <Icon name="download" />
                {t("card.download")}
              </button>
              <button type="button" className="btn-outline" onClick={() => window.print()}>
                {t("card.print")}
              </button>
              <Link to={`/child/${path}/consent`} className="btn-outline">
                {t("card.consent")}
              </Link>
            </>
          )}
        </LoadView>
      </Main>
    </Screen>
  );
}

const VERIFY_STORAGE_KEY = "ps:shared:verified-children";

function readVerifiedChild(pid: string): boolean {
  try {
    const raw = window.localStorage.getItem(VERIFY_STORAGE_KEY);
    if (!raw) return false;
    const parsed = JSON.parse(raw) as Record<string, boolean>;
    return Boolean(parsed[pid]);
  } catch {
    return false;
  }
}

function writeVerifiedChild(pid: string, verified: boolean): void {
  try {
    const raw = window.localStorage.getItem(VERIFY_STORAGE_KEY);
    const parsed = raw ? (JSON.parse(raw) as Record<string, boolean>) : {};
    parsed[pid] = verified;
    window.localStorage.setItem(VERIFY_STORAGE_KEY, JSON.stringify(parsed));
  } catch {
    // ignore storage errors
  }
}

const VERIFY: Array<{ key: string; icon: IconName }> = [
  { key: "aadhaar", icon: "id" },
  { key: "digilocker", icon: "lock" },
  { key: "face", icon: "camera" },
  { key: "match", icon: "shield" },
];

/** Local verification checklist recording parent, DOB, and identity checks cleanly for offline-first AWC records. */
export function VerifyPage() {
  const { t } = useTranslation("common");
  const { pid, path } = useChildId();
  const navigate = useNavigate();
  const toast = useToast();
  const [checks, setChecks] = useState<Record<string, boolean>>(() => {
    const saved = readVerifiedChild(pid);
    return {
      aadhaar: saved,
      digilocker: saved,
      face: saved,
      match: saved,
    };
  });
  const [guardianConfirmed, setGuardianConfirmed] = useState(() => readVerifiedChild(pid));

  const toggle = (key: string) => {
    setChecks((prev) => ({ ...prev, [key]: !prev[key] }));
  };

  const completedCount = Object.values(checks).filter(Boolean).length;

  const confirmVerification = () => {
    if (!guardianConfirmed || completedCount === 0) {
      toast("Confirm at least one identity check and guardian match before saving");
      return;
    }
    writeVerifiedChild(pid, true);
    toast("Child identity verification saved");
    navigate(`/child/${path}`);
  };

  return (
    <Screen nav>
      <Header title={t("verify.title")} backTo={`/child/${path}`} action={<LanguageSelect />} />
      <Main>
        <Link to="/help" className="card flex min-h-[72px] items-center gap-3 px-4 font-bold">
          <span className="rounded-xl bg-brand-dark p-3 text-white">
            <Icon name="play" />
          </span>
          <span className="flex-1">{t("verify.how")}</span>
          <Icon name="right" size={20} />
        </Link>
        {VERIFY.map((item) => {
          const done = Boolean(checks[item.key]);
          return (
            <div key={item.key} className="card flex min-h-[72px] items-center gap-3 px-4">
              <Icon name={item.icon} />
              <span className="min-w-0 flex-1 font-bold">
                {t(`verify.${item.key}`)}
                <span className={`block text-sm font-normal ${done ? "text-ok font-semibold" : "text-muted"}`}>
                  {done ? "Checked" : t("verify.not_done")}
                </span>
              </span>
              <button
                type="button"
                className={done ? "btn-primary min-h-[40px] px-3 text-sm" : "btn-outline min-h-[40px] px-3 text-sm"}
                onClick={() => toggle(item.key)}
              >
                {done ? "Done" : t("verify.start")}
              </button>
            </div>
          );
        })}
        <label className="card flex items-start gap-3 p-4 font-semibold">
          <input
            type="checkbox"
            className="mt-1 h-5 w-5"
            checked={guardianConfirmed}
            onChange={(e) => setGuardianConfirmed(e.target.checked)}
          />
          <span className="text-sm">
            Child identity, DOB, and parent/guardian name visually matched against MCP / household card
          </span>
        </label>
        <p className="text-muted">{t("verify.limit")}</p>
        <Notice tone="ok" icon="check">
          {t("verify.skip_ok")}
        </Notice>
        <button
          type="button"
          disabled={!guardianConfirmed || completedCount === 0}
          className="btn-primary disabled:opacity-50"
          onClick={confirmVerification}
        >
          Confirm &amp; Save Verification ({completedCount}/{VERIFY.length})
        </button>
        <Link to={`/child/${path}`} className="btn-outline">
          {t("verify.skip")}
        </Link>
      </Main>
    </Screen>
  );
}

export function FindAbhaPage() {
  const { t } = useTranslation(["common", "errors"]);
  const { path } = useChildId();
  const navigate = useNavigate();
  const toast = useToast();
  const [phone, setPhone] = useState("");
  const [bad, setBad] = useState(false);

  return (
    <Screen nav>
      <Header title={t("abha.title")} backTo={`/child/${path}`} action={<LanguageSelect />} />
      <Main>
        <section className="card flex flex-col gap-4 p-4">
          <TextField
            label={t("person.phone")}
            inputMode="tel"
            value={phone}
            onChange={(event) => setPhone(event.target.value)}
          />
          <FieldError id="abha-phone">{bad ? t("phone", { ns: "errors" }) : null}</FieldError>
          <button
            type="button"
            className="btn-primary"
            onClick={() => {
              const ok = /^[6-9]\d{9}$/.test(phone.replace(/\D/g, "").slice(-10));
              setBad(!ok);
              if (ok) toast(t("ui.coming_soon"));
            }}
          >
            {t("reset.send_otp")}
          </button>
        </section>
        <section className="card px-4 py-1">
          <Row label={t("abha.number")} value="—" />
        </section>
        <Notice tone="grey" icon="check">
          {t("abha.none")}
        </Notice>
        <button type="button" className="btn-outline" onClick={() => navigate(`/child/${path}`)}>
          {t("verify.skip")}
        </button>
      </Main>
    </Screen>
  );
}
