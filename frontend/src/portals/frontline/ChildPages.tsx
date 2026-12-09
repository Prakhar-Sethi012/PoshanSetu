import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { Link, useLocation, useNavigate, useParams } from "react-router-dom";
import { apiClient } from "../../api/client";
import {
  getBeneficiaryImmunizations,
  seedImmunizationSchedule,
  upsertImmunizationRecord,
} from "../../api/phase4Client";
import type {
  BeneficiaryImmunizationsResponse,
  ImmunizationRecordItem,
  ImmunizationUpsertInput,
} from "../../api/phase4Types";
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
import { flagTone, matchesTab, personName } from "./people";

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
          .map((item) => (
            <tr key={item.measurement_id} className="border-t border-line">
              <td className="py-3 text-left">{dateText(item.measurement_date)}</td>
              <td>{item.weight_kg ?? "—"}</td>
              <td>{item.height_cm ?? "—"}</td>
              <td>{item.muac_cm ?? "—"}</td>
            </tr>
          ))}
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
              (item) => item.pseudonym_id === pid && matchesTab(item, "all"),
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
                <ImmunizationPanel pseudonymId={pid} />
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
                  {open[0]?.status === "REFERRED" && (
                    <Go
                      to={`/cases/${encodeURIComponent(open[0].case_id)}/referral`}
                      icon="id"
                      label={t("referral.title")}
                    />
                  )}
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

const UIP_VACCINE_CODES: ImmunizationUpsertInput["vaccine_code"][] = [
  "BCG", "OPV_0", "HEP_B_BIRTH", "OPV_1", "PENTA_1", "ROTA_1", "IPV_1",
  "PENTA_2", "ROTA_2", "PENTA_3", "IPV_2", "MR_1", "MR_2", "DPT_BOOSTER", "TD_1", "TD_2",
];

function isUipVaccineCode(code: string): code is ImmunizationUpsertInput["vaccine_code"] {
  return UIP_VACCINE_CODES.some((vaccineCode) => vaccineCode === code);
}

