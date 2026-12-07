import { useState } from "react";
import { SyncReminder } from "../MorePages";
import { useTranslation } from "react-i18next";
import ashaArt from "../../../assets/art/role-asha.svg";
import pregnantArt from "../../../assets/art/cat-pregnant.jpg";
import toddlerArt from "../../../assets/art/cat-toddler.jpg";
import { Link } from "react-router-dom";
import { apiClient } from "../../../api/client";
import { usePortalState } from "../../../api/mocks/portalState";
import type {
  AshaVisitApiItem,
  CaseListResponse,
  CaseWorklistItem,
  ConsentHistoryResponse,
  HandoverListResponse,
  PostDischargeTimelineResponse,
} from "../../../api/types";
import { usePrincipal } from "../../../core/auth/AuthContext";
import { Tag } from "../../../core/ui/forms";
import { Icon, type IconName } from "../../../core/ui/Icon";
import { Empty, Header, LanguageSelect, Main, OnlinePill, Screen, SectionTitle } from "../../../core/ui/layout";
import { LoadView, useLoad } from "../../../core/ui/request";
import { useDateText } from "../ChildPages";
import { namesOf } from "../people";

type AshaTab = "all" | "hbnc" | "anc" | "nrc";

interface PostNrcEntry {
  caseItem: CaseWorklistItem;
  timeline: PostDischargeTimelineResponse;
  consentActive: boolean;
}

