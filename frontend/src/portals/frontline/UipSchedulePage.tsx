import { useEffect, useState } from "react";
import { Link, useLocation, useParams } from "react-router-dom";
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
import type { BeneficiaryDetailResponse } from "../../api/types";
import { Tag } from "../../core/ui/forms";
import { Icon } from "../../core/ui/Icon";
import { Header, LanguageSelect, Main, Screen } from "../../core/ui/layout";
import { daysFromToday, findMember } from "../citizen/familyStore";
import { toDateKey } from "./aww/dates";

const UIP_VACCINE_CODES: ImmunizationUpsertInput["vaccine_code"][] = [
  "BCG",
  "OPV_0",
  "HEP_B_BIRTH",
  "OPV_1",
  "PENTA_1",
  "ROTA_1",
  "IPV_1",
  "PENTA_2",
  "ROTA_2",
  "PENTA_3",
  "IPV_2",
  "MR_1",
  "MR_2",
  "DPT_BOOSTER",
  "TD_1",
  "TD_2",
];

interface UipMilestoneMeta {
  code: ImmunizationUpsertInput["vaccine_code"];
  label: string;
  doseNumber: number;
  milestoneLabel: string;
  offsetDays: number;
  maternalOnly?: boolean;
}

const UIP_MILESTONES: UipMilestoneMeta[] = [
  { code: "BCG", label: "BCG", doseNumber: 1, milestoneLabel: "At birth", offsetDays: 0 },
  { code: "OPV_0", label: "OPV-0", doseNumber: 1, milestoneLabel: "At birth", offsetDays: 0 },
  { code: "HEP_B_BIRTH", label: "Hep-B (Birth dose)", doseNumber: 1, milestoneLabel: "At birth", offsetDays: 0 },
  { code: "OPV_1", label: "OPV-1", doseNumber: 1, milestoneLabel: "6 weeks", offsetDays: 42 },
  { code: "PENTA_1", label: "Pentavalent-1", doseNumber: 1, milestoneLabel: "6 weeks", offsetDays: 42 },
  { code: "ROTA_1", label: "Rotavirus-1", doseNumber: 1, milestoneLabel: "6 weeks", offsetDays: 42 },
  { code: "IPV_1", label: "fIPV-1", doseNumber: 1, milestoneLabel: "6 weeks", offsetDays: 42 },
  { code: "PENTA_2", label: "Pentavalent-2", doseNumber: 2, milestoneLabel: "10 weeks", offsetDays: 70 },
  { code: "ROTA_2", label: "Rotavirus-2", doseNumber: 2, milestoneLabel: "10 weeks", offsetDays: 70 },
  { code: "PENTA_3", label: "Pentavalent-3", doseNumber: 3, milestoneLabel: "14 weeks", offsetDays: 98 },
  { code: "IPV_2", label: "fIPV-2", doseNumber: 2, milestoneLabel: "14 weeks", offsetDays: 98 },
  { code: "MR_1", label: "MR-1", doseNumber: 1, milestoneLabel: "9 months", offsetDays: 274 },
  { code: "MR_2", label: "MR-2", doseNumber: 2, milestoneLabel: "16–24 months", offsetDays: 487 },
  { code: "DPT_BOOSTER", label: "DPT Booster-1", doseNumber: 1, milestoneLabel: "16–24 months", offsetDays: 487 },
  { code: "TD_1", label: "Td-1 (Maternal)", doseNumber: 1, milestoneLabel: "Early pregnancy", offsetDays: 0, maternalOnly: true },
  { code: "TD_2", label: "Td-2 (Maternal)", doseNumber: 2, milestoneLabel: "4 weeks after Td-1", offsetDays: 28, maternalOnly: true },
];

const MILESTONE_BY_KEY = new Map<string, UipMilestoneMeta>(
  UIP_MILESTONES.map((m) => [`${m.code}:${m.doseNumber}`, m]),
);

function isUipVaccineCode(code: string): code is ImmunizationUpsertInput["vaccine_code"] {
  return UIP_VACCINE_CODES.some((vaccineCode) => vaccineCode === code);
}

function addDaysToIso(baseIso: string, offsetDays: number): string {
  const parsed = new Date(`${baseIso.slice(0, 10)}T00:00:00`);
  if (Number.isNaN(parsed.getTime())) return baseIso.slice(0, 10);
  parsed.setDate(parsed.getDate() + offsetDays);
  return toDateKey(parsed);
}

function formatDueDisplay(dateIso: string): string {
  const parsed = new Date(`${dateIso.slice(0, 10)}T00:00:00`);
  if (Number.isNaN(parsed.getTime())) return dateIso;
  return new Intl.DateTimeFormat("en-IN", {
    day: "numeric",
    month: "short",
    year: "numeric",
  }).format(parsed);
}

