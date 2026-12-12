import { useState, type ReactNode } from "react";
import { useTranslation } from "react-i18next";
import { Link, useNavigate, useParams, useSearchParams } from "react-router-dom";
import { apiClient } from "../../../api/client";
import { phase3Client } from "../../../api/phase3Client";
import type {
  CentreScorecardItem,
  CentreWorkerItem,
  FraudAlertItem,
  GrievanceTicketResponse,
} from "../../../api/phase3Types";
import type {
  AntiCollusionIndicator,
  CaseListResponse,
  HandoverKpiResponse,
  HandoverListResponse,
  HandoverStatus,
  IngestionReceipt,
  PhcInboxResponse,
  QualityScoreRow,
  SplinkQueueItem,
  SplinkQueueResponse,
  SplinkRecordSummary,
  SplinkRunResponse,
} from "../../../api/types";
import { usePrincipal } from "../../../core/auth/AuthContext";
import { AskBox, Choices, Notice, Row, Tag, type Tone } from "../../../core/ui/forms";
import infantArt from "../../../assets/art/cat-infant.jpg";
import lactatingArt from "../../../assets/art/cat-lactating.jpg";
import pregnantArt from "../../../assets/art/cat-pregnant.jpg";
import preschoolArt from "../../../assets/art/cat-preschool.jpg";
import toddlerArt from "../../../assets/art/cat-toddler.jpg";
import beneficiaryArt from "../../../assets/art/role-beneficiary.jpg";
import supervisorArt from "../../../assets/art/role-supervisor.jpg";
import workerArt from "../../../assets/art/role-worker.jpg";
import { Icon, type IconName } from "../../../core/ui/Icon";
import { Empty, FieldError, Header, LanguageSelect, Main, OnlinePill, Screen, SectionTitle } from "../../../core/ui/layout";
import { LoadView, useLoad, useSubmit } from "../../../core/ui/request";
import { useToast } from "../../../core/ui/Toast";
import { useDateText, useDateTimeText } from "../../frontline/ChildPages";
import { dueState, flagTone, matchesTab, personName } from "../../frontline/people";
import { centreWorkers } from "./supervisorStore";
import { readJson, writeJson } from "../../../core/storage";
import { HoldButton, PhotoProof, type Photo } from "../../../core/ui/proof";
import { RecordBadges } from "../../frontline/RationPages";
import { OfficerScreen, Tile } from "../shared";

const WEAK_SCORE = 70;

/** The supervisor's main jobs as big picture tiles, laid out like the worker's home page. */
type Tile = { to: string; icon: IconName; key: string; colour: string; art: string; count?: "urgent" | "weak" | "same" };

/** The supervisor's tools, grouped by what they are about. */
const SUP_GROUPS: Array<{ key: string; icon: IconName; tiles: Tile[] }> = [
  {
    key: "supgroup.children",
    icon: "calendar",
    tiles: [
      { to: "/emergency", icon: "warning", key: "glance.emergency", colour: "bg-[#FDECEC] text-[#B42318]", art: infantArt, count: "urgent" },
      { to: "/same-child", icon: "people", key: "same.title", colour: "bg-[#F3E8FF] text-[#6D28D9]", art: preschoolArt, count: "same" },
      { to: "/quality", icon: "scale", key: "quality.title", colour: "bg-[#ECFDF5] text-[#047857]", art: toddlerArt, count: "weak" },
    ],
  },
  {
    key: "supgroup.centres",
    icon: "home",
    tiles: [
      { to: "/centre-report", icon: "calendar", key: "creport.title", colour: "bg-[#EFF6FF] text-[#1D4ED8]", art: workerArt },
      { to: "/centre-compare", icon: "list", key: "compare.title", colour: "bg-[#E6F7F8] text-[#0B7F8A]", art: supervisorArt },
      { to: "/stock", icon: "box", key: "stock.title", colour: "bg-[#FEF9E7] text-[#B45309]", art: lactatingArt },
    ],
  },
  {
    key: "supgroup.records",
    icon: "cloud",
    tiles: [
      { to: "/ration-report", icon: "box", key: "report.title", colour: "bg-[#FEF9E7] text-[#B45309]", art: beneficiaryArt },
      { to: "/upload", icon: "cloud", key: "upload.title", colour: "bg-[#ECFDF5] text-[#047857]", art: pregnantArt },
    ],
  },
];

const HOSPITAL_CARED_STATUSES = new Set([
  "IN_NRC_CARE",
  "ADMITTED_NRC",
  "SENT_TO_HOSPITAL",
  "POST_DISCHARGE_FOLLOWUP",
]);