export function ImmunizationPanel({ pseudonymId }: { pseudonymId: string }) {
  const [data, setData] = useState<BeneficiaryImmunizationsResponse | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [drafts, setDrafts] = useState<Record<string, {
    status: ImmunizationUpsertInput["status"];
    administered_date: string;
    batch_number: string;
    notes: string;
  }>>({});

  const refresh = async () => {
    setError("");
    try {
      setData(await getBeneficiaryImmunizations(pseudonymId));
    } catch (loadError) {
      setError(loadError instanceof Error ? loadError.message : "Could not load vaccines.");
    }
  };

  useEffect(() => {
    let active = true;
    setData(null);
    setError("");
    void getBeneficiaryImmunizations(pseudonymId)
      .then((response) => {
        if (active) setData(response);
      })
      .catch((loadError: unknown) => {
        if (active) setError(loadError instanceof Error ? loadError.message : "Could not load vaccines.");
      });
    return () => {
      active = false;
    };
  }, [pseudonymId]);

  const seed = async () => {
    setBusy(true);
    setError("");
    try {
      await seedImmunizationSchedule(pseudonymId);
      await refresh();
    } catch (seedError) {
      setError(seedError instanceof Error ? seedError.message : "Could not generate the UIP schedule.");
    } finally {
      setBusy(false);
    }
  };

  const save = async (
    record: ImmunizationRecordItem,
    draft: {
      status: ImmunizationUpsertInput["status"];
      administered_date: string;
      batch_number: string;
      notes: string;
    },
  ) => {
    if (!isUipVaccineCode(record.vaccine_code)) {
      setError(`Unsupported vaccine code: ${record.vaccine_code}`);
      return;
    }
    setBusy(true);
    setError("");
    try {
      await upsertImmunizationRecord({
        pseudonym_id: pseudonymId,
        vaccine_code: record.vaccine_code,
        dose_number: record.dose_number,
        due_date: record.due_date,
        status: draft.status,
        administered_date: draft.administered_date || null,
        batch_number: draft.batch_number.trim() || null,
        notes: draft.notes.trim() || null,
      });
      await refresh();
    } catch (saveError) {
      setError(saveError instanceof Error ? saveError.message : "Could not save vaccine record.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <section className="card flex flex-col gap-3 p-4">
      <h2 className="font-bold">Immunization registry</h2>
      {data && (
        <div className="flex flex-wrap gap-2 text-sm">
          <Tag tone="ok">Administered: {data.summary.administered}</Tag>
          <Tag tone="warn">Due: {data.summary.due}</Tag>
          <Tag tone={data.summary.overdue > 0 ? "danger" : "grey"}>Overdue: {data.summary.overdue}</Tag>
        </div>
      )}
      {error && <p role="alert" className="text-sm text-danger">{error}</p>}
      {data?.records.length === 0 && (
        <button type="button" className="btn-primary" disabled={busy} onClick={() => void seed()}>
          Generate UIP Schedule
        </button>
      )}
      {data?.records.map((record) => {
        const draft = drafts[record.immunization_id] ?? {
          status: record.status,
          administered_date: record.administered_date ?? "",
          batch_number: record.batch_number ?? "",
          notes: record.notes ?? "",
        };
        return (
          <article key={record.immunization_id} className="space-y-2 border-t border-line pt-3">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <p className="font-bold">{record.vaccine_code} · dose {record.dose_number}</p>
              <div className="flex gap-2">
                <Tag tone={record.status === "ADMINISTERED" ? "ok" : "warn"}>{record.status}</Tag>
                {record.is_overdue && <Tag tone="danger">Overdue</Tag>}
              </div>
            </div>
            <p className="text-sm text-muted">Due {record.due_date}{record.administered_date ? ` · Given ${record.administered_date}` : ""}</p>
            <label className="block text-sm font-semibold">Record / Update
              <select className="mt-1 w-full rounded-lg border border-line bg-card p-3" value={draft.status}
                onChange={(event) => setDrafts({
                  ...drafts,
                  [record.immunization_id]: { ...draft, status: event.currentTarget.value as ImmunizationUpsertInput["status"] },
                })}>
                <option value="DUE">DUE</option><option value="ADMINISTERED">ADMINISTERED</option>
                <option value="MISSED">MISSED</option><option value="CONTRAINDICATED">CONTRAINDICATED</option>
              </select>
            </label>
            <input aria-label={`${record.vaccine_code} administered date`} type="date" className="w-full rounded-lg border border-line bg-card p-3"
              value={draft.administered_date} onChange={(event) => setDrafts({
                ...drafts,
                [record.immunization_id]: { ...draft, administered_date: event.currentTarget.value },
              })} />
            <input aria-label={`${record.vaccine_code} batch number`} className="w-full rounded-lg border border-line bg-card p-3"
              placeholder="Batch number (optional)" value={draft.batch_number} onChange={(event) => setDrafts({
                ...drafts,
                [record.immunization_id]: { ...draft, batch_number: event.currentTarget.value },
              })} />
            <textarea aria-label={`${record.vaccine_code} notes`} className="w-full rounded-lg border border-line bg-card p-3"
              placeholder="Notes (optional)" rows={2} value={draft.notes} onChange={(event) => setDrafts({
                ...drafts,
                [record.immunization_id]: { ...draft, notes: event.currentTarget.value },
              })} />
            <button type="button" className="btn-outline w-full" disabled={busy} onClick={() => void save(record, draft)}>
              Record / Update
            </button>
          </article>
        );
      })}
    </section>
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

const VERIFY: Array<{ key: string; icon: IconName }> = [
  { key: "aadhaar", icon: "id" },
  { key: "digilocker", icon: "lock" },
  { key: "face", icon: "camera" },
  { key: "match", icon: "shield" },
];

/** The server has no Aadhaar, DigiLocker, face or eKYC service, so nothing is collected here. */
export function VerifyPage() {
  const { t } = useTranslation("common");
  const { path } = useChildId();
  const toast = useToast();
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
        {VERIFY.map((item) => (
          <div key={item.key} className="card flex min-h-[72px] items-center gap-3 px-4">
            <Icon name={item.icon} />
            <span className="min-w-0 flex-1 font-bold">
              {t(`verify.${item.key}`)}
              <span className="block text-sm font-normal text-muted">{t("verify.not_done")}</span>
            </span>
            <button type="button" className="btn-outline" onClick={() => toast(t("ui.coming_soon"))}>
              {t("verify.start")}
            </button>
          </div>
        ))}
        <p className="text-muted">{t("verify.limit")}</p>
        <Notice tone="ok" icon="check">
          {t("verify.skip_ok")}
        </Notice>
        <Link to={`/child/${path}`} className="btn-primary">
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
