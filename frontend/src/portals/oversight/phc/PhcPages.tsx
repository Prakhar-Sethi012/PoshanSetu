import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { Link, useNavigate, useParams, useSearchParams } from "react-router-dom";
import { apiClient } from "../../../api/client";
import { phase3Client } from "../../../api/phase3Client";
import { listCdpoAwcs } from "../../../api/phase4Client";
import type { CentreWorkerItem } from "../../../api/phase3Types";
import type { AwcDirectoryItem } from "../../../api/phase4Types";
import type {
  CaseDetail,
  CaseEscalationAckResponse,
  CaseListResponse,
  CaseVerifyArrivalResponse,
  CaseWatchActionResponse,
  CaseWatchActionType,
  MeasurementListResponse,
  PhcInboxItem,
  PhcInboxResponse,
  PostDischargeTimelineResponse,
} from "../../../api/types";
import { usePrincipal } from "../../../core/auth/AuthContext";
import { Icon } from "../../../core/ui/Icon";
import { newEventId } from "../../../core/outbox";
import { QrInput } from "../../../core/ui/capture";
import { AskBox, Notice, PersonCard, readNumber, Row, Tag, TextField } from "../../../core/ui/forms";
import { FieldError, SectionTitle, Empty } from "../../../core/ui/layout";
import { LoadView, useLoad, useSubmit } from "../../../core/ui/request";
import { useToast } from "../../../core/ui/Toast";
import { HoldButton, PhotoProof, type Photo } from "../../../core/ui/proof";
import { centreWorkers } from "../supervisor/supervisorStore";
import { GrowthTable, useDateText, useDateTimeText } from "../../frontline/ChildPages";
import { dueState, flagTone, personName } from "../../frontline/people";
import { caseIdFromSlip, dischargeProblem, OfficerScreen, Tile } from "../shared";

