import { useState } from "react";
import { useTranslation } from "react-i18next";
import { Link, useParams } from "react-router-dom";
import { apiClient } from "../../api/client";
import type { CaseListResponse, MeasurementHistoryItem, MeasurementListResponse } from "../../api/types";
import { usePrincipal } from "../../core/auth/AuthContext";
import { Notice, Tag, type Tone } from "../../core/ui/forms";
import { Icon } from "../../core/ui/Icon";
import { Header, LanguageSelect, Main, Screen, SectionTitle, Empty } from "../../core/ui/layout";
import { LoadView, useLoad } from "../../core/ui/request";
import { toDateKey } from "./aww/dates";
import { fetchChild, GrowthTable, useDateText } from "./ChildPages";
import { personName } from "./people";

export type GrowthStatus = "sam" | "mam" | "normal" | "unknown";

/** Same cut-offs the worker is trained on: weight-for-height z-score, arm size (MUAC) and swelling on both feet. */
export function growthStatus(item: MeasurementHistoryItem | undefined): GrowthStatus {
  if (!item) return "unknown";
  const swelling = item.oedema_grade && item.oedema_grade !== "NONE";
  if (swelling || (item.whz !== null && item.whz < -3) || (item.muac_cm !== null && item.muac_cm < 11.5)) return "sam";
  if ((item.whz !== null && item.whz < -2) || (item.muac_cm !== null && item.muac_cm < 12.5)) return "mam";
  if (item.whz === null && item.muac_cm === null) return "unknown";
  return "normal";
}

const TONE: Record<GrowthStatus, Tone> = { sam: "danger", mam: "warn", normal: "ok", unknown: "grey" };
const TABS = ["all", "due", "sam", "mam", "normal"] as const;
type GrowthTab = (typeof TABS)[number];

interface ChildGrowth {
  pid: string;
  name: string;
  mother: string | null;
  last: MeasurementHistoryItem | undefined;
  status: GrowthStatus;
  due: boolean;
}

function newestFirst(items: MeasurementHistoryItem[]) {
  return [...items].sort((a, b) => b.measurement_date.localeCompare(a.measurement_date));
}

