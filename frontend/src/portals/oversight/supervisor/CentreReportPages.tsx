import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { Link, useNavigate, useParams, useSearchParams } from "react-router-dom";
import { apiClient } from "../../../api/client";
import { phase3Client } from "../../../api/phase3Client";
import type {
  CentreScorecardItem,
  CentreWorkerItem,
  SupervisionVisitResponse,
  WorkerTaskResponse,
} from "../../../api/phase3Types";
import type {
  RandomAuditSampleResponse,
  CaseListResponse,
  HandoverListResponse,
  MeasurementHistoryItem,
  MeasurementListResponse,
  QualityScoreRow,
} from "../../../api/types";
import { usePrincipal } from "../../../core/auth/AuthContext";
import { useSettings } from "../../../core/settings/SettingsContext";
import { Notice, Tag } from "../../../core/ui/forms";
import { Icon, type IconName } from "../../../core/ui/Icon";
import { Empty, FieldError, SectionTitle } from "../../../core/ui/layout";
import { LoadView, useLoad } from "../../../core/ui/request";
import { intlLocale } from "../../../i18n/languages";
import { HoldButton, PhotoProof, type Photo } from "../../../core/ui/proof";
import { useToast } from "../../../core/ui/Toast";
import { useDateText } from "../../frontline/ChildPages";
import { growthStatus } from "../../frontline/GrowthPages";
import {
  addVisit,
  newId,
  VISIT_ITEMS,
  visitIn,
  type CentreVisit,
  type VisitItem,
} from "./supervisorStore";
import { matchesTab } from "../../frontline/people";
import { OfficerScreen } from "../shared";

/** The last three calendar months, newest first, as "YYYY-MM". */
export function recentMonths(): string[] {
  const now = new Date();
  return [0, 1, 2].map((back) => {
    const day = new Date(now.getFullYear(), now.getMonth() - back, 1);
    return `${day.getFullYear()}-${String(day.getMonth() + 1).padStart(2, "0")}`;
  });
}

export function useMonthName() {
  const { language } = useSettings();
  return (month: string) => {
    const [year, number] = month.split("-").map(Number);
    return new Intl.DateTimeFormat(intlLocale(language), { month: "long", year: "numeric" }).format(new Date(year, number - 1, 1));
  };
}

interface CentreMonth {
  awc: string;
  children: number;
  measured: number;
  sam: number;
  mam: number;
  normal: number;
  openCases: number;
  urgent: number;
  newCases: number;
  given: number;
  confirmed: number;
  waiting: number;
  notReceived: number;
  noQr: number;
  quality: QualityScoreRow | null;
  visit: CentreVisit | null;
}

/** Everything one centre did in one month, worked out from the sector's records. */
export function summarise(
  awc: string,
  month: string,
  cases: CaseListResponse,
  measured: MeasurementHistoryItem[],
  handovers: HandoverListResponse,
  scores: QualityScoreRow[],
): CentreMonth {
  const atCentre = cases.items.filter((item) => item.awc_id === awc);
  const open = atCentre.filter((item) => matchesTab(item, "all"));
  const rows = measured.filter((item) => item.awc_id === awc);
  const kids = new Set([...atCentre.map((item) => item.pseudonym_id), ...rows.map((item) => item.pseudonym_id)]);
  const inMonth = rows.filter((item) => item.measurement_date.startsWith(month));
  // Each child's last measurement in the month decides SAM / MAM / normal.
  const latest = new Map<string, MeasurementHistoryItem>();
  for (const item of [...inMonth].sort((a, b) => a.measurement_date.localeCompare(b.measurement_date))) latest.set(item.pseudonym_id, item);
  const statuses = [...latest.values()].map(growthStatus);
  const rations = handovers.items.filter((item) => item.awc_id === awc && item.initiated_at.slice(0, 7) === month);
  const done = ["VERIFIED_COMPLETED", "FALLBACK_COMPLETED", "VERIFIED_BY_ASHA_COSIGN", "FLAGGED_FOR_REVIEW"];
  const quality = scores.filter((item) => item.awc_id === awc).sort((a, b) => b.computed_date.localeCompare(a.computed_date))[0] ?? null;
  return {
    awc,
    children: kids.size,
    measured: latest.size,
    sam: statuses.filter((item) => item === "sam").length,
    mam: statuses.filter((item) => item === "mam").length,
    normal: statuses.filter((item) => item === "normal").length,
    openCases: open.length,
    urgent: open.filter((item) => item.is_express_lane).length,
    newCases: atCentre.filter((item) => item.created_at.startsWith(month)).length,
    given: rations.length,
    confirmed: rations.filter((item) => done.includes(item.status)).length,
    waiting: rations.filter((item) => item.status === "PENDING_BENEFICIARY_ACK").length,
    notReceived: rations.filter((item) => item.status === "DISPUTED").length,
    noQr: rations.filter((item) => !item.child_qr_present).length,
    quality,
    visit: visitIn(awc, month),
  };
}