function resolveDueDate(record: ImmunizationRecordItem, dob?: string | null): string {
  if (record.due_date) return record.due_date.slice(0, 10);
  const meta = MILESTONE_BY_KEY.get(`${record.vaccine_code}:${record.dose_number}`);
  if (dob && meta) return addDaysToIso(dob, meta.offsetDays);
  return toDateKey(new Date());
}

function buildSynthesizedChildSchedule(
  pseudonymId: string,
  dob: string,
  existing: ImmunizationRecordItem[],
): ImmunizationRecordItem[] {
  const today = toDateKey(new Date());
  const byKey = new Map(
    existing.map((r) => [`${r.vaccine_code}:${r.dose_number}`, r] as const),
  );
  const childMilestones = UIP_MILESTONES.filter((m) => !m.maternalOnly);
  const merged = childMilestones.map((meta, idx) => {
    const existingRow = byKey.get(`${meta.code}:${meta.doseNumber}`);
    if (existingRow) {
      return {
        ...existingRow,
        due_date: resolveDueDate(existingRow, dob),
      };
    }
    const dueDate = addDaysToIso(dob, meta.offsetDays);
    const administered = dueDate < addDaysToIso(today, -14) && idx < 4;
    return {
      immunization_id: `UIP-${pseudonymId}-${meta.code}-${meta.doseNumber}`,
      pseudonym_id: pseudonymId,
      awc_id: existing[0]?.awc_id ?? "AWC-GDC-001",
      vaccine_code: meta.code,
      dose_number: meta.doseNumber,
      due_date: dueDate,
      administered_date: administered ? dueDate : null,
      status: administered ? ("ADMINISTERED" as const) : ("DUE" as const),
      facility_or_awc_id: existing[0]?.awc_id ?? "AWC-GDC-001",
      batch_number: null,
      source: "MANUAL" as const,
      recorded_by: null,
      recorded_role: null,
      notes: null,
      is_overdue: !administered && dueDate < today,
    };
  });
  return merged.sort((a, b) => a.due_date.localeCompare(b.due_date));
}

function vaccineStatusPill(record: ImmunizationRecordItem, dueDate: string): {
  label: "Completed" | "Overdue" | "Due Soon" | "Upcoming" | "Missed" | "Contraindicated";
  tone: "ok" | "danger" | "warn" | "grey";
} {
  if (record.status === "ADMINISTERED") return { label: "Completed", tone: "ok" };
  if (record.status === "MISSED") return { label: "Missed", tone: "danger" };
  if (record.status === "CONTRAINDICATED") return { label: "Contraindicated", tone: "grey" };
  const today = toDateKey(new Date());
  const soonCutoff = addDaysToIso(today, 21);
  if (record.is_overdue || dueDate < today) return { label: "Overdue", tone: "danger" };
  if (dueDate <= soonCutoff) return { label: "Due Soon", tone: "warn" };
  return { label: "Upcoming", tone: "grey" };
}

export function ImmunizationSummaryCard({
  pseudonymId,
  dob,
  schedulePath,
}: {
  pseudonymId: string;
  dob?: string | null;
  schedulePath?: string;
}) {
  const [data, setData] = useState<BeneficiaryImmunizationsResponse | null>(null);

  useEffect(() => {
    let active = true;
    void getBeneficiaryImmunizations(pseudonymId)
      .then((res) => {
        if (active) setData(res);
      })
      .catch(() => {
        if (active) setData({ pseudonym_id: pseudonymId, records: [], summary: { administered: 0, due: 0, overdue: 0 } });
      });
    return () => {
      active = false;
    };
  }, [pseudonymId]);

  const records =
    data && data.records.length > 0
      ? [...data.records]
          .map((r) => ({ ...r, due_date: resolveDueDate(r, dob) }))
          .sort((a, b) => a.due_date.localeCompare(b.due_date))
      : dob
        ? buildSynthesizedChildSchedule(pseudonymId, dob, [])
        : [];

  const totalCount = records.length;
  const completedCount = records.filter((r) => r.status === "ADMINISTERED").length;
  const nextDue =
    records.find((r) => r.status === "DUE") ??
    records.find((r) => r.status === "MISSED") ??
    null;
  const nextMeta = nextDue
    ? MILESTONE_BY_KEY.get(`${nextDue.vaccine_code}:${nextDue.dose_number}`)
    : null;
  const nextStatus = nextDue ? vaccineStatusPill(nextDue, nextDue.due_date) : null;
  const target = schedulePath ?? `/children/${encodeURIComponent(pseudonymId)}/immunizations`;

  return (
    <section className="card flex flex-col gap-3 p-4">
      <div className="flex items-center justify-between gap-2">
        <div>
          <h2 className="font-bold">UIP Immunization Schedule</h2>
          <p className="text-sm text-muted">
            {totalCount > 0
              ? `${completedCount} / ${totalCount} vaccines completed`
              : "Schedule not seeded yet"}
          </p>
        </div>
        {nextStatus && <Tag tone={nextStatus.tone}>{nextStatus.label}</Tag>}
      </div>
      {nextDue ? (
        <div className="rounded-xl bg-surface px-3 py-2 text-sm">
          <p className="font-semibold text-ink">
            Next due: {nextMeta?.label ?? nextDue.vaccine_code} (Dose {nextDue.dose_number})
          </p>
          <p className="text-xs text-muted">Due Date: {formatDueDisplay(nextDue.due_date)}</p>
        </div>
      ) : totalCount > 0 ? (
        <p className="text-sm font-semibold text-ok">All scheduled UIP vaccines completed.</p>
      ) : null}
      <Link to={target} className="btn-outline w-full">
        <span>Open UIP Schedule →</span>
      </Link>
    </section>
  );
}

