import { useState } from "react";
import { useTranslation } from "react-i18next";
import { apiClient } from "../../../api/client";
import type {
  BlockSupplyForecast,
  BlockTriageStateResponse,
  HandoverKpiResponse,
  PhcInboxResponse,
  SuppressedCount,
  SuppressedSupplyForecastRow,
} from "../../../api/types";
import { usePrincipal } from "../../../core/auth/AuthContext";
import { AskBox, Notice, Row, Tag } from "../../../core/ui/forms";
import { FieldError, SectionTitle, Empty } from "../../../core/ui/layout";
import { LoadView, useLoad, useSubmit } from "../../../core/ui/request";
import { Icon, type IconName } from "../../../core/ui/Icon";
import { useDateText } from "../../frontline/ChildPages";
import { readJson, writeJson } from "../../../core/storage";
import { HoldButton } from "../../../core/ui/proof";
import { useToast } from "../../../core/ui/Toast";
import { MenuRow, OfficerScreen, Tile } from "../shared";

export function CdpoHome() {
  const { t } = useTranslation("common");
  const { user_id } = usePrincipal();
  const [result, reload] = useLoad(user_id, async () => {
    const [inbox, kpi] = await Promise.all([
      apiClient.get<PhcInboxResponse>("/api/v1/phc/inbox"),
      apiClient.get<HandoverKpiResponse>("/api/v1/handovers/kpi"),
    ]);
    return { inbox, kpi };
  });
  return (
    <OfficerScreen title={t("app_name")}>
      <LoadView result={result} reload={reload}>
        {({ inbox, kpi }) => (
          <>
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
  const dateText = useDateText();
  const submit = useSubmit();
  const [asking, setAsking] = useState<Choice | null>(null);
  const [state, setState] = useState<BlockTriageStateResponse | null>(null);
  const batch = state?.batch_triage_active ?? batchOn;

  const apply = ({ kind, on }: Choice) =>
    submit
      .run(async () => {
        setState(
          kind === "quiet"
            ? await apiClient.post<BlockTriageStateResponse>("/api/v1/cdpo/shadow-mode", {
                block_id,
                enabled: on,
                duration_days: 14,
              })
            : await apiClient.post<BlockTriageStateResponse>("/api/v1/cdpo/batch-triage", {
                block_id,
                active: on,
                duration_hours: 24,
              }),
        );
      })
      .then(() => setAsking(null));

  return (
    <>
      <SectionTitle icon="warning">{t("alerts.title")}</SectionTitle>
      <section className="card flex flex-col gap-3 p-4">
        <p className="font-bold">{t("alerts.quiet")}</p>
        <p className="text-sm text-muted">{t("alerts.quiet_sub")}</p>
        {state && (
          <p>
            <Tag tone={state.shadow_mode_until ? "warn" : "ok"}>
              {state.shadow_mode_until
                ? t("consent.until", { date: dateText(state.shadow_mode_until) })
                : t("alerts.off")}
            </Tag>
          </p>
        )}
        <div className="grid grid-cols-2 gap-2">
          <button type="button" className="btn-outline" onClick={() => setAsking({ kind: "quiet", on: true })}>
            {t("alerts.turn_on")}
          </button>
          <button type="button" className="btn-outline" onClick={() => setAsking({ kind: "quiet", on: false })}>
            {t("alerts.turn_off")}
          </button>
        </div>
      </section>
      <section className="card flex flex-col gap-3 p-4">
        <p className="flex items-center justify-between gap-2 font-bold">
          {t("alerts.batch")}
          <Tag tone={batch ? "warn" : "grey"}>{t(batch ? "alerts.on" : "alerts.off")}</Tag>
        </p>
        <p className="text-sm text-muted">{t("alerts.batch_sub")}</p>
        <button type="button" className="btn-outline" onClick={() => setAsking({ kind: "batch", on: !batch })}>
          {t(batch ? "alerts.turn_off" : "alerts.turn_on")}
        </button>
      </section>
      <FieldError id="alerts-error">{submit.error}</FieldError>
      {asking && (
        <AskBox
          text={`${t(asking.kind === "quiet" ? "alerts.quiet" : "alerts.batch")}: ${t(
            asking.on ? "alerts.turn_on" : "alerts.turn_off",
          )}?`}
          yes={t(asking.on ? "alerts.turn_on" : "alerts.turn_off")}
          busy={submit.busy}
          onYes={() => void apply(asking)}
          onNo={() => setAsking(null)}
        />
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
  const [result, reload] = useLoad(user_id, () => apiClient.get<Forecast[]>(url));
  return (
    <OfficerScreen title={t("stock.title")} backTo="/home">
      <LoadView result={result} reload={reload}>
        {(rows) => {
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
                  <StockFlow id={`${row.block_id}:rutf`} need={row.rutf_sachets_30d} system={row.current_rutf_stock} />
                  <Item
                    icon="heart"
                    name={t("stock.ifa")}
                    need={row.ifa_tablets_30d}
                    have={row.current_ifa_stock}
                    days={row.ifa_days_of_stock}
                    low={row.ifa_stockout_alert}
                  />
                  <StockFlow id={`${row.block_id}:ifa`} need={row.ifa_tablets_30d} system={row.current_ifa_stock} />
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

interface StockStep {
  counted?: number;
  countedAt?: string;
  ordered?: number;
  orderedAt?: string;
  received?: number;
  receivedAt?: string;
}

const STOCK_KEY = "ps:shared:stock-flow";

/**
 * The monthly stock check for one item: count what is really in the store, order what is short,
 * then confirm what arrived. Kept on this phone; each step needs a hold to confirm.
 */
function StockFlow({ id, need, system }: { id: string; need: SuppressedCount; system: SuppressedCount }) {
  const { t } = useTranslation("common");
  const dateText = useDateText();
  const toast = useToast();
  const key = `${new Date().toISOString().slice(0, 7)}:${id}`;
  const [step, setStep] = useState<StockStep>(() => readJson<Record<string, StockStep>>(STOCK_KEY, {})[key] ?? {});
  const [count, setCount] = useState("");
  const [got, setGot] = useState("");
  if (typeof need !== "number") return null;
  const save = (next: StockStep, message: string) => {
    const all = readJson<Record<string, StockStep>>(STOCK_KEY, {});
    if (!writeJson(STOCK_KEY, { ...all, [key]: next })) return;
    setStep(next);
    toast(message);
  };
  const short = step.counted === undefined ? 0 : Math.max(0, need - step.counted);
  const stage = step.receivedAt ? 3 : step.orderedAt ? 2 : step.countedAt ? 1 : 0;
  const steps = ["stock.step_count", "stock.step_order", "stock.step_receive"];
  return (
    <div className="flex flex-col gap-3 rounded-xl bg-canvas p-3">
      <ol className="grid grid-cols-3 gap-1 text-center text-xs font-semibold">
        {steps.map((label, index) => (
          <li key={label} className="flex flex-col items-center gap-1">
            <span
              className={`flex h-7 w-7 items-center justify-center rounded-full text-sm font-bold ${
                stage > index ? "bg-green-700 text-white" : stage === index ? "bg-brand-dark text-white" : "bg-line text-muted"
              }`}
            >
              {stage > index ? <Icon name="check" size={16} /> : index + 1}
            </span>
            {t(label)}
          </li>
        ))}
      </ol>
      {stage === 0 && (
        <>
          <label className="flex flex-col gap-1.5">
            <span className="font-semibold">{t("stock.counted")}</span>
            <input className="field" inputMode="numeric" maxLength={6} value={count} onChange={(event) => setCount(event.target.value.replace(/\D/g, ""))} />
          </label>
          <HoldButton
            label={t("stock.confirm_count")}
            icon="check"
            disabled={count === ""}
            onDone={() => save({ counted: Number(count), countedAt: new Date().toISOString() }, t("stock.count_saved"))}
          />
        </>
      )}
      {stage >= 1 && (
        <p className="text-sm">
          {t("stock.counted_on", { count: step.counted, date: dateText(step.countedAt ?? "") })}
          {typeof system === "number" && step.counted !== system && (
            <span className="mt-1 block font-semibold text-danger">{t("stock.mismatch", { count: system })}</span>
          )}
        </p>
      )}
      {stage === 1 &&
        (short > 0 ? (
          <HoldButton
            label={t("stock.order", { count: short })}
            icon="box"
            onDone={() => save({ ...step, ordered: short, orderedAt: new Date().toISOString() }, t("stock.order_sent"))}
          />
        ) : (
          <p className="font-semibold text-ok">{t("stock.no_order")}</p>
        ))}
      {stage >= 2 && <p className="text-sm">{t("stock.ordered_on", { count: step.ordered, date: dateText(step.orderedAt ?? "") })}</p>}
      {stage === 2 && (
        <>
          <label className="flex flex-col gap-1.5">
            <span className="font-semibold">{t("stock.received_qty")}</span>
            <input className="field" inputMode="numeric" maxLength={6} value={got} onChange={(event) => setGot(event.target.value.replace(/\D/g, ""))} />
          </label>
          <HoldButton
            label={t("stock.confirm_received")}
            icon="check"
            disabled={got === ""}
            onDone={() => save({ ...step, received: Number(got), receivedAt: new Date().toISOString() }, t("stock.received_saved"))}
          />
        </>
      )}
      {stage === 3 && (
        <p className="text-sm font-semibold text-ok">
          {t("stock.received_on", { count: step.received, date: dateText(step.receivedAt ?? "") })}
          {step.received !== undefined && step.ordered !== undefined && step.received < step.ordered && (
            <span className="mt-1 block text-danger">{t("stock.short_delivery", { count: step.ordered - step.received })}</span>
          )}
        </p>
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