/** One load for the whole sector; DPO strictly fetches aggregated quality & scorecard endpoints only. */
export function useSectorRecords(month?: string) {
  const { user_id, role } = usePrincipal();
  const loaded = useLoad(`${user_id}:${role}:centre-report:${month ?? "cur"}`, async () => {
    if (role === "DPO") {
      const [scores, scorecards, visits] = await Promise.all([
        apiClient.get<QualityScoreRow[]>("/api/v1/quality/awc-scores"),
        phase3Client.getCentreScorecards(month).catch(() => [] as CentreScorecardItem[]),
        phase3Client.listCentreVisits(undefined, month).catch(() => [] as SupervisionVisitResponse[]),
      ]);
      const sortedVisits = [...visits].sort((a, b) => b.visited_at.localeCompare(a.visited_at));
      const centres = new Set<string>([
        ...scores.map((item) => item.awc_id),
        ...scorecards.map((item) => item.awc_id),
        ...sortedVisits.map((item) => item.awc_id),
      ]);
      return {
        isDpo: true,
        cases: { items: [], total: 0, limit: 0, offset: 0 } as CaseListResponse,
        measured: [] as MeasurementHistoryItem[],
        handovers: { items: [], total: 0, limit: 0, offset: 0 } as HandoverListResponse,
        scores,
        scorecards,
        visits: sortedVisits,
        centres: [...centres].sort(),
      };
    }
    const [cases, measured, handovers, scores, visits] = await Promise.all([
      apiClient.get<CaseListResponse>("/api/v1/cases?limit=200"),
      apiClient.get<MeasurementListResponse>("/api/v1/measurements?limit=200"),
      apiClient.get<HandoverListResponse>("/api/v1/handovers?limit=200"),
      apiClient.get<QualityScoreRow[]>("/api/v1/quality/awc-scores"),
      phase3Client.listCentreVisits(undefined, month).catch(() => [] as SupervisionVisitResponse[]),
    ]);
    const sortedVisits = [...visits].sort((a, b) => b.visited_at.localeCompare(a.visited_at));
    const centres = new Set<string>([
      ...scores.map((item) => item.awc_id),
      ...cases.items.map((item) => item.awc_id),
      ...measured.items.map((item) => item.awc_id),
      ...handovers.items.map((item) => item.awc_id),
      ...sortedVisits.map((item) => item.awc_id),
    ]);
    return {
      isDpo: false,
      cases,
      measured: measured.items,
      handovers,
      scores,
      scorecards: [] as CentreScorecardItem[],
      visits: sortedVisits,
      centres: [...centres].sort(),
    };
  });
  const [, reload] = loaded;
  useEffect(() => {
    const onVisitSaved = () => reload();
    window.addEventListener("poshan:centre-visit-saved", onVisitSaved);
    return () => window.removeEventListener("poshan:centre-visit-saved", onVisitSaved);
  }, [reload]);
  return loaded;
}

function formatSuppressedCount(count: number): string | number {
  return count > 0 && count < 5 ? "< 5 (Protected)" : count;
}

export function MonthPicker({ value, onChange }: { value: string; onChange: (month: string) => void }) {
  const { t } = useTranslation("common");
  const monthName = useMonthName();
  return (
    <div className="grid grid-cols-3 gap-2" role="radiogroup" aria-label={t("creport.month")}>
      {recentMonths().map((month) => (
        <button
          key={month}
          type="button"
          role="radio"
          aria-checked={value === month}
          className={`min-h-[48px] rounded-xl border-2 px-1 text-sm font-bold leading-tight ${
            value === month ? "border-brand-dark bg-brand-dark text-white" : "border-line bg-card"
          }`}
          onClick={() => onChange(month)}
        >
          {monthName(month)}
        </button>
      ))}
    </div>
  );
}

/** Supervisor: pick a month, see every centre's headline numbers, open one for its full report. */
export function CentreReportListPage() {
  const { t } = useTranslation("common");
  const [params, setParams] = useSearchParams();
  const month = params.get("month") ?? recentMonths()[0];
  const [result, reload] = useSectorRecords(month);

  return (
    <OfficerScreen title={t("creport.title")} backTo="/home">
      <MonthPicker value={month} onChange={(next) => setParams({ month: next }, { replace: true })} />
      <Link to={`/centre-compare?month=${month}`} className="btn-outline">
        <Icon name="list" size={20} />
        {t("compare.title")}
      </Link>
      <LoadView result={result} reload={reload}>
        {({ isDpo, cases, measured, handovers, scores, scorecards, visits, centres }) =>
          centres.length === 0 ? (
            <Empty>{t("creport.no_centres")}</Empty>
          ) : (
            centres.map((awc) => {
              if (isDpo) {
                const quality = scores
                  .filter((s) => s.awc_id === awc)
                  .sort((a, b) => b.computed_date.localeCompare(a.computed_date))[0] ?? null;
                const sc = scorecards.find((s) => s.awc_id === awc) ?? null;
                const visit = visits.find((v) => v.awc_id === awc) ?? null;
                return (
                  <Link
                    key={awc}
                    to={`/centre-report/${encodeURIComponent(awc)}?month=${month}`}
                    className="card flex flex-col gap-2 p-4"
                  >
                    <span className="flex items-center justify-between gap-2">
                      <span className="flex items-center gap-2 font-bold">
                        <Icon name="home" size={20} />
                        {awc}
                      </span>
                      {quality && (
                        <Tag tone={quality.quality_score >= 70 ? "ok" : "danger"}>
                          {t("creport.score", { score: Math.round(quality.quality_score) })}
                        </Tag>
                      )}
                    </span>
                    <span className="grid grid-cols-3 gap-2 text-center text-sm">
                      <Mini value={quality ? quality.trailing_30d_count : sc?.measured_count ?? 0} label={t("creport.measured")} />
                      <Mini value={sc ? formatSuppressedCount(sc.sam_count) : "—"} label="SAM" tone={sc && sc.sam_count > 0 ? "text-danger" : ""} />
                      <Mini
                        value={
                          sc && sc.total_handovers > 0
                            ? `${Math.round((sc.confirmed_count / sc.total_handovers) * 100)}%`
                            : "—"
                        }
                        label={t("creport.ration_ok")}
                      />
                    </span>
                    <span className="flex items-center justify-between gap-1 text-sm font-semibold text-brand-dark">
                      <span className={visit ? "text-ok" : "text-muted"}>
                        {visit ? t("visit2.done_score", { score: visit.score_pct }) : "Aggregated view"}
                      </span>
                      <span className="flex items-center gap-1">
                        {t("creport.open")}
                        <Icon name="right" size={16} />
                      </span>
                    </span>
                  </Link>
                );
              }
              const row = summarise(awc, month, cases, measured, handovers, scores);
              const apiVisit = visits.find((v) => v.awc_id === awc) ?? null;
              const visitScore = apiVisit?.score_pct ?? row.visit?.score ?? null;
              return (
                <Link
                  key={awc}
                  to={`/centre-report/${encodeURIComponent(awc)}?month=${month}`}
                  className="card flex flex-col gap-2 p-4"
                >
                  <span className="flex items-center justify-between gap-2">
                    <span className="flex items-center gap-2 font-bold">
                      <Icon name="home" size={20} />
                      {awc}
                    </span>
                    {row.quality && (
                      <Tag tone={row.quality.quality_score >= 70 ? "ok" : "danger"}>
                        {t("creport.score", { score: Math.round(row.quality.quality_score) })}
                      </Tag>
                    )}
                  </span>
                  <span className="grid grid-cols-3 gap-2 text-center text-sm">
                    <Mini value={`${row.measured}/${row.children}`} label={t("creport.measured")} />
                    <Mini value={row.sam} label="SAM" tone={row.sam > 0 ? "text-danger" : ""} />
                    <Mini value={`${row.confirmed}/${row.given}`} label={t("creport.ration_ok")} />
                  </span>
                  <span className="flex items-center justify-between gap-1 text-sm font-semibold text-brand-dark">
                    <span className={visitScore !== null ? "text-ok" : "text-warn"}>
                      {visitScore !== null ? t("visit2.done_score", { score: visitScore }) : t("visit2.not_done")}
                    </span>
                    <span className="flex items-center gap-1">
                      {t("creport.open")}
                      <Icon name="right" size={16} />
                    </span>
                  </span>
                </Link>
              );
            })
          )
        }
      </LoadView>
    </OfficerScreen>
  );
}

