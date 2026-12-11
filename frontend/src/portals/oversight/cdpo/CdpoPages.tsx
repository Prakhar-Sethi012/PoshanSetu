import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";
import { apiClient } from "../../../api/client";
import { getAccountabilityKpis, getCdpoBlockSummary, listCdpoAwcs } from "../../../api/phase4Client";
import { phase3Client } from "../../../api/phase3Client";
import type { AwcDirectoryItem } from "../../../api/phase4Types";
import type { StockItemType, StockSummaryResponse } from "../../../api/phase3Types";
import type {
  BlockSupplyForecast,
  BlockTriageStateResponse,
  CaseListResponse,
  HandoverKpiResponse,
  PhcInboxResponse,
  SupplyItemSnapshot,
  SuppressedCount,
  SuppressedSupplyForecastRow,
} from "../../../api/types";
import { usePrincipal } from "../../../core/auth/AuthContext";
import { AskBox, Notice, Row, Tag } from "../../../core/ui/forms";
import { FieldError, SectionTitle, Empty } from "../../../core/ui/layout";
import { LoadView, useLoad, useSubmit } from "../../../core/ui/request";
import { Icon, type IconName } from "../../../core/ui/Icon";
import { useToast } from "../../../core/ui/Toast";
import { MenuRow, OfficerScreen, Tile } from "../shared";

const STOCK_DISPLAY_NAMES: Record<string, string> = {
  RUTF: "RUTF sachets",
  IFA: "IFA tablets",
  THR: "THR packets",
  F75_F100: "Hospital milk packets (F-75, F-100)",
  ORS_ZINC: "ORS + Zinc kits",
};

const STOCK_MIN_THRESHOLDS: Record<string, number> = {
  RUTF: 20,
  IFA: 50,
  THR: 15,
  F75_F100: 10,
  ORS_ZINC: 25,
};