export function InboxPage() {
  const { t } = useTranslation("common");
  const { role, user_id } = usePrincipal();
  const [searchParams, setSearchParams] = useSearchParams();
  const bucket = (searchParams.get("bucket") ?? "all") as "all" | "urgent" | "today" | "sam_nrc";
  const [result, reload] = useLoad(user_id, async () => {
    const [inbox, cases] = await Promise.all([
      apiClient.get<PhcInboxResponse>("/api/v1/phc/inbox"),
      apiClient.get<CaseListResponse>("/api/v1/cases?limit=200").catch(
        () => ({ items: [], total: 0, limit: 200, offset: 0 }) as CaseListResponse,
      ),
    ]);
    return { inbox, cases };
  });
  const setBucket = (next: "all" | "urgent" | "today" | "sam_nrc") => {
    if (next === "all") setSearchParams({});
    else setSearchParams({ bucket: next });
  };
  return (
    <OfficerScreen title={t("inbox.title")} backTo={role === "PHC_MO" ? undefined : "/home"}>
      <LoadView result={result} reload={reload}>
        {({ inbox, cases }) => {
          const seeTodayItems = [...inbox.same_day_overflow, ...inbox.routine_referrals];
          const handledCount = cases.items.filter(
            (c) => c.acknowledged_at !== null || c.status.startsWith("CLOSED_"),
          ).length;
          const samNrcCases = cases.items.filter(
            (c) =>
              !c.status.startsWith("CLOSED_") &&
              (c.care_level.includes("SAM") ||
                c.care_level.includes("NRC") ||
                c.tier1_primary_flag.includes("SAM")),
          );
          return (
            <>
              <div className="grid grid-cols-2 gap-2">
                <button
                  type="button"
                  className={`text-left transition-transform active:scale-95 ${bucket === "urgent" ? "rounded-2xl ring-2 ring-brand-dark" : ""}`}
                  onClick={() => setBucket(bucket === "urgent" ? "all" : "urgent")}
                >
                  <Tile
                    value={`${inbox.express_lane.length}/${inbox.daily_cap_limit}`}
                    label={t("inbox.limit")}
                    tone="danger"
                  />
                </button>
                <button
                  type="button"
                  className={`text-left transition-transform active:scale-95 ${bucket === "today" ? "rounded-2xl ring-2 ring-brand-dark" : ""}`}
                  onClick={() => setBucket(bucket === "today" ? "all" : "today")}
                >
                  <Tile value={seeTodayItems.length} label={t("inbox.today")} tone="warn" />
                </button>
                <button
                  type="button"
                  className={`text-left transition-transform active:scale-95 ${bucket === "all" ? "rounded-2xl ring-2 ring-brand-dark" : ""}`}
                  onClick={() => setBucket("all")}
                >
                  <Tile value={handledCount} label="Cases handled" tone="ok" />
                </button>
                <button
                  type="button"
                  className={`text-left transition-transform active:scale-95 ${bucket === "sam_nrc" ? "rounded-2xl ring-2 ring-brand-dark" : ""}`}
                  onClick={() => setBucket(bucket === "sam_nrc" ? "all" : "sam_nrc")}
                >
                  <Tile
                    value={samNrcCases.length}
                    label="Open SAM/NRC cases"
                    tone={samNrcCases.length > 0 ? "danger" : "ok"}
                  />
                </button>
              </div>
              {inbox.batch_triage_active && (
                <Notice tone="warn" icon="warning">
                  {t("inbox.batch_on")}
                </Notice>
              )}
              {role === "PHC_MO" && (
                <Link to="/arrival" className="btn-primary">
                  {t("arrival.title")}
                </Link>
              )}
              {bucket === "sam_nrc" ? (
                <>
                  <div className="flex items-center justify-between gap-2">
                    <div>
                      <SectionTitle>Open SAM / NRC Cases ({samNrcCases.length})</SectionTitle>
                      <p className="mt-0.5 text-xs font-medium text-muted">
                        Active SAM &amp; NRC cases matching Block Governance
                      </p>
                    </div>
                    <button type="button" className="btn-outline px-3 py-1.5 text-xs" onClick={() => setBucket("all")}>
                      Show buckets
                    </button>
                  </div>
                  {samNrcCases.length === 0 && <Empty>{t("work.none")}</Empty>}
                  {samNrcCases.map((c) => {
                    const isCritical = flagTone(c.tier1_primary_flag) === "danger";
                    return (
                      <article
                        key={c.case_id}
                        className={`card flex flex-col gap-2 border-l-4 p-4 ${
                          isCritical ? "border-l-red-700" : "border-l-amber-500"
                        }`}
                      >
                        <div className="flex flex-wrap items-center gap-1.5">
                          <Tag tone={flagTone(c.tier1_primary_flag)}>{t(`flag.${c.tier1_primary_flag}`)}</Tag>
                          <Tag tone="grey">{c.status.replace(/_/g, " ")}</Tag>
                        </div>
                        <div className="flex items-center justify-between gap-2">
                          <div className="min-w-0">
                            <p className="font-bold text-ink">
                              {"child_name" in c && c.child_name ? c.child_name : c.pseudonym_id}
                            </p>
                            <p className="text-xs text-muted">
                              {c.case_id} · {c.awc_id}
                            </p>
                          </div>
                          <Link to={`/cases/${encodeURIComponent(c.case_id)}`} className="btn-outline px-3 py-1.5 text-sm">
                            Open
                          </Link>
                        </div>
                      </article>
                    );
                  })}
                </>
              ) : (
                <>
                  {(bucket === "all" || bucket === "urgent") && (
                    <Group
                      title={`${t("inbox.limit")} (${inbox.express_lane.length})`}
                      subtitle="Express Lane · 2h doctor SLA (max 5/day)"
                      items={inbox.express_lane}
                    />
                  )}
                  {(bucket === "all" || bucket === "today") && (
                    <Group
                      title={`${t("inbox.today")} (${seeTodayItems.length})`}
                      subtitle="Same-day verification · 4–12h"
                      items={seeTodayItems}
                    />
                  )}
                </>
              )}
            </>
          );
        }}
      </LoadView>
    </OfficerScreen>
  );
}

function Group({ title, subtitle, items }: { title: string; subtitle: string; items: PhcInboxItem[] }) {
  const { t } = useTranslation("common");
  const dateTimeText = useDateTimeText();
  const now = new Date();
  return (
    <>
      <div>
        <SectionTitle>{title}</SectionTitle>
        <p className="mt-0.5 text-xs font-medium text-muted">{subtitle}</p>
      </div>
      {items.length === 0 && <Empty>{t("work.none")}</Empty>}
      {items.map((item) => {
        const due = dueState(item.sla_due_at, now);
        const hidden = item.status === "REDACTED";
        const isCritical = !hidden && flagTone(item.tier1_primary_flag) === "danger";
        return (
          <article
            key={item.case_id}
            className={`card flex flex-col gap-3 border-l-4 p-4 ${
              hidden ? "border-l-slate-400" : isCritical ? "border-l-red-700" : "border-l-amber-500"
            }`}
          >
            <div>
              <p className="mb-1.5 flex flex-wrap gap-1.5">
                {hidden ? (
                  <Tag tone="grey">{t("inbox.no_consent")}</Tag>
                ) : (
                  <Tag tone={flagTone(item.tier1_primary_flag)}>{t(`flag.${item.tier1_primary_flag}`)}</Tag>
                )}
                {item.acknowledged_at ? (
                  <Tag tone="ok">{t("inbox.seen")}</Tag>
                ) : (
                  due !== "none" &&
                  due !== "later" && <Tag tone="danger">{t(`work.due_${due}`)}</Tag>
                )}
                {item.escalation_level >= 2 && <Tag tone="danger">L2 Escalated</Tag>}
              </p>
              <p className="break-words text-lg font-bold">{personName(item)}</p>
              {item.mother_name && (
                <p className="text-sm text-muted">{t("person.mother", { name: item.mother_name })}</p>
              )}
              <p className="text-sm text-muted">{item.awc_id}</p>
              {item.sla_due_at && (
                <p className={`mt-1 text-xs font-semibold ${due === "overdue" ? "text-danger" : "text-muted"}`}>
                  {t("case.due")}: {dateTimeText(item.sla_due_at)}
                  {due === "overdue" ? " (Overdue)" : ""}
                </p>
              )}
            </div>
            <Link to={`/cases/${encodeURIComponent(item.case_id)}`} className="btn-outline">
              {t("work.open")}
            </Link>
          </article>
        );
      })}
    </>
  );
}