export function SupervisorHome() {
  const { t } = useTranslation("common");
  const principal = usePrincipal();
  const toast = useToast();
  const [grievanceNote, setGrievanceNote] = useState<Record<string, string>>({});
  const [grievanceVerify, setGrievanceVerify] = useState<Record<string, "GENUINE" | "UNFOUNDED">>({});
  const [grievanceAssignee, setGrievanceAssignee] = useState<Record<string, string>>({});
  const [grievanceConfirm, setGrievanceConfirm] = useState<
    Record<string, "GENUINE" | "UNFOUNDED" | "RESOLVE" | null>
  >({});
  const [grievanceErr, setGrievanceErr] = useState<Record<string, string>>({});
  const [result, reload] = useLoad(principal.user_id, async () => {
    const [inbox, scores, same, cases, kpi, scorecards, grievances, workers] = await Promise.all([
      apiClient.get<PhcInboxResponse>("/api/v1/phc/inbox"),
      apiClient.get<QualityScoreRow[]>("/api/v1/quality/awc-scores"),
      apiClient.get<SplinkQueueResponse>("/api/v1/splink/queue?status=PENDING"),
      apiClient.get<CaseListResponse>("/api/v1/cases?limit=200"),
      apiClient.get<HandoverKpiResponse>("/api/v1/handovers/kpi"),
      phase3Client.getCentreScorecards().catch(() => [] as CentreScorecardItem[]),
      phase3Client.listOversightGrievances().catch(() => [] as GrievanceTicketResponse[]),
      phase3Client.listCentreWorkers().catch(() => [] as CentreWorkerItem[]),
    ]);
    return { inbox, scores, same, cases, kpi, scorecards, grievances, workers };
  });
  return (
    <Screen nav>
      <Header
        title={t("app_name")}
        subtitle={principal.sector_id ? t("sup.sector", { id: principal.sector_id }) : t("roles.SUPERVISOR")}
        beside={<OnlinePill />}
        action={<LanguageSelect />}
      />
      <Main>
        <LoadView result={result} reload={reload}>
          {({ inbox, scores, same, cases, grievances, workers }) => {
            // Emergency cases awaiting action (exclude already hospitalized / NRC care cases).
            const emergency = cases.items.filter(
              (item) =>
                item.is_express_lane &&
                matchesTab(item, "all") &&
                !HOSPITAL_CARED_STATUSES.has(item.status),
            );
            const openGrievances = grievances.filter((g) => g.status !== "RESOLVED");
            const casesHandled = cases.items.filter(
              (item) => item.acknowledged_at !== null || item.status.startsWith("CLOSED_"),
            ).length;
            const seeTodayCount = inbox.same_day_overflow.length + inbox.routine_referrals.length;
            const counts = { urgent: emergency.length, weak: scores.filter(isWeak).length, same: same.total };
            return (
              <>
                <div className="grid grid-cols-2 gap-2">
                  <Link to="/emergency" className="block transition-transform active:scale-95">
                    <Tile value={emergency.length} label="Urgent today" tone="danger" />
                  </Link>
                  <Link to="/inbox?bucket=today" className="block transition-transform active:scale-95">
                    <Tile value={seeTodayCount} label={t("inbox.today")} tone="warn" />
                  </Link>
                  <Link to="/inbox?bucket=all" className="block transition-transform active:scale-95">
                    <Tile value={casesHandled} label="Cases handled" tone="ok" />
                  </Link>
                  <Link to="/quality" className="block transition-transform active:scale-95">
                    <Tile value={counts.weak} label={t("sup.weak")} tone={counts.weak > 0 ? "danger" : "ok"} />
                  </Link>
                </div>
                {SUP_GROUPS.map((group) => (
                  <section key={group.key} className="flex flex-col gap-3">
                    <SectionTitle icon={group.icon}>{t(group.key)}</SectionTitle>
                    <nav aria-label={t(group.key)} className={`grid gap-3 ${group.tiles.length === 4 ? "grid-cols-2" : "grid-cols-3"}`}>
                      {group.tiles.map((item) => {
                        const badge = item.count ? counts[item.count] : 0;
                        return (
                          <Link
                            key={item.to}
                            to={item.to}
                            className="card relative flex min-h-[124px] flex-col items-center justify-center gap-2 p-2 text-center font-bold leading-tight transition-transform active:scale-95"
                          >
                            <img src={item.art} alt="" className="h-14 w-14 rounded-full bg-white object-cover" />
                            <span className={`absolute right-2 top-2 flex h-7 w-7 items-center justify-center rounded-full ${item.colour}`}>
                              <Icon name={item.icon} size={16} />
                            </span>
                            {badge > 0 && (
                              <span className="absolute left-2 top-2 min-w-[26px] rounded-full bg-coral px-2 py-0.5 text-sm font-bold text-white">
                                {badge}
                              </span>
                            )}
                            <span className="break-words text-sm">{t(item.key)}</span>
                          </Link>
                        );
                      })}
                    </nav>
                  </section>
                ))}

                <SectionTitle icon="warning">
                  {`Citizen Grievances (${openGrievances.length} open)`}
                </SectionTitle>
                {grievances.length === 0 ? (
                  <Empty>No citizen grievances reported.</Empty>
                ) : (
                  <div className="flex flex-col gap-2">
                    {grievances.slice(0, 6).map((g) => {
                      const awcWorkers = workers.filter((w) => !w.awc_id || w.awc_id === g.awc_id);
                      const fallbackWorkers = centreWorkers(g.awc_id).map((w) => ({
                        user_id: w.id,
                        full_name: w.name,
                        role: w.role,
                      }));
                      const staffList = awcWorkers.length > 0 ? awcWorkers : fallbackWorkers;
                      const currentVerify = grievanceVerify[g.ticket_id];
                      const currentAssignee = grievanceAssignee[g.ticket_id] ?? g.assigned_to_user_id ?? "";
                      const buildNotes = (fallback: string) => {
                        const rawNote = (grievanceNote[g.ticket_id] ?? "").trim();
                        const prefix =
                          currentVerify === "GENUINE"
                            ? "[Verified: Genuine]"
                            : currentVerify === "UNFOUNDED"
                              ? "[Verified: Unfounded]"
                              : "";
                        return [prefix, rawNote || fallback].filter(Boolean).join(" ").trim() || undefined;
                      };
                      const verifiedTag =
                        g.resolution_notes?.includes("[Verified: Genuine]")
                          ? "Verified: Genuine"
                          : g.resolution_notes?.includes("[Verified: Unfounded]")
                            ? "Verified: Unfounded"
                            : null;
                      return (
                      <div key={g.ticket_id} className="card flex flex-col gap-2 p-3">
                        <div className="flex items-center justify-between gap-2">
                          <span className="font-bold">{g.category}</span>
                          <Tag tone={g.status === "RESOLVED" ? "ok" : g.status === "IN_PROGRESS" ? "warn" : "danger"}>
                            {g.status}
                          </Tag>
                        </div>
                        <p className="text-sm text-muted">{g.awc_id} · {g.description}</p>
                        {(verifiedTag || g.assigned_to_user_id) && (
                          <div className="flex flex-wrap gap-1.5 text-xs">
                            {verifiedTag && (
                              <Tag tone={verifiedTag.includes("Genuine") ? "danger" : "grey"}>{verifiedTag}</Tag>
                            )}
                            {g.assigned_to_user_id && (
                              <Tag tone="ok">Follow-up: {g.assigned_to_user_id}</Tag>
                            )}
                          </div>
                        )}
                        {g.status !== "RESOLVED" && (
                          <div className="flex flex-col gap-2 pt-1">
                            <input
                              type="text"
                              className="min-h-[40px] rounded-lg border border-line px-3 text-sm"
                              placeholder="Verification / resolution note (min 5 chars)..."
                              value={grievanceNote[g.ticket_id] ?? ""}
                              onChange={(e) => {
                                const val = e.target.value;
                                setGrievanceNote((prev) => ({ ...prev, [g.ticket_id]: val }));
                                if (val.trim().length >= 5 && grievanceErr[g.ticket_id]) {
                                  setGrievanceErr((prev) => ({ ...prev, [g.ticket_id]: "" }));
                                }
                              }}
                            />
                            <div className="grid grid-cols-2 gap-2">
                              <button
                                type="button"
                                aria-pressed={currentVerify === "GENUINE"}
                                className={`min-h-[36px] rounded-lg border px-2 text-xs font-bold ${
                                  currentVerify === "GENUINE"
                                    ? "border-danger bg-danger-soft text-danger"
                                    : "border-line bg-card text-ink"
                                }`}
                                onClick={() => {
                                  const raw = (grievanceNote[g.ticket_id] ?? "").trim();
                                  setGrievanceVerify((prev) => ({ ...prev, [g.ticket_id]: "GENUINE" }));
                                  if (raw.length < 5) {
                                    setGrievanceErr((prev) => ({
                                      ...prev,
                                      [g.ticket_id]: "Enter a verification note (at least 5 characters) before verifying.",
                                    }));
                                    return;
                                  }
                                  setGrievanceErr((prev) => ({ ...prev, [g.ticket_id]: "" }));
                                  setGrievanceConfirm((prev) => ({ ...prev, [g.ticket_id]: "GENUINE" }));
                                }}
                              >
                                Verify — Genuine
                              </button>
                              <button
                                type="button"
                                aria-pressed={currentVerify === "UNFOUNDED"}
                                className={`min-h-[36px] rounded-lg border px-2 text-xs font-bold ${
                                  currentVerify === "UNFOUNDED"
                                    ? "border-brand-dark bg-brand-soft text-brand-dark"
                                    : "border-line bg-card text-ink"
                                }`}
                                onClick={() => {
                                  const raw = (grievanceNote[g.ticket_id] ?? "").trim();
                                  setGrievanceVerify((prev) => ({ ...prev, [g.ticket_id]: "UNFOUNDED" }));
                                  if (raw.length < 5) {
                                    setGrievanceErr((prev) => ({
                                      ...prev,
                                      [g.ticket_id]: "Enter a verification note (at least 5 characters) before verifying.",
                                    }));
                                    return;
                                  }
                                  setGrievanceErr((prev) => ({ ...prev, [g.ticket_id]: "" }));
                                  setGrievanceConfirm((prev) => ({ ...prev, [g.ticket_id]: "UNFOUNDED" }));
                                }}
                              >
                                Verify — Unfounded
                              </button>
                            </div>
                            {grievanceConfirm[g.ticket_id] && (
                              <div className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-warn bg-warn-soft p-2 text-xs">
                                <span className="font-semibold text-ink">
                                  {grievanceConfirm[g.ticket_id] === "RESOLVE"
                                    ? "Confirm resolving this grievance?"
                                    : `Confirm marking verification as ${grievanceConfirm[g.ticket_id] === "GENUINE" ? "Genuine" : "Unfounded"}?`}
                                </span>
                                <div className="flex gap-1.5">
                                  <button
                                    type="button"
                                    className="rounded-md bg-brand-dark px-2.5 py-1 font-bold text-white"
                                    onClick={() => {
                                      const action = grievanceConfirm[g.ticket_id];
                                      const raw = (grievanceNote[g.ticket_id] ?? "").trim();
                                      if (raw.length < 5) {
                                        setGrievanceErr((prev) => ({
                                          ...prev,
                                          [g.ticket_id]: "Enter a verification note (at least 5 characters).",
                                        }));
                                        return;
                                      }
                                      const nextStatus =
                                        action === "RESOLVE"
                                          ? "RESOLVED"
                                          : g.status === "OPEN"
                                            ? "IN_PROGRESS"
                                            : (g.status as "OPEN" | "IN_PROGRESS" | "RESOLVED");
                                      void phase3Client
                                        .updateOversightGrievance(g.ticket_id, {
                                          status: nextStatus,
                                          assigned_to_user_id: currentAssignee || undefined,
                                          resolution_notes: buildNotes(""),
                                        })
                                        .then(() => {
                                          setGrievanceConfirm((prev) => ({ ...prev, [g.ticket_id]: null }));
                                          setGrievanceErr((prev) => ({ ...prev, [g.ticket_id]: "" }));
                                          toast(
                                            action === "RESOLVE"
                                              ? "Grievance Resolved"
                                              : "Verification saved",
                                          );
                                          reload();
                                        });
                                    }}
                                  >
                                    Confirm
                                  </button>
                                  <button
                                    type="button"
                                    className="rounded-md border border-line bg-card px-2.5 py-1 font-semibold"
                                    onClick={() =>
                                      setGrievanceConfirm((prev) => ({ ...prev, [g.ticket_id]: null }))
                                    }
                                  >
                                    Cancel
                                  </button>
                                </div>
                              </div>
                            )}
                            <label className="flex flex-col gap-1 text-xs font-semibold text-muted">
                              <span>Assign Follow-Up</span>
                              <select
                                aria-label={`Assign Follow-Up ${g.ticket_id}`}
                                className="min-h-[40px] rounded-lg border border-line bg-card px-2 text-sm text-ink"
                                value={currentAssignee}
                                onChange={(e) => {
                                  const nextUser = e.target.value;
                                  setGrievanceAssignee((prev) => ({ ...prev, [g.ticket_id]: nextUser }));
                                }}
                              >
                                <option value="">Select staff for follow-up...</option>
                                {staffList.map((w) => (
                                  <option key={w.user_id} value={w.user_id}>
                                    {w.full_name ?? w.user_id} ({w.role})
                                  </option>
                                ))}
                              </select>
                            </label>
                            {grievanceErr[g.ticket_id] && (
                              <p role="alert" className="text-xs font-semibold text-danger">
                                {grievanceErr[g.ticket_id]}
                              </p>
                            )}
                            <div className="flex gap-2">
                              <button
                                type="button"
                                className="min-h-[36px] flex-1 rounded-lg border border-brand-dark px-2 text-sm font-bold"
                                onClick={() => {
                                  const raw = (grievanceNote[g.ticket_id] ?? "").trim();
                                  if (!currentVerify && !verifiedTag && !currentAssignee) {
                                    setGrievanceErr((prev) => ({
                                      ...prev,
                                      [g.ticket_id]: "Select Verify — Genuine / Unfounded or assign follow-up staff first.",
                                    }));
                                    return;
                                  }
                                  if (raw.length < 5) {
                                    setGrievanceErr((prev) => ({
                                      ...prev,
                                      [g.ticket_id]: "Enter a verification note (at least 5 characters).",
                                    }));
                                    return;
                                  }
                                  setGrievanceErr((prev) => ({ ...prev, [g.ticket_id]: "" }));
                                  void phase3Client
                                    .updateOversightGrievance(g.ticket_id, {
                                      status: g.status === "OPEN" ? "IN_PROGRESS" : (g.status as "OPEN" | "IN_PROGRESS" | "RESOLVED"),
                                      assigned_to_user_id: currentAssignee || undefined,
                                      resolution_notes: buildNotes(""),
                                    })
                                    .then(() => {
                                      toast("Verification & follow-up saved");
                                      reload();
                                    });
                                }}
                              >
                                In Progress / Save
                              </button>
                              <button
                                type="button"
                                className="min-h-[36px] flex-1 rounded-lg bg-brand-dark px-2 text-sm font-bold text-white"
                                onClick={() => {
                                  const raw = (grievanceNote[g.ticket_id] ?? "").trim();
                                  if (!currentVerify && !verifiedTag) {
                                    setGrievanceErr((prev) => ({
                                      ...prev,
                                      [g.ticket_id]: "Choose Verify — Genuine or Verify — Unfounded first.",
                                    }));
                                    return;
                                  }
                                  if (raw.length < 5) {
                                    setGrievanceErr((prev) => ({
                                      ...prev,
                                      [g.ticket_id]: "Enter a verification note (at least 5 characters) before resolving.",
                                    }));
                                    return;
                                  }
                                  setGrievanceErr((prev) => ({ ...prev, [g.ticket_id]: "" }));
                                  setGrievanceConfirm((prev) => ({ ...prev, [g.ticket_id]: "RESOLVE" }));
                                }}
                              >
                                Resolve
                              </button>
                            </div>
                          </div>
                        )}
                      </div>
                      );
                    })}
                  </div>
                )}
              </>
            );
          }}
        </LoadView>
      </Main>
    </Screen>
  );
}