export function CdpoHome() {
  const { t } = useTranslation("common");
  const { user_id } = usePrincipal();
  const [govOpen, setGovOpen] = useState(false);
  const [result, reload] = useLoad(user_id, async () => {
    const month = new Date().toISOString().slice(0, 7);
    const [inbox, kpi, summary, accountability, cases] = await Promise.all([
      apiClient.get<PhcInboxResponse>("/api/v1/phc/inbox"),
      apiClient.get<HandoverKpiResponse>("/api/v1/handovers/kpi"),
      getCdpoBlockSummary(month),
      getAccountabilityKpis(30),
      apiClient.get<CaseListResponse>("/api/v1/cases?limit=200").catch(
        () => ({ items: [], total: 0, limit: 200, offset: 0 }) as CaseListResponse,
      ),
    ]);
    return { inbox, kpi, summary, accountability, cases };
  });
  return (
    <OfficerScreen title={t("app_name")}>
      <LoadView result={result} reload={reload}>
        {({ inbox, kpi, summary, accountability, cases }) => {
          const totalStaff = summary.active_aww + summary.active_asha + summary.active_supervisors;
          const totalOpenGov =
            summary.open_sam_nrc_cases + summary.open_fraud_alerts + summary.open_grievances;
          const casesHandled =
            cases.items.length > 0
              ? cases.items.filter(
                  (c) => c.acknowledged_at !== null || c.status.startsWith("CLOSED_"),
                ).length
              : accountability.acknowledged_count;
          const openIssueRows = [
            {
              label: `Open SAM/NRC Cases (${summary.open_sam_nrc_cases})`,
              value: summary.open_sam_nrc_cases,
              to: "/inbox?bucket=sam_nrc",
              tone: summary.open_sam_nrc_cases > 0 ? ("danger" as const) : ("ok" as const),
            },
            {
              label: `Open Fraud Alerts (${summary.open_fraud_alerts})`,
              value: summary.open_fraud_alerts,
              to: "/ration-report?status=FLAGGED_FOR_REVIEW",
              tone: summary.open_fraud_alerts > 0 ? ("danger" as const) : ("ok" as const),
            },
            {
              label: `Open Grievances (${summary.open_grievances})`,
              value: summary.open_grievances,
              to: "/watch?section=grievances",
              tone: summary.open_grievances > 0 ? ("warn" as const) : ("ok" as const),
            },
          ];
          const monthParam = new Date().toISOString().slice(0, 7);
          const directoryOpRows = [
            {
              label: `AWC Directory (${summary.active_awcs})`,
              subtitle: "Register, assign & manage centres",
              value: summary.active_awcs,
              to: "/staff?tab=awcs",
              tone: "grey" as const,
            },
            {
              label: `Staff Directory (${totalStaff})`,
              subtitle: "Manage AWW, ASHA & supervisors",
              value: totalStaff,
              to: "/staff?tab=staff",
              tone: "grey" as const,
            },
            {
              label: `Pending PLI Incentives (${summary.pending_pli_incentives})`,
              subtitle: null as string | null,
              value: summary.pending_pli_incentives,
              to: `/rewards?status=PENDING&month=${encodeURIComponent(monthParam)}`,
              tone: summary.pending_pli_incentives > 0 ? ("warn" as const) : ("ok" as const),
            },
            {
              label: `Recent Watch Actions (${summary.recent_watch_actions})`,
              subtitle: null as string | null,
              value: summary.recent_watch_actions,
              to: "/watch?days=30",
              tone: "grey" as const,
            },
          ];
          const todayCount = inbox.same_day_overflow.length + inbox.routine_referrals.length;
          return (
            <>
              <section className="card flex flex-col gap-2.5 p-4">
                <div className="flex items-center justify-between gap-2">
                  <h2 className="font-bold">Accountability KPIs · {accountability.window_days}d</h2>
                  <Tag tone="ok">{casesHandled} Cases handled</Tag>
                </div>
                <div className="grid grid-cols-2 gap-2">
                  <div className="rounded-xl border border-line bg-surface p-2.5">
                    <p className="text-xs font-semibold text-muted">Alert Ack Rate</p>
                    <p className="text-lg font-bold">{accountability.ack_rate_pct}%</p>
                    <p className="text-xs text-muted">
                      {accountability.acknowledged_count} / {accountability.total_cases}
                    </p>
                  </div>
                  <div className="rounded-xl border border-line bg-surface p-2.5">
                    <p className="text-xs font-semibold text-muted">Time to Action</p>
                    <p className="text-lg font-bold">{accountability.median_time_to_action_hours}h</p>
                    <p className="text-xs text-muted">
                      avg {accountability.avg_time_to_action_hours}h
                    </p>
                  </div>
                  <div className="rounded-xl border border-line bg-surface p-2.5">
                    <p className="text-xs font-semibold text-muted">Referral Arrival</p>
                    <p className="text-lg font-bold">{accountability.referral_arrival_rate_pct}%</p>
                    <p className="text-xs text-muted">
                      {accountability.arrivals_verified} / {accountability.referred_total}
                    </p>
                  </div>
                  <div className="rounded-xl border border-line bg-surface p-2.5">
                    <p className="text-xs font-semibold text-muted">SLA Compliance</p>
                    <p className="text-lg font-bold">{accountability.sla_escalation_compliance_pct}%</p>
                    <p className="text-xs text-muted">
                      {accountability.overdue_unacted_count} overdue
                    </p>
                  </div>
                </div>
              </section>
              <section className="card flex flex-col gap-2.5 p-4">
                <button
                  type="button"
                  aria-expanded={govOpen}
                  className="flex w-full items-center justify-between gap-2 text-left"
                  onClick={() => setGovOpen(!govOpen)}
                >
                  <span className="min-w-0">
                    <span className="block font-bold">
                      Block governance · {new Date().toISOString().slice(0, 7)}
                    </span>
                    <span className="block text-xs text-muted">
                      {summary.active_awcs} AWCs · {totalStaff} staff
                    </span>
                  </span>
                  <span className="flex items-center gap-2 shrink-0">
                    <Tag tone={totalOpenGov > 0 ? "warn" : "ok"}>{totalOpenGov} open</Tag>
                    <Icon name={govOpen ? "down" : "right"} size={20} />
                  </span>
                </button>
                {govOpen && (
                  <div className="flex flex-col gap-3 border-t border-line pt-3">
                    <div>
                      <p className="mb-1 text-xs font-bold uppercase tracking-wide text-muted">
                        Open Issues ({totalOpenGov})
                      </p>
                      <div className="flex flex-col divide-y divide-line">
                        {openIssueRows.map((row) => (
                          <Link
                            key={row.label}
                            to={row.to}
                            className="flex min-h-[44px] items-center justify-between gap-2 py-2 transition-colors hover:bg-surface"
                          >
                            <span className="font-semibold text-ink">{row.label}</span>
                            <span className="flex items-center gap-2">
                              <Tag tone={row.tone}>{row.value}</Tag>
                              <Icon name="right" size={18} />
                            </span>
                          </Link>
                        ))}
                      </div>
                    </div>
                    <div>
                      <p className="mb-1 text-xs font-bold uppercase tracking-wide text-muted">
                        Directory &amp; Operations
                      </p>
                      <div className="flex flex-col divide-y divide-line">
                        {directoryOpRows.map((row) => (
                          <Link
                            key={row.label}
                            to={row.to}
                            className="flex min-h-[44px] items-center justify-between gap-2 py-2 transition-colors hover:bg-surface"
                          >
                            <span className="min-w-0">
                              <span className="block font-semibold text-ink">{row.label}</span>
                              {row.subtitle && (
                                <span className="block text-xs text-muted">{row.subtitle}</span>
                              )}
                            </span>
                            <span className="flex shrink-0 items-center gap-2">
                              <Tag tone={row.tone}>{row.value}</Tag>
                              <Icon name="right" size={18} />
                            </span>
                          </Link>
                        ))}
                      </div>
                    </div>
                  </div>
                )}
              </section>
              <div className="flex flex-col gap-2">
                <Link
                  to="/inbox?bucket=urgent"
                  className="flex items-center justify-between gap-3 rounded-2xl border border-danger/30 bg-danger-soft px-3.5 py-2.5 text-danger transition-transform active:scale-[0.99]"
                >
                  <span className="min-w-0">
                    <span className="block font-bold leading-tight">{t("work.tab_urgent")}</span>
                    <span className="block text-xs opacity-85">Express Lane · 2h doctor SLA</span>
                  </span>
                  <span className="flex shrink-0 items-center gap-2">
                    <span className="text-2xl font-bold leading-none">{inbox.express_lane.length}</span>
                    <Icon name="right" size={18} />
                  </span>
                </Link>
                <Link
                  to="/inbox?bucket=today"
                  className="flex items-center justify-between gap-3 rounded-2xl border border-warn/30 bg-warn-soft px-3.5 py-2.5 text-warn transition-transform active:scale-[0.99]"
                >
                  <span className="min-w-0">
                    <span className="block font-bold leading-tight">{t("inbox.today")}</span>
                    <span className="block text-xs opacity-85">Same-day check · 4–12h SLA</span>
                  </span>
                  <span className="flex shrink-0 items-center gap-2">
                    <span className="text-2xl font-bold leading-none">{todayCount}</span>
                    <Icon name="right" size={18} />
                  </span>
                </Link>
                <Link
                  to="/ration-report?status=DISPUTED"
                  className="flex items-center justify-between gap-3 rounded-2xl border border-danger/30 bg-danger-soft px-3.5 py-2.5 text-danger transition-transform active:scale-[0.99]"
                >
                  <span className="min-w-0">
                    <span className="block font-bold leading-tight">{t("ration.DISPUTED")}</span>
                    <span className="block text-xs opacity-85">Unconfirmed THR/RUTF handovers</span>
                  </span>
                  <span className="flex shrink-0 items-center gap-2">
                    <span className="text-2xl font-bold leading-none">{kpi.disputed}</span>
                    <Icon name="right" size={18} />
                  </span>
                </Link>
              </div>
              <MenuRow to="/inbox" icon="warning" label={t("inbox.title")} badge={inbox.express_lane.length} />
              <MenuRow to="/quality" icon="scale" label={t("quality.title")} />
              <MenuRow to="/same-child" icon="people" label={t("same.title")} />
              <MenuRow to="/ration-report" icon="box" label={t("report.title")} />
              <MenuRow to="/upload" icon="cloud" label={t("upload.title")} />
              <MenuRow to="/stock" icon="list" label={t("stock.title")} />
              <MenuRow to="/records" icon="shield" label={t("records.title")} />
              <MenuRow to="/summary" icon="list" label={t("cdpo.summary")} />
              <MenuRow to="/field-visit" icon="check" label={t("cdpo.visit")} />
              <MenuRow to="/visit-logs" icon="calendar" label={t("cdpo.logs")} />
              <MenuRow to="/rewards" icon="heart" label={t("cdpo.rewards")} />
              <MenuRow to="/staff" icon="people" label={t("cdpo.staff")} />
              <AlertControls
                batchOn={inbox.batch_triage_active}
                shadowUntil={inbox.shadow_mode_until ?? null}
                shadowActive={Boolean(inbox.shadow_mode_active)}
                onUpdated={reload}
              />
            </>
          );
        }}
      </LoadView>
    </OfficerScreen>
  );
}