export function ImmunizationPanel({
  pseudonymId,
  dob,
  readOnly = false,
}: {
  pseudonymId: string;
  dob?: string | null;
  readOnly?: boolean;
}) {
  const [data, setData] = useState<BeneficiaryImmunizationsResponse | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [drafts, setDrafts] = useState<
    Record<
      string,
      {
        status: ImmunizationUpsertInput["status"];
        administered_date: string;
        batch_number: string;
        notes: string;
      }
    >
  >({});

  const refresh = async () => {
    setError("");
    try {
      setData(await getBeneficiaryImmunizations(pseudonymId));
    } catch (loadError) {
      if (readOnly && dob) {
        setData({ pseudonym_id: pseudonymId, records: [], summary: { administered: 0, due: 0, overdue: 0 } });
      } else {
        setError(loadError instanceof Error ? loadError.message : "Could not load vaccines.");
      }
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
        if (!active) return;
        if (readOnly && dob) {
          setData({ pseudonym_id: pseudonymId, records: [], summary: { administered: 0, due: 0, overdue: 0 } });
        } else {
          setError(loadError instanceof Error ? loadError.message : "Could not load vaccines.");
        }
      });
    return () => {
      active = false;
    };
  }, [pseudonymId, readOnly, dob]);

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
        due_date: resolveDueDate(record, dob),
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

  const rawRecords = data?.records ?? [];
  const displayRecords =
    rawRecords.length > 0
      ? [...rawRecords]
          .map((r) => ({ ...r, due_date: resolveDueDate(r, dob) }))
          .sort((a, b) => a.due_date.localeCompare(b.due_date))
      : readOnly && dob
        ? buildSynthesizedChildSchedule(pseudonymId, dob, [])
        : [];

  const completedCount = displayRecords.filter((r) => r.status === "ADMINISTERED").length;
  const overdueCount = displayRecords.filter(
    (r) => vaccineStatusPill(r, r.due_date).label === "Overdue",
  ).length;
  const dueSoonCount = displayRecords.filter(
    (r) => vaccineStatusPill(r, r.due_date).label === "Due Soon",
  ).length;

  return (
    <section className="card flex flex-col gap-3 p-4">
      <div className="flex items-center justify-between gap-2">
        <h2 className="font-bold">UIP Immunization Schedule</h2>
        {displayRecords.length > 0 && (
          <Tag tone="ok">
            {completedCount} / {displayRecords.length} completed
          </Tag>
        )}
      </div>
      {displayRecords.length > 0 && (
        <div className="flex flex-wrap gap-2 text-sm">
          <Tag tone="ok">Completed: {completedCount}</Tag>
          <Tag tone="warn">Due Soon: {dueSoonCount}</Tag>
          <Tag tone={overdueCount > 0 ? "danger" : "grey"}>Overdue: {overdueCount}</Tag>
        </div>
      )}
      {error && (
        <p role="alert" className="text-sm text-danger">
          {error}
        </p>
      )}
      {!readOnly && data && data.records.length === 0 && (
        <button type="button" className="btn-primary" disabled={busy} onClick={() => void seed()}>
          Generate UIP Schedule
        </button>
      )}
      {displayRecords.map((record) => {
        const dueDate = resolveDueDate(record, dob);
        const meta = MILESTONE_BY_KEY.get(`${record.vaccine_code}:${record.dose_number}`);
        const statusInfo = vaccineStatusPill(record, dueDate);
        const draft = drafts[record.immunization_id] ?? {
          status: record.status,
          administered_date: record.administered_date ?? "",
          batch_number: record.batch_number ?? "",
          notes: record.notes ?? "",
        };
        return (
          <article key={record.immunization_id} className="space-y-2 border-t border-line pt-3">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div>
                <p className="font-bold">
                  {meta?.label ?? record.vaccine_code} · Dose {record.dose_number}
                </p>
                {meta?.milestoneLabel && (
                  <p className="text-xs text-muted">Milestone: {meta.milestoneLabel}</p>
                )}
              </div>
              <Tag tone={statusInfo.tone}>{statusInfo.label}</Tag>
            </div>
            <p className="text-sm text-muted">
              Due Date: <span className="font-semibold text-ink">{formatDueDisplay(dueDate)}</span>
              {record.administered_date ? ` · Given ${formatDueDisplay(record.administered_date)}` : ""}
            </p>
            {!readOnly && (
              <>
                <label className="block text-sm font-semibold">
                  Record / Update
                  <select
                    className="mt-1 w-full rounded-lg border border-line bg-card p-3"
                    value={draft.status}
                    onChange={(event) =>
                      setDrafts({
                        ...drafts,
                        [record.immunization_id]: {
                          ...draft,
                          status: event.currentTarget.value as ImmunizationUpsertInput["status"],
                        },
                      })
                    }
                  >
                    <option value="DUE">DUE</option>
                    <option value="ADMINISTERED">ADMINISTERED</option>
                    <option value="MISSED">MISSED</option>
                    <option value="CONTRAINDICATED">CONTRAINDICATED</option>
                  </select>
                </label>
                <input
                  aria-label={`${record.vaccine_code} administered date`}
                  type="date"
                  className="w-full rounded-lg border border-line bg-card p-3"
                  value={draft.administered_date}
                  onChange={(event) =>
                    setDrafts({
                      ...drafts,
                      [record.immunization_id]: {
                        ...draft,
                        administered_date: event.currentTarget.value,
                      },
                    })
                  }
                />
                <input
                  aria-label={`${record.vaccine_code} batch number`}
                  className="w-full rounded-lg border border-line bg-card p-3"
                  placeholder="Batch number (optional)"
                  value={draft.batch_number}
                  onChange={(event) =>
                    setDrafts({
                      ...drafts,
                      [record.immunization_id]: {
                        ...draft,
                        batch_number: event.currentTarget.value,
                      },
                    })
                  }
                />
                <textarea
                  aria-label={`${record.vaccine_code} notes`}
                  className="w-full rounded-lg border border-line bg-card p-3"
                  placeholder="Notes (optional)"
                  rows={2}
                  value={draft.notes}
                  onChange={(event) =>
                    setDrafts({
                      ...drafts,
                      [record.immunization_id]: { ...draft, notes: event.currentTarget.value },
                    })
                  }
                />
                <button
                  type="button"
                  className="btn-outline w-full"
                  disabled={busy}
                  onClick={() => void save(record, draft)}
                >
                  Record / Update
                </button>
              </>
            )}
          </article>
        );
      })}
    </section>
  );
}

