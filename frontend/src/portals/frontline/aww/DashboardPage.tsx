import { useCallback, useEffect, useState } from "react";
import { SyncReminder } from "../MorePages";
import { useTranslation } from "react-i18next";
import beneficiaryArt from "../../../assets/art/role-beneficiary.jpg";
import preschoolArt from "../../../assets/art/cat-preschool.jpg";
import lactatingArt from "../../../assets/art/cat-lactating.jpg";
import workerArt from "../../../assets/art/role-worker.jpg";
import toddlerArt from "../../../assets/art/cat-toddler.jpg";
import { Link } from "react-router-dom";
import { apiClient } from "../../../api/client";
import { listDueImmunizations } from "../../../api/phase4Client";
import { phase3Client } from "../../../api/phase3Client";
import type { DueImmunizationItem } from "../../../api/phase4Types";
import type {
  AwwRegistrationRequestItem,
  CentreStatusResponse,
  DailyTrackResponse,
  WorkerTaskResponse,
} from "../../../api/phase3Types";
import type {
  CaseListResponse,
  HandoverKpiResponse,
  MeasurementListResponse,
} from "../../../api/types";
import { usePrincipal } from "../../../core/auth/AuthContext";
import { errorKey } from "../../../core/errors";
import { useSettings } from "../../../core/settings/SettingsContext";
import { Icon, type IconName } from "../../../core/ui/Icon";
import {
  Header,
  LanguageSelect,
  Main,
  OnlinePill,
  Screen,
  SectionTitle,
} from "../../../core/ui/layout";
import { HoldButton, PhotoProof, type Photo } from "../../../core/ui/proof";
import { useToast } from "../../../core/ui/Toast";
import { intlLocale } from "../../../i18n/languages";
import { namesOf } from "../people";
import { TRACK_KINDS } from "./dailyTrack";
import { summarizeWork, type WorkSummary } from "./dashboardSummary";
import { fromDateKey, toDateKey } from "./dates";

type Load = { state: "loading" } | { state: "error"; key: string } | { state: "ok"; work: WorkSummary };

/** The five main jobs of the worker, always on top of the home page. */
const MAIN: Array<{ to: string; icon: IconName; key: string; colour: string; art: string }> = [
  { to: "/beneficiaries", icon: "people", key: "nav.beneficiaries", colour: "bg-[#E6F7F8] text-[#0B7F8A]", art: beneficiaryArt },
  { to: "/daily-track", icon: "list", key: "nav.daily", colour: "bg-[#EFF6FF] text-[#1D4ED8]", art: preschoolArt },
  { to: "/ration", icon: "box", key: "dash.ration_short", colour: "bg-[#FEF9E7] text-[#B45309]", art: lactatingArt },
  { to: "/visits", icon: "home", key: "dash.visits_short", colour: "bg-[#F3E8FF] text-[#6D28D9]", art: workerArt },
  { to: "/growth", icon: "scale", key: "dash.growth_short", colour: "bg-[#ECFDF5] text-[#047857]", art: toddlerArt },
];

const KIND_ICON: Record<string, IconName> = { attendance: "check", snack: "cookie", meal: "bowl" };