/** Every open emergency case in the sector, separating urgent action-needed from cases already in hospital care. */
export function EmergencyCasesPage() {
  const { t } = useTranslation("common");
  const { user_id } = usePrincipal();
  const dateTimeText = useDateTimeText();
  const [viewTab, setViewTab] = useState<"action" | "hospital">("action");
  const [result, reload] = useLoad(`emergency:${user_id}`, () => apiClient.get<CaseListResponse>("/api/v1/cases?limit=200"));
  return (
    <OfficerScreen title={t("glance.emergency")} backTo="/home">
      <LoadView result={result} reload={reload}>
        {(data) => {
          const now = new Date();
          const expressAll = data.items
            .filter((item) => item.is_express_lane && matchesTab(item, "all"))
            .sort((a, b) => (a.sla_due_at ?? "9").localeCompare(b.sla_due_at ?? "9"));
          const actionNeeded = expressAll.filter((item) => !HOSPITAL_CARED_STATUSES.has(item.status));
          const inHospital = expressAll.filter((item) => HOSPITAL_CARED_STATUSES.has(item.status));
          const shown = viewTab === "action" ? actionNeeded : inHospital;
          const centres = [...new Set(shown.map((item) => item.awc_id))].sort();
          return (
            <>
              <Choices
                label="Emergency queue filter"
                value={viewTab}
                options={[
                  { value: "action", label: `Emergency — Action Needed (${actionNeeded.length})` },
                  { value: "hospital", label: `In Hospital / Monitoring (${inHospital.length})` },
                ]}
                onChange={setViewTab}
              />
              {viewTab === "action" && actionNeeded.length > 0 && (
                <Notice tone="danger" icon="warning">
                  {t("emerg.summary", { count: actionNeeded.length, centres: centres.length })}
                </Notice>
              )}
              {viewTab === "hospital" && (
                <Notice tone="ok" icon="heart">
                  Children already admitted to hospital / NRC care or in post-discharge monitoring are tracked here separately from the urgent queue.
                </Notice>
              )}
              {shown.length === 0 ? (
                <Empty>{viewTab === "action" ? t("emerg.none") : "No children currently in hospital / NRC monitoring."}</Empty>
              ) : (
                centres.map((awc) => {
                  const items = shown.filter((item) => item.awc_id === awc);
                  return (
                    <section key={awc} className="flex flex-col gap-2">
                      <SectionTitle icon="home">{`${awc} (${items.length})`}</SectionTitle>
                      {items.map((item) => {
                        const due = dueState(item.sla_due_at, now);
                        return (
                          <Link
                            key={item.case_id}
                            to={`/cases/${encodeURIComponent(item.case_id)}`}
                            className={`card flex min-h-[64px] items-center gap-3 border-l-4 p-3 ${
                              viewTab === "hospital" ? "border-l-teal-700" : "border-l-red-700"
                            }`}
                          >
                            <span className="min-w-0 flex-1">
                              <span className="mb-1 flex flex-wrap gap-1.5">
                                <Tag tone={flagTone(item.tier1_primary_flag)}>{t(`flag.${item.tier1_primary_flag}`)}</Tag>
                                {viewTab === "hospital" ? (
                                  <Tag tone="ok">{t(`status.${item.status}`, { defaultValue: item.status })}</Tag>
                                ) : item.acknowledged_at ? (
                                  <Tag tone="ok">{t("inbox.seen")}</Tag>
                                ) : (
                                  due !== "none" && due !== "later" && <Tag tone="danger">{t(`work.due_${due}`)}</Tag>
                                )}
                              </span>
                              <span className="block break-words font-bold">{personName(item)}</span>
                              {item.sla_due_at && (
                                <span className="mt-0.5 block text-xs text-muted">
                                  Do before: {dateTimeText(item.sla_due_at)}
                                  {due === "overdue" && viewTab === "action" ? " (Overdue)" : ""}
                                </span>
                              )}
                            </span>
                            <Icon name="right" size={20} />
                          </Link>
                        );
                      })}
                    </section>
                  );
                })
              )}
            </>
          );
        }}
      </LoadView>
    </OfficerScreen>
  );
}