export default function AshaHomePage() {
  const { t } = useTranslation("common");
  const principal = usePrincipal();
  const dateText = useDateText();
  const portal = usePortalState();
  const [tab, setTab] = useState<AshaTab>("all");

  const [result, reload] = useLoad(`asha-home:${principal.user_id}`, async () => {
    const [casesRes, handoversRes, visitsRes] = await Promise.all([
      apiClient.get<CaseListResponse>("/api/v1/cases?limit=200"),
      apiClient.get<HandoverListResponse>("/api/v1/handovers?status=PENDING_BENEFICIARY_ACK&limit=50"),
      apiClient.get<AshaVisitApiItem[]>("/api/v1/asha/visits").catch(() => []),
    ]);

    const postNrcCases = casesRes.items.filter(
      (item) => item.status === "POST_DISCHARGE_FOLLOWUP",
    );
    const postNrcEntries: PostNrcEntry[] = await Promise.all(
      postNrcCases.map(async (caseItem) => {
        const [timeline, consent] = await Promise.all([
          apiClient.get<PostDischargeTimelineResponse>(
            `/api/v1/cases/${encodeURIComponent(caseItem.case_id)}/post-discharge-timeline`,
          ),
          apiClient
            .get<ConsentHistoryResponse>(
              `/api/v1/consent/${encodeURIComponent(caseItem.pseudonym_id)}`,
            )
            .catch(() => ({ pseudonym_id: caseItem.pseudonym_id, active_consent: null, history: [] })),
        ]);
        const consentActive = Boolean(consent.active_consent?.phc_referral_sharing);
        return { caseItem, timeline, consentActive };
      }),
    );

    const missedAncCases = casesRes.items.filter(
      (item) =>
        !item.status.startsWith("CLOSED_") &&
        item.tier1_primary_flag === "PW_MISSED_ANC",
    );

    const referralCases = casesRes.items.filter(
      (item) =>
        !item.status.startsWith("CLOSED_") &&
        (item.status === "REFERRED" ||
          item.status === "CONFIRMED_CASE" ||
          item.status === "ARRIVED_VERIFIED" ||
          item.status === "IN_NRC_CARE" ||
          item.is_express_lane),
    );

    return {
      casesRes,
      pendingHandovers: handoversRes.items.filter((h) => h.status === "PENDING_BENEFICIARY_ACK"),
      postNrcEntries,
      missedAncCases,
      referralCases,
      apiVisits: visitsRes,
    };
  });

  return (
    <Screen nav>
      <Header
        title={t("asha.home_title")}
        subtitle={t("roles.ASHA")}
        beside={<OnlinePill />}
        action={<LanguageSelect />}
      />
      <Main>
        <SyncReminder />
        <LoadView result={result} reload={reload}>
          {({ pendingHandovers, postNrcEntries, missedAncCases, referralCases, apiVisits }) => {
            const visitsSource =
              apiVisits.length > 0
                ? apiVisits.map((v) => {
                    const localMatch = portal.ashaVisits.find((p) => p.visit_id === v.asha_visit_id);
                    return {
                      visit_id: v.asha_visit_id,
                      kind: (v.visit_type === "HIGH_RISK_ANC" ? "HIGH_RISK_ANC" : "HBNC") as "HBNC" | "HIGH_RISK_ANC",
                      beneficiary_name: localMatch?.beneficiary_name ?? v.pseudonym_id ?? v.asha_visit_id,
                      mother_name: localMatch?.mother_name,
                      awc_id: v.awc_id,
                      status: v.status as "DUE" | "COMPLETED" | "REFERRED_PHC",
                      hbnc_day: v.day_offset ?? localMatch?.hbnc_day,
                      is_lbw: localMatch?.is_lbw ?? false,
                      birth_weight_kg: localMatch?.birth_weight_kg,
                      hb_g_dl: localMatch?.hb_g_dl,
                      hypertension: localMatch?.hypertension ?? false,
                    };
                  })
                : portal.ashaVisits;
            const dueVisits = visitsSource.filter((v) => v.status === "DUE");
            const hbncVisits = visitsSource.filter((v) => v.kind === "HBNC");
            const ancVisits = visitsSource.filter((v) => v.kind === "HIGH_RISK_ANC");
            const openNrcTasks = postNrcEntries.reduce(
              (acc, entry) =>
                acc + entry.timeline.tasks.filter((task) => task.status !== "COMPLETED").length,
              0,
            );
            const pendingEscorts = referralCases.filter(
              (c) =>
                !portal.escorts[c.case_id] ||
                portal.escorts[c.case_id].status !== "ACCOMPANIED",
            ).length;
            const pendingCosigns = pendingHandovers.filter((h) => !h.child_qr_present).length || pendingHandovers.length;

            return (
              <>
                {/* Only the cards that open other pages; the visit filters are the tab row below (no duplicates). */}
                <div className="grid grid-cols-2 gap-2.5">
                  <SummaryLink
                    to="/asha/referrals"
                    value={pendingEscorts}
                    label={t("asha.card_urgent_escorts")}
                    sub={t("asha.card_escorts_sub")}
                    tone="text-danger"
                  />
                  <SummaryLink
                    to="/asha/ration-cosign"
                    value={pendingCosigns}
                    label={t("asha.card_pending_cosign")}
                    sub={t("asha.card_cosign_sub")}
                    tone="text-ok"
                  />
                </div>

                <div className="grid grid-cols-3 gap-2">
                  <QuickAction to="/asha/vhsnd" icon="calendar" art={ashaArt} label={t("asha.vhsnd_due")} />
                  <QuickAction to="/asha/vhsnd?tab=flag" icon="plus" art={pregnantArt} label={t("asha.flag_birth_preg")} />
                  <QuickAction to="/asha/vhsnd?tab=muac" icon="scale" art={toddlerArt} label={t("asha.community_muac")} />
                </div>

                <div className="grid grid-cols-4 gap-1" role="tablist">
                  {(
                    [
                      ["all", "asha.tab_all"],
                      ["hbnc", "asha.tab_hbnc"],
                      ["anc", "asha.tab_anc"],
                      ["nrc", "asha.tab_nrc"],
                    ] as Array<[AshaTab, string]>
                  ).map(([key, labelKey]) => (
                    <button
                      key={key}
                      type="button"
                      role="tab"
                      aria-selected={tab === key}
                      className={`min-h-[48px] rounded-full border-2 px-1 text-xs font-semibold leading-tight ${
                        tab === key
                          ? "border-brand-dark bg-brand-dark text-white"
                          : "border-line bg-card text-ink"
                      }`}
                      onClick={() => setTab(key)}
                    >
                      {t(labelKey)} ({key === "all" ? dueVisits.length : key === "hbnc" ? hbncVisits.length : key === "anc" ? ancVisits.length : openNrcTasks})
                    </button>
                  ))}
                </div>

                {(tab === "all" || tab === "hbnc") && (
                  <>
                    <SectionTitle icon="heart">{t("asha.hbnc_section")}</SectionTitle>
                    {hbncVisits.length === 0 && <Empty>{t("work.none")}</Empty>}
                    {hbncVisits.map((visit) => (
                      <article key={visit.visit_id} className="card flex flex-col gap-3 p-4">
                        <div className="flex items-start justify-between gap-2">
                          <div className="min-w-0">
                            <p className="break-words text-lg font-bold">{visit.beneficiary_name}</p>
                            {visit.mother_name && (
                              <p className="text-sm text-muted">
                                {t("person.mother", { name: visit.mother_name })} · {visit.awc_id}
                              </p>
                            )}
                          </div>
                          <Tag
                            tone={
                              visit.status === "COMPLETED"
                                ? "ok"
                                : visit.status === "REFERRED_PHC"
                                  ? "danger"
                                  : "warn"
                            }
                          >
                            {t(`asha.visit_${visit.status}`)}
                          </Tag>
                        </div>
                        <div className="flex flex-wrap gap-2">
                          {visit.hbnc_day !== undefined && (
                            <Tag tone="grey">{t("asha.hbnc_day", { day: visit.hbnc_day })}</Tag>
                          )}
                          {visit.is_lbw && (
                            <Tag tone="danger">
                              {t("asha.lbw_priority", {
                                kg: visit.birth_weight_kg?.toFixed(1) ?? "—",
                              })}
                            </Tag>
                          )}
                        </div>
                        <Link
                          to={`/asha/visit/${encodeURIComponent(visit.visit_id)}`}
                          className={visit.status === "DUE" ? "btn-primary" : "btn-outline"}
                        >
                          {t(visit.status === "DUE" ? "visit.start" : "asha.view_log")}
                        </Link>
                      </article>
                    ))}
                  </>
                )}

                {(tab === "all" || tab === "anc") && (
                  <>
                    <SectionTitle icon="warning">{t("asha.anc_section")}</SectionTitle>
                    {ancVisits.length === 0 && <Empty>{t("work.none")}</Empty>}
                    {ancVisits.map((visit) => (
                      <article key={visit.visit_id} className="card flex flex-col gap-3 p-4">
                        <div className="flex items-start justify-between gap-2">
                          <div className="min-w-0">
                            <p className="break-words text-lg font-bold">{visit.beneficiary_name}</p>
                            <p className="text-sm text-muted">{visit.awc_id}</p>
                          </div>
                          <Tag
                            tone={
                              visit.status === "COMPLETED"
                                ? "ok"
                                : visit.status === "REFERRED_PHC"
                                  ? "danger"
                                  : "warn"
                            }
                          >
                            {t(`asha.visit_${visit.status}`)}
                          </Tag>
                        </div>
                        <div className="flex flex-wrap gap-2">
                          {visit.hb_g_dl !== undefined && visit.hb_g_dl < 7 && (
                            <Tag tone="danger">{t("asha.hb_severe", { hb: visit.hb_g_dl })}</Tag>
                          )}
                          {visit.hypertension && (
                            <Tag tone="danger">{t("asha.hypertension")}</Tag>
                          )}
                        </div>
                        <Link
                          to={`/asha/visit/${encodeURIComponent(visit.visit_id)}`}
                          className={visit.status === "DUE" ? "btn-primary" : "btn-outline"}
                        >
                          {t(visit.status === "DUE" ? "visit.start" : "asha.view_log")}
                        </Link>
                      </article>
                    ))}
                  </>
                )}

                {(tab === "all" || tab === "anc") && missedAncCases.length > 0 && (
                  <>
                    <SectionTitle icon="warning">Missed ANC Silence Alerts (48h SLA)</SectionTitle>
                    {missedAncCases.map((mc) => (
                      <article key={mc.case_id} className="card flex flex-col gap-2 border-l-4 border-amber-500 p-4">
                        <div className="flex items-start justify-between gap-2">
                          <div>
                            <p className="font-bold text-ink">Beneficiary {mc.pseudonym_id}</p>
                            <p className="text-xs text-muted">Pending ANC Follow-up · Action due within 48h</p>
                          </div>
                          <Tag tone="danger">48h SLA</Tag>
                        </div>
                        <p className="text-xs text-slate-600">
                          Closure requires one proof: New ANC Checkup / Hb, Delivery Recorded, or Record Migrated Out.
                        </p>
                      </article>
                    ))}
                  </>
                )}

                {(tab === "all" || tab === "nrc") && (
                  <>
                    <SectionTitle icon="calendar">{t("asha.post_nrc_section")}</SectionTitle>
                    {postNrcEntries.length === 0 && <Empty>{t("work.none")}</Empty>}
                    {postNrcEntries.map(({ caseItem, timeline, consentActive }) => {
                      const { name, mother } = namesOf(caseItem);
                      const nextTask = timeline.tasks.find((task) => task.status !== "COMPLETED");
                      const careNote = portal.counterReferrals[caseItem.case_id];
                      return (
                        <article key={caseItem.case_id} className="card flex flex-col gap-3 p-4">
                          <div className="flex items-start justify-between gap-2">
                            <div className="min-w-0">
                              <p className="break-words text-lg font-bold">{name}</p>
                              {mother && (
                                <p className="text-sm text-muted">{t("person.mother", { name: mother })}</p>
                              )}
                            </div>
                            <Tag tone="warn">{t("doctor.discharged_watch")}</Tag>
                          </div>
                          <p className="text-xs font-semibold text-muted">
                            Today: {dateText(new Date().toISOString())}
                          </p>
                          <div className="flex flex-wrap gap-1.5">
                            {timeline.tasks.map((task) => {
                              const dueWeekday = new Date(task.due_at).toLocaleDateString(undefined, {
                                weekday: "short",
                                day: "numeric",
                                month: "short",
                              });
                              return (
                                <Tag
                                  key={task.task_id}
                                  tone={task.status === "COMPLETED" ? "ok" : task === nextTask ? "warn" : "grey"}
                                >
                                  {t("case.day", { day: task.day_offset })}{" "}
                                  {task.status === "COMPLETED" ? "✓" : `· ${dueWeekday}`}
                                </Tag>
                              );
                            })}
                          </div>
                          {consentActive && (timeline.counter_referral_note || careNote) && (
                            <div className="rounded-xl bg-brand-soft p-3 text-sm">
                              <p className="font-bold text-brand-dark">{t("asha.counter_referral_note")}</p>
                              <p className="mt-0.5 text-ink">{timeline.counter_referral_note ?? careNote?.care_note}</p>
                            </div>
                          )}
                          {nextTask && (
                            <Link
                              to={`/cases/${encodeURIComponent(caseItem.case_id)}/visit?day=${nextTask.day_offset}`}
                              className="btn-primary"
                            >
                              {t("asha.log_post_nrc_day", { day: nextTask.day_offset })}
                            </Link>
                          )}
                        </article>
                      );
                    })}
                  </>
                )}
              </>
            );
          }}
        </LoadView>
      </Main>
    </Screen>
  );
}

function SummaryLink({
  to,
  value,
  label,
  sub,
  tone,
}: {
  to: string;
  value: number;
  label: string;
  sub: string;
  tone: string;
}) {
  return (
    <Link to={to} className="card flex flex-col items-start gap-1 p-3 text-left active:bg-brand-soft">
      <span className={`text-2xl font-bold ${tone}`}>{value}</span>
      <span className="text-sm font-bold leading-tight">{label}</span>
      <span className="text-xs text-muted">{sub}</span>
    </Link>
  );
}

function QuickAction({ to, icon, label, art }: { to: string; icon: IconName; label: string; art: string }) {
  return (
    <Link
      to={to}
      className="card relative flex min-h-[96px] flex-col items-center justify-center gap-1.5 p-2 text-center text-xs font-bold leading-tight active:bg-brand-soft"
    >
      <img src={art} alt="" className="h-12 w-12 rounded-full bg-white object-cover" />
      <span className="absolute right-1.5 top-1.5 flex h-6 w-6 items-center justify-center rounded-full bg-brand-soft text-brand-dark">
        <Icon name={icon} size={14} />
      </span>
      {label}
    </Link>
  );
}