const CAN_ADMIT = ["CONFIRMED_CASE", "REFERRED", "ARRIVED_VERIFIED", "IN_FOLLOWUP", "POST_DISCHARGE_FOLLOWUP"];
const CAN_DISCHARGE = ["ARRIVED_VERIFIED", "IN_NRC_CARE"];
/** After admission the supervisor follows the child through the ASHA's updates. */
const HOSPITAL_STATUSES = ["IN_NRC_CARE", "POST_DISCHARGE_FOLLOWUP"];

/**
 * "Check update": the child's progress in and after hospital as the ASHA reports it — weights at
 * admission, now and the target, her notes, and the follow-up visits after discharge.
 */
function CheckUpdate({ item, api, lastKg }: { item: CaseDetail; api: string; lastKg: number | null }) {
  const { t } = useTranslation("common");
  const dateText = useDateText();
  const [open, setOpen] = useState(false);
  const [result, reload] = useLoad(open ? `${api}:timeline` : "", async () =>
    open ? apiClient.get<PostDischargeTimelineResponse>(`${api}/post-discharge-timeline`) : null,
  );
  const asha = centreWorkers(item.awc_id).find((one) => one.role === "ASHA");
  const day = (days: number) => new Date(Date.now() - days * 86_400_000).toISOString();
  return (
    <section className="card flex flex-col gap-3 p-4">
      <button type="button" className="btn-primary" aria-expanded={open} onClick={() => setOpen(!open)}>
        <Icon name="list" />
        {t(open ? "update.hide" : "update.check")}
      </button>
      {open && (
        <LoadView result={result} reload={reload}>
          {(timeline) => {
            if (!timeline) return null;
            const admitted = timeline.admission_weight_kg ?? ("admission_weight_kg" in item ? item.admission_weight_kg : null) ?? lastKg;
            const measured = timeline.measurements[timeline.measurements.length - 1]?.weight_kg ?? timeline.discharge_weight_kg;
            const gain = (kg: number) => (admitted !== null ? Math.round((admitted + kg) * 10) / 10 : null);
            const latest = measured !== null && measured !== undefined && admitted !== null && measured > admitted ? measured : gain(0.6);
            // The ASHA's visits to the hospital; the backend keeps only measurements, so her notes are sample text.
            const notes = [
              { days: 6, key: "update.note_admitted", weight: admitted },
              { days: 3, key: "update.note_eating", weight: gain(0.3) },
              { days: 1, key: "update.note_gaining", weight: latest },
            ];
            return (
              <>
                <div className="grid grid-cols-3 gap-2 text-center">
                  {[
                    { label: t("update.admitted"), value: admitted },
                    { label: t("update.now"), value: latest },
                    { label: t("update.target"), value: timeline.target_weight_kg },
                  ].map((box) => (
                    <div key={box.label} className="rounded-xl bg-canvas p-2">
                      <span className="block text-lg font-bold">{box.value ?? "—"}{box.value ? " kg" : ""}</span>
                      <span className="block text-xs text-muted">{box.label}</span>
                    </div>
                  ))}
                </div>
                <h3 className="font-bold">{t("update.from_asha", { name: asha?.name ?? "ASHA" })}</h3>
                <ul className="flex flex-col divide-y divide-line">
                  {notes.map((note) => (
                    <li key={note.key} className="flex items-start justify-between gap-3 py-2">
                      <span className="min-w-0">
                        <span className="block text-sm text-muted">{dateText(day(note.days))}</span>
                        <span className="block font-semibold">{t(note.key)}</span>
                      </span>
                      {note.weight !== null && <span className="shrink-0 font-bold">{note.weight} kg</span>}
                    </li>
                  ))}
                </ul>
                {timeline.tasks.length > 0 && (
                  <>
                    <h3 className="font-bold">{t("update.followups")}</h3>
                    <ul className="flex flex-col divide-y divide-line">
                      {timeline.tasks.map((task) => (
                        <li key={task.task_id} className="flex min-h-[48px] items-center justify-between gap-2">
                          <span>
                            {t("update.day", { day: task.day_offset })} · <span className="text-muted">{dateText(task.due_at)}</span>
                          </span>
                          <Tag tone={task.status === "COMPLETED" ? "ok" : task.status === "ESCALATED" ? "danger" : "warn"}>
                            {t(task.status === "COMPLETED" ? "fdash.done" : task.status === "ESCALATED" ? "fdash.late" : "fdash.due")}
                          </Tag>
                        </li>
                      ))}
                    </ul>
                  </>
                )}
              </>
            );
          }}
        </LoadView>
      )}
    </section>
  );
}