function Mini({ value, label, tone = "" }: { value: number | string; label: string; tone?: string }) {
  return (
    <span className="flex flex-col rounded-xl bg-canvas p-2">
      <span className={`text-lg font-bold ${tone}`}>{value}</span>
      <span className="leading-tight text-muted">{label}</span>
    </span>
  );
}

function Line({ icon, label, value, tone }: { icon?: IconName; label: string; value: number | string; tone?: "ok" | "warn" | "danger" }) {
  const colour = tone === "danger" ? "text-danger" : tone === "warn" ? "text-warn" : tone === "ok" ? "text-ok" : "";
  return (
    <div className="flex min-h-[44px] items-center justify-between gap-3 border-b border-line last:border-0">
      <span className="flex items-center gap-2">
        {icon && <Icon name={icon} size={18} />}
        {label}
      </span>
      <span className={`text-lg font-bold ${colour}`}>{value}</span>
    </div>
  );
}

/** One centre's monthly progress report, ready to print or save as PDF. */
export function CentreReportPage() {
  const { t } = useTranslation("common");
  const { awc = "" } = useParams();
  const [params, setParams] = useSearchParams();
  const month = params.get("month") ?? recentMonths()[0];
  const monthName = useMonthName();
  const dateText = useDateText();
  const [result, reload] = useSectorRecords(month);
  const [printing, setPrinting] = useState(false);

  const print = () => {
    setPrinting(true);
    window.setTimeout(() => {
      window.print();
      setPrinting(false);
    }, 50);
  };

  return (
    <OfficerScreen title={t("creport.one_title")} backTo="/centre-report">
      <MonthPicker value={month} onChange={(next) => setParams({ month: next }, { replace: true })} />
      <LoadView result={result} reload={reload}>
        {({ isDpo, cases, measured, handovers, scores, scorecards, visits }) => {
          if (isDpo) {
            const quality =
              scores
                .filter((item) => item.awc_id === awc)
                .sort((a, b) => b.computed_date.localeCompare(a.computed_date))[0] ?? null;
            const sc = scorecards.find((item) => item.awc_id === awc) ?? null;
            const latestVisit = visits.find((v) => v.awc_id === awc) ?? null;
            const rationPct =
              sc && sc.total_handovers > 0
                ? Math.round((sc.confirmed_count / sc.total_handovers) * 100)
                : 100;
            return (
              <>
                <Notice tone="grey" icon="shield">
                  DPO Aggregate Report — Zero-PII boundary active. Individual child/case records are suppressed; counts under 5 are masked.
                </Notice>
                <section className="card flex flex-col gap-1 p-4">
                  <span className="flex items-center gap-2 text-xl font-bold">
                    <Icon name="home" />
                    {awc}
                  </span>
                  <span className="text-muted">{t("creport.for_month", { month: monthName(month) })}</span>
                </section>
                <SectionTitle icon="check">{t("creport.quality")}</SectionTitle>
                <section className="card px-4 py-1">
                  {quality ? (
                    <>
                      <Line
                        icon="shield"
                        label={t("creport.quality_score")}
                        value={Math.round(quality.quality_score)}
                        tone={quality.quality_score >= 70 ? "ok" : "danger"}
                      />
                      <Line icon="calendar" label="Measured in 30 days" value={quality.trailing_30d_count} />
                      <Line icon="check" label="Correct (90d)" value={`${quality.valid_rate_pct}%`} />
                      <Line icon="list" label="Digit Heaping (90d)" value={`${quality.digit_heaping_pct}%`} tone={quality.digit_heaping_alert ? "danger" : "ok"} />
                      <Line
                        icon="scale"
                        label={t("creport.scale")}
                        value={t(quality.scale_drift_alert ? "creport.check_needed" : "creport.fine")}
                        tone={quality.scale_drift_alert ? "danger" : "ok"}
                      />
                      <Line icon="list" label="Copy-Paste Rate %" value={`${quality.copy_paste_rate_pct}%`} />
                    </>
                  ) : (
                    <p className="py-3 text-muted">{t("creport.no_quality")}</p>
                  )}
                </section>
                <SectionTitle icon="scale">Aggregated Monthly Summary</SectionTitle>
                <section className="card px-4 py-1">
                  {sc ? (
                    <>
                      <Line icon="scale" label={t("creport.measured_long")} value={formatSuppressedCount(sc.measured_count)} />
                      <Line icon="check" label="Valid Readings" value={formatSuppressedCount(sc.valid_count)} />
                      <Line icon="warning" label="Flagged Readings" value={formatSuppressedCount(sc.flagged_count)} tone={sc.flagged_count > 0 ? "warn" : "ok"} />
                      <Line icon="warning" label="SAM Count" value={formatSuppressedCount(sc.sam_count)} tone={sc.sam_count > 0 ? "danger" : "ok"} />
                      <Line icon="scale" label="MAM Count" value={formatSuppressedCount(sc.mam_count)} tone={sc.mam_count > 0 ? "warn" : "ok"} />
                      <Line icon="box" label={t("creport.ration_confirmed")} value={`${rationPct}%`} tone={rationPct < 80 ? "warn" : "ok"} />
                    </>
                  ) : (
                    <p className="py-3 text-muted">No monthly aggregate scorecard available yet.</p>
                  )}
                </section>
                <SectionTitle icon="home">Latest Supervision Visit</SectionTitle>
                <section className="card flex flex-col gap-2 p-4">
                  {latestVisit ? (
                    <>
                      <Line icon="home" label={t("visit2.score")} value={`${latestVisit.score_pct}%`} tone={latestVisit.score_pct >= 75 ? "ok" : latestVisit.score_pct >= 50 ? "warn" : "danger"} />
                      <span className="text-sm text-muted">
                        {dateText(latestVisit.visited_at)}
                        {latestVisit.notes ? ` · ${latestVisit.notes}` : ""}
                      </span>
                    </>
                  ) : (
                    <p className="text-muted">{t("visit2.none_month")}</p>
                  )}
                  <Link to={`/centre-visit/${encodeURIComponent(awc)}`} className="btn-outline print:hidden">
                    <Icon name="shield" size={20} />
                    Inspect Centre Quality Metrics
                  </Link>
                </section>
                <button type="button" className="btn-primary print:hidden" disabled={printing} onClick={print}>
                  <Icon name="download" />
                  {t("creport.print")}
                </button>
              </>
            );
          }
          const r = summarise(awc, month, cases, measured, handovers, scores);
          const pct = r.children ? Math.round((r.measured / r.children) * 100) : 0;
          const rationPct = r.given ? Math.round((r.confirmed / r.given) * 100) : 0;
          return (
            <>
              <section className="card flex flex-col gap-1 p-4">
                <span className="flex items-center gap-2 text-xl font-bold">
                  <Icon name="home" />
                  {awc}
                </span>
                <span className="text-muted">{t("creport.for_month", { month: monthName(month) })}</span>
              </section>

              {(r.sam > 0 || r.notReceived > 0 || (r.quality && r.quality.quality_score < 70)) && (
                <Notice tone="danger" icon="warning">
                  {[
                    r.sam > 0 && t("creport.flag_sam", { count: r.sam }),
                    r.notReceived > 0 && t("creport.flag_ration", { count: r.notReceived }),
                    r.quality && r.quality.quality_score < 70 && t("creport.flag_quality"),
                  ]
                    .filter(Boolean)
                    .join(" · ")}
                </Notice>
              )}

              <SectionTitle icon="scale">{t("creport.growth")}</SectionTitle>
              <section className="card flex flex-col gap-2 p-4">
                <div className="flex items-center justify-between font-semibold">
                  <span>{t("creport.measured_long")}</span>
                  <span>
                    {r.measured}/{r.children} ({pct}%)
                  </span>
                </div>
                <span className="h-3 overflow-hidden rounded-full bg-line">
                  <span className="block h-full rounded-full bg-brand" style={{ width: `${pct}%` }} />
                </span>
                <Line icon="warning" label="SAM" value={r.sam} tone={r.sam ? "danger" : undefined} />
                <Line icon="scale" label="MAM" value={r.mam} tone={r.mam ? "warn" : undefined} />
                <Line icon="check" label={t("growth.normal")} value={r.normal} tone="ok" />
              </section>

              <SectionTitle icon="warning">{t("creport.cases")}</SectionTitle>
              <section className="card px-4 py-1">
                <Line icon="list" label={t("creport.open_cases")} value={r.openCases} />
                <Line icon="warning" label={t("creport.urgent")} value={r.urgent} tone={r.urgent ? "danger" : undefined} />
                <Line icon="plus" label={t("creport.new_cases")} value={r.newCases} />
              </section>

              <SectionTitle icon="box">{t("creport.ration")}</SectionTitle>
              <section className="card flex flex-col gap-2 p-4">
                <div className="flex items-center justify-between font-semibold">
                  <span>{t("creport.ration_confirmed")}</span>
                  <span>
                    {r.confirmed}/{r.given} ({rationPct}%)
                  </span>
                </div>
                <span className="h-3 overflow-hidden rounded-full bg-line">
                  <span className="block h-full rounded-full bg-green-700" style={{ width: `${rationPct}%` }} />
                </span>
                <Line icon="calendar" label={t("ration.PENDING_BENEFICIARY_ACK")} value={r.waiting} tone={r.waiting ? "warn" : undefined} />
                <Line icon="close" label={t("ration.DISPUTED")} value={r.notReceived} tone={r.notReceived ? "danger" : undefined} />
                <Line icon="qr" label={t("creport.no_qr")} value={r.noQr} />
              </section>

              <SectionTitle icon="check">{t("creport.quality")}</SectionTitle>
              <section className="card px-4 py-1">
                {r.quality ? (
                  <>
                    <Line
                      icon="shield"
                      label={t("creport.quality_score")}
                      value={Math.round(r.quality.quality_score)}
                      tone={r.quality.quality_score >= 70 ? "ok" : "danger"}
                    />
                    <Line icon="check" label={t("creport.valid_rate")} value={`${r.quality.valid_rate_pct}%`} />
                    <Line
                      icon="scale"
                      label={t("creport.scale")}
                      value={t(r.quality.scale_drift_alert ? "creport.check_needed" : "creport.fine")}
                      tone={r.quality.scale_drift_alert ? "danger" : "ok"}
                    />
                    <Line
                      icon="list"
                      label={t("creport.rounding")}
                      value={t(r.quality.digit_heaping_alert ? "creport.check_needed" : "creport.fine")}
                      tone={r.quality.digit_heaping_alert ? "danger" : "ok"}
                    />
                  </>
                ) : (
                  <p className="py-3 text-muted">{t("creport.no_quality")}</p>
                )}
              </section>

              <SectionTitle icon="calendar">{t("trend.title")}</SectionTitle>
              <Trends awc={awc} cases={cases} measured={measured} handovers={handovers} scores={scores} />

              <SectionTitle icon="home">{t("visit2.title")}</SectionTitle>
              <section className="card flex flex-col gap-3 p-4">
                {(() => {
                  const apiVisit = visits.find((v) => v.awc_id === awc) ?? null;
                  const visitScore = apiVisit?.score_pct ?? r.visit?.score ?? null;
                  const visitAt = apiVisit?.visited_at ?? r.visit?.at ?? null;
                  const visitNotes = apiVisit?.notes ?? r.visit?.notes ?? null;
                  if (visitScore === null || !visitAt) {
                    return <p className="text-muted">{t("visit2.none_month")}</p>;
                  }
                  return (
                    <>
                      <Line icon="home" label={t("visit2.score")} value={`${visitScore}%`} tone={visitScore >= 75 ? "ok" : visitScore >= 50 ? "warn" : "danger"} />
                      <span className="flex items-center gap-3">
                        {r.visit?.photo && (
                          <img src={r.visit.photo} alt="" className="h-16 w-16 rounded-lg object-cover" />
                        )}
                        <span className="text-sm text-muted">
                          {dateText(visitAt)}
                          {visitNotes ? ` · ${visitNotes}` : ""}
                        </span>
                      </span>
                    </>
                  );
                })()}
                <Link to={`/centre-visit/${encodeURIComponent(awc)}`} className="btn-outline print:hidden">
                  <Icon name="check" size={20} />
                  {t("visit2.start")}
                </Link>
              </section>

              <SectionTitle icon="list">{t("note.title")}</SectionTitle>
              <SendNote awc={awc} />

              <button type="button" className="btn-primary print:hidden" disabled={printing} onClick={print}>
                <Icon name="download" />
                {t("creport.print")}
              </button>
            </>
          );
        }}
      </LoadView>
    </OfficerScreen>
  );
}