/** Growth monitoring for the centre: who is due this month, and who is SAM, MAM or normal. */
export function GrowthPage() {
  const { t } = useTranslation("common");
  const principal = usePrincipal();
  const dateText = useDateText();
  const [tab, setTab] = useState<GrowthTab>("all");
  const month = toDateKey(new Date()).slice(0, 7);
  const [result, reload] = useLoad(`${principal.user_id}:growth`, async () => {
    const [cases, measured] = await Promise.all([
      apiClient.get<CaseListResponse>("/api/v1/cases?limit=200"),
      apiClient.get<MeasurementListResponse>("/api/v1/measurements?limit=200"),
    ]);
    const people = new Map<string, { name: string; mother: string | null }>();
    for (const item of cases.items) {
      people.set(item.pseudonym_id, {
        name: personName(item as { pseudonym_id: string; child_name?: string | null }),
        mother: "mother_name" in item ? (item.mother_name ?? null) : null,
      });
    }
    for (const item of measured.items) {
      if (!people.has(item.pseudonym_id)) people.set(item.pseudonym_id, { name: item.pseudonym_id, mother: null });
    }
    const rows: ChildGrowth[] = [...people.entries()].map(([pid, who]) => {
      const last = newestFirst(measured.items.filter((item) => item.pseudonym_id === pid))[0];
      return { pid, ...who, last, status: growthStatus(last), due: !last || !last.measurement_date.startsWith(month) };
    });
    return rows.sort((a, b) => ["sam", "mam", "unknown", "normal"].indexOf(a.status) - ["sam", "mam", "unknown", "normal"].indexOf(b.status));
  });

  return (
    <Screen nav>
      <Header title={t("dash.growth")} backTo="/home" action={<LanguageSelect />} />
      <Main>
        <LoadView result={result} reload={reload}>
          {(rows) => {
            const count = (tabName: GrowthTab) =>
              tabName === "all" ? rows.length : tabName === "due" ? rows.filter((row) => row.due).length : rows.filter((row) => row.status === tabName).length;
            const shown = rows.filter((row) => (tab === "all" ? true : tab === "due" ? row.due : row.status === tab));
            const measuredNow = rows.length - count("due");
            return (
              <>
                <section className="card flex flex-col gap-2 p-4">
                  <div className="flex items-center justify-between font-semibold">
                    <span>{t("growth.this_month")}</span>
                    <span>
                      {measuredNow}/{rows.length}
                    </span>
                  </div>
                  <span className="h-3 overflow-hidden rounded-full bg-line">
                    <span
                      className="block h-full rounded-full bg-brand transition-[width] duration-700"
                      style={{ width: `${rows.length ? (measuredNow / rows.length) * 100 : 0}%` }}
                    />
                  </span>
                </section>
                <div className="grid grid-cols-3 gap-2">
                  {(["sam", "mam", "normal"] as const).map((key) => (
                    <button
                      key={key}
                      type="button"
                      onClick={() => setTab(key)}
                      className={`card flex flex-col items-center p-3 text-center ${tab === key ? "ring-2 ring-brand-dark" : ""}`}
                    >
                      <span className={`text-2xl font-bold ${key === "sam" ? "text-danger" : key === "mam" ? "text-warn" : "text-ok"}`}>
                        {count(key)}
                      </span>
                      <span className="text-sm">{t(`growth.${key}`)}</span>
                    </button>
                  ))}
                </div>
                <div className="scrollbar-none flex gap-2 overflow-x-auto pb-1" role="tablist">
                  {TABS.map((item) => (
                    <button
                      key={item}
                      type="button"
                      role="tab"
                      aria-selected={tab === item}
                      className={`min-h-[44px] shrink-0 rounded-full border-2 px-3 text-sm font-semibold ${
                        tab === item ? "border-brand-dark bg-brand-dark text-white" : "border-line bg-card"
                      }`}
                      onClick={() => setTab(item)}
                    >
                      {t(`growth.tab_${item}`)} ({count(item)})
                    </button>
                  ))}
                </div>
                {shown.length === 0 && <Empty>{t("work.none")}</Empty>}
                {shown.map((row) => (
                  <Link key={row.pid} to={`/growth/${encodeURIComponent(row.pid)}`} className="card flex items-center gap-3 p-3">
                    <span
                      className={`flex h-12 w-12 shrink-0 items-center justify-center rounded-full text-lg font-bold ${
                        row.status === "sam" ? "bg-red-100 text-danger" : row.status === "mam" ? "bg-warn-soft text-warn" : "bg-brand-soft"
                      }`}
                    >
                      {row.name[0]}
                    </span>
                    <span className="min-w-0 flex-1">
                      <span className="block break-words font-bold">{row.name}</span>
                      <span className="block text-sm text-muted">
                        {row.last
                          ? `${dateText(row.last.measurement_date)}${row.last.weight_kg !== null ? ` · ${row.last.weight_kg} ${t("measure.weight_short")}` : ""}`
                          : t("person.no_growth")}
                      </span>
                      <span className="mt-1 flex flex-wrap gap-1">
                        <Tag tone={TONE[row.status]}>{t(`growth.${row.status}`)}</Tag>
                        {row.due && <Tag tone="warn">{t("growth.due")}</Tag>}
                      </span>
                    </span>
                    <Icon name="right" size={20} />
                  </Link>
                ))}
              </>
            );
          }}
        </LoadView>
      </Main>
    </Screen>
  );
}

/** Weight over time as a simple line chart. */
function WeightChart({ items }: { items: MeasurementHistoryItem[] }) {
  const { t } = useTranslation("common");
  const dateText = useDateText();
  const points = [...items]
    .filter((item) => item.weight_kg !== null)
    .sort((a, b) => a.measurement_date.localeCompare(b.measurement_date))
    .slice(-8);
  if (points.length < 2) return <p className="text-muted">{t("growth.chart_need")}</p>;
  const weights = points.map((item) => item.weight_kg as number);
  const low = Math.floor(Math.min(...weights) - 0.5);
  const high = Math.ceil(Math.max(...weights) + 0.5);
  const x = (index: number) => 36 + (index * 268) / (points.length - 1);
  const y = (kg: number) => 140 - ((kg - low) / (high - low)) * 120;
  const line = points.map((item, index) => `${x(index)},${y(item.weight_kg as number)}`).join(" ");
  return (
    <figure>
      <svg viewBox="0 0 320 170" className="w-full" role="img" aria-label={t("growth.chart")}>
        {[low, (low + high) / 2, high].map((kg) => (
          <g key={kg}>
            <line x1="36" x2="304" y1={y(kg)} y2={y(kg)} stroke="var(--line)" strokeDasharray="4 4" />
            <text x="30" y={y(kg) + 4} textAnchor="end" fontSize="11" fill="var(--muted)">
              {Math.round(kg * 10) / 10}
            </text>
          </g>
        ))}
        <polyline points={line} fill="none" stroke="var(--brand)" strokeWidth="3" strokeLinejoin="round" strokeLinecap="round" />
        {points.map((item, index) => {
          const status = growthStatus(item);
          const colour = status === "sam" ? "var(--danger)" : status === "mam" ? "var(--warn)" : "var(--brand)";
          return <circle key={item.measurement_id} cx={x(index)} cy={y(item.weight_kg as number)} r="5" fill={colour} stroke="white" strokeWidth="2" />;
        })}
        <text x="36" y="162" fontSize="11" fill="var(--muted)">
          {dateText(points[0].measurement_date)}
        </text>
        <text x="304" y="162" fontSize="11" fill="var(--muted)" textAnchor="end">
          {dateText(points[points.length - 1].measurement_date)}
        </text>
      </svg>
      <figcaption className="text-center text-sm text-muted">{t("growth.chart")}</figcaption>
    </figure>
  );
}