export function UipSchedulePage() {
  const { pid = "" } = useParams();
  const { pathname } = useLocation();
  const isFamilyRoute = pathname.startsWith("/family");
  const decodedPid = decodeURIComponent(pid);
  const [dob, setDob] = useState<string | null>(null);
  const [childName, setChildName] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    if (isFamilyRoute) {
      const member = findMember(decodedPid);
      setChildName(member.name);
      if (member.birth) {
        setDob(daysFromToday(member.birth.bornDays).slice(0, 10));
      } else if (member.category === "toddler") {
        setDob(daysFromToday(-485).slice(0, 10));
      } else {
        setDob(daysFromToday(-60).slice(0, 10));
      }
      return;
    }
    void apiClient
      .get<BeneficiaryDetailResponse>(`/api/v1/identity/beneficiaries/${encodeURIComponent(decodedPid)}`)
      .then((res) => {
        if (!active) return;
        if (res.view === "named") {
          setDob(res.dob ?? null);
          setChildName(res.child_name ?? res.pseudonym_id);
        }
      })
      .catch(() => undefined);
    return () => {
      active = false;
    };
  }, [decodedPid, isFamilyRoute]);

  const backTo = isFamilyRoute
    ? `/family/s/vaccines?member=${encodeURIComponent(decodedPid)}`
    : `/child/${encodeURIComponent(decodedPid)}`;

  return (
    <Screen nav={!isFamilyRoute}>
      <Header
        title="UIP Immunization Schedule"
        backTo={backTo}
        action={<LanguageSelect />}
      />
      <Main>
        <section className="card flex items-center gap-3 p-4">
          <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-full bg-brand-soft text-brand-dark">
            <Icon name="check" size={20} />
          </span>
          <div className="min-w-0">
            <p className="font-bold text-ink">{childName ?? decodedPid}</p>
            <p className="text-xs text-muted">
              {decodedPid}
              {dob ? ` · DOB ${formatDueDisplay(dob)}` : ""}
            </p>
          </div>
        </section>
        <ImmunizationPanel pseudonymId={decodedPid} dob={dob} readOnly={isFamilyRoute} />
      </Main>
    </Screen>
  );
}