type Records = Pick<ReturnType<typeof summarise>, never> & {
  cases: CaseListResponse;
  measured: MeasurementHistoryItem[];
  handovers: HandoverListResponse;
  scores: QualityScoreRow[];
};

/** Three small bar charts (oldest to newest month) so it shows whether the centre is getting better or worse. */
function Trends({ awc, cases, measured, handovers, scores }: Records & { awc: string }) {
  const { t } = useTranslation("common");
  const monthName = useMonthName();
  const months = [...recentMonths()].reverse();
  const rows = months.map((month) => summarise(awc, month, cases, measured, handovers, scores));
  const charts: Array<{ key: string; values: number[]; unit: string; good: "up" | "down"; colour: string }> = [
    {
      key: "trend.measured",
      values: rows.map((row) => (row.children ? Math.round((row.measured / row.children) * 100) : 0)),
      unit: "%",
      good: "up",
      colour: "bg-brand",
    },
    {
      key: "trend.ration",
      values: rows.map((row) => (row.given ? Math.round((row.confirmed / row.given) * 100) : 0)),
      unit: "%",
      good: "up",
      colour: "bg-green-700",
    },
    { key: "trend.sam", values: rows.map((row) => row.sam), unit: "", good: "down", colour: "bg-red-700" },
  ];
  return (
    <section className="card grid grid-cols-3 gap-3 p-4">
      {charts.map((chart) => {
        const max = Math.max(1, ...chart.values);
        const [first, , last] = chart.values;
        const better = chart.good === "up" ? last > first : last < first;
        const worse = chart.good === "up" ? last < first : last > first;
        return (
          <figure key={chart.key} className="flex flex-col gap-1">
            <figcaption className="text-sm font-semibold leading-tight">{t(chart.key)}</figcaption>
            <div className="flex h-20 items-end gap-1.5" role="img" aria-label={`${t(chart.key)}: ${chart.values.join(", ")}`}>
              {chart.values.map((value, index) => (
                <span key={months[index]} className="flex flex-1 flex-col items-center justify-end gap-0.5">
                  <span className="text-[13px] font-bold">
                    {value}
                    {chart.unit}
                  </span>
                  <span
                    className={`w-full rounded-t ${chart.colour} ${index === 2 ? "" : "opacity-50"}`}
                    style={{ height: `${Math.max(4, (value / max) * 48)}px` }}
                  />
                </span>
              ))}
            </div>
            <span className="flex justify-between text-[12px] text-muted">
              {months.map((month) => (
                <span key={month}>{monthName(month).slice(0, 3)}</span>
              ))}
            </span>
            <span className={`text-sm font-bold ${better ? "text-ok" : worse ? "text-danger" : "text-muted"}`}>
              {t(better ? "trend.better" : worse ? "trend.worse" : "trend.same")}
            </span>
          </figure>
        );
      })}
    </section>
  );
}

