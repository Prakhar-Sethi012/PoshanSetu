import { useState } from "react";
import { useTranslation } from "react-i18next";
import { Link, useSearchParams } from "react-router-dom";
import { apiClient } from "../../api/client";
import type { CaseListResponse, CaseWorklistItem, HandoverKpiResponse } from "../../api/types";
import { usePrincipal } from "../../core/auth/AuthContext";
import { Tag } from "../../core/ui/forms";
import { Icon, type IconName } from "../../core/ui/Icon";
import { Header, LanguageSelect, Main, OnlinePill, Screen, Empty } from "../../core/ui/layout";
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
  const [tab] = useState<WorkTab>(wanted && tabs.includes(wanted) ? wanted : "all");
  const [onlyDue, setOnlyDue] = useState(false);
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
        beside={asha ? <OnlinePill /> : undefined}
        action={<LanguageSelect />}
      />
      <Main>
        <LoadView result={result} reload={reload}>
          {({ cases, kpi }) => {
            const open = cases.items.filter((item) => matchesTab(item, "all"));
            const now = new Date();
            const isDue = (item: CaseWorklistItem) => ["overdue", "today"].includes(dueState(item.sla_due_at, now));
            const due = open.filter(isDue).length;
            const shown = open.filter((item) => matchesTab(item, tab) && (!onlyDue || isDue(item)));
            return (
              <>
                <div className="grid grid-cols-3 gap-2">
                  <Tile value={kpi.verified_deliveries} label={t("work.verified")} tone="text-ok" />
                  <Link to={asha ? "/ration-check" : "/ration"} className="card flex flex-col items-center p-2 text-center active:scale-95">
                    <span className="text-xl font-bold text-warn">{kpi.pending_ack}</span>
                    <span className="text-xs font-semibold leading-tight">{t("work.waiting")}</span>
                  </Link>
                  <button
                    type="button"
                    aria-pressed={onlyDue}
                    className={`card flex flex-col items-center p-2 text-center active:scale-95 ${onlyDue ? "ring-2 ring-[var(--brand-dark)]" : ""}`}
                    onClick={() => setOnlyDue(!onlyDue)}
                  >
                    <span className="text-xl font-bold text-danger">{due}</span>
                    <span className="text-xs font-semibold leading-tight">{t("work.due")}</span>
                  </button>
                </div>
                <div className="grid grid-cols-2 gap-2">
                  {asha ? (
                    <>
                      <Action to="/pregnant" icon="heart" label={t("work.mother_baby")} />
                      <Action to="/ration-check" icon="box" label={t("cosign.title")} />
                    </>
                  ) : (
                    <>
                      <Action to="/beneficiaries/add" icon="plus" label={t("ben.add")} />
                      <Action to="/ration" icon="box" label={t("ration.title")} />
                    </>
                  )}
                </div>
                {shown.length === 0 && <Empty>{t("work.none")}</Empty>}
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
    <div className="card flex flex-col items-center p-2 text-center">
      <span className={`text-xl font-bold ${tone}`}>{value}</span>
      <span className="text-xs font-semibold leading-tight">{label}</span>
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
  const casePath = encodeURIComponent(item.case_id);
  const isHospitalReferred =
    item.status === "REFERRED" ||
    item.status === "REFERRED_PHC" ||
    item.status === "ARRIVED_VERIFIED";
  const isInFacilityOrPost =
    isHospitalReferred ||
    item.status === "IN_NRC_CARE" ||
    item.status === "POST_DISCHARGE_FOLLOWUP";
  const statusCue = isHospitalReferred
    ? "Waiting for PHC Doctor visit — referral active"
    : item.status === "IN_NRC_CARE"
      ? "Admitted in hospital / NRC care"
      : item.status === "POST_DISCHARGE_FOLLOWUP"
        ? "60-day post-discharge follow-up active"
        : null;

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
        {!asha && statusCue && (
          <p className="mt-2 rounded-lg bg-brand-soft px-3 py-1.5 text-xs font-semibold text-brand-dark">
            {statusCue}
          </p>
        )}
      </div>
      {asha ? (
        <div className="grid grid-cols-1 gap-2">
          <Link to={`/cases/${casePath}`} className="btn-outline">
            {t("work.visit")}
          </Link>
        </div>
      ) : isHospitalReferred ? (
        <div className="grid grid-cols-2 gap-2">
          <Link to={`/cases/${casePath}`} className="btn-primary">
            {t("work.open")}
          </Link>
          <Link to={`/cases/${casePath}/referral`} className="btn-outline">
            Show referral slip
          </Link>
        </div>
      ) : isInFacilityOrPost ? (
        <div className="grid grid-cols-1 gap-2">
          <Link to={`/cases/${casePath}`} className="btn-primary">
            {t("work.open")}
          </Link>
        </div>
      ) : (
        <div className="grid grid-cols-2 gap-2">
          <Link to={`/cases/${casePath}`} className="btn-outline">
            {t("work.open")}
          </Link>
          <Link
            to={`/child/${pid}/measure`}
            className="flex min-h-[48px] items-center justify-center rounded-xl bg-brand-dark px-4 font-semibold text-white"
          >
            {t("measure.title")}
          </Link>
        </div>
      )}
    </article>
  );
}