type Choice = { kind: "quiet" | "batch"; on: boolean };

function AlertControls({
  batchOn,
  shadowUntil,
  shadowActive,
  onUpdated,
}: {
  batchOn: boolean;
  shadowUntil: string | null;
  shadowActive: boolean;
  onUpdated: () => void;
}) {
  const { t } = useTranslation("common");
  const { block_id } = usePrincipal();
  const toast = useToast();
  const submit = useSubmit();
  const [asking, setAsking] = useState<Choice | null>(null);
  const [reason, setReason] = useState("");
  const [reasonErr, setReasonErr] = useState("");
  const [state, setState] = useState<BlockTriageStateResponse | null>(null);

  const effectiveShadowUntil = state !== null ? state.shadow_mode_until : shadowUntil;
  const isQuietOn = Boolean(
    effectiveShadowUntil ? new Date(effectiveShadowUntil).getTime() > Date.now() : state === null && shadowActive,
  );
  const quietDaysLeft = effectiveShadowUntil
    ? Math.max(1, Math.ceil((new Date(effectiveShadowUntil).getTime() - Date.now()) / 86_400_000))
    : 14;

  const isBatchOn = state !== null ? state.batch_triage_active : batchOn;
  const effectiveBatchExpires = state?.batch_triage_expires_at ?? null;
  const batchHoursLeft = effectiveBatchExpires
    ? Math.max(1, Math.ceil((new Date(effectiveBatchExpires).getTime() - Date.now()) / 3_600_000))
    : 24;

  const cleanReason = reason.trim();
  const reasonValid = cleanReason.replace(/\s+/g, "").length >= 5;

  const openPrompt = (choice: Choice) => {
    setReason("");
    setReasonErr("");
    setAsking(choice);
  };

  const apply = ({ kind, on }: Choice) => {
    if (on && !reasonValid) {
      setReasonErr("Enter a 1-line reason with at least 5 characters.");
      return;
    }
    setReasonErr("");
    void submit
      .run(async () => {
        setState(
          kind === "quiet"
            ? await apiClient.post<BlockTriageStateResponse>("/api/v1/cdpo/shadow-mode", {
                block_id,
                enabled: on,
                duration_days: 14,
                ...(on ? { reason: cleanReason } : {}),
              })
            : await apiClient.post<BlockTriageStateResponse>("/api/v1/cdpo/batch-triage", {
                block_id,
                active: on,
                duration_hours: 24,
                ...(on ? { reason: cleanReason } : {}),
              }),
        );
        toast(on ? "Updated with governance reason" : "Turned off");
        setAsking(null);
        setReason("");
        onUpdated();
      });
  };

  return (
    <>
      <SectionTitle icon="warning">{t("alerts.title")}</SectionTitle>
      <section className="card flex flex-col gap-3 p-4">
        <div className="flex items-center justify-between gap-2">
          <p className="font-bold">{t("alerts.quiet")}</p>
          <Tag tone={isQuietOn ? "warn" : "grey"}>
            {isQuietOn ? `${t("alerts.on")} · ${quietDaysLeft}d left` : t("alerts.off")}
          </Tag>
        </div>
        <p className="text-sm text-muted">{t("alerts.quiet_sub")}</p>
        {state?.reason && isQuietOn && (
          <p className="rounded-lg bg-surface px-3 py-1.5 text-xs text-muted">
            Reason: <span className="font-semibold text-ink">{state.reason}</span>
          </p>
        )}
        <button
          type="button"
          className="btn-outline"
          onClick={() => openPrompt({ kind: "quiet", on: !isQuietOn })}
        >
          {t(isQuietOn ? "alerts.turn_off" : "alerts.turn_on")}
        </button>
      </section>
      <section className="card flex flex-col gap-3 p-4">
        <div className="flex items-center justify-between gap-2">
          <p className="font-bold">{t("alerts.batch")}</p>
          <Tag tone={isBatchOn ? "warn" : "grey"}>
            {isBatchOn ? `${t("alerts.on")} · ${batchHoursLeft}h left` : t("alerts.off")}
          </Tag>
        </div>
        <p className="text-sm text-muted">{t("alerts.batch_sub")}</p>
        {state?.reason && isBatchOn && (
          <p className="rounded-lg bg-surface px-3 py-1.5 text-xs text-muted">
            Reason: <span className="font-semibold text-ink">{state.reason}</span>
          </p>
        )}
        <button
          type="button"
          className="btn-outline"
          onClick={() => openPrompt({ kind: "batch", on: !isBatchOn })}
        >
          {t(isBatchOn ? "alerts.turn_off" : "alerts.turn_on")}
        </button>
      </section>
      <FieldError id="alerts-error">{submit.error}</FieldError>
      {asking && (
        asking.on ? (
          <div className="fixed inset-0 z-50 flex items-end justify-center bg-black/50 p-3 sm:items-center" role="dialog" aria-modal="true">
            <div className="card w-full max-w-md space-y-3 p-4">
              <h3 className="text-lg font-bold">
                {t(asking.kind === "quiet" ? "alerts.quiet" : "alerts.batch")} — {t("alerts.turn_on")}
              </h3>
              <p className="text-sm text-muted">
                Provide a mandatory governance reason (logged to the audit trail, min 5 characters).
              </p>
              <input
                type="text"
                className="field"
                placeholder="e.g., Diarrhea camp in Sector 2"
                maxLength={240}
                value={reason}
                onChange={(e) => {
                  setReason(e.target.value);
                  setReasonErr("");
                }}
              />
              {reasonErr && <p role="alert" className="text-sm font-semibold text-danger">{reasonErr}</p>}
              <div className="grid grid-cols-2 gap-2">
                <button
                  type="button"
                  className="btn-outline"
                  disabled={submit.busy}
                  onClick={() => setAsking(null)}
                >
                  {t("ui.cancel")}
                </button>
                <button
                  type="button"
                  className="btn-primary"
                  disabled={submit.busy || !reasonValid}
                  onClick={() => void apply(asking)}
                >
                  {t(submit.busy ? "ui.loading" : "alerts.turn_on")}
                </button>
              </div>
            </div>
          </div>
        ) : (
          <AskBox
            text={`${t(asking.kind === "quiet" ? "alerts.quiet" : "alerts.batch")}: ${t("alerts.turn_off")}?`}
            yes={t("alerts.turn_off")}
            busy={submit.busy}
            onYes={() => void apply(asking)}
            onNo={() => setAsking(null)}
          />
        )
      )}
    </>
  );
}