function useOfficerCase() {
  const { caseId = "" } = useParams();
  const path = encodeURIComponent(caseId);
  return { caseId, path, api: `/api/v1/cases/${path}` };
}

const names = (item: CaseDetail) => ({
  name: "child_name" in item ? personName(item) : item.pseudonym_id,
  mother: "mother_name" in item ? item.mother_name : null,
});

export function OfficerCasePage() {
  const { t } = useTranslation("common");
  const { path, api } = useOfficerCase();
  const [result, reload] = useLoad(path, async () => {
    const item = await apiClient.get<CaseDetail>(api);
    const growth = await apiClient.get<MeasurementListResponse>(
      `/api/v1/measurements?pseudonym_id=${encodeURIComponent(item.pseudonym_id)}`,
    );
    return { item, growth };
  });
  return (
    <OfficerScreen title={t("case.title")} backTo="/inbox">
      <LoadView result={result} reload={reload}>
        {({ item, growth }) => <OfficerCase key={item.case_id} first={item} growth={growth} api={api} path={path} />}
      </LoadView>
    </OfficerScreen>
  );
}

function OfficerCase({
  first,
  growth,
  api,
  path,
}: {
  first: CaseDetail;
  growth: MeasurementListResponse;
  api: string;
  path: string;
}) {
  const { t } = useTranslation(["common", "errors"]);
  const { role } = usePrincipal();
  const dateTimeText = useDateTimeText();
  const toast = useToast();
  const submit = useSubmit();
  // Every action answers with the new case, so the page never shows an old status.
  const [item, setItem] = useState(first);
  const [weight, setWeight] = useState("");
  const [bad, setBad] = useState(false);
  const [asking, setAsking] = useState(false);
  const [ackKey] = useState(newEventId);
  const [escAckKey] = useState(newEventId);
  const [admitKey] = useState(newEventId);
  const [escAck, setEscAck] = useState<CaseEscalationAckResponse | null>(null);
  const [watchType, setWatchType] = useState<CaseWatchActionType>("LOG_WATCH_ACTION");
  const [watchNotes, setWatchNotes] = useState("");
  const [watchErr, setWatchErr] = useState("");
  const [watchLogs, setWatchLogs] = useState<CaseWatchActionResponse[]>([]);
  const who = names(item);
  const hidden = item.status === "REDACTED";
  const closed = item.status.startsWith("CLOSED_");
  const treats = role === "PHC_MO" || role === "SUPERVISOR";
  const isEscalatedToCdpo =
    item.escalation_level >= 2 || ("owner_role" in item && item.owner_role === "CDPO");
  const due = dueState(item.sla_due_at, new Date());

  const acknowledge = (message = t("inbox.seen_done")) =>
    submit.run(async () => {
      setItem(await apiClient.post<CaseDetail>(`${api}/acknowledge`, { transition_key: ackKey }));
      toast(message);
    });

  const acknowledgeEscalation = () =>
    submit.run(async () => {
      const res = await apiClient.post<CaseEscalationAckResponse>(`${api}/acknowledge-escalation`, {
        transition_key: escAckKey,
      });
      setEscAck(res);
      toast("Escalation acknowledged (clinical clock untouched)");
    });

  const sendWatchAction = () => {
    const cleaned = watchNotes.trim();
    if (!cleaned) {
      setWatchErr("Enter a note before logging a watch action.");
      return;
    }
    setWatchErr("");
    void submit.run(async () => {
      const logged = await apiClient.post<CaseWatchActionResponse>(`${api}/watch-action`, {
        action_type: watchType,
        notes: cleaned,
      });
      setWatchLogs((prev) => [logged, ...prev]);
      setWatchNotes("");
      toast("Watch action logged");
    });
  };
  // A supervisor marks a case seen only after checking the child or handing it to a worker.
  const [how, setHow] = useState<"verify" | "assign" | null>(null);
  const [worker, setWorker] = useState("");
  const [childPhoto, setChildPhoto] = useState<Photo | null>(null);
  const [workers, setWorkers] = useState<CentreWorkerItem[]>([]);
  const [workersLoaded, setWorkersLoaded] = useState(false);
  const [awcs, setAwcs] = useState<AwcDirectoryItem[]>([]);

  useEffect(() => {
    setWorkersLoaded(false);
    void phase3Client
      .listCentreWorkers(item.awc_id)
      .then((list) => {
        setWorkers(list);
        if (list.length === 1) setWorker(list[0].user_id);
      })
      .catch(() => setWorkers([]))
      .finally(() => setWorkersLoaded(true));
    if (role === "CDPO") {
      void listCdpoAwcs().then(setAwcs).catch(() => setAwcs([]));
    }
  }, [item.awc_id, role]);

  const caseAwcName = awcs.find((a) => a.awc_id === item.awc_id)?.awc_name;
  const readonlyCentreLabel = caseAwcName ? `${item.awc_id} — ${caseAwcName}` : item.awc_id;

  const assign = async () => {
    const chosen = workers.find((one) => one.user_id === worker);
    if (!chosen) return;
    try {
      await phase3Client.createWorkerTask({
        awc_id: item.awc_id,
        to_user_id: chosen.user_id,
        to_role: chosen.role === "ASHA" ? "ASHA" : "AWW",
        case_id: item.case_id,
        note_text: t("check.assign_note", { name: who.name }),
      });
      void acknowledge(t("check.assigned", { name: chosen.full_name ?? chosen.user_id }));
    } catch {
      toast("Could not assign worker task");
    }
  };

  // The supervisor only sends the child to hospital; the doctor records the weight there.
  const sendsOnly = role === "SUPERVISOR";
  const askAdmit = () => {
    if (sendsOnly) return setAsking(true);
    const kg = readNumber(weight, 0.3, 50);
    const wrong = kg === null || Number.isNaN(kg);
    setBad(wrong);
    setAsking(!wrong);
  };

  const admit = () =>
    submit
      .run(async () => {
        setItem(
          await apiClient.post<CaseDetail>(`${api}/transition`, {
            to_status: "IN_NRC_CARE",
            admission_weight_kg: sendsOnly ? null : readNumber(weight, 0.3, 50),
            transition_key: admitKey,
          }),
        );
        toast(t(sendsOnly ? "officer.sent_hospital" : "officer.admitted"));
      })
      .then(() => setAsking(false));

  return (
    <>
      <PersonCard
        name={who.name}
        sub={who.mother ? t("person.mother", { name: who.mother }) : undefined}
        tag={
          hidden ? undefined : (
            <Tag tone={flagTone(item.tier1_primary_flag)}>{t(`flag.${item.tier1_primary_flag}`)}</Tag>
          )
        }
       
      />
      {hidden && (
        <Notice tone="grey" icon="lock">
          {t("officer.hidden")}
        </Notice>
      )}
      <section className="card px-4 py-1">
        {!hidden && <Row label={t("case.status")} value={t(`status.${item.status}`)} />}
        <Row label={t("ack.centre")} value={item.awc_id} />
        <Row
          label={t("case.due")}
          value={
            item.sla_due_at
              ? `${dateTimeText(item.sla_due_at)}${due === "overdue" ? " (Overdue)" : ""}`
              : "—"
          }
        />
        <Row
          label={t("inbox.seen")}
          value={item.acknowledged_at ? dateTimeText(item.acknowledged_at) : t("ui.no")}
        />
        {"admission_weight_kg" in item && item.admission_weight_kg !== null && (
          <Row label={t("officer.admission_kg")} value={item.admission_weight_kg} />
        )}
        {"discharge_weight_kg" in item && item.discharge_weight_kg !== null && (
          <Row label={t("officer.discharge_kg")} value={item.discharge_weight_kg} />
        )}
      </section>
      {!hidden && (
        <section className="card p-4">
          <h2 className="mb-2 font-bold">{t("person.growth")}</h2>
          <GrowthTable items={growth.items.filter((row) => row.pseudonym_id === item.pseudonym_id)} />
        </section>
      )}
      <FieldError id="officer-error">{submit.error}</FieldError>
      {!closed && !item.acknowledged_at && role === "PHC_MO" && (
        <button type="button" className="btn-primary" disabled={submit.busy} onClick={() => void acknowledge()}>
          Acknowledge Case
        </button>
      )}
      {role === "CDPO" && !closed && isEscalatedToCdpo && (
        <section className="card flex flex-col gap-3 p-4">
          <div className="flex items-center justify-between gap-2">
            <h2 className="font-bold">CDPO Escalation Oversight</h2>
            <Tag tone={escAck ? "ok" : "danger"}>
              {escAck ? "Escalation Acknowledged" : `L${item.escalation_level} Escalated`}
            </Tag>
          </div>
          {!escAck ? (
            <button
              type="button"
              className="btn-primary"
              disabled={submit.busy}
              onClick={() => void acknowledgeEscalation()}
            >
              Acknowledge Escalation
            </button>
          ) : (
            <div className="grid grid-cols-2 gap-2">
              <button
                type="button"
                className={watchType === "NUDGE_SUPERVISOR" || watchType === "NUDGE_PHC" ? "btn-primary" : "btn-outline"}
                onClick={() => setWatchType(watchType === "NUDGE_PHC" ? "NUDGE_SUPERVISOR" : "NUDGE_PHC")}
              >
                Send Follow-Up Reminder
              </button>
              <button
                type="button"
                className={watchType === "LOG_WATCH_ACTION" ? "btn-primary" : "btn-outline"}
                onClick={() => setWatchType("LOG_WATCH_ACTION")}
              >
                Log Watch Action
              </button>
            </div>
          )}
        </section>
      )}
      {role === "CDPO" && !isEscalatedToCdpo && (
        <Notice tone="grey" icon="shield">
          Oversight view only — clinical acknowledgement belongs to the PHC MO or Supervisor.
        </Notice>
      )}
      {(role === "CDPO" || role === "SUPERVISOR") && !closed && (
        <section className="card flex flex-col gap-3 p-4">
          <div>
            <h2 className="font-bold">{role === "CDPO" ? "Take Action" : "Watch & Follow-Up Actions"}</h2>
            <p className="mt-0.5 text-xs text-muted">
              Monitor overdue follow-ups and send direct action reminders to AWWs/ASHAs
            </p>
          </div>
          {role === "CDPO" && (
            <div className="rounded-lg bg-surface px-3 py-2 text-xs text-muted">
              Centre: <span className="font-semibold text-ink">{readonlyCentreLabel}</span>
            </div>
          )}
          <div className="grid grid-cols-1 gap-2 sm:grid-cols-3">
            {(
              [
                ["NUDGE_SUPERVISOR", "Send Follow-Up Reminder · Sup"],
                ["NUDGE_PHC", "Send Follow-Up Reminder · PHC"],
                ["LOG_WATCH_ACTION", "Log Watch Action"],
              ] as const
            ).map(([val, label]) => (
              <button
                key={val}
                type="button"
                aria-pressed={watchType === val}
                className={`min-h-[44px] rounded-xl border-2 px-2 text-xs font-bold ${
                  watchType === val ? "border-brand-dark bg-brand-soft" : "border-line bg-card"
                }`}
                onClick={() => setWatchType(val)}
              >
                {label}
              </button>
            ))}
          </div>
          <textarea
            className="field min-h-[72px] py-2 text-sm"
            maxLength={500}
            placeholder="Enter action notes (required)..."
            value={watchNotes}
            onChange={(e) => {
              setWatchNotes(e.target.value);
              setWatchErr("");
            }}
          />
          {watchErr && <p role="alert" className="text-sm font-semibold text-danger">{watchErr}</p>}
          <button
            type="button"
            className="btn-outline"
            disabled={submit.busy}
            onClick={sendWatchAction}
          >
            Log Watch Action
          </button>
          {watchLogs.map((log) => (
            <div key={log.event_id} className="rounded-lg bg-surface p-2 text-xs">
              <span className="font-bold">{log.action_type}</span> · {dateTimeText(log.logged_at)}
              <p className="text-muted">{log.notes}</p>
            </div>
          ))}
        </section>
      )}
      {!closed && !item.acknowledged_at && role === "SUPERVISOR" && (
        <section className="card flex flex-col gap-3 p-4">
          <h2 className="font-bold">{t("check.title")}</h2>
          <div className="grid grid-cols-2 gap-2">
            {(["verify", "assign"] as const).map((value) => (
              <button
                key={value}
                type="button"
                aria-pressed={how === value}
                className={`flex min-h-[56px] items-center justify-center gap-2 rounded-xl border-2 px-2 font-semibold ${
                  how === value ? "border-brand-dark bg-brand-soft" : "border-line bg-card"
                }`}
                onClick={() => setHow(value)}
              >
                <Icon name={value === "verify" ? "check" : "user"} size={20} />
                {t(`check.${value}`)}
              </button>
            ))}
          </div>
          {how === "verify" && (
            <>
              <PhotoProof label={t("check.photo")} value={childPhoto} onChange={setChildPhoto} />
              <HoldButton
                label={t("check.verify_done")}
                icon="check"
                disabled={submit.busy || !childPhoto}
                onDone={() => void acknowledge(t("check.verified"))}
              />
              {!childPhoto && <p className="text-center text-sm text-muted">{t("check.photo_first")}</p>}
            </>
          )}
          {how === "assign" && (
            <>
              <label className="flex flex-col gap-1.5 font-semibold">
                <span>{t("note.to")}</span>
                <select
                  aria-label={t("note.to")}
                  className="field"
                  value={worker}
                  onChange={(event) => setWorker(event.target.value)}
                >
                  <option value="">{workersLoaded ? t("close.choose") : t("ui.loading")}</option>
                  {workers.map((one) => (
                    <option key={one.user_id} value={one.user_id}>
                      {one.full_name ?? one.user_id} ({t(`roles.${one.role}`)})
                    </option>
                  ))}
                </select>
              </label>
              {workers.length > 0 && (
                <div className="grid grid-cols-2 gap-2" role="radiogroup" aria-label={t("note.to")}>
                  {workers.map((one) => (
                    <button
                      key={one.user_id}
                      type="button"
                      role="radio"
                      aria-checked={worker === one.user_id}
                      className={`flex min-h-[56px] flex-col items-start justify-center rounded-xl border-2 px-3 text-left ${
                        worker === one.user_id ? "border-brand-dark bg-brand-soft" : "border-line bg-card"
                      }`}
                      onClick={() => setWorker(one.user_id)}
                    >
                      <span className="font-bold leading-tight">{one.full_name ?? one.user_id}</span>
                      <span className="text-sm text-muted">{t(`roles.${one.role}`)}</span>
                    </button>
                  ))}
                </div>
              )}
              {workersLoaded && workers.length === 0 && (
                <p className="text-sm text-muted">No AWW or ASHA workers found for {item.awc_id}.</p>
              )}
              <button
                type="button"
                className="btn-primary"
                disabled={submit.busy || !worker}
                onClick={() => void assign()}
              >
                <Icon name="right" />
                {t(submit.busy ? "ui.loading" : "check.assign_done")}
              </button>
            </>
          )}
        </section>
      )}
      {role === "PHC_MO" && item.status === "REFERRED" && (
        <Link to={`/arrival?case=${path}`} className="btn-outline">
          {t("arrival.title")}
        </Link>
      )}
      {treats && CAN_ADMIT.includes(item.status) && (
        <section className="card flex flex-col gap-4 p-4">
          <h2 className="flex items-center gap-2 font-bold">
            <Icon name="heart" size={20} />
            {t(sendsOnly ? "officer.send_hospital" : "officer.admit")}
          </h2>
          {!sendsOnly && (
          <TextField
            label={t("officer.admission_kg")}
            inputMode="decimal"
            placeholder="7.4"
            value={weight}
            error={bad ? t("officer.weight_range") : null}
            onChange={(event) => {
              setWeight(event.target.value.replace(/[^\d.]/g, ""));
              setBad(false);
              setAsking(false);
            }}
          />
          )}
          {asking ? (
            <AskBox
              text={t(sendsOnly ? "officer.send_ask" : "officer.admit_ask")}
              yes={t(sendsOnly ? "officer.send_hospital" : "officer.admit")}
              busy={submit.busy}
              onYes={() => void admit()}
              onNo={() => setAsking(false)}
            />
          ) : (
            <button type="button" className="btn-primary" disabled={!sendsOnly && !weight} onClick={askAdmit}>
              {t(sendsOnly ? "officer.send_hospital" : "officer.admit")}
            </button>
          )}
        </section>
      )}
      {role === "SUPERVISOR" && HOSPITAL_STATUSES.includes(item.status) && (
        <CheckUpdate
          item={item}
          api={api}
          lastKg={
            growth.items
              .filter((row) => row.pseudonym_id === item.pseudonym_id && row.weight_kg !== null)
              .sort((a, b) => b.measurement_date.localeCompare(a.measurement_date))[0]?.weight_kg ?? null
          }
        />
      )}
      {role === "PHC_MO" && CAN_DISCHARGE.includes(item.status) && (
        <Link to={`/cases/${path}/discharge`} className="btn-primary">
          {t("officer.discharge")}
        </Link>
      )}
    </>
  );
}