export default function DashboardPage() {
  const { t } = useTranslation(["common", "errors"]);
  const { language } = useSettings();
  const principal = usePrincipal();
  const toast = useToast();
  const today = toDateKey(new Date());
  const [opened, setOpened] = useState<CentreStatusResponse | null>(null);
  const [photo, setPhoto] = useState<Photo | null>(null);
  const [needPhoto, setNeedPhoto] = useState(false);
  const [savingCentre, setSavingCentre] = useState(false);
  const [load, setLoad] = useState<Load>({ state: "loading" });
  const [dailyTrack, setDailyTrack] = useState<DailyTrackResponse | null>(null);
  const [pendingRegs, setPendingRegs] = useState<AwwRegistrationRequestItem[]>([]);
  const [dueVaccines, setDueVaccines] = useState<DueImmunizationItem[]>([]);
  const [dueVaccineError, setDueVaccineError] = useState("");
  const [expandedVaccineChild, setExpandedVaccineChild] = useState<string | null>(null);
  const [childNames, setChildNames] = useState<Record<string, string>>({});

  useEffect(() => {
    let active = true;
    void listDueImmunizations({ awc_id: principal.awc_id ?? undefined, days_ahead: 14 })
      .then((items) => {
        if (active) {
          setDueVaccines(items);
          setDueVaccineError("");
        }
      })
      .catch((error: unknown) => {
        if (active) {
          setDueVaccineError(error instanceof Error ? error.message : "Could not load due vaccines.");
        }
      });
    return () => {
      active = false;
    };
  }, [principal.awc_id]);

  const fetchWork = useCallback(async () => {
    setLoad({ state: "loading" });
    try {
      const [cases, kpi, measured, centreStatus, track, regs] = await Promise.all([
        apiClient.get<CaseListResponse>("/api/v1/cases?limit=200"),
        apiClient.get<HandoverKpiResponse>("/api/v1/handovers/kpi"),
        apiClient.get<MeasurementListResponse>("/api/v1/measurements?limit=200"),
        phase3Client.getCentreStatus(today).catch(() => null),
        phase3Client.getDailyTrack(today).catch(() => null),
        phase3Client.getRegistrationRequests("PENDING").catch(() => []),
      ]);
      setOpened(centreStatus);
      setDailyTrack(track);
      setPendingRegs(regs);
      const nameMap: Record<string, string> = {};
      for (const c of cases.items) {
        if (c.pseudonym_id) {
          nameMap[c.pseudonym_id] = namesOf(c).name;
        }
      }
      setChildNames(nameMap);
      setLoad({ state: "ok", work: summarizeWork(cases, kpi, measured, today.slice(0, 7)) });
    } catch (error) {
      setLoad({ state: "error", key: errorKey(error) });
    }
  }, [today]);

  useEffect(() => {
    void fetchWork();
    const onSync = () => void fetchWork();
    window.addEventListener("poshan:outbox-synced", onSync);
    return () => window.removeEventListener("poshan:outbox-synced", onSync);
  }, [fetchWork]);

  const chooseOpen = async (value: boolean) => {
    if (!photo) return setNeedPhoto(true);
    setSavingCentre(true);
    try {
      let photoMediaId = "MED-CENTRE-OPEN";
      if (apiClient.getMode() === "live") {
        const b64 = photo.dataUrl.includes(",") ? photo.dataUrl.split(",")[1] : photo.dataUrl;
        const uploaded = await apiClient.post<{ media_id: string }>("/api/v1/media/upload", {
          purpose: "CENTRE_OPEN",
          entity_type: "AWC",
          entity_id: principal.awc_id ?? "AWC-GDC-001",
          content_type: "image/jpeg",
          data_base64: b64,
        });
        photoMediaId = uploaded.media_id;
      }
      const saved = await phase3Client.saveCentreStatus({
        session_date: today,
        is_open: value,
        photo_media_id: photoMediaId,
      });
      setOpened(saved);
      toast(t("dash.saved_phone"));
    } catch (error) {
      toast(t(errorKey(error), { ns: "errors" }));
    } finally {
      setSavingCentre(false);
    }
  };
  const number = new Intl.NumberFormat(intlLocale(language));
  const dateText = new Intl.DateTimeFormat(intlLocale(language), {
    day: "numeric",
    month: "short",
  }).format(fromDateKey(today));

  return (
    <Screen nav>
      <Header
        title={t("app_name")}
        subtitle={principal.awc_id ? t("dash.centre", { id: principal.awc_id }) : undefined}
        beside={<OnlinePill />}
        action={<LanguageSelect />}
      />
      <Main>
        <SyncReminder />
        {load.state === "ok" && load.work.urgent > 0 && (
          <div className="flex items-center gap-3 rounded-2xl border border-warn bg-warn-soft p-3 text-warn">
            <Icon name="warning" />
            <span className="flex-1 font-bold">{t("dash.urgent", { count: load.work.urgent })}</span>
            <Link
              to="/worklist?tab=urgent"
              className="flex min-h-[44px] items-center gap-1 rounded-xl bg-warn px-3 font-bold text-white"
            >
              {t("dash.view_cases")}
              <Icon name="right" size={18} />
            </Link>
          </div>
        )}

        <SupervisorNotes />

        {pendingRegs.length > 0 && (
          <Link
            to="/beneficiaries"
            className="card flex items-center gap-3 border-l-4 border-l-coral p-3"
          >
            <span className="rounded-xl bg-coral/15 p-2 text-coral">
              <Icon name="people" />
            </span>
            <span className="min-w-0 flex-1">
              <span className="block font-bold">
                Pending Family Registrations ({pendingRegs.length})
              </span>
              <span className="block text-sm text-muted">
                Tap to review and approve
              </span>
            </span>
            <Icon name="right" size={20} />
          </Link>
        )}

        <nav aria-label={t("dash.main")} className="grid grid-cols-6 gap-3">
          {MAIN.map((item) => (
            <Link
              key={item.to}
              to={item.to}
              className={`card relative flex min-h-[132px] flex-col items-center justify-center gap-2 p-2 text-center font-bold leading-tight transition-transform active:scale-95 ${
                "col-span-2"
              }`}
            >
              <img src={item.art} alt="" className="h-16 w-16 rounded-full bg-white object-cover" />
              <span className={`absolute right-2 top-2 flex h-8 w-8 items-center justify-center rounded-full ${item.colour}`}>
                <Icon name={item.icon} size={18} />
              </span>
              <span className="break-words">{t(item.key)}</span>
            </Link>
          ))}
        </nav>

        <section className="card flex flex-col gap-3 p-4">
          <h2 className="flex items-center justify-between gap-2 font-bold">
            <span>Due vaccines · next 14 days</span>
            <span className="rounded-full bg-brand-soft px-3 py-1 text-sm">{dueVaccines.length}</span>
          </h2>
          {dueVaccineError && <p role="alert" className="text-sm text-danger">{dueVaccineError}</p>}
          {(() => {
            const grouped = new Map<
              string,
              { pid: string; items: DueImmunizationItem[]; overdueCount: number; earliestDue: string }
            >();
            for (const item of dueVaccines) {
              const cur = grouped.get(item.pseudonym_id) ?? {
                pid: item.pseudonym_id,
                items: [],
                overdueCount: 0,
                earliestDue: item.due_date,
              };
              cur.items.push(item);
              if (item.is_overdue) cur.overdueCount += 1;
              if (item.due_date < cur.earliestDue) cur.earliestDue = item.due_date;
              grouped.set(item.pseudonym_id, cur);
            }
            const childGroups = [...grouped.values()].sort((a, b) => {
              if ((a.overdueCount > 0) !== (b.overdueCount > 0)) return a.overdueCount > 0 ? -1 : 1;
              return a.earliestDue.localeCompare(b.earliestDue);
            });
            return childGroups.map((group) => {
              const displayName = childNames[group.pid] ?? group.pid;
              const isOpen = expandedVaccineChild === group.pid;
              return (
                <div key={group.pid} className="border-t border-line pt-2">
                  <button
                    type="button"
                    aria-expanded={isOpen}
                    className="flex min-h-[48px] w-full items-center justify-between gap-2 text-left text-sm"
                    onClick={() => setExpandedVaccineChild(isOpen ? null : group.pid)}
                  >
                    <span className="min-w-0 flex-1 font-bold text-ink">{displayName}</span>
                    <span
                      className={`shrink-0 rounded-full px-2.5 py-1 text-xs font-bold ${
                        group.overdueCount > 0
                          ? "bg-red-100 text-red-800"
                          : "bg-amber-100 text-amber-900"
                      }`}
                    >
                      {group.items.length} due · {group.overdueCount > 0 ? "Overdue" : "Due Soon"}
                    </span>
                    <span className={`inline-flex transition-transform ${isOpen ? "rotate-180" : ""}`}>
                      <Icon name="down" size={18} />
                    </span>
                  </button>
                  {isOpen && (
                    <div className="mt-2 flex flex-col gap-2 rounded-xl bg-base/50 p-3 text-xs">
                      {group.items.map((item) => (
                        <div key={item.immunization_id} className="flex items-center justify-between gap-2">
                          <span className="text-ink">
                            <span className="font-semibold">{item.vaccine_code}</span> · Due {item.due_date}
                          </span>
                          <span
                            className={`shrink-0 rounded-full px-2 py-0.5 font-bold ${
                              item.is_overdue
                                ? "bg-red-100 text-red-800"
                                : "bg-amber-100 text-amber-900"
                            }`}
                          >
                            {item.is_overdue ? "Overdue" : "Due Soon"}
                          </span>
                        </div>
                      ))}
                      <Link
                        to={`/children/${encodeURIComponent(group.pid)}/immunizations`}
                        className="mt-1 inline-flex items-center gap-1 self-end font-bold text-brand-dark underline"
                      >
                        Open UIP Schedule →
                      </Link>
                    </div>
                  )}
                </div>
              );
            });
          })()}
          {dueVaccines.length === 0 && !dueVaccineError && <p className="text-sm text-muted">No vaccines are due in this period.</p>}
        </section>

        <section className="card flex flex-col gap-3 p-4">
          <h2 className="flex flex-wrap items-center gap-2 font-bold">
            <Icon name="calendar" size={20} />
            {t("dash.status_title")} · {dateText}
            {opened !== null && (
              <span
                className={`ml-auto rounded-full px-3 py-1 text-sm font-bold text-white ${opened.is_open ? "bg-green-700" : "bg-red-700"}`}
              >
                {t(opened.is_open ? "dash.centre_opened" : "dash.centre_closed")}
              </span>
            )}
          </h2>
          {opened !== null ? (
            /* Marked for today: the question is gone, only the result and its photo stay. */
            <div className="flex items-center gap-3">
              {photo && <img src={photo.dataUrl} alt="" className="h-14 w-14 rounded-lg object-cover" />}
              <span className="text-sm text-muted">{t("dash.status_saved")}</span>
            </div>
          ) : (
            <>
              <p className="font-semibold">1. {t("dash.photo_first")}</p>
              <PhotoProof
                label={t("dash.photo")}
                value={photo}
                onChange={(next) => {
                  setPhoto(next);
                  setNeedPhoto(false);
                }}
                error={needPhoto ? t("dash.photo_needed") : null}
              />
              <p className={`font-semibold ${photo ? "" : "text-muted"}`}>2. {t("dash.opened")}</p>
              <div className="grid grid-cols-2 gap-3">
                <HoldButton label={t("dash.yes_open")} icon="check" disabled={!photo || savingCentre} onDone={() => void chooseOpen(true)} />
                <HoldButton label={t("dash.no_closed")} icon="close" tone="danger" disabled={!photo || savingCentre} onDone={() => void chooseOpen(false)} />
              </div>
              {!photo && <p className="text-sm text-muted">{t("dash.locked_photo")}</p>}
            </>
          )}
        </section>

        <SectionTitle icon="list">{t("dash.tracking")}</SectionTitle>
        <div className="grid grid-cols-3 gap-3">
          {TRACK_KINDS.map((kind) => {
            const totalChildren = dailyTrack?.children.length ?? 0;
            const yesCount =
              dailyTrack?.children.filter((c) =>
                kind === "attendance" ? c.attendance : kind === "snack" ? c.morning_snack : c.hot_cooked_meal,
              ).length ?? 0;
            return (
              <Link
                key={kind}
                to={`/daily-track?tab=${kind}`}
                className="card flex min-h-[104px] flex-col justify-between p-3"
              >
                <span className="flex items-center justify-between text-sm">
                  {t(`daily.${kind}`)}
                  <Icon name={KIND_ICON[kind]} size={18} />
                </span>
                <span className="text-xl font-bold">
                  {number.format(yesCount)}
                  <span className="text-sm font-normal text-muted"> / {number.format(totalChildren)}</span>
                </span>
                <span className="h-2 overflow-hidden rounded-full bg-line">
                  <span
                    className="block h-full bg-brand"
                    style={{ width: `${totalChildren > 0 ? (yesCount / totalChildren) * 100 : 0}%` }}
                  />
                </span>
              </Link>
            );
          })}
        </div>

        {load.state === "error" && (
          <div role="alert" className="card flex flex-col gap-3 p-4">
            <p className="font-semibold text-danger">{t(load.key, { ns: "errors" })}</p>
            <button type="button" className="btn-outline" onClick={() => void fetchWork()}>
              {t("ui.retry")}
            </button>
          </div>
        )}
      </Main>
    </Screen>
  );
}

