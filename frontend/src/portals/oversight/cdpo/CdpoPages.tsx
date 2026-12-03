import { useState } from "react";
import { useTranslation } from "react-i18next";
import { apiClient } from "../../../api/client";
import type {
  BlockSupplyForecast,
  BlockTriageStateResponse,
  HandoverKpiResponse,
  PhcInboxResponse,
  SuppressedSupplyForecastRow,
} from "../../../api/types";
import { usePrincipal } from "../../../core/auth/AuthContext";
import { AskBox, Notice, Row, Tag } from "../../../core/ui/forms";
import { FieldError, SectionTitle, Empty } from "../../../core/ui/layout";
import { LoadView, useLoad, useSubmit } from "../../../core/ui/request";
import { Icon, type IconName } from "../../../core/ui/Icon";
import { useDateText } from "../../frontline/ChildPages";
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
                  <Item
                    icon="heart"
                    name={t("stock.ifa")}
                    need={row.ifa_tablets_30d}
                    have={row.current_ifa_stock}
                    days={row.ifa_days_of_stock}
                    low={row.ifa_stockout_alert}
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
  need: number;
  have: number;
  days: number;
  low: boolean;
}) {
  const { t } = useTranslation("common");
  const share = need > 0 ? Math.min(100, Math.round((have / need) * 100)) : 100;
  const order = Math.max(0, need - have);
  return (
    <div className="flex flex-col gap-2 rounded-xl border border-line p-3">
      <p className="flex items-center justify-between gap-2 font-bold">
        <span className="flex items-center gap-2">
          <span className={`flex h-9 w-9 items-center justify-center rounded-full ${low ? "bg-red-100 text-danger" : "bg-ok-soft text-ok"}`}>
            <Icon name={icon} size={20} />
          </span>
          {name}
        </span>
        {have > 0 && <Tag tone={low ? "danger" : "ok"}>{t(low ? "stock.low" : "stock.enough")}</Tag>}
      </p>
      {have > 0 ? (
        <>
          <div className="flex items-end justify-between gap-2">
            <span className="text-2xl font-bold">
              {have}
              <span className="text-base font-normal text-muted"> / {need}</span>
            </span>
            <span className={`font-bold ${low ? "text-danger" : "text-ok"}`}>{t("stock.lasts", { days: Math.floor(days) })}</span>
          </div>
          <span className="h-3 overflow-hidden rounded-full bg-line" aria-hidden="true">
            <span className={`block h-full rounded-full ${low ? "bg-red-700" : "bg-green-700"}`} style={{ width: `${share}%` }} />
          </span>
          <p className="text-sm text-muted">{t("stock.of_need", { pct: share })}</p>
          {order > 0 && (
            <p className="flex items-center gap-2 rounded-lg bg-warn-soft px-3 py-2 font-bold text-warn">
              <Icon name="plus" size={18} />
              {t("stock.order", { count: order })}
            </p>
          )}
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