type Forecast = BlockSupplyForecast | SuppressedSupplyForecastRow;

function resolveRowItems(
  row: Forecast,
  summary: StockSummaryResponse | null,
  useLiveSummary: boolean,
): SupplyItemSnapshot[] {
  const baseItems: SupplyItemSnapshot[] =
    row.items && row.items.length > 0
      ? row.items
      : [
          {
            item_code: "RUTF",
            display_name: STOCK_DISPLAY_NAMES.RUTF,
            in_stock: typeof row.current_rutf_stock === "number" ? row.current_rutf_stock : 0,
            min_threshold: STOCK_MIN_THRESHOLDS.RUTF,
            target_stock: row.rutf_sachets_30d,
            on_order_qty: 0,
            recommended_order_qty:
              typeof row.rutf_sachets_30d === "number"
                ? Math.max(0, row.rutf_sachets_30d - (typeof row.current_rutf_stock === "number" ? row.current_rutf_stock : 0))
                : "<5",
            is_low_stock:
              (typeof row.current_rutf_stock === "number" ? row.current_rutf_stock : 0) < STOCK_MIN_THRESHOLDS.RUTF,
          },
          {
            item_code: "IFA",
            display_name: STOCK_DISPLAY_NAMES.IFA,
            in_stock: typeof row.current_ifa_stock === "number" ? row.current_ifa_stock : 0,
            min_threshold: STOCK_MIN_THRESHOLDS.IFA,
            target_stock: row.ifa_tablets_30d,
            on_order_qty: 0,
            recommended_order_qty:
              typeof row.ifa_tablets_30d === "number"
                ? Math.max(0, row.ifa_tablets_30d - (typeof row.current_ifa_stock === "number" ? row.current_ifa_stock : 0))
                : "<5",
            is_low_stock:
              (typeof row.current_ifa_stock === "number" ? row.current_ifa_stock : 0) < STOCK_MIN_THRESHOLDS.IFA,
          },
          {
            item_code: "F75_F100",
            display_name: STOCK_DISPLAY_NAMES.F75_F100,
            in_stock: 0,
            min_threshold: STOCK_MIN_THRESHOLDS.F75_F100,
            target_stock: row.f75_f100_packets_30d,
            on_order_qty: 0,
            recommended_order_qty: row.f75_f100_packets_30d,
            is_low_stock: true,
          },
          {
            item_code: "ORS_ZINC",
            display_name: STOCK_DISPLAY_NAMES.ORS_ZINC,
            in_stock: 0,
            min_threshold: STOCK_MIN_THRESHOLDS.ORS_ZINC,
            target_stock: typeof row.weekly_ors_zinc_kits === "number" ? row.weekly_ors_zinc_kits * 4 : "<5",
            on_order_qty: 0,
            recommended_order_qty: typeof row.weekly_ors_zinc_kits === "number" ? row.weekly_ors_zinc_kits * 4 : "<5",
            is_low_stock: true,
          },
        ];

  return baseItems.map((snap) => {
    const inStock =
      useLiveSummary && summary && summary.balances[snap.item_code] !== undefined
        ? summary.balances[snap.item_code]
        : snap.in_stock;
    const onOrder =
      useLiveSummary && summary
        ? summary.open_orders
            .filter((o) => o.item_type === snap.item_code)
            .reduce((sum, o) => sum + Math.max(0, o.requested_qty - o.received_qty), 0)
        : snap.on_order_qty;
    const minThresh = snap.min_threshold ?? (STOCK_MIN_THRESHOLDS[snap.item_code] ?? 20);
    const recommended =
      typeof snap.target_stock === "number"
        ? Math.max(0, snap.target_stock - inStock - onOrder)
        : snap.recommended_order_qty;
    return {
      ...snap,
      display_name:
        snap.item_code === "F75_F100"
          ? STOCK_DISPLAY_NAMES.F75_F100
          : snap.display_name || STOCK_DISPLAY_NAMES[snap.item_code] || snap.item_code,
      in_stock: inStock,
      min_threshold: minThresh,
      on_order_qty: onOrder,
      recommended_order_qty: recommended,
      is_low_stock: inStock < minThresh,
    };
  });
}