type RiskResolutionAction = "AUDIT_STOCK" | "CALL_BENEFICIARY" | "ESCALATE_CDPO" | "MARK_RESOLVED";
const RISK_RESOLUTION_ACTIONS: Array<{ value: RiskResolutionAction; label: string; icon: IconName }> = [
  { value: "AUDIT_STOCK", label: "Physical Stock Audit Completed", icon: "box" },
  { value: "CALL_BENEFICIARY", label: "Verified by Calling Beneficiary", icon: "phone" },
  { value: "ESCALATE_CDPO", label: "Escalated to CDPO & Logged", icon: "warning" },
  { value: "MARK_RESOLVED", label: "Verified in Person & Resolved", icon: "check" },
];
type RiskCheck = { how: RiskResolutionAction | "verify"; label?: string; at: string; note: string };
const RISK_KEY = "ps:shared:risk-checks";
const riskKey = (item: AntiCollusionIndicator) => `${item.indicator}:${item.subject_id ?? ""}`;
const readRiskChecks = () => readJson<Record<string, RiskCheck>>(RISK_KEY, {});

/**
 * One fraud risk / ration discrepancy warning: anti-malpractice governance actions only
 * (never "Assign / Give to Worker" which creates a conflict of interest).
 */
export function RiskCheckPage() {
  const { t } = useTranslation("common");
  const { key = "" } = useParams();
  const { user_id } = usePrincipal();
  const toast = useToast();
  const dateText = useDateText();
  const [action, setAction] = useState<RiskResolutionAction | null>(null);
  const [photo, setPhoto] = useState<Photo | null>(null);
  const [note, setNote] = useState("");
  const [busy, setBusy] = useState(false);
  const [done, setDone] = useState<RiskCheck | null>(() => readRiskChecks()[key] ?? null);
  const [result, reload] = useLoad(`${user_id}:risk`, async () => {
    const [kpi, list, fraudAlerts] = await Promise.all([
      apiClient.get<HandoverKpiResponse>("/api/v1/handovers/kpi"),
      apiClient.get<HandoverListResponse>("/api/v1/handovers?limit=200"),
      phase3Client.listFraudAlerts("OPEN").catch(() => [] as FraudAlertItem[]),
    ]);
    return { kpi, list, fraudAlerts };
  });
  const save = (check: RiskCheck) => {
    if (!writeJson(RISK_KEY, { ...readRiskChecks(), [key]: check })) return;
    setDone(check);
  };
  return (
    <OfficerScreen title={t("riskc.title")} backTo="/ration-report">
      <LoadView result={result} reload={reload}>
        {({ kpi, list, fraudAlerts }) => {
          const item = (kpi.anti_collusion_indicators ?? []).find((one) => riskKey(one) === key);
          if (!item) return <Empty>{t("riskc.gone")}</Empty>;
          const subject = item.subject_id ?? "";
          const records = list.items.filter((one) => one.pseudonym_id === subject || subject.includes(one.aww_user_id));
          const awc = records[0]?.awc_id ?? "AWC-GDC-001";
          const matchedAlert = fraudAlerts.find(
            (a) =>
              a.indicator_code === item.indicator &&
              (!subject || a.pseudonym_id === subject || a.aww_user_id === subject),
          );
          const chosenMeta = RISK_RESOLUTION_ACTIONS.find((a) => a.value === action) ?? null;
          const submitAction = async () => {
            if (!chosenMeta || note.trim().length < 3) return;
            setBusy(true);
            try {
              if (matchedAlert) {
                await phase3Client
                  .resolveFraudAlert(matchedAlert.alert_id, {
                    resolution_how: "VERIFIED_IN_PERSON",
                    resolution_note: `[${chosenMeta.label}] ${note.trim()}`,
                  })
                  .catch(() => null);
              }
              save({
                how: chosenMeta.value,
                label: chosenMeta.label,
                at: new Date().toISOString(),
                note: note.trim(),
              });
              toast(`${chosenMeta.label} recorded`);
            } finally {
              setBusy(false);
            }
          };
          return (
            <>
              <section className={`card flex flex-col gap-2 border-l-4 p-4 ${item.severity === "HIGH" ? "border-l-red-700" : "border-l-amber-500"}`}>
                <span className="flex items-center justify-between gap-2">
                  <span className="text-lg font-bold">{t(`risk.${item.indicator}`)}</span>
                  <Tag tone={item.severity === "HIGH" ? "danger" : "warn"}>{t(`risk.${item.severity}`)}</Tag>
                </span>
                {subject && <span className="break-words font-mono text-sm">{subject}</span>}
                {item.detail && <p className="text-sm">{item.detail}</p>}
                <p className="text-sm text-muted">{t("riskc.centre", { awc })}</p>
              </section>

              <SectionTitle icon="box">{t("riskc.records")}</SectionTitle>
              {records.length === 0 ? (
                <Empty>{t("ration.none")}</Empty>
              ) : (
                <div className="card divide-y divide-line">
                  {records.slice(0, 8).map((one) => (
                    <div key={one.handover_id} className="flex min-h-[56px] flex-wrap items-center gap-2 px-4 py-2">
                      <span className="min-w-0 flex-1">
                        <span className="block font-semibold">{dateText(one.initiated_at)}</span>
                        <span className="text-sm text-muted">{one.pseudonym_id}</span>
                      </span>
                      {!one.child_qr_present && <Tag tone="warn">{t("ration.no_qr_tag")}</Tag>}
                      <Tag tone={STATUS_TONE[one.status]}>{t(`ration.${one.status}`)}</Tag>
                    </div>
                  ))}
                </div>
              )}

              {done ? (
                <Notice tone={done.how === "ESCALATE_CDPO" ? "warn" : "ok"} icon="check">
                  {done.label ?? "Action recorded"} · {dateText(done.at)}
                  {done.note && <span className="mt-1 block font-normal">{done.note}</span>}
                </Notice>
              ) : (
                <section className="card flex flex-col gap-3 p-4">
                  <div>
                    <h2 className="font-bold">Supervisor Governance Action</h2>
                    <p className="mt-0.5 text-xs text-muted">
                      Worker self-assignment is disabled for ration discrepancy & collusion safeguards.
                    </p>
                  </div>
                  <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
                    {RISK_RESOLUTION_ACTIONS.map((opt) => (
                      <button
                        key={opt.value}
                        type="button"
                        aria-pressed={action === opt.value}
                        className={`flex min-h-[52px] items-center gap-2 rounded-xl border-2 px-3 py-2 text-left text-sm font-semibold ${
                          action === opt.value ? "border-brand-dark bg-brand-soft" : "border-line bg-card"
                        }`}
                        onClick={() => setAction(opt.value)}
                      >
                        <Icon name={opt.icon} size={18} />
                        <span>{opt.label}</span>
                      </button>
                    ))}
                  </div>
                  {action && (
                    <>
                      {(action === "AUDIT_STOCK" || action === "MARK_RESOLVED") && (
                        <PhotoProof label="Optional verification photo" value={photo} onChange={setPhoto} />
                      )}
                      <label className="flex flex-col gap-1.5">
                        <span className="font-semibold">Audit / verification note (required)</span>
                        <textarea
                          className="field min-h-[80px] py-3"
                          maxLength={300}
                          placeholder="Record verification findings, beneficiary call summary, or escalation details..."
                          value={note}
                          onChange={(event) => setNote(event.target.value)}
                        />
                      </label>
                      <HoldButton
                        label={chosenMeta?.label ?? "Submit Action"}
                        icon="check"
                        disabled={busy || note.trim().length < 3}
                        onDone={() => void submitAction()}
                      />
                    </>
                  )}
                </section>
              )}
            </>
          );
        }}
      </LoadView>
    </OfficerScreen>
  );
}

function isWeak(row: QualityScoreRow): boolean {
  return row.quality_score < WEAK_SCORE || row.scale_drift_alert || row.digit_heaping_alert;
}

/** Copied numbers above this share mean the worker may be repeating old readings. */
const COPY_LIMIT = 5;

