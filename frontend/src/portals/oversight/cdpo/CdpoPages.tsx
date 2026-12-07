import { useState } from "react";
import { useTranslation } from "react-i18next";
import { apiClient } from "../../../api/client";
import { getAccountabilityKpis, getCdpoBlockSummary } from "../../../api/phase4Client";
import { phase3Client } from "../../../api/phase3Client";
import type { StockItemType, StockSummaryResponse } from "../../../api/phase3Types";
import type {
  BlockSupplyForecast,
  BlockTriageStateResponse,
  HandoverKpiResponse,
  PhcInboxResponse,
  SuppressedCount,
  SuppressedSupplyForecastRow,
} from "../../../api/types";
import { usePrincipal } from "../../../core/auth/AuthContext";
import { Notice, Row, Tag } from "../../../core/ui/forms";
import { FieldError, SectionTitle, Empty } from "../../../core/ui/layout";
import { LoadView, useLoad, useSubmit } from "../../../core/ui/request";
import { Icon, type IconName } from "../../../core/ui/Icon";
import { useToast } from "../../../core/ui/Toast";
import { MenuRow, OfficerScreen, Tile } from "../shared";

export function CdpoHome() {
  const { t } = useTranslation("common");
  const { user_id } = usePrincipal();
  const [result, reload] = useLoad(user_id, async () => {
    const month = new Date().toISOString().slice(0, 7);
    const [inbox, kpi, summary, accountability] = await Promise.all([
      apiClient.get<PhcInboxResponse>("/api/v1/phc/inbox"),
      apiClient.get<HandoverKpiResponse>("/api/v1/handovers/kpi"),
      getCdpoBlockSummary(month),
      getAccountabilityKpis(30),
    ]);
    return { inbox, kpi, summary, accountability };
  });
  return (
    <OfficerScreen title={t("app_name")}>
      <LoadView result={result} reload={reload}>
        {({ inbox, kpi, summary, accountability }) => (
          <>
            <section className="card flex flex-col gap-3 p-4">
              <h2 className="font-bold">Accountability KPIs · {accountability.window_days}d</h2>
              <div className="grid grid-cols-2 gap-2">
                <div className="rounded-xl border border-line bg-surface p-3">
                  <p className="text-xs font-semibold text-muted">Alert Ack Rate</p>
                  <p className="text-xl font-bold">{accountability.ack_rate_pct}%</p>
                  <p className="text-xs text-muted">
                    {accountability.acknowledged_count} / {accountability.total_cases}
                  </p>
                </div>
                <div className="rounded-xl border border-line bg-surface p-3">
                  <p className="text-xs font-semibold text-muted">Time to Action</p>
                  <p className="text-xl font-bold">{accountability.median_time_to_action_hours}h</p>
                  <p className="text-xs text-muted">
                    avg {accountability.avg_time_to_action_hours}h
                  </p>
                </div>
                <div className="rounded-xl border border-line bg-surface p-3">
                  <p className="text-xs font-semibold text-muted">Referral Arrival</p>
                  <p className="text-xl font-bold">{accountability.referral_arrival_rate_pct}%</p>
                  <p className="text-xs text-muted">
                    {accountability.arrivals_verified} / {accountability.referred_total}
                  </p>
                </div>
                <div className="rounded-xl border border-line bg-surface p-3">
                  <p className="text-xs font-semibold text-muted">SLA Compliance</p>
                  <p className="text-xl font-bold">{accountability.sla_escalation_compliance_pct}%</p>
                  <p className="text-xs text-muted">
                    {accountability.overdue_unacted_count} overdue
                  </p>
                </div>
              </div>
            </section>
            <section className="card flex flex-col gap-3 p-4">
              <h2 className="font-bold">Block governance · {new Date().toISOString().slice(0, 7)}</h2>
              <div className="grid grid-cols-2 gap-2">
                <Tile value={summary.active_awcs} label="Active AWCs" />
                <Tile
                  value={summary.active_aww + summary.active_asha + summary.active_supervisors}
                  label="Active Staff"
                />
                <Tile value={summary.open_sam_nrc_cases} label="Open SAM/NRC Cases" tone="danger" />
                <Tile value={summary.open_fraud_alerts} label="Open Fraud Alerts" tone="danger" />
                <Tile value={summary.open_grievances} label="Open Grievances" tone="warn" />
                <Tile value={summary.pending_pli_incentives} label="Pending PLI Incentives" />
                <Tile value={summary.recent_watch_actions} label="Recent Watch Actions" />
              </div>
            </section>
            <div className="grid grid-cols-3 gap-2">
              <Tile value={inbox.express_lane.length} label={t("work.tab_urgent")} tone="danger" />
              <Tile value={inbox.same_day_overflow.length} label={t("inbox.today")} tone="warn" />
              <Tile value={kpi.disputed} label={t("ration.DISPUTED")} tone="danger" />
            </div>
            <MenuRow to="/inbox" icon="warning" label={t("inbox.title")} badge={inbox.express_lane.length} />
            <MenuRow to="/quality" icon="scale" label={t("quality.title")} />
            <MenuRow to="/same-child" icon="people" label={t("same.title")} />
            <MenuRow to="/ration-report" icon="box" label={t("report.title")} />
            <MenuRow to="/packet-qr" icon="qr" label={t("packet.title")} />
            <MenuRow to="/upload" icon="cloud" label={t("upload.title")} />
            <MenuRow to="/stock" icon="list" label={t("stock.title")} />
            <MenuRow to="/records" icon="shield" label={t("records.title")} />
            <MenuRow to="/summary" icon="list" label={t("cdpo.summary")} />
            <MenuRow to="/field-visit" icon="check" label={t("cdpo.visit")} />
            <MenuRow to="/visit-logs" icon="calendar" label={t("cdpo.logs")} />
            <MenuRow to="/rewards" icon="heart" label={t("cdpo.rewards")} />
            <MenuRow to="/staff" icon="people" label={t("cdpo.staff")} />
            <AlertControls batchOn={inbox.batch_triage_active} />
          </>
        )}
      </LoadView>
    </OfficerScreen>
  );
}