export function StockPage() {
  const { t } = useTranslation("common");
  const { role, user_id } = usePrincipal();
  const [awcs, setAwcs] = useState<AwcDirectoryItem[]>([]);
  const [selectedAwc, setSelectedAwc] = useState("");
  useEffect(() => {
    if (role !== "CDPO") return;
    void listCdpoAwcs().then(setAwcs).catch(() => setAwcs([]));
  }, [role]);
  const forecastBase =
    role === "SUPERVISOR" ? "/api/v1/analytics/supply-forecast" : "/api/v1/analytics/supply-forecast/suppressed";
  const url = selectedAwc
    ? `${forecastBase}?awc_id=${encodeURIComponent(selectedAwc)}`
    : forecastBase;
  const [result, reload] = useLoad(`${user_id}:stock:${selectedAwc || "block"}`, async () => {
    const [rows, summary] = await Promise.all([
      apiClient.get<Forecast[]>(url),
      phase3Client.getStockSummary(selectedAwc || undefined).catch(() => null as StockSummaryResponse | null),
    ]);
    return { rows, summary };
  });
  return (
    <OfficerScreen title={t("stock.title")} backTo="/home">
      {role === "CDPO" && (
        <label className="card flex flex-col gap-1.5 p-4 text-sm font-semibold">
          <span>Centre</span>
          <select
            aria-label="Centre"
            className="field"
            value={selectedAwc}
            onChange={(e) => setSelectedAwc(e.target.value)}
          >
            <option value="">All block centres (Block store)</option>
            {awcs.map((awc) => (
              <option key={awc.awc_id} value={awc.awc_id}>
                {awc.awc_id} — {awc.awc_name}
              </option>
            ))}
          </select>
        </label>
      )}
      <LoadView result={result} reload={reload}>
        {({ rows, summary }) => {
          const resolvedBlocks = rows.map((row, idx) => ({
            row,
            items: resolveRowItems(row, summary, idx === 0),
          }));
          const primaryLowCount = resolvedBlocks[0]
            ? resolvedBlocks[0].items.filter((i) => i.is_low_stock).length
            : 0;
          const strictAlerts = (summary?.low_stock_alerts ?? []).filter(
            (a) => a.balance < a.threshold,
          );
          const lowBannerCount =
            primaryLowCount > 0 || resolvedBlocks.length > 0 ? primaryLowCount : strictAlerts.length;

          return (
            <>
              {rows.length > 0 && (
                <Notice tone={lowBannerCount > 0 ? "danger" : "ok"} icon={lowBannerCount > 0 ? "warning" : "check"}>
                  {lowBannerCount > 0 ? t("stock.summary_low", { count: lowBannerCount }) : t("stock.summary_ok")}
                </Notice>
              )}
              {strictAlerts.length > 0 && (
                <Notice tone="warn" icon="warning">
                  Low stock:{" "}
                  {strictAlerts
                    .map(
                      (a) =>
                        `${a.display_name ?? STOCK_DISPLAY_NAMES[a.item_type] ?? a.item_type} (${a.balance}/${a.threshold})`,
                    )
                    .join(", ")}
                </Notice>
              )}
              <SectionTitle icon="box">{t("stock.sub")}</SectionTitle>
              {rows.length === 0 && <Empty>{t("consent.nothing")}</Empty>}
              {resolvedBlocks.map(({ row, items }, idx) => {
                const headerTitle =
                  idx === 0 && summary
                    ? summary.scope_name && summary.scope_name !== summary.scope_id
                      ? `${summary.scope_id} — ${summary.scope_name}`
                      : summary.scope_id
                    : row.block_name;
                return (
                <article key={row.block_id} className="card flex flex-col gap-3 p-4">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <h2 className="flex items-center gap-2 text-lg font-bold">
                      <Icon name="home" size={20} />
                      {headerTitle}
                    </h2>
                    {idx === 0 && summary && (
                      <Tag tone="grey">
                        {summary.scope_type}: {summary.scope_id}
                      </Tag>
                    )}
                  </div>
                  <div className="grid grid-cols-3 gap-2">
                    <Tile value={row.uncomplicated_sam_count} label="SAM (AWC)" tone="warn" />
                    <Tile value={row.complicated_sam_count} label={t("flag.SAM_COMPLICATED")} tone="danger" />
                    <Tile value={row.anaemic_pw_count} label={t("flag.PW_ANAEMIA")} tone="warn" />
                  </div>
                  {items.map((snap) => {
                    const icon: IconName =
                      snap.item_code === "IFA"
                        ? "heart"
                        : snap.item_code === "F75_F100"
                          ? "bowl"
                          : "box";
                    const days =
                      snap.item_code === "RUTF"
                        ? row.rutf_days_of_stock
                        : snap.item_code === "IFA"
                          ? row.ifa_days_of_stock
                          : null;
                    return (
                      <div key={snap.item_code} className="flex flex-col gap-2">
                        <ItemSnapshotCard
                          icon={icon}
                          snap={snap}
                          days={days}
                        />
                        {idx === 0 && (
                          <StockFlow
                            itemType={snap.item_code as StockItemType}
                            displayName={snap.display_name}
                            currentBal={snap.in_stock}
                            recommendedOrder={snap.recommended_order_qty}
                            need={snap.target_stock}
                            summary={summary}
                            selectedAwc={selectedAwc || undefined}
                            onUpdated={reload}
                          />
                        )}
                      </div>
                    );
                  })}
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

function ItemSnapshotCard({
  icon,
  snap,
  days,
}: {
  icon: IconName;
  snap: SupplyItemSnapshot;
  days: SuppressedCount | null;
}) {
  const { t } = useTranslation("common");
  return (
    <div className="flex flex-col gap-2 rounded-xl border border-line p-3">
      <div className="flex flex-wrap items-center justify-between gap-2 font-bold">
        <span className="flex items-center gap-2">
          <Icon name={icon} size={18} />
          {snap.display_name}
        </span>
        <span className="flex flex-wrap items-center gap-1.5">
          {snap.on_order_qty > 0 && <Tag tone="warn">{snap.on_order_qty} due order</Tag>}
          <Tag tone={snap.is_low_stock ? "danger" : "ok"}>
            {t(snap.is_low_stock ? "stock.low" : "stock.enough")}
          </Tag>
        </span>
      </div>
      <Row label={t("stock.need")} value={snap.target_stock} />
      <Row label={t("stock.have")} value={`${snap.in_stock} (min ${snap.min_threshold})`} />
      {days !== null && (
        <Row label={t("stock.days")} value={typeof days === "number" ? Math.floor(days) : days} />
      )}
      {typeof snap.recommended_order_qty === "number" && snap.recommended_order_qty > 0 && (
        <Row label="Recommended order" value={snap.recommended_order_qty} />
      )}
    </div>
  );
}

/**
 * The monthly stock check for one item: count what is really in the store, order what is short,
 * then confirm what arrived. Single source of truth bound to `in_stock`.
 */
function StockFlow({
  itemType,
  displayName,
  currentBal,
  recommendedOrder,
  need,
  summary,
  selectedAwc,
  onUpdated,
}: {
  itemType: StockItemType;
  displayName: string;
  currentBal: number;
  recommendedOrder: SuppressedCount;
  need: SuppressedCount;
  summary: StockSummaryResponse | null;
  selectedAwc?: string;
  onUpdated: () => void;
}) {
  const { t } = useTranslation("common");
  const toast = useToast();
  const [count, setCount] = useState("");
  const [got, setGot] = useState("");
  const [busy, setBusy] = useState(false);

  const openOrder = summary?.open_orders.find((o) => o.item_type === itemType) ?? null;
  const orderQty =
    typeof recommendedOrder === "number"
      ? recommendedOrder
      : typeof need === "number"
        ? Math.max(0, need - currentBal)
        : 0;

  const handleCount = async () => {
    const qty = Number(count);
    if (!Number.isFinite(qty) || qty < 0) return;
    setBusy(true);
    try {
      const res = await phase3Client.recordStockCount({
        item_type: itemType,
        counted_qty: qty,
        awc_id: selectedAwc,
      });
      toast(res.warning ?? t("stock.counted", { count: qty }));
      setCount("");
      onUpdated();
    } catch {
      toast("Could not save stock count");
    } finally {
      setBusy(false);
    }
  };

  const handleOrder = async () => {
    if (orderQty <= 0) return;
    setBusy(true);
    try {
      await phase3Client.createStockOrder({
        item_type: itemType,
        requested_qty: orderQty,
        awc_id: selectedAwc,
      });
      toast(t("stock.ordered", { count: orderQty }));
      onUpdated();
    } catch {
      toast("Could not create stock order");
    } finally {
      setBusy(false);
    }
  };

  const handleReceive = async () => {
    if (!openOrder) return;
    const qty = Number(got);
    if (!Number.isFinite(qty) || qty < 0) return;
    setBusy(true);
    try {
      const res = await phase3Client.receiveStockOrder(openOrder.order_id, { received_qty: qty });
      toast(res.warning ?? t("stock.received", { count: qty }));
      setGot("");
      onUpdated();
    } catch {
      toast("Could not record stock receipt");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="flex flex-col gap-2 rounded-xl border border-line bg-surface p-3">
      <div className="flex items-center gap-2">
        <input
          type="number"
          min={0}
          className="min-h-[40px] flex-1 rounded-lg border border-line bg-card px-3 text-sm"
          placeholder={`Count ${displayName} (current: ${currentBal})`}
          value={count}
          onChange={(e) => setCount(e.target.value)}
        />
        <button
          type="button"
          disabled={busy || !count}
          className="min-h-[40px] rounded-lg border border-brand-dark px-3 text-sm font-bold disabled:opacity-50"
          onClick={() => void handleCount()}
        >
          {t("stock.count_btn")}
        </button>
      </div>
      {orderQty > 0 && !openOrder && (
        <button
          type="button"
          disabled={busy}
          className="min-h-[40px] rounded-lg bg-brand-dark px-3 text-sm font-bold text-white disabled:opacity-50"
          onClick={() => void handleOrder()}
        >
          {t("stock.order_btn", { count: orderQty })}
        </button>
      )}
      {openOrder && (
        <div className="flex items-center gap-2">
          <input
            type="number"
            min={0}
            className="min-h-[40px] flex-1 rounded-lg border border-line bg-card px-3 text-sm"
            placeholder={`Receive order (${Math.max(0, openOrder.requested_qty - openOrder.received_qty)} due)`}
            value={got}
            onChange={(e) => setGot(e.target.value)}
          />
          <button
            type="button"
            disabled={busy || !got}
            className="min-h-[40px] rounded-lg bg-ok px-3 text-sm font-bold text-white disabled:opacity-50"
            onClick={() => void handleReceive()}
          >
            {t("stock.receive_btn")}
          </button>
        </div>
      )}
    </div>
  );
}