export function QualityPage() {
  const { t } = useTranslation("common");
  const { user_id } = usePrincipal();
  const [only, setOnly] = useState<"all" | "weak">("all");
  const [result, reload] = useLoad(user_id, () =>
    apiClient.get<QualityScoreRow[]>("/api/v1/quality/awc-scores"),
  );
  return (
    <OfficerScreen title={t("quality.title")} backTo="/home">
      <LoadView result={result} reload={reload}>
        {(rows) => {
          const weak = rows.filter(isWeak);
          const average = rows.length ? Math.round(rows.reduce((sum, row) => sum + row.quality_score, 0) / rows.length) : 0;
          const shown = (only === "all" ? rows : weak).slice().sort((a, b) => a.quality_score - b.quality_score);
          return (
            <>
              <div className="grid grid-cols-3 gap-2">
                <Stat value={rows.length} label={t("quality.centres")} tone="grey" />
                <Stat value={weak.length} label={t("quality.attention")} tone={weak.length ? "danger" : "ok"} />
                <Stat value={average} label={t("quality.average")} tone={average < WEAK_SCORE ? "danger" : "ok"} />
              </div>
              <Choices
                label={t("quality.show")}
                value={only}
                options={[
                  { value: "all", label: `${t("work.tab_all")} (${rows.length})` },
                  { value: "weak", label: `${t("sup.weak")} (${weak.length})` },
                ]}
                onChange={setOnly}
              />
              {shown.length === 0 && <Empty>{t("quality.all_good")}</Empty>}
              {shown.map((row) => {
                const score = Math.round(row.quality_score);
                const bad = isWeak(row);
                const problems = [
                  row.scale_drift_alert && "quality.fix_scale",
                  row.digit_heaping_alert && "quality.fix_round",
                  row.copy_paste_rate_pct > COPY_LIMIT && "quality.fix_copy",
                ].filter(Boolean) as string[];
                return (
                  <article key={row.awc_id} className={`card flex flex-col gap-3 border-l-4 p-4 ${bad ? "border-l-red-700" : "border-l-green-700"}`}>
                    <div className="flex items-center justify-between gap-3">
                      <span className="min-w-0">
                        <span className="block break-words text-lg font-bold">{row.awc_id}</span>
                        <Tag tone={bad ? "danger" : "ok"}>{t(bad ? "quality.attention_one" : "quality.good")}</Tag>
                      </span>
                      <span className={`text-3xl font-bold ${score < WEAK_SCORE ? "text-danger" : "text-ok"}`}>{score}</span>
                    </div>
                    <div className="h-2 overflow-hidden rounded-full bg-line" aria-hidden="true">
                      <div className={`h-full rounded-full ${score < WEAK_SCORE ? "bg-red-700" : "bg-green-700"}`} style={{ width: `${score}%` }} />
                    </div>
                    {problems.length > 0 && (
                      <ul className="flex flex-col gap-2">
                        {problems.map((key) => (
                          <li key={key} className="flex items-start gap-2 rounded-xl bg-red-50 p-3 text-sm font-semibold text-danger dark:bg-red-950">
                            <Icon name="warning" size={18} />
                            <span>{t(key)}</span>
                          </li>
                        ))}
                      </ul>
                    )}
                    <div className="grid grid-cols-3 gap-2 text-center">
                      <Mini value={row.trailing_30d_count} label={t("quality.measured30")} />
                      <Mini value={`${Math.round(row.valid_rate_pct)}%`} label={t("quality.right")} />
                      <Mini value={`${Math.round(row.digit_heaping_pct)}%`} label={t("quality.rounded")} />
                    </div>
                    <div className="grid grid-cols-2 gap-2">
                      <Link to={`/centre-visit/${encodeURIComponent(row.awc_id)}`} className={bad ? "btn-primary" : "btn-outline"}>
                        <Icon name="home" />
                        {t("quality.visit")}
                      </Link>
                      <Link to={`/centre-report/${encodeURIComponent(row.awc_id)}`} className="btn-outline">
                        <Icon name="calendar" />
                        {t("quality.report")}
                      </Link>
                    </div>
                  </article>
                );
              })}
            </>
          );
        }}
      </LoadView>
    </OfficerScreen>
  );
}

/** One summary number at the top of the quality page. */
function Stat({ value, label, tone }: { value: number; label: string; tone: "grey" | "ok" | "danger" }) {
  const colour = tone === "danger" ? "text-danger" : tone === "ok" ? "text-ok" : "text-ink";
  return (
    <div className="card flex flex-col items-center justify-center gap-0.5 p-3 text-center">
      <span className={`text-2xl font-bold ${colour}`}>{value}</span>
      <span className="text-xs font-semibold leading-tight text-muted">{label}</span>
    </div>
  );
}

/** A small number with its name, inside a centre card. */
function Mini({ value, label }: { value: ReactNode; label: string }) {
  return (
    <div className="rounded-xl bg-canvas p-2">
      <span className="block text-lg font-bold">{value}</span>
      <span className="block text-xs leading-tight text-muted">{label}</span>
    </div>
  );
}

const isNamed = (item: SplinkQueueItem) => item.view === "supervisor";

export function SameChildPage() {
  const { t } = useTranslation("common");
  const { user_id } = usePrincipal();
  const submit = useSubmit();
  const [asking, setAsking] = useState(false);
  const [run, setRun] = useState<SplinkRunResponse | null>(null);
  const [result, reload] = useLoad(user_id, () =>
    apiClient.get<SplinkQueueResponse>("/api/v1/splink/queue?status=PENDING"),
  );

  const find = () =>
    submit.run(async () => {
      setRun(await apiClient.post<SplinkRunResponse>("/api/v1/splink/run", { include_mother_child: true }));
      setAsking(false);
      reload();
    });

  return (
    <OfficerScreen title={t("same.title")} backTo="/home">
      <div className="flex items-center justify-between gap-2">
        <p className="text-muted">{t("same.sub")}</p>
      </div>
      {run && (
        <Notice tone="ok" icon="check">
          <p>{t("same.joined", { count: run.auto_merged_count })}</p>
          <p>{t("same.to_check", { count: run.queued_for_review_count })}</p>
        </Notice>
      )}
      <LoadView result={result} reload={reload}>
        {(data) => {
          const waiting = data.items.filter((item) => item.status === "PENDING");
          if (waiting.length === 0) return <Empty>{t("same.none")}</Empty>;
          return waiting.map((item) => (
            <Link
              key={item.review_id}
              to={`/same-child/${encodeURIComponent(item.review_id)}`}
              className="card flex min-h-[72px] items-center gap-3 px-4 py-3"
            >
              <span className="min-w-0 flex-1">
                <span className="mb-1 flex flex-wrap items-center gap-1.5">
                  <Tag tone="warn">{Math.round(item.match_probability * 100)}% match</Tag>
                  <span className="text-xs text-muted">{item.review_id}</span>
                </span>
                <span className="block break-words font-bold">
                  {item.view === "supervisor" && item.left_child_name
                    ? item.left_child_name
                    : item.left_pseudonym_id}
                </span>
                <span className="block text-sm font-normal text-muted">
                  {item.left_pseudonym_id} · {item.right_pseudonym_id}
                </span>
                {item.match_reasons && item.match_reasons.length > 0 && (
                  <span className="mt-1.5 flex flex-wrap gap-1">
                    {item.match_reasons.map((reason) => (
                      <span
                        key={reason}
                        className="rounded-full border border-amber-200 bg-amber-50 px-2 py-0.5 text-xs font-semibold text-amber-900"
                      >
                        {reason}
                      </span>
                    ))}
                  </span>
                )}
              </span>
              <Icon name="right" size={20} />
            </Link>
          ));
        }}
      </LoadView>
      <FieldError id="same-error">{submit.error}</FieldError>
      {asking ? (
        <AskBox
          text={t("same.find_ask")}
          yes={t("same.find")}
          busy={submit.busy}
          onYes={() => void find()}
          onNo={() => setAsking(false)}
        />
      ) : (
        <button type="button" className="btn-outline" onClick={() => setAsking(true)}>
          {t("same.find")}
        </button>
      )}
    </OfficerScreen>
  );
}