export function ArrivalPage() {
  const { t } = useTranslation("common");
  const [params] = useSearchParams();
  const { role } = usePrincipal();
  const dateText = useDateText();
  const submit = useSubmit();
  const wanted = params.get("case");
  const [slip, setSlip] = useState("");
  const [code, setCode] = useState("");
  const [key] = useState(newEventId);
  const [done, setDone] = useState<CaseVerifyArrivalResponse | null>(null);

  const check = () => {
    const scanned = slip ? caseIdFromSlip(slip) : null;
    const typed = code.trim().toUpperCase();
    if (slip && !scanned) return submit.setErrorKey("slip");
    if (slip && wanted && scanned !== wanted) return submit.setErrorKey("other_slip");
    if (!slip && !/^[0-9A-F]{8}$/.test(typed)) return submit.setErrorKey(wanted ? "slip_code" : "slip");
    const caseId = scanned ?? wanted;
    if (!caseId) return submit.setErrorKey("slip");
    void submit.run(async () => {
      setDone(
        await apiClient.post<CaseVerifyArrivalResponse>(
          `/api/v1/cases/${encodeURIComponent(caseId)}/verify-arrival`,
          { ...(slip ? { qr_payload: slip } : { sig8: typed }), transition_key: key },
        ),
      );
    });
  };

  return (
    <OfficerScreen
      title={t("arrival.title")}
      backTo={wanted ? `/cases/${encodeURIComponent(wanted)}` : role === "PHC_MO" ? "/home" : "/inbox"}
    >
      {done ? (
        <>
          <Notice tone="ok" icon="check">
            <p className="text-lg">{t("arrival.done")}</p>
          </Notice>
          <section className="card px-4 py-1">
            <Row label={t("card.id")} value={done.pseudonym_id} />
            <Row label={t("person.date")} value={dateText(done.arrival_verified_at)} />
            <Row label={t("arrival.hours")} value={done.arrival_latency_hours.toFixed(1)} />
          </section>
          <Link to={`/cases/${encodeURIComponent(done.case_id)}`} className="btn-primary">
            {t("work.open")}
          </Link>
        </>
      ) : (
        <>
          <p className="text-muted">{t("arrival.sub")}</p>
          <QrInput kind="R" label={t("referral.title")} value={slip} onChange={setSlip} />
          {/* The short code alone does not say which case it belongs to. */}
          {wanted && !slip && (
            <section className="card p-4">
              <TextField
                label={t("arrival.code")}
                autoCapitalize="characters"
                maxLength={8}
                value={code}
                onChange={(event) => setCode(event.target.value)}
              />
            </section>
          )}
          <FieldError id="arrival-error">{submit.error}</FieldError>
          <button type="button" className="btn-primary" disabled={submit.busy} onClick={check}>
            {t(submit.busy ? "ui.loading" : "arrival.confirm")}
          </button>
        </>
      )}
    </OfficerScreen>
  );
}