function resolveTaskRoute(item: WorkerTaskResponse): string {
  if (item.case_id) return `/cases/${encodeURIComponent(item.case_id)}`;
  const text = item.note_text.toLowerCase();
  if (/ration|thr|stock|sachet/.test(text)) return "/ration";
  if (/measur|weigh|growth|height|muac/.test(text)) return "/growth";
  if (/visit|home|follow/.test(text)) return "/visits";
  if (/daily|snack|meal|attendance/.test(text)) return "/daily-track";
  if (/immun|vaccin/.test(text)) return "/beneficiaries";
  return "/worklist";
}

/** Notes and tasks the supervisor sent to this centre; the worker confirms with a note when done. */
function SupervisorNotes() {
  const { t } = useTranslation("common");
  const toast = useToast();
  const [notes, setNotes] = useState<WorkerTaskResponse[]>([]);
  const [confirmingId, setConfirmingId] = useState<string | null>(null);
  const [completionNote, setCompletionNote] = useState("");
  const [savingId, setSavingId] = useState<string | null>(null);

  useEffect(() => {
    void phase3Client
      .listWorkerTasks(undefined, false)
      .then(setNotes)
      .catch(() => setNotes([]));
  }, []);

  if (notes.length === 0) return null;

  const done = async (id: string) => {
    if (completionNote.trim().length < 3) {
      toast("Please enter a short completion note (at least 3 characters)");
      return;
    }
    setSavingId(id);
    try {
      await phase3Client.markWorkerTaskDone(id);
      setNotes((prev) => prev.filter((item) => item.task_id !== id));
      setConfirmingId(null);
      setCompletionNote("");
      toast(t("note.marked_done"));
    } catch {
      toast(t("note.marked_done"));
    } finally {
      setSavingId(null);
    }
  };

  return (
    <section className="card flex flex-col gap-3 border-l-4 border-l-brand-dark p-4">
      <h2 className="flex items-center gap-2 font-bold">
        <Icon name="list" size={20} />
        {t("note.from_supervisor")}
      </h2>
      {notes.map((item) => (
        <div key={item.task_id} className="flex flex-col gap-2 border-t border-line pt-2.5">
          <div className="flex items-start justify-between gap-2">
            <div className="min-w-0 flex-1">
              <p className="break-words font-semibold text-ink">{item.note_text}</p>
              <p className="mt-0.5 text-xs font-semibold text-muted">
                {item.due_date ? t("note.by_date", { date: item.due_date }) : "Due: Today"}
              </p>
            </div>
            <div className="flex shrink-0 flex-col items-end gap-1.5 sm:flex-row">
              <Link
                to={resolveTaskRoute(item)}
                className="flex min-h-[38px] items-center gap-1 rounded-lg bg-brand-soft px-3 text-xs font-bold text-brand-dark"
              >
                Open Task →
              </Link>
              <button
                type="button"
                className="min-h-[38px] rounded-lg border-2 border-brand-dark px-3 text-xs font-bold text-ink"
                onClick={() => {
                  setConfirmingId(confirmingId === item.task_id ? null : item.task_id);
                  setCompletionNote("");
                }}
              >
                {t("note.mark_done")}
              </button>
            </div>
          </div>
          {confirmingId === item.task_id && (
            <div className="flex flex-col gap-2 rounded-xl border border-line bg-base/50 p-3">
              <label className="flex flex-col gap-1 text-xs font-semibold text-ink">
                Completion confirmation note (required)
                <input
                  type="text"
                  className="field min-h-[40px]"
                  placeholder="e.g. Home visit completed and weight logged"
                  value={completionNote}
                  onChange={(e) => setCompletionNote(e.target.value)}
                />
              </label>
              <div className="flex gap-2">
                <button
                  type="button"
                  disabled={savingId === item.task_id || completionNote.trim().length < 3}
                  className="min-h-[38px] flex-1 rounded-lg bg-brand-dark px-3 text-xs font-bold text-white disabled:opacity-50"
                  onClick={() => void done(item.task_id)}
                >
                  Confirm Done
                </button>
                <button
                  type="button"
                  className="min-h-[38px] rounded-lg border border-line bg-card px-3 text-xs font-semibold"
                  onClick={() => {
                    setConfirmingId(null);
                    setCompletionNote("");
                  }}
                >
                  Cancel
                </button>
              </div>
            </div>
          )}
        </div>
      ))}
    </section>
  );
}