/** One child's growth: status now, how the weight moved, the chart and every measurement. */
export function GrowthChildPage() {
  const { t } = useTranslation("common");
  const principal = usePrincipal();
  const { pid = "" } = useParams();
  const path = encodeURIComponent(pid);
  const dateText = useDateText();
  const [result, reload] = useLoad(`growth:${pid}`, async () => {
    const [data, child] = await Promise.all([
      apiClient.get<MeasurementListResponse>(`/api/v1/measurements?pseudonym_id=${path}`),
      // The name is shown when this role may see it; otherwise the ID stays.
      fetchChild(path).catch(() => null),
    ]);
    return { data, name: child ? personName(child) : pid };
  });
  const name = result.state === "ok" ? result.data.name : pid;

  return (
    <Screen nav>
      <Header title={t("dash.growth")} subtitle={name} backTo="/growth" action={<LanguageSelect />} />
      <Main>
        <LoadView result={result} reload={reload}>
          {({ data }) => {
            const items = newestFirst(data.items.filter((item) => item.pseudonym_id === pid));
            const [last, before] = items;
            const status = growthStatus(last);
            const change =
              last?.weight_kg != null && before?.weight_kg != null ? Math.round((last.weight_kg - before.weight_kg) * 10) / 10 : null;
            return (
              <>
                <section className="card flex flex-col gap-2 p-4">
                  <div className="flex items-center justify-between gap-2">
                    <h2 className="font-bold">{t("growth.now")}</h2>
                    <Tag tone={TONE[status]}>{t(`growth.${status}`)}</Tag>
                  </div>
                  {last ? (
                    <p className="text-muted">
                      {t("growth.last_on", { date: dateText(last.measurement_date) })}
                      {last.whz !== null && ` · WHZ ${last.whz}`}
                      {last.muac_cm !== null && ` · MUAC ${last.muac_cm}`}
                    </p>
                  ) : (
                    <p>{t("person.no_growth")}</p>
                  )}
                  {change !== null && (
                    <Notice tone={change < 0 ? "danger" : change === 0 ? "warn" : "ok"} icon={change < 0 ? "warning" : "scale"}>
                      {t(change < 0 ? "growth.lost" : change === 0 ? "growth.same" : "growth.gained", { kg: Math.abs(change) })}
                    </Notice>
                  )}
                  {status === "sam" && (
                    <Notice tone="danger" icon="warning">
                      {t("growth.sam_act")}
                    </Notice>
                  )}
                </section>
                <section className="card p-4">
                  <WeightChart items={items} />
                </section>
                <section className="card p-4">
                  <SectionTitle icon="scale">{t("person.growth")}</SectionTitle>
                  <GrowthTable items={items} />
                </section>
                <div className="grid grid-cols-2 gap-2">
                  {principal.role === "AWW" && (
                    <Link to={`/child/${path}/measure`} className="btn-primary">
                      <Icon name="scale" />
                      {t("measure.title")}
                    </Link>
                  )}
                  <Link to={`/child/${path}`} state={{ from: `/growth/${path}` }} className="btn-outline">
                    <Icon name="user" />
                    {t("person.open")}
                  </Link>
                </div>
              </>
            );
          }}
        </LoadView>
      </Main>
    </Screen>
  );
}