export function SameChildCheckPage() {
  const { t } = useTranslation("common");
  const { reviewId = "" } = useParams();
  const navigate = useNavigate();
  const toast = useToast();
  const submit = useSubmit();
  const [keep, setKeep] = useState<string | null>(null);
  const [asking, setAsking] = useState<"CONFIRMED_MERGE" | "KEPT_SEPARATE" | null>(null);
  const [result, reload] = useLoad(reviewId, () =>
    apiClient.get<SplinkQueueResponse>("/api/v1/splink/queue?status=PENDING"),
  );

  const decide = (decision: "CONFIRMED_MERGE" | "KEPT_SEPARATE") =>
    submit
      .run(async () => {
        await apiClient.post(`/api/v1/splink/${encodeURIComponent(reviewId)}/resolve`, {
          decision,
          canonical_pseudonym_id: decision === "CONFIRMED_MERGE" ? keep : null,
        });
        toast(t(decision === "CONFIRMED_MERGE" ? "same.done_joined" : "same.done_separate"));
        navigate("/same-child", { replace: true });
      })
      .then(() => setAsking(null));

  return (
    <OfficerScreen title={t("same.check")} backTo="/same-child">
      <LoadView result={result} reload={reload}>
        {(data) => {
          const item = data.items.find((entry) => entry.review_id === reviewId);
          if (!item || item.status !== "PENDING") return <Empty>{t("same.gone")}</Empty>;
          const leftScore = summaryScore(item.left_summary);
          const rightScore = summaryScore(item.right_summary);
          const recommendedSide =
            leftScore > rightScore ? "left" : rightScore > leftScore ? "right" : null;
          return (
            <>
              <SectionTitle>
                {t("same.alike", { percent: Math.round(item.match_probability * 100) })}
              </SectionTitle>
              {item.match_reasons && item.match_reasons.length > 0 && (
                <section className="card flex flex-col gap-2 p-4">
                  <p className="text-sm font-bold text-ink">Match reasons</p>
                  <ul className="flex flex-wrap gap-1.5">
                    {item.match_reasons.map((reason) => (
                      <li
                        key={reason}
                        className="rounded-full border border-amber-200 bg-amber-50 px-2.5 py-1 text-xs font-semibold text-amber-900"
                      >
                        {reason}
                      </li>
                    ))}
                  </ul>
                </section>
              )}
              <RecordCard
                item={item}
                side="left"
                keep={keep}
                recommended={recommendedSide === "left"}
                onKeep={setKeep}
              />
              <RecordCard
                item={item}
                side="right"
                keep={keep}
                recommended={recommendedSide === "right"}
                onKeep={setKeep}
              />
              {!isNamed(item) && <p className="text-muted">{t("same.no_names")}</p>}
              <FieldError id="decide-error">{submit.error}</FieldError>
              {asking ? (
                <AskBox
                  text={t(asking === "CONFIRMED_MERGE" ? "same.join_ask" : "same.separate_ask")}
                  yes={t(asking === "CONFIRMED_MERGE" ? "same.join" : "same.separate")}
                  busy={submit.busy}
                  onYes={() => void decide(asking)}
                  onNo={() => setAsking(null)}
                />
              ) : (
                <>
                  <button
                    type="button"
                    className="btn-primary"
                    onClick={() =>
                      keep ? setAsking("CONFIRMED_MERGE") : submit.setErrorKey("choose_record")
                    }
                  >
                    {t("same.join")}
                  </button>
                  <button type="button" className="btn-outline" onClick={() => setAsking("KEPT_SEPARATE")}>
                    {t("same.separate")}
                  </button>
                </>
              )}
            </>
          );
        }}
      </LoadView>
    </OfficerScreen>
  );
}

function summaryScore(summary?: SplinkRecordSummary | null): number {
  if (!summary) return 0;
  return (
    (summary.consent_verified ? 1000 : 0) +
    (summary.rch_linked ? 200 : 0) +
    (summary.measurement_count ?? 0) * 10 +
    (summary.handover_count ?? 0) * 5 +
    (summary.active_case_count ?? 0) * 2
  );
}

function formatMonthYear(iso?: string | null): string {
  if (!iso) return "—";
  const parsed = new Date(iso);
  if (Number.isNaN(parsed.getTime())) return "—";
  return new Intl.DateTimeFormat("en-IN", { month: "short", year: "numeric" }).format(parsed);
}

function formatDayMonthYear(iso?: string | null): string {
  if (!iso) return "—";
  const parsed = new Date(iso);
  if (Number.isNaN(parsed.getTime())) return "—";
  return new Intl.DateTimeFormat("en-IN", {
    day: "numeric",
    month: "short",
    year: "numeric",
  }).format(parsed);
}

function RecordCard({
  item,
  side,
  keep,
  recommended,
  onKeep,
}: {
  item: SplinkQueueItem;
  side: "left" | "right";
  keep: string | null;
  recommended: boolean;
  onKeep: (id: string) => void;
}) {
  const { t } = useTranslation("common");
  const dateText = useDateText();
  const id = item[`${side}_pseudonym_id`];
  const summary = item[`${side}_summary`];
  const awcLabel =
    summary?.awc_name && summary?.awc_id
      ? `${summary.awc_name} · ${summary.awc_id}`
      : summary?.awc_name ?? summary?.awc_id ?? "Block AWC record";
  const measCount = summary?.measurement_count ?? 0;
  const handoverCount = summary?.handover_count ?? 0;
  const activeCases = summary?.active_case_count ?? 0;
  const consentVerified = Boolean(summary?.consent_verified);
  const rchLinked = Boolean(summary?.rch_linked);
  const registeredText = formatMonthYear(summary?.registered_at);
  const lastVisitText = formatDayMonthYear(summary?.last_visit_at);

  return (
    <label
      className={`flex items-start gap-3 rounded-2xl border-2 bg-card p-4 transition-colors ${
        keep === id ? "border-brand-dark" : "border-line"
      }`}
    >
      <input
        type="radio"
        name="keep"
        className="mt-1 h-6 w-6 accent-[var(--brand-dark)]"
        checked={keep === id}
        onChange={() => onKeep(id)}
      />
      <span className="min-w-0 flex-1 space-y-2">
        <span className="flex flex-wrap items-center justify-between gap-2">
          <span className="font-bold">{t("same.keep")}</span>
          {recommended && (
            <span className="rounded-full bg-emerald-100 px-2.5 py-0.5 text-xs font-bold text-emerald-900">
              Recommended · More history
            </span>
          )}
        </span>
        <span className="block break-words text-sm font-semibold text-muted">{id}</span>
        <span className="block space-y-1.5 rounded-xl border border-line bg-surface p-2.5 text-xs">
          <span className="block text-ink">
            <span className="font-semibold text-muted">Centre:</span> {awcLabel}
          </span>
          <span className="flex flex-wrap items-center gap-1.5 text-ink">
            <span className="font-semibold text-muted">History:</span>
            <span>
              {measCount} measurements · {handoverCount} handovers
            </span>
            {activeCases > 0 && (
              <span className="rounded-full bg-amber-100 px-2 py-0.5 font-semibold text-amber-900">
                {activeCases} active case{activeCases === 1 ? "" : "s"}
              </span>
            )}
          </span>
          <span className="flex flex-wrap items-center gap-1.5">
            <span className="font-semibold text-muted">Status:</span>
            <span
              className={`rounded-full px-2 py-0.5 font-semibold ${
                consentVerified
                  ? "bg-emerald-100 text-emerald-900"
                  : "bg-amber-100 text-amber-900"
              }`}
            >
              {consentVerified ? "Consent verified" : "Consent pending"}
            </span>
            <span
              className={`rounded-full px-2 py-0.5 font-semibold ${
                rchLinked ? "bg-teal-100 text-teal-900" : "bg-slate-200 text-slate-700"
              }`}
            >
              {rchLinked ? "RCH Linked" : "AWC Only"}
            </span>
          </span>
          <span className="block text-ink">
            <span className="font-semibold text-muted">Timeline:</span> Registered {registeredText}{" "}
            · Last visit {lastVisitText}
          </span>
        </span>
        {item.view === "supervisor" && (
          <span className="block space-y-0.5 pt-1">
            <Row label={t("add.child_name")} value={item[`${side}_child_name`] ?? "—"} />
            <Row label={t("add.mother_name")} value={item[`${side}_mother_name`] ?? "—"} />
            <Row label={t("add.dob")} value={dateText(item[`${side}_dob`])} />
          </span>
        )}
      </span>
    </label>
  );
}

const MAX_UPLOAD = 10 * 1024 * 1024;

