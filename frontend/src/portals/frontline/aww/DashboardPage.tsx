import { useCallback, useEffect, useState, type ReactNode } from "react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";
import { apiClient } from "../../../api/client";
import type {
  CaseListResponse,
  HandoverKpiResponse,
  MeasurementListResponse,
} from "../../../api/types";
import { usePrincipal } from "../../../core/auth/AuthContext";
import { errorKey } from "../../../core/errors";
import { useSettings } from "../../../core/settings/SettingsContext";
import { readJson, scopedKey, writeJson } from "../../../core/storage";
import { Icon, type IconName } from "../../../core/ui/Icon";
import {
  DemoBadge,
  Header,
  LanguageSelect,
  Main,
  MockBadge,
  OnlinePill,
  Screen,
  SectionTitle,
} from "../../../core/ui/layout";
import { useToast } from "../../../core/ui/Toast";
import { intlLocale } from "../../../i18n/languages";
import { CATEGORIES, DEMO_TOTAL } from "./categories";
import { CategoryCard } from "./CategoryCard";
import {
  DEMO_CHILDREN,
  EMPTY_DAY,
  TRACK_KINDS,
  dayKey,
  summarize,
  type DayRecord,
} from "./dailyTrack";
import { summarizeWork, type WorkSummary } from "./dashboardSummary";
import { fromDateKey, toDateKey } from "./dates";

type Load = { state: "loading" } | { state: "error"; key: string } | { state: "ok"; work: WorkSummary };

const KIND_ICON: Record<string, IconName> = { attendance: "check", snack: "cookie", meal: "bowl" };
const IDS = DEMO_CHILDREN.map((child) => child.id);