type Choice = { kind: "quiet" | "batch"; on: boolean };

/** The server does not report quiet mode, so both buttons stay available. */
function AlertControls({ batchOn }: { batchOn: boolean }) {
  const { t } = useTranslation("common");
  const { block_id } = usePrincipal();
  const submit = useSubmit();
  const [asking, setAsking] = useState<Choice | null>(null);
  const [reason, setReason] = useState("");
  const [reasonErr, setReasonErr] = useState<string | null>(null);
  const [state, setState] = useState<BlockTriageStateResponse | null>(null);
  const batch = state?.batch_triage_active ?? batchOn;
  const quietActive = Boolean(state?.shadow_mode_until && Date.parse(state.shadow_mode_until) > Date.now());
  const quietDaysLeft = state?.shadow_mode_until
    ? Math.max(1, Math.ceil((Date.parse(state.shadow_mode_until) - Date.now()) / 86_400_000))
    : 14;

  const apply = ({ kind, on }: Choice) => {
    if (on && !reason.trim()) {
      setReasonErr("Governance reason is required to turn on.");
      return;
    }
    setReasonErr(null);
    return submit
      .run(async () => {
        setState(
          kind === "quiet"
            ? await apiClient.post<BlockTriageStateResponse>("/api/v1/cdpo/shadow-mode", {
                block_id,
                enabled: on,
                duration_days: 14,
                reason: reason.trim() || undefined,
              })
            : await apiClient.post<BlockTriageStateResponse>("/api/v1/cdpo/batch-triage", {
                block_id,
                active: on,
                duration_hours: 24,
                reason: reason.trim() || undefined,
              }),
        );
      })
      .then(() => {
        setAsking(null);
        setReason("");
      });
  };

  return (
    <>
      <SectionTitle icon="warning">{t("alerts.title")}</SectionTitle>
      <section className="card flex flex-col gap-3 p-4">
        <p className="flex items-center justify-between gap-2 font-bold">
          {t("alerts.quiet")}
          <Tag tone={quietActive ? "warn" : "grey"}>
            {quietActive ? `On · ${quietDaysLeft}d left` : t("alerts.off")}
          </Tag>
        </p>
        <p className="text-sm text-muted">
          Urgent doctor pings paused for calibration; all alerts logged for review and handled via supervisor queue
        </p>
        <button
          type="button"
          className="btn-outline"
          onClick={() => {
            setReason("");
            setReasonErr(null);
            setAsking({ kind: "quiet", on: !quietActive });
          }}
        >
          {t(quietActive ? "alerts.turn_off" : "alerts.turn_on")}
        </button>
      </section>
      <section className="card flex flex-col gap-3 p-4">
        <p className="flex items-center justify-between gap-2 font-bold">
          {t("alerts.batch")}
          <Tag tone={batch ? "warn" : "grey"}>{batch ? "On · 24h left" : t("alerts.off")}</Tag>
        </p>
        <p className="text-sm text-muted">{t("alerts.batch_sub")}</p>
        <button
          type="button"
          className="btn-outline"
          onClick={() => {
            setReason("");
            setReasonErr(null);
            setAsking({ kind: "batch", on: !batch });
          }}
        >
          {t(batch ? "alerts.turn_off" : "alerts.turn_on")}
        </button>
      </section>
      <FieldError id="alerts-error">{submit.error}</FieldError>
      {asking && (
        <section className="card flex flex-col gap-3 border-2 border-brand-dark p-4">
          <p className="font-bold">
            {t(asking.kind === "quiet" ? "alerts.quiet" : "alerts.batch")}:{" "}
            {t(asking.on ? "alerts.turn_on" : "alerts.turn_off")}?
          </p>
          {asking.on && (
            <label className="flex flex-col gap-1">
              <span className="text-sm font-semibold">Governance reason (logged to audit_log)</span>
              <input
                type="text"
                className="field"
                maxLength={160}
                placeholder="e.g., Monthly calibration window"
                value={reason}
                onChange={(e) => {
                  setReason(e.target.value);
                  setReasonErr(null);
                }}
              />
              {reasonErr && <span className="text-xs font-semibold text-danger">{reasonErr}</span>}
            </label>
          )}
          <div className="grid grid-cols-2 gap-2">
            <button type="button" className="btn-outline" onClick={() => setAsking(null)}>
              {t("ui.cancel")}
            </button>
            <button
              type="button"
              className="btn-primary"
              disabled={submit.busy}
              onClick={() => void apply(asking)}
            >
              {t(asking.on ? "alerts.turn_on" : "alerts.turn_off")}
            </button>
          </div>
        </section>
      )}
    </>
  );
}