export function UploadPage() {
  const { t } = useTranslation("common");
  const { user_id } = usePrincipal();
  const dateText = useDateText();
  const submit = useSubmit();
  const [file, setFile] = useState<File | null>(null);
  const [receipt, setReceipt] = useState<IngestionReceipt | null>(null);
  const [result, reload] = useLoad(user_id, () =>
    apiClient.get<IngestionReceipt[]>("/api/v1/ingest/batches"),
  );

  const send = () => {
    if (!file) return submit.setErrorKey("choose_file");
    if (!/\.(csv|xlsx)$/i.test(file.name) || file.size === 0) return submit.setErrorKey("file_type");
    if (file.size > MAX_UPLOAD) return submit.setErrorKey("file_big");
    void submit.run(async () => {
      const form = new FormData();
      form.append("file", file);
      setReceipt(await apiClient.uploadFormData<IngestionReceipt>("/api/v1/ingest/poshan-csv", form));
      setFile(null);
      reload();
    });
  };

  return (
    <OfficerScreen title={t("upload.title")} backTo="/home">
      <section className="card flex flex-col gap-3 p-4">
        <p className="font-semibold">{t("upload.sub")}</p>
        <label className="flex min-h-[96px] cursor-pointer flex-col items-center justify-center gap-2 rounded-xl border-2 border-dashed border-muted p-3 text-center font-semibold focus-within:border-brand-dark">
          <Icon name="cloud" size={32} />
          <span className="max-w-full break-words">{file?.name ?? t("upload.choose")}</span>
          <input
            type="file"
            accept=".csv,.xlsx"
            className="sr-only"
            onChange={(event) => {
              setFile(event.target.files?.[0] ?? null);
              setReceipt(null);
              submit.setErrorKey(null);
              // The same file must be choosable again after an error.
              event.target.value = "";
            }}
          />
        </label>
        <FieldError id="upload-error">{submit.error}</FieldError>
        <button type="button" className="btn-primary" disabled={submit.busy} onClick={send}>
          {t(submit.busy ? "ui.loading" : "upload.send")}
        </button>
      </section>
      {receipt && (
        <section className="card p-4" role="status">
          <SectionTitle icon="check">{t("result.title")}</SectionTitle>
          <Row label={t("upload.rows")} value={receipt.total_rows} />
          <Row label={t("upload.new")} value={receipt.new_rows} />
          <Row label={t("upload.old")} value={receipt.skipped_duplicates} />
          <Row label={t("work.tab_remeasure")} value={receipt.routed_quality_guardian} />
          <Row label={t("work.tab_urgent")} value={receipt.routed_express_lane} />
          <Row label={t("upload.wrong")} value={receipt.row_errors.length} />
          {receipt.row_errors.slice(0, 5).map((row) => (
            <p key={row.row_index} className="text-sm text-danger">
              {t("upload.row", { row: row.row_index })}: {row.error}
            </p>
          ))}
        </section>
      )}
      <SectionTitle icon="cloud">{t("upload.past")}</SectionTitle>
      <LoadView result={result} reload={reload}>
        {(rows) => (
          <>
            {rows.length === 0 && <Empty>{t("consent.nothing")}</Empty>}
            {rows.slice(0, 10).map((row) => (
              <div key={row.batch_id} className="card flex flex-col gap-2 p-4">
                <span className="flex items-center justify-between gap-2">
                  <span className="min-w-0">
                    <span className="block font-bold">{dateText(row.created_at)}</span>
                    <span className="break-words text-xs text-muted">{row.batch_id}</span>
                  </span>
                  <span className="font-semibold">{t("upload.count", { count: row.total_rows })}</span>
                </span>
                <span className="flex flex-wrap gap-1.5">
                  <Tag tone="ok">{`${t("upload.new")}: ${row.new_rows}`}</Tag>
                  <Tag tone="grey">{`${t("upload.old")}: ${row.skipped_duplicates}`}</Tag>
                  {row.row_errors.length > 0 && <Tag tone="danger">{`${t("upload.wrong")}: ${row.row_errors.length}`}</Tag>}
                </span>
              </div>
            ))}
          </>
        )}
      </LoadView>
    </OfficerScreen>
  );
}

const STATUS_TONE: Record<HandoverStatus, Tone> = {
  PENDING_BENEFICIARY_ACK: "warn",
  PENDING_SYNC: "grey",
  VERIFIED_COMPLETED: "ok",
  FALLBACK_COMPLETED: "ok",
  FLAGGED_FOR_REVIEW: "danger",
  REJECTED: "danger",
  VERIFIED_BY_ASHA_COSIGN: "ok",
  DISPUTED: "danger",
  EXPIRED_UNCONFIRMED: "grey",
};