/** A short note or task for the centre's worker; she sees it on her home page. */
function SendNote({ awc }: { awc: string }) {
  const { t } = useTranslation("common");
  const toast = useToast();
  const [text, setText] = useState("");
  const [due, setDue] = useState("");
  const [bad, setBad] = useState<"worker" | "text" | null>(null);
  const [workers, setWorkers] = useState<CentreWorkerItem[]>([]);
  const [to, setTo] = useState("");
  const [notes, setNotes] = useState<WorkerTaskResponse[]>([]);

  useEffect(() => {
    void phase3Client.listCentreWorkers(awc).then(setWorkers).catch(() => setWorkers([]));
    void phase3Client.listWorkerTasks(awc).then(setNotes).catch(() => setNotes([]));
  }, [awc]);

  const send = async () => {
    const worker = workers.find((item) => item.user_id === to);
    if (!worker) return setBad("worker");
    if (text.trim().length < 5) return setBad("text");
    try {
      const created = await phase3Client.createWorkerTask({
        awc_id: awc,
        to_user_id: worker.user_id,
        to_role: worker.role === "ASHA" ? "ASHA" : "AWW",
        note_text: text.trim(),
        due_date: due || undefined,
      });
      setNotes((prev) => [created, ...prev]);
      setText("");
      setDue("");
      setBad(null);
      toast(t("note.sent_to", { name: worker.full_name ?? worker.user_id }));
    } catch {
      toast("Could not send task");
    }
  };

  return (
    <section className="card flex flex-col gap-3 p-4 print:hidden">
      <div className="flex flex-col gap-1.5" role="radiogroup" aria-label={t("note.to")}>
        <span className="font-semibold">{t("note.to")}</span>
        <div className="grid grid-cols-2 gap-2">
          {workers.map((worker) => (
            <button
              key={worker.user_id}
              type="button"
              role="radio"
              aria-checked={to === worker.user_id}
              className={`flex min-h-[60px] flex-col items-start justify-center rounded-xl border-2 px-3 text-left ${
                to === worker.user_id ? "border-brand-dark bg-brand-soft" : "border-line bg-card"
              }`}
              onClick={() => {
                setTo(worker.user_id);
                if (bad === "worker") setBad(null);
              }}
            >
              <span className="font-bold leading-tight">{worker.full_name || worker.user_id}</span>
              <span className="text-sm text-muted">{t(`roles.${worker.role}`)}</span>
            </button>
          ))}
        </div>
      </div>
      <label className="flex flex-col gap-1.5">
        <span className="font-semibold">{t("note.text")}</span>
        <textarea
          className="field min-h-[96px] py-3"
          maxLength={300}
          value={text}
          placeholder={t("note.placeholder")}
          onChange={(event) => setText(event.target.value)}
        />
      </label>
      <label className="flex flex-col gap-1.5">
        <span className="font-semibold">{t("note.due")}</span>
        <input type="date" className="field" value={due} onChange={(event) => setDue(event.target.value)} />
      </label>
      <FieldError id="note-error">{bad === "worker" ? t("note.pick_worker") : bad === "text" ? t("note.too_short") : null}</FieldError>
      <button type="button" className="btn-primary" onClick={send}>
        <Icon name="right" />
        {t("note.send")}
      </button>
      {notes.length > 0 && (
        <ul className="flex flex-col divide-y divide-line">
          {notes.slice(0, 5).map((item) => (
            <li key={item.task_id} className="flex items-center justify-between gap-2 py-2 text-sm">
              <span className="min-w-0 break-words">
                {(item.to_user_id || item.to_role) && (
                  <span className="block font-semibold">{item.to_user_id ?? item.to_role}</span>
                )}
                {item.note_text}
              </span>
              <Tag tone={item.done ? "ok" : "warn"}>{t(item.done ? "note.done" : "note.open")}</Tag>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}

/** DPO aggregated centre quality inspection (strict zero-PII, no child/case/audit-sample calls). */
function DpoCentreInspectionView({ awc }: { awc: string }) {
  const { t } = useTranslation("common");
  const { user_id } = usePrincipal();
  const dateText = useDateText();
  const month = recentMonths()[0];
  const [result, reload] = useLoad(`${user_id}:dpo-visit:${awc}`, async () => {
    const [scores, scorecards, visits] = await Promise.all([
      apiClient.get<QualityScoreRow[]>("/api/v1/quality/awc-scores"),
      phase3Client.getCentreScorecards(month, awc).catch(() => [] as CentreScorecardItem[]),
      phase3Client.listCentreVisits(awc).catch(() => [] as SupervisionVisitResponse[]),
    ]);
    return {
      quality:
        scores
          .filter((item) => item.awc_id === awc)
          .sort((a, b) => b.computed_date.localeCompare(a.computed_date))[0] ?? null,
      scorecard: scorecards.find((s) => s.awc_id === awc) ?? null,
      visits,
    };
  });

  return (
    <OfficerScreen title="Centre Quality Inspection (Aggregated)" backTo="/quality">
      <Notice tone="grey" icon="shield">
        DPO Aggregate Oversight View — Individual child records, beneficiary names, and active cases are suppressed for DPDP compliance.
      </Notice>
      <section className="card flex items-center gap-2 p-4 text-lg font-bold">
        <Icon name="home" />
        {awc}
      </section>
      <LoadView result={result} reload={reload}>
        {({ quality, scorecard, visits }) => (
          <>
            <SectionTitle icon="scale">Aggregated Quality Metrics</SectionTitle>
            <section className="card px-4 py-1">
              {quality ? (
                <>
                  <Line
                    icon="shield"
                    label="Quality Score"
                    value={Math.round(quality.quality_score)}
                    tone={quality.quality_score >= 70 ? "ok" : "danger"}
                  />
                  <Line icon="calendar" label="Measured in 30 days" value={quality.trailing_30d_count} />
                  <Line icon="check" label="Correct (90d)" value={`${Math.round(quality.valid_rate_pct)}%`} />
                  <Line
                    icon="list"
                    label="Digit Heaping (90d)"
                    value={`${Math.round(quality.digit_heaping_pct)}%`}
                    tone={quality.digit_heaping_alert ? "danger" : "ok"}
                  />
                  <Line
                    icon="scale"
                    label="Scale Drift Alert"
                    value={t(quality.scale_drift_alert ? "creport.check_needed" : "creport.fine")}
                    tone={quality.scale_drift_alert ? "danger" : "ok"}
                  />
                  <Line icon="list" label="Copy-Paste Rate %" value={`${Math.round(quality.copy_paste_rate_pct)}%`} />
                </>
              ) : (
                <p className="py-3 text-muted">{t("creport.no_quality")}</p>
              )}
            </section>
            <SectionTitle icon="warning">Suppressed Monthly Counts</SectionTitle>
            <section className="card px-4 py-1">
              {scorecard ? (
                <>
                  <Line icon="scale" label="Measured Count" value={formatSuppressedCount(scorecard.measured_count)} />
                  <Line icon="warning" label="SAM Count" value={formatSuppressedCount(scorecard.sam_count)} tone={scorecard.sam_count > 0 ? "danger" : "ok"} />
                  <Line icon="scale" label="MAM Count" value={formatSuppressedCount(scorecard.mam_count)} tone={scorecard.mam_count > 0 ? "warn" : "ok"} />
                  <Line
                    icon="box"
                    label="Ration Confirmed"
                    value={
                      scorecard.total_handovers > 0
                        ? `${Math.round((scorecard.confirmed_count / scorecard.total_handovers) * 100)}%`
                        : "—"
                    }
                  />
                </>
              ) : (
                <p className="py-3 text-muted">No monthly aggregate scorecard recorded.</p>
              )}
            </section>
            <SectionTitle icon="home">Recorded Supervision Visits ({visits.length})</SectionTitle>
            <section className="card flex flex-col gap-2 p-4">
              {visits.length === 0 ? (
                <p className="text-sm text-muted">No supervision visits logged for this centre yet.</p>
              ) : (
                visits.slice(0, 5).map((v) => (
                  <div key={v.visit_id} className="flex items-center justify-between gap-2 border-b border-line py-2 text-sm last:border-0">
                    <div>
                      <p className="font-semibold">{dateText(v.visited_at)}</p>
                      {v.notes && <p className="text-xs text-muted">{v.notes}</p>}
                    </div>
                    <Tag tone={v.score_pct >= 75 ? "ok" : v.score_pct >= 50 ? "warn" : "danger"}>{v.score_pct}%</Tag>
                  </div>
                ))
              )}
            </section>
            <Link to={`/centre-report/${encodeURIComponent(awc)}`} className="btn-primary">
              <Icon name="calendar" />
              Open Full Aggregated Centre Report
            </Link>
          </>
        )}
      </LoadView>
    </OfficerScreen>
  );
}

/** Supervisor's centre visit: a checklist, a photo at the centre, and a score for the monthly report. */
export function CentreVisitPage() {
  const { t } = useTranslation("common");
  const { awc = "" } = useParams();
  const principal = usePrincipal();
  if (principal.role === "DPO") {
    return <DpoCentreInspectionView awc={awc} />;
  }
  const navigate = useNavigate();
  const toast = useToast();
  const [answers, setAnswers] = useState<Partial<Record<VisitItem, boolean>>>({});
  const [photo, setPhoto] = useState<Photo | null>(null);
  const [notes, setNotes] = useState("");
  const answered = VISIT_ITEMS.filter((item) => answers[item] !== undefined).length;
  const yes = VISIT_ITEMS.filter((item) => answers[item]).length;
  const score = Math.round((yes / VISIT_ITEMS.length) * 100);
  const ready = photo !== null && answered === VISIT_ITEMS.length;

  const [saving, setSaving] = useState(false);

  const save = async () => {
    if (!photo || answered < VISIT_ITEMS.length || saving) return;
    setSaving(true);
    const cleanNotes = notes.trim();
    const visit: CentreVisit = {
      id: newId("VISIT"),
      awc,
      at: new Date().toISOString(),
      answers: answers as Record<VisitItem, boolean>,
      score,
      photo: photo.dataUrl,
      notes: cleanNotes,
      by: principal.user_id,
    };
    try {
      if (apiClient.getMode() === "live") {
        await phase3Client.saveCentreVisit({
          awc_id: awc,
          checklist_json: answers as Record<string, boolean>,
          score_pct: score,
          notes: cleanNotes || undefined,
        });
      }
      addVisit(visit);
      window.dispatchEvent(new CustomEvent("poshan:centre-visit-saved"));
      toast(t("visit2.saved", { score }));
      navigate(`/centre-report/${encodeURIComponent(awc)}`, { replace: true });
    } catch {
      toast("Could not save centre visit to server.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <OfficerScreen title={t("visit2.title")} backTo={`/centre-report/${encodeURIComponent(awc)}`}>
      <section className="card flex items-center gap-2 p-4 text-lg font-bold">
        <Icon name="home" />
        {awc}
      </section>
      <section className="card flex flex-col gap-3 p-4">
        <h2 className="font-bold">1. {t("visit2.photo")}</h2>
        <PhotoProof label={t("visit2.photo_button")} value={photo} onChange={setPhoto} />
      </section>
      <section className={`card flex flex-col gap-2 p-4 transition-opacity ${photo ? "" : "opacity-50"}`}>
        <h2 className="font-bold">2. {t("visit2.checklist")}</h2>
        <fieldset disabled={!photo} className="flex flex-col gap-2">
          {VISIT_ITEMS.map((item) => (
            <div
              key={item}
              className={`flex min-h-[60px] items-center justify-between gap-3 rounded-xl border px-3 py-2 transition-colors ${
                answers[item] === undefined ? "border-transparent bg-[#E5E7EB] text-muted" : "border-line bg-white text-ink"
              }`}
            >
              <span className="font-semibold">{t(`visit2.i_${item}`)}</span>
              <span className="grid shrink-0 grid-cols-2 gap-1.5">
                {[true, false].map((value) => (
                  <button
                    key={String(value)}
                    type="button"
                    aria-pressed={answers[item] === value}
                    aria-label={`${t(`visit2.i_${item}`)}: ${t(value ? "ui.yes" : "ui.no")}`}
                    className={`flex h-11 w-14 items-center justify-center rounded-lg border-2 font-bold ${
                      answers[item] === value
                        ? value
                          ? "border-transparent bg-green-700 text-white"
                          : "border-transparent bg-red-700 text-white"
                        : "border-line bg-card"
                    }`}
                    onClick={() => setAnswers({ ...answers, [item]: value })}
                  >
                    <Icon name={value ? "check" : "close"} size={20} />
                  </button>
                ))}
              </span>
            </div>
          ))}
        </fieldset>
        <label className="flex flex-col gap-1.5 pt-2">
          <span className="font-semibold">{t("close.notes")}</span>
          <input className="field" maxLength={200} value={notes} disabled={!photo} onChange={(event) => setNotes(event.target.value)} />
        </label>
      </section>
      <Remeasure awc={awc} />
      <section className="card flex items-center justify-between p-4">
        <span className="font-bold">{t("visit2.score")}</span>
        <span className={`text-2xl font-bold ${score >= 75 ? "text-ok" : score >= 50 ? "text-warn" : "text-danger"}`}>
          {answered ? `${score}%` : "—"}
        </span>
      </section>
      <HoldButton label={t("visit2.save")} icon="check" disabled={!ready || saving} onDone={() => void save()} />
      {!ready && <p className="text-center text-sm text-muted">{t("visit2.finish_first")}</p>}
    </OfficerScreen>
  );
}

/** Children the server picked at random for the supervisor to weigh again, to check the worker's measurements. */
function Remeasure({ awc }: { awc: string }) {
  const { t } = useTranslation("common");
  const dateText = useDateText();
  const [result, reload] = useLoad(`audit-sample:${awc}`, () =>
    apiClient.get<RandomAuditSampleResponse>("/api/v1/analytics/random-audit-sample?sample_size=50"),
  );
  return (
    <section className="card flex flex-col gap-2 p-4">
      <h2 className="font-bold">3. {t("remeasure.title")}</h2>
      <LoadView result={result} reload={reload}>
        {(data) => {
          const items = data.items.filter((item) => item.awc_id === awc);
          return items.length === 0 ? (
            <Empty>{t("remeasure.none")}</Empty>
          ) : (
            <ul className="flex flex-col divide-y divide-line">
              {items.map((item) => (
                <li key={item.measurement_id} className="flex min-h-[52px] items-center justify-between gap-2">
                  <span className="font-mono font-semibold">{item.pseudonym_id}</span>
                  <span className="text-sm text-muted">{t("remeasure.last", { date: dateText(item.measurement_date) })}</span>
                </li>
              ))}
            </ul>
          );
        }}
      </LoadView>
    </section>
  );
}

/** All centres side by side for one month, weakest first, so the supervisor knows where to go. */
export function CompareCentresPage() {
  const { t } = useTranslation("common");
  const { user_id } = usePrincipal();
  const [params, setParams] = useSearchParams();
  const month = params.get("month") ?? recentMonths()[0];
  const [result, reload] = useLoad(`${user_id}:compare:${month}`, () =>
    phase3Client.getCentreScorecards(month),
  );

  return (
    <OfficerScreen title={t("compare.title")} backTo="/centre-report">
      <MonthPicker value={month} onChange={(next) => setParams({ month: next }, { replace: true })} />
      <LoadView result={result} reload={reload}>
        {(scorecards: CentreScorecardItem[]) => {
          if (scorecards.length === 0) return <Empty>{t("creport.none")}</Empty>;
          return scorecards.map((sc, index) => {
            const total = Math.round(sc.quality_score);
            const rationPct = sc.total_handovers > 0 ? Math.round((sc.confirmed_count / sc.total_handovers) * 100) : 100;
            return (
              <Link
                key={sc.awc_id}
                to={`/centre-report/${encodeURIComponent(sc.awc_id)}?month=${month}`}
                className={`card flex flex-col gap-2 border-l-4 p-4 ${total < 60 ? "border-l-red-700" : total < 75 ? "border-l-amber-500" : "border-l-green-700"}`}
              >
                <span className="flex items-center justify-between gap-2">
                  <span className="font-bold">
                    {index + 1}. {sc.awc_id}
                  </span>
                  <span className="flex items-center gap-2">
                    {index === 0 && scorecards.length > 1 && <Tag tone="danger">{t("compare.weakest")}</Tag>}
                    <span className={`text-xl font-bold ${total < 60 ? "text-danger" : total < 75 ? "text-warn" : "text-ok"}`}>{total}</span>
                  </span>
                </span>
                <span className="grid grid-cols-4 gap-1 text-center text-[13px]">
                  <Mini value={sc.measured_count} label={t("creport.measured")} />
                  <Mini value={sc.sam_count} label="SAM" tone={sc.sam_count ? "text-danger" : ""} />
                  <Mini value={`${rationPct}%`} label={t("compare.ration")} />
                  <Mini value={Math.round(sc.quality_score)} label={t("compare.quality")} />
                </span>
              </Link>
            );
          });
        }}
      </LoadView>
    </OfficerScreen>
  );
}