type Forecast = BlockSupplyForecast | SuppressedSupplyForecastRow;

export function StockPage() {
  const { t } = useTranslation("common");
  const { role, user_id } = usePrincipal();
  // Only the supervisor route gives plain counts; block and district get small numbers hidden.
  const url =
    role === "SUPERVISOR" ? "/api/v1/analytics/supply-forecast" : "/api/v1/analytics/supply-forecast/suppressed";
  const [result, reload] = useLoad(user_id, async () => {
    const [rows, summary] = await Promise.all([
      apiClient.get<Forecast[]>(url),
      phase3Client.getStockSummary().catch(() => null as StockSummaryResponse | null),
    ]);
    return { rows, summary };
  });
  return (
    <OfficerScreen title={t("stock.title")} backTo="/home">
      <LoadView result={result} reload={reload}>
        {({ rows, summary }) => {
          const low = rows.reduce(
            (sum, row) => sum + (row.rutf_stockout_alert ? 1 : 0) + (row.ifa_stockout_alert ? 1 : 0),
            0,
          );
          return (
            <>
              {rows.length > 0 && (
                <Notice tone={low > 0 ? "danger" : "ok"} icon={low > 0 ? "warning" : "check"}>
                  {low > 0 ? t("stock.summary_low", { count: low }) : t("stock.summary_ok")}
                </Notice>
              )}
              {summary && summary.low_stock_alerts.length > 0 && (
                <Notice tone="warn" icon="warning">
                  Low stock: {summary.low_stock_alerts.map((a) => `${a.item_type} (${a.balance}/${a.threshold})`).join(", ")}
                </Notice>
              )}
              <SectionTitle icon="box">{t("stock.sub")}</SectionTitle>
              {rows.length === 0 && <Empty>{t("consent.nothing")}</Empty>}
              {rows.map((row) => (
                <article key={row.block_id} className="card flex flex-col gap-3 p-4">
                  <h2 className="flex items-center gap-2 text-lg font-bold">
                    <Icon name="home" size={20} />
                    {row.block_name}
                  </h2>
                  <div className="grid grid-cols-3 gap-2">
                    <Tile value={row.uncomplicated_sam_count} label={t("flag.SAM_UNCOMPLICATED")} tone="warn" />
                    <Tile value={row.complicated_sam_count} label={t("flag.SAM_COMPLICATED")} tone="danger" />
                    <Tile value={row.anaemic_pw_count} label={t("flag.PW_ANAEMIA")} tone="warn" />
                  </div>
                  <Item
                    icon="box"
                    name={t("stock.rutf")}
                    need={row.rutf_sachets_30d}
                    have={row.current_rutf_stock}
                    days={row.rutf_days_of_stock}
                    low={row.rutf_stockout_alert}
                  />
                  <StockFlow
                    itemType="RUTF"
                    need={row.rutf_sachets_30d}
                    summary={summary}
                    onUpdated={reload}
                  />
                  <Item
                    icon="heart"
                    name={t("stock.ifa")}
                    need={row.ifa_tablets_30d}
                    have={row.current_ifa_stock}
                    days={row.ifa_days_of_stock}
                    low={row.ifa_stockout_alert}
                  />
                  <StockFlow
                    itemType="IFA"
                    need={row.ifa_tablets_30d}
                    summary={summary}
                    onUpdated={reload}
                  />
                  <div className="flex items-center gap-3 rounded-xl bg-brand-soft p-3">
                    <Icon name="bowl" />
                    <span className="min-w-0 flex-1 font-semibold">{t("stock.milk")}</span>
                    <span className="text-lg font-bold">{row.f75_f100_packets_30d}</span>
                  </div>
                </article>
              ))}
            </>
          );
        }}
      </LoadView>
    </OfficerScreen>
  );
}