export function RationReportPage() {
  const { t } = useTranslation("common");
  const { user_id } = usePrincipal();
  const toast = useToast();
  const [searchParams] = useSearchParams();
  const dateText = useDateText();
  const initialStatus = (searchParams.get("status") ?? "") as HandoverStatus | "";
  const [status, setStatus] = useState<HandoverStatus | "">(initialStatus);
  const [openHandoverId, setOpenHandoverId] = useState<string | null>(null);
  const [handoverAction, setHandoverAction] = useState<RiskResolutionAction>("AUDIT_STOCK");
  const [handoverNote, setHandoverNote] = useState("");
  const [savedChecks, setSavedChecks] = useState<Record<string, RiskCheck>>(() => readRiskChecks());
  const [kpi, reloadKpi] = useLoad(user_id, () =>
    apiClient.get<HandoverKpiResponse>("/api/v1/handovers/kpi"),
  );
  const [list, reloadList] = useLoad(`${user_id}:${status}`, () =>
    apiClient.get<HandoverListResponse>(`/api/v1/handovers?limit=50${status ? `&status=${status}` : ""}`),
  );
  const [alertsRes, reloadAlerts] = useLoad(`${user_id}:fraud-alerts`, () =>
    phase3Client.listFraudAlerts("OPEN").catch(() => [] as FraudAlertItem[]),
  );
  const openAlerts = alertsRes.state === "ok" ? alertsRes.data : [];
  const [resolvingAlertId, setResolvingAlertId] = useState<string | null>(null);
  const [alertResolveNote, setAlertResolveNote] = useState("");
  const [alertAction, setAlertAction] = useState<RiskResolutionAction>("AUDIT_STOCK");

  const resolveOpenFraudAlert = async (alertId: string) => {
    const trimmed = alertResolveNote.trim();
    if (trimmed.length < 3) return;
    const label = RISK_RESOLUTION_ACTIONS.find((a) => a.value === alertAction)?.label ?? alertAction;
    await phase3Client.resolveFraudAlert(alertId, {
      resolution_how: "VERIFIED_IN_PERSON",
      resolution_note: `[${label}] ${trimmed}`,
    });
    setResolvingAlertId(null);
    setAlertResolveNote("");
    reloadAlerts();
    reloadKpi();
    toast(`${label} saved`);
  };

  const saveHandoverAction = async (handoverId: string) => {
    const trimmed = handoverNote.trim();
    if (trimmed.length < 3) return;
    const meta = RISK_RESOLUTION_ACTIONS.find((a) => a.value === handoverAction);
    const label = meta?.label ?? handoverAction;
    const matched = openAlerts.find((a) => a.handover_id === handoverId);
    if (matched) {
      await phase3Client
        .resolveFraudAlert(matched.alert_id, {
          resolution_how: "VERIFIED_IN_PERSON",
          resolution_note: `[${label}] ${trimmed}`,
        })
        .catch(() => null);
    }
    const next = {
      ...readRiskChecks(),
      [`handover:${handoverId}`]: {
        how: handoverAction,
        label,
        at: new Date().toISOString(),
        note: trimmed,
      },
    };
    if (!writeJson(RISK_KEY, next)) return;
    setSavedChecks(next);
    setOpenHandoverId(null);
    setHandoverNote("");
    toast(`${label} saved`);
  };

  return (
    <OfficerScreen title={t("report.title")} backTo="/home">
      <LoadView result={kpi} reload={reloadKpi}>
        {(data) => {
          const total = data.verified_deliveries + data.pending_ack + data.disputed + data.expired_unconfirmed;
          const pct = total ? Math.round((data.verified_deliveries / total) * 100) : 0;
          const filters: Array<{ value: HandoverStatus | ""; label: string; count?: number; tone?: string }> = [
            { value: "", label: t("work.tab_all") },
            { value: "PENDING_BENEFICIARY_ACK", label: t("work.waiting"), count: data.pending_ack, tone: "text-warn" },
            { value: "DISPUTED", label: t("ration.DISPUTED"), count: data.disputed, tone: "text-danger" },
            { value: "EXPIRED_UNCONFIRMED", label: t("ration.EXPIRED_UNCONFIRMED"), count: data.expired_unconfirmed },
            { value: "FLAGGED_FOR_REVIEW", label: t("ration.FLAGGED_FOR_REVIEW"), count: data.flagged_for_review_count ?? 0, tone: "text-danger" },
          ];
          return (
          <>
            {data.no_qr_anomaly_alert && (
              <Notice tone="danger" icon="warning">
                {t("ration.no_qr_anomaly")}
              </Notice>
            )}
            <section className="card flex flex-col gap-2 p-4">
              <span className="flex items-baseline justify-between gap-2">
                <span className="font-semibold">{t("report.confirmed_of", { done: data.verified_deliveries, total })}</span>
                <span className="text-2xl font-bold text-ok">{pct}%</span>
              </span>
              <span className="h-3 overflow-hidden rounded-full bg-line">
                <span className="block h-full rounded-full bg-green-700" style={{ width: `${pct}%` }} />
              </span>
            </section>
            <div className="flex gap-2 overflow-x-auto pb-1" role="group" aria-label={t("quality.show")}>
              {filters.map((item) => (
                <button
                  key={item.value || "all"}
                  type="button"
                  aria-pressed={status === item.value}
                  className={`flex min-h-[44px] shrink-0 items-center gap-1.5 rounded-full border-2 px-4 font-semibold ${
                    status === item.value ? "border-brand-dark bg-brand-dark text-white" : "border-line bg-card"
                  }`}
                  onClick={() => setStatus(item.value)}
                >
                  {item.label}
                  {item.count !== undefined && (
                    <span className={`font-bold ${status === item.value ? "" : item.count ? item.tone ?? "" : "text-muted"}`}>{item.count}</span>
                  )}
                </button>
              ))}
            </div>
            <SectionTitle icon="warning">{t("risk.title")}</SectionTitle>
            {(data.anti_collusion_indicators ?? []).length === 0 ? (
              <Notice tone="ok" icon="check">
                {t("risk.none")}
              </Notice>
            ) : (
              (data.anti_collusion_indicators ?? []).map((item) => {
                const key = riskKey(item);
                const done = savedChecks[key];
                return (
                  <Link
                    key={key}
                    to={`/risk/${encodeURIComponent(key)}`}
                    className={`card flex flex-col gap-1 border-l-4 p-3 ${done ? "border-l-green-700" : item.severity === "HIGH" ? "border-l-red-700" : "border-l-amber-500"}`}
                  >
                    <span className="flex items-center justify-between gap-2">
                      <span className="font-bold">{t(`risk.${item.indicator}`)}</span>
                      {done ? (
                        <Tag tone="ok">{done.label ?? "Action recorded"}</Tag>
                      ) : (
                        <Tag tone={item.severity === "HIGH" ? "danger" : "warn"}>{t(`risk.${item.severity}`)}</Tag>
                      )}
                    </span>
                    {item.subject_id && <span className="break-words text-sm text-muted">{item.subject_id}</span>}
                    <span className="flex items-center justify-between gap-2 text-sm font-semibold">
                      {t(`risk.act_${item.action}`, { defaultValue: item.action })}
                      <Icon name="right" size={18} />
                    </span>
                  </Link>
                );
              })
            )}
            {(status === "FLAGGED_FOR_REVIEW" || openAlerts.length > 0) && (
              <section className="flex flex-col gap-2">
                <SectionTitle icon="warning">Open Fraud Alerts ({openAlerts.length})</SectionTitle>
                {openAlerts.length === 0 ? (
                  <Notice tone="ok" icon="check">No open fraud alerts remaining.</Notice>
                ) : (
                  openAlerts.map((alert) => {
                    const expanded = resolvingAlertId === alert.alert_id;
                    return (
                      <article key={alert.alert_id} className="card flex flex-col gap-2 border-l-4 border-l-red-700 p-3">
                        <div className="flex items-center justify-between gap-2">
                          <span className="font-bold text-ink">{alert.awc_id} · {alert.indicator_code.replace(/_/g, " ")}</span>
                          <Tag tone={alert.severity === "HIGH" ? "danger" : "warn"}>{alert.severity}</Tag>
                        </div>
                        <p className="text-xs text-muted">
                          Alert {alert.alert_id} · {alert.pseudonym_id} · {dateText(alert.created_at)}
                        </p>
                        {!expanded ? (
                          <button
                            type="button"
                            className="btn-outline text-sm"
                            onClick={() => {
                              setResolvingAlertId(alert.alert_id);
                              setAlertResolveNote("");
                              setAlertAction("AUDIT_STOCK");
                            }}
                          >
                            Verify &amp; Resolve
                          </button>
                        ) : (
                          <div className="flex flex-col gap-2">
                            <label className="flex flex-col gap-1 text-xs font-semibold">
                              <span>Audit Outcome (Completed Before Closing)</span>
                              <select
                                className="field text-sm"
                                value={alertAction}
                                onChange={(e) => setAlertAction(e.target.value as RiskResolutionAction)}
                              >
                                {RISK_RESOLUTION_ACTIONS.map((opt) => (
                                  <option key={opt.value} value={opt.value}>
                                    {opt.label}
                                  </option>
                                ))}
                              </select>
                            </label>
                            <input
                              type="text"
                              className="field text-sm"
                              placeholder="Verification note (min 3 chars)..."
                              value={alertResolveNote}
                              onChange={(e) => setAlertResolveNote(e.target.value)}
                            />
                            <div className="flex gap-2">
                              <button type="button" className="btn-outline flex-1 text-sm" onClick={() => setResolvingAlertId(null)}>
                                Cancel
                              </button>
                              <button
                                type="button"
                                className="btn-primary flex-1 text-sm"
                                disabled={alertResolveNote.trim().length < 3}
                                onClick={() => void resolveOpenFraudAlert(alert.alert_id)}
                              >
                                Resolve Alert
                              </button>
                            </div>
                          </div>
                        )}
                      </article>
                    );
                  })
                )}
              </section>
            )}
          </>
          );
        }}
      </LoadView>
      <SectionTitle>{t(status ? `ration.${status}` : "ration.list")}</SectionTitle>
      <LoadView result={list} reload={reloadList}>
        {(data) => (
          <>
            {data.items.length === 0 && <Empty>{t("ration.none")}</Empty>}
            {data.items.map((item) => {
              const isDiscrepancy = item.status === "DISPUTED" || item.status === "FLAGGED_FOR_REVIEW";
              const resolved = savedChecks[`handover:${item.handover_id}`];
              const expanded = openHandoverId === item.handover_id;
              return (
              <div key={item.handover_id} className="card flex min-h-[68px] flex-wrap items-center gap-2 px-4 py-2">
                <span className="min-w-0 flex-1">
                  <span className="block break-words font-bold">{item.awc_id}</span>
                  <span className="text-sm text-muted">
                    {item.pseudonym_id} · {dateText(item.initiated_at)}
                  </span>
                </span>
                {!item.child_qr_present && <Tag tone="warn">{t("ration.no_qr_tag")}</Tag>}
                <Tag tone={STATUS_TONE[item.status]}>{t(`ration.${item.status}`)}</Tag>
                <span className="basis-full">
                  <RecordBadges item={item} />
                </span>
                {isDiscrepancy && (
                  <div className="basis-full border-t border-line pt-2">
                    {resolved ? (
                      <p className="text-xs font-semibold text-ok">
                        {resolved.label ?? "Resolved"}: {resolved.note}
                      </p>
                    ) : !expanded ? (
                      <button
                        type="button"
                        className="btn-outline w-full text-sm"
                        onClick={() => {
                          setOpenHandoverId(item.handover_id);
                          setHandoverAction("AUDIT_STOCK");
                          setHandoverNote("");
                        }}
                      >
                        Resolve Discrepancy
                      </button>
                    ) : (
                      <div className="flex flex-col gap-2">
                        <label className="flex flex-col gap-1 text-xs font-semibold">
                          <span>Audit Outcome (Completed Before Closing)</span>
                          <select
                            className="field text-sm"
                            value={handoverAction}
                            onChange={(e) => setHandoverAction(e.target.value as RiskResolutionAction)}
                          >
                            {RISK_RESOLUTION_ACTIONS.map((opt) => (
                              <option key={opt.value} value={opt.value}>
                                {opt.label}
                              </option>
                            ))}
                          </select>
                        </label>
                        <input
                          type="text"
                          className="field text-sm"
                          placeholder="Audit note (required, min 3 chars)..."
                          value={handoverNote}
                          onChange={(e) => setHandoverNote(e.target.value)}
                        />
                        <div className="flex gap-2">
                          <button
                            type="button"
                            className="btn-outline flex-1 text-sm"
                            onClick={() => setOpenHandoverId(null)}
                          >
                            Cancel
                          </button>
                          <button
                            type="button"
                            className="btn-primary flex-1 text-sm"
                            disabled={handoverNote.trim().length < 3}
                            onClick={() => void saveHandoverAction(item.handover_id)}
                          >
                            Save Action
                          </button>
                        </div>
                      </div>
                    )}
                  </div>
                )}
              </div>
              );
            })}
          </>
        )}
      </LoadView>
    </OfficerScreen>
  );
}
