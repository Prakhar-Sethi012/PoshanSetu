import { useState } from "react";
import { useTranslation } from "react-i18next";
import { Link, useSearchParams } from "react-router-dom";
import { apiClient } from "../../api/client";
import type { CaseListResponse, CaseWorklistItem, HandoverKpiResponse } from "../../api/types";
import { usePrincipal } from "../../core/auth/AuthContext";
import { Tag } from "../../core/ui/forms";
import { Icon, type IconName } from "../../core/ui/Icon";
import { Header, LanguageSelect, Main, MockBadge, OnlinePill, Screen } from "../../core/ui/layout";
import { LoadView, useLoad } from "../../core/ui/request";
import { dueState, flagTone, matchesTab, namesOf, type WorkTab } from "./people";

const AWW_TABS: WorkTab[] = ["all", "urgent", "remeasure", "discharged"];
const ASHA_TABS: WorkTab[] = ["all", "urgent", "newborn", "discharged"];

/** AWW: "My work". ASHA: "Home visits" (the server already limits cases to the village). */
export default function WorklistPage({ asha = false }: { asha?: boolean }) {
  const { t } = useTranslation("common");
  const principal = usePrincipal();
  const [params] = useSearchParams();
  const tabs = asha ? ASHA_TABS : AWW_TABS;
  const wanted = params.get("tab") as WorkTab | null;
  const [tab, setTab] = useState<WorkTab>(wanted && tabs.includes(wanted) ? wanted : "all");
  const [result, reload] = useLoad(principal.user_id, async () => {
    const [cases, kpi] = await Promise.all([
      apiClient.get<CaseListResponse>("/api/v1/cases?limit=200"),
      apiClient.get<HandoverKpiResponse>("/api/v1/handovers/kpi"),
    ]);
    return { cases, kpi };
  });

  return (
    <Screen nav>
      <Header
        title={t(asha ? "work.visits" : "work.title")}
        backTo={asha ? undefined : "/home"}
        action={<LanguageSelect />}
      >
        {asha && (
          <div className="mt-2">
            <OnlinePill />
          </div>
        )}
      </Header>
      <Main>
        <LoadView result={result} reload={reload}>
          {({ cases, kpi }) => {
            const open = cases.items.filter((item) => matchesTab(item, "all"));
            const now = new Date();
            const due = open.filter((item) =>
              ["overdue", "today"].includes(dueState(item.sla_due_at, now)),
            ).length;
            const shown = open.filter((item) => matchesTab(item, tab));
            return (
              <>
                <div className="flex justify-end">
                  <MockBadge />
                </div>
                <div className="grid grid-cols-3 gap-2">
                  <Tile value={kpi.verified_deliveries} label={t("work.verified")} tone="text-ok" />
                  <Tile value={kpi.pending_ack} label={t("work.waiting")} tone="text-warn" />
                  <Tile value={due} label={t("work.due")} tone="text-danger" />
                </div>
                <div className={`grid gap-2 ${asha ? "grid-cols-2" : "grid-cols-3"}`}>
                  {asha ? (
                    <>
                      <Action to="/pregnant" icon="heart" label={t("work.mother_baby")} />
                      <Action to="/ration-check" icon="box" label={t("cosign.title")} />
                    </>
                  ) : (
                    <>
                      <Action to="/beneficiaries/add" icon="plus" label={t("ben.add")} />
                      <Action to="/ration" icon="box" label={t("ration.title")} />
                      <Action to="/ration" icon="qr" label={t("cap.scan")} />
                    </>
                  )}
                </div>
                <div className="grid grid-cols-4 gap-1" role="tablist">
                  {tabs.map((item) => (
                    <button
                      key={item}
                      type="button"
                      role="tab"
                      aria-selected={tab === item}
                      className={`min-h-[48px] rounded-full border-2 px-1 text-sm font-semibold leading-tight ${
                        tab === item ? "border-brand-dark bg-brand-dark text-white" : "border-line bg-card"
                      }`}
                      onClick={() => setTab(item)}
                    >
                      {t(`work.tab_${item}`)}
                    </button>
                  ))}
                </div>
                {shown.length === 0 && <p className="card p-4">{t("work.none")}</p>}
                {shown.map((item) => (
                  <CaseCard key={item.case_id} item={item} now={now} asha={asha} />
                ))}
                {cases.total > cases.items.length && <p className="text-muted">{t("work.more")}</p>}
              </>
            );
          }}
        </LoadView>
      </Main>
    </Screen>
  );
}

function Tile({ value, label, tone }: { value: number; label: string; tone: string }) {
  return (
    <div className="card flex flex-col items-center p-3 text-center">
      <span className={`text-2xl font-bold ${tone}`}>{value}</span>
      <span className="text-sm leading-tight">{label}</span>
    </div>
  );
}

function Action({ to, icon, label }: { to: string; icon: IconName; label: string }) {
  return (
    <Link
      to={to}
      className="card flex min-h-[84px] flex-col items-center justify-center gap-1 p-2 text-center text-sm font-bold leading-tight"
    >
      <Icon name={icon} />
      {label}
    </Link>
  );
}

function CaseCard({ item, now, asha }: { item: CaseWorklistItem; now: Date; asha: boolean }) {
  const { t } = useTranslation("common");
  const { name, mother } = namesOf(item);
  const due = dueState(item.sla_due_at, now);
  const pid = encodeURIComponent(item.pseudonym_id);
  return (
    <article className="card flex flex-col gap-3 p-4">
      <div>
        <p className="break-words text-lg font-bold">{name}</p>
        {mother && <p className="text-sm text-muted">{t("person.mother", { name: mother })}</p>}
        <p className="mt-1 flex flex-wrap gap-2">
          {/* A doubtful measurement must not be shown as a normal child. */}
          {!(item.status === "PENDING_REMEASURE" && item.tier1_primary_flag === "NORMAL") && (
            <Tag tone={flagTone(item.tier1_primary_flag)}>{t(`flag.${item.tier1_primary_flag}`)}</Tag>
          )}
          {item.status === "PENDING_REMEASURE" && <Tag tone="warn">{t("work.tab_remeasure")}</Tag>}
          {due !== "none" && (
            <Tag tone={due === "later" ? "grey" : "danger"}>{t(`work.due_${due}`)}</Tag>
          )}
        </p>
      </div>
      <div className={`grid gap-2 ${asha ? "grid-cols-1" : "grid-cols-2"}`}>
        <Link to={`/cases/${encodeURIComponent(item.case_id)}`} className="btn-outline">
          {t(asha ? "work.visit" : "work.open")}
        </Link>
        {!asha && (
          <Link
            to={`/child/${pid}/measure`}
            className="flex min-h-[48px] items-center justify-center rounded-xl bg-brand-dark px-4 font-semibold text-white"
          >
            {t("measure.title")}
          </Link>
        )}
      </div>
    </article>
  );
}