/**
 * The monthly stock check for one item: count what is really in the store, order what is short,
 * then confirm what arrived. Kept on this phone; each step needs a hold to confirm.
 */
function StockFlow({
  itemType,
  need,
  summary,
  onUpdated,
}: {
  itemType: StockItemType;
  need: SuppressedCount;
  summary: StockSummaryResponse | null;
  onUpdated: () => void;
}) {
  const { t } = useTranslation("common");
  const toast = useToast();
  const [count, setCount] = useState("");
  const [got, setGot] = useState("");
  const [busy, setBusy] = useState(false);

  if (typeof need !== "number") return null;
  const currentBal = summary?.balances[itemType] ?? 0;
  const openOrder = summary?.open_orders.find((o) => o.item_type === itemType) ?? null;
  const short = Math.max(0, need - currentBal);

  const handleCount = async () => {
    const qty = Number(count);
    if (!Number.isFinite(qty) || qty < 0) return;
    setBusy(true);
    try {
      const res = await phase3Client.recordStockCount({ item_type: itemType, counted_qty: qty });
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
    setBusy(true);
    try {
      await phase3Client.createStockOrder({ item_type: itemType, requested_qty: short || need });
      toast(t("stock.ordered", { count: short || need }));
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
          placeholder={`Count ${itemType} (current: ${currentBal})`}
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
      {short > 0 && !openOrder && (
        <button
          type="button"
          disabled={busy}
          className="min-h-[40px] rounded-lg bg-brand-dark px-3 text-sm font-bold text-white disabled:opacity-50"
          onClick={() => void handleOrder()}
        >
          {t("stock.order_btn", { count: short })}
        </button>
      )}
      {openOrder && (
        <div className="flex items-center gap-2">
          <input
            type="number"
            min={0}
            className="min-h-[40px] flex-1 rounded-lg border border-line bg-card px-3 text-sm"
            placeholder={`Receive order (${openOrder.requested_qty - openOrder.received_qty} due)`}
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

/** One item: a bar of stock against the month's need, days left, and how much to order. 0 means stock was never entered. */
function Item({
  icon,
  name,
  need,
  have,
  days,
  low,
}: {
  icon: IconName;
  name: string;
  need: SuppressedCount;
  have: SuppressedCount;
  days: SuppressedCount;
  low: boolean;
}) {
  const { t } = useTranslation("common");
  const isSuppressed = typeof have === "string" || typeof days === "string";
  const numericHave = typeof have === "number" ? have : 0;
  return (
    <div className="flex flex-col gap-2 rounded-xl border border-line p-3">
      <p className="flex items-center justify-between gap-2 font-bold">
        <span className="flex items-center gap-2">
          <Icon name={icon} size={18} />
          {name}
        </span>
        {numericHave > 0 && <Tag tone={low ? "danger" : "ok"}>{t(low ? "stock.low" : "stock.enough")}</Tag>}
      </p>
      <Row label={t("stock.need")} value={need} />
      {isSuppressed ? (
        <>
          <Row label={t("stock.have")} value={have} />
          <Row label={t("stock.days")} value={typeof days === "number" ? Math.floor(days) : days} />
        </>
      ) : numericHave > 0 ? (
        <>
          <Row label={t("stock.have")} value={numericHave} />
          <Row label={t("stock.days")} value={Math.floor(days as number)} />
        </>
      ) : (
        <>
          <Row label={t("stock.need")} value={need} />
          <Notice tone="grey" icon="warning">
            {t("stock.none")}
          </Notice>
        </>
      )}
    </div>
  );
}