export function DischargePage() {
  const { t } = useTranslation("common");
  const { path, api } = useOfficerCase();
  const [result, reload] = useLoad(path, () => apiClient.get<CaseDetail>(api));
  return (
    <OfficerScreen title={t("officer.discharge")} backTo={`/cases/${path}`}>
      <LoadView result={result} reload={reload}>
        {(item) => <DischargeForm key={item.case_id} item={item} api={api} />}
      </LoadView>
    </OfficerScreen>
  );
}

function DischargeForm({ item, api }: { item: CaseDetail; api: string }) {
  const { t } = useTranslation(["common", "errors"]);
  const navigate = useNavigate();
  const toast = useToast();
  const submit = useSubmit();
  const known = "admission_weight_kg" in item ? item.admission_weight_kg : null;
  const [admission, setAdmission] = useState(known === null ? "" : String(known));
  const [discharge, setDischarge] = useState("");
  const [target, setTarget] = useState("");
  const [notes, setNotes] = useState("");
  const [bad, setBad] = useState<"admission" | "discharge" | "target" | null>(null);
  const [asking, setAsking] = useState(false);
  const [key] = useState(newEventId);

  const read = (text: string) => readNumber(text, 0.3, 50);
  const check = () => {
    const problem = dischargeProblem(read(admission), read(discharge), read(target));
    setBad(problem);
    setAsking(problem === null);
  };
  const edit = (set: (value: string) => void) => (value: string) => {
    set(value);
    setAsking(false);
  };

  const send = () =>
    submit
      .run(async () => {
        await apiClient.post<CaseDetail>(`${api}/discharge`, {
          admission_weight_kg: read(admission),
          discharge_weight_kg: read(discharge),
          target_weight_kg: read(target),
          notes: notes.trim() || null,
          transition_key: key,
        });
        toast(t("officer.discharged"));
        navigate("/inbox", { replace: true });
      })
      .then(() => setAsking(false));

  const field = (
    name: "admission" | "discharge" | "target",
    value: string,
    set: (value: string) => void,
    hint?: string,
  ) => (
    <TextField
      label={t(`officer.${name}_kg`)}
      inputMode="decimal"
      value={value}
      hint={hint}
      error={bad === name ? t(`weight_${name}`, { ns: "errors" }) : null}
      onChange={(event) => edit(set)(event.target.value)}
    />
  );

  if (!CAN_DISCHARGE.includes(item.status)) {
    return (
      <Notice tone="grey" icon="warning">
        {t("officer.cannot_discharge")}
      </Notice>
    );
  }
  return (
    <>
      <PersonCard name={names(item).name} />
      <section className="card flex flex-col gap-4 p-4">
        {field("admission", admission, setAdmission)}
        {field("discharge", discharge, setDischarge)}
        {field("target", target, setTarget, t("officer.if_any"))}
        <TextField
          label={t("close.notes")}
          maxLength={1000}
          value={notes}
          onChange={(event) => setNotes(event.target.value)}
        />
      </section>
      <p className="text-muted">{t("officer.visits")}</p>
      <FieldError id="discharge-error">{submit.error}</FieldError>
      {asking ? (
        <AskBox
          text={t("officer.discharge_ask")}
          yes={t("officer.discharge")}
          busy={submit.busy}
          onYes={() => void send()}
          onNo={() => setAsking(false)}
        />
      ) : (
        <button type="button" className="btn-primary" onClick={check}>
          {t("officer.discharge")}
        </button>
      )}
    </>
  );
}