export default function DashboardPage() {
  const { t } = useTranslation(["common", "errors"]);
  const { language } = useSettings();
  const principal = usePrincipal();
  const toast = useToast();
  const today = toDateKey(new Date());
  const openKey = scopedKey(principal, `open:${today}`);
  const [opened, setOpened] = useState<boolean | null>(() => readJson<boolean | null>(openKey, null));
  const [load, setLoad] = useState<Load>({ state: "loading" });
  const day = readJson<DayRecord>(scopedKey(principal, dayKey(today)), EMPTY_DAY);

  const fetchWork = useCallback(async () => {
    setLoad({ state: "loading" });
    try {
      const [cases, kpi, measured] = await Promise.all([
        apiClient.get<CaseListResponse>("/api/v1/cases?limit=200"),
        apiClient.get<HandoverKpiResponse>("/api/v1/handovers/kpi"),
        apiClient.get<MeasurementListResponse>("/api/v1/measurements?limit=200"),
      ]);
      setLoad({ state: "ok", work: summarizeWork(cases, kpi, measured, today.slice(0, 7)) });
    } catch (error) {
      setLoad({ state: "error", key: errorKey(error) });
    }
  }, [today]);

  useEffect(() => {
    void fetchWork();
  }, [fetchWork]);

  const chooseOpen = (value: boolean) => {
    if (!writeJson(openKey, value)) return toast(t("storage", { ns: "errors" }));
    setOpened(value);
    toast(t("dash.saved_phone"));
  };

  const soon = () => toast(t("ui.coming_soon"));
  const number = new Intl.NumberFormat(intlLocale(language));
  const dateText = new Intl.DateTimeFormat(intlLocale(language), {
    day: "numeric",
    month: "short",
  }).format(fromDateKey(today));

  const openButton = (value: boolean, label: string, icon: IconName) => (
    <button
      type="button"
      aria-pressed={opened === value}
      className={`flex min-h-[52px] items-center justify-center gap-2 rounded-xl border-2 px-2 font-semibold ${
        opened === value ? "border-brand-dark bg-brand-dark text-white" : "border-line bg-card"
      }`}
      onClick={() => chooseOpen(value)}
    >
      <Icon name={icon} size={20} />
      {label}
    </button>
  );

  return (
    <Screen nav>
      <Header
        title={t("app_name")}
        subtitle={principal.awc_id ? t("dash.centre", { id: principal.awc_id }) : undefined}
        action={<LanguageSelect />}
      >
        <div className="mt-2">
          <OnlinePill />
        </div>
      </Header>
      <Main>
        {load.state === "ok" && load.work.urgent > 0 && (
          <Link
            to="/worklist?tab=urgent"
            className="flex items-center gap-2 rounded-2xl bg-warn-soft p-4 font-semibold text-warn"
          >
            <Icon name="warning" />
            <span className="flex-1">{t("dash.urgent", { count: load.work.urgent })}</span>
            <MockBadge />
          </Link>
        )}

        <section className="card flex flex-col gap-3 p-4">
          <div className="flex items-center justify-between gap-2">
            <h2 className="flex items-center gap-2 font-bold">
              <Icon name="calendar" size={20} />
              {t("dash.status_title")} · {dateText}
            </h2>
            <button
              type="button"
              className="flex min-h-[48px] items-center gap-2 rounded-xl border-2 border-line px-3 font-semibold"
              onClick={soon}
            >
              <Icon name="camera" size={20} />
              {t("dash.photo")}
            </button>
          </div>
          <p className="text-lg font-bold">{t("dash.opened")}</p>
          <div className="grid grid-cols-2 gap-3">
            {openButton(true, t("dash.yes_open"), "check")}
            {openButton(false, t("dash.no_closed"), "close")}
          </div>
          {opened !== null && <p className="text-sm text-muted">{t("dash.saved_phone")}</p>}
        </section>

        <SectionTitle right={<DemoBadge />}>
          {t("dash.registry")} · {t("dash.total", { count: DEMO_TOTAL })}
        </SectionTitle>
        <div className="grid grid-cols-2 gap-3">
          {CATEGORIES.map((item) => (
            <Link key={item.id} to={`/beneficiaries/list/${item.id}`} className="block">
              <CategoryCard category={item} />
            </Link>
          ))}
        </div>

        <SectionTitle right={<DemoBadge />}>{t("dash.tracking")}</SectionTitle>
        <div className="grid grid-cols-3 gap-3">
          {TRACK_KINDS.map((kind) => {
            const sum = summarize(day, kind, IDS);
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
                  {number.format(sum.yes)}
                  <span className="text-sm font-normal text-muted"> / {number.format(sum.total)}</span>
                </span>
                <span className="h-2 overflow-hidden rounded-full bg-line">
                  <span
                    className="block h-full bg-brand"
                    style={{ width: `${(sum.yes / sum.total) * 100}%` }}
                  />
                </span>
              </Link>
            );
          })}
        </div>

        <SectionTitle right={<MockBadge />}>{t("dash.field")}</SectionTitle>
        {load.state === "loading" && <p role="status">{t("ui.loading")}</p>}
        {load.state === "error" && (
          <div role="alert" className="card flex flex-col gap-3 p-4">
            <p className="font-semibold text-danger">{t(load.key, { ns: "errors" })}</p>
            <button type="button" className="btn-outline" onClick={() => void fetchWork()}>
              {t("ui.retry")}
            </button>
          </div>
        )}
        {load.state === "ok" && (
          <>
            <WorkRow
              icon="heart"
              title={t("dash.visits")}
              subtitle={t("dash.visits_sub", { count: load.work.followUps })}
              badge={load.work.followUps > 0 && t("dash.due_badge", { count: load.work.followUps })}
              to="/worklist?tab=discharged"
            />
            <WorkRow
              icon="scale"
              title={t("dash.growth")}
              subtitle={t("dash.growth_sub", { count: load.work.measured })}
              badge={load.work.sam > 0 && t("dash.sam_badge", { count: load.work.sam })}
              to="/worklist"
            />
            <WorkRow
              icon="box"
              title={t("dash.ration")}
              subtitle={t("dash.ration_sub", {
                verified: load.work.verified,
                pending: load.work.pending,
              })}
              badge={false}
              to="/ration"
            />
          </>
        )}
      </Main>
    </Screen>
  );
}

interface WorkRowProps {
  icon: IconName;
  title: string;
  subtitle: string;
  badge: ReactNode;
  to: string;
}

function WorkRow({ icon, title, subtitle, badge, to }: WorkRowProps) {
  return (
    <Link to={to} className="card flex min-h-[76px] items-center gap-3 p-3">
      <span className="rounded-xl bg-brand-soft p-3">
        <Icon name={icon} />
      </span>
      <span className="min-w-0 flex-1">
        <span className="block font-bold">{title}</span>
        <span className="block text-sm text-muted">{subtitle}</span>
      </span>
      {badge && (
        <span className="rounded-lg bg-coral px-2 py-1 text-sm font-bold text-white">{badge}</span>
      )}
      <Icon name="right" size={20} />
    </Link>
  );
}
