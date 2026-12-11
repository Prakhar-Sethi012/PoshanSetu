import { useState } from "react";
import { useTranslation } from "react-i18next";
import infantArt from "../../../assets/art/cat-infant.jpg";
import doctorArt from "../../../assets/art/role-doctor.svg";
import pregnantArt from "../../../assets/art/cat-pregnant.jpg";
import toddlerArt from "../../../assets/art/cat-toddler.jpg";
import { Link } from "react-router-dom";
import { apiClient } from "../../../api/client";
import type { CaseListResponse, PhcAncAlertItem, PhcInboxItem, PhcInboxResponse } from "../../../api/types";
import { usePrincipal } from "../../../core/auth/AuthContext";
import { Notice, Tag } from "../../../core/ui/forms";
import { Icon } from "../../../core/ui/Icon";
import { Empty, FieldError, Header, LanguageSelect, Main, OnlinePill, Screen, SectionTitle } from "../../../core/ui/layout";
import { LoadView, useLoad, useSubmit } from "../../../core/ui/request";
import { useToast } from "../../../core/ui/Toast";
import { dueState, flagTone, personName } from "../../frontline/people";
import { AncManagementList } from "./AncManagement";
import { isArrivalVerified, statusShowsArrival } from "./verified";

type DoctorInboxTab = "express" | "all" | "anc";

export default function DoctorInboxPage() {
  const { t } = useTranslation("common");
  const principal = usePrincipal();
  const toast = useToast();
  const submit = useSubmit();
  const [tab, setTab] = useState<DoctorInboxTab>("express");

  const [result, reload] = useLoad(`doctor-inbox:${principal.user_id}`, async () => {
    const [inbox, casesRes, ancAlerts] = await Promise.all([
      apiClient.get<PhcInboxResponse>("/api/v1/phc/inbox"),
      apiClient.get<CaseListResponse>("/api/v1/cases?limit=200"),
      apiClient
        .get<PhcAncAlertItem[]>("/api/v1/phc/anc-alerts")
        .catch(() => [] as PhcAncAlertItem[]),
    ]);
    return { inbox, cases: casesRes.items, ancAlerts };
  });

  const markSeen = (caseId: string) =>
    void submit.run(async () => {
      await apiClient.post(`/api/v1/cases/${encodeURIComponent(caseId)}/acknowledge`, {});
      toast(t("inbox.seen_done"));
      reload();
    });

  return (
    <Screen nav>
      <Header
        title={t("app_name")}
        subtitle={principal.phc_id ? `${t("roles.doctor")} · ${principal.phc_id}` : t("roles.doctor")}
        beside={<OnlinePill />}
        action={<LanguageSelect />}
      />
      <Main>
        <LoadView result={result} reload={reload}>
          {({ inbox, cases, ancAlerts }) => {
            const expressActive = inbox.express_lane.filter(
              (item) =>
                item.status !== "IN_NRC_CARE" &&
                item.status !== "POST_DISCHARGE_FOLLOWUP" &&
                !String(item.status).startsWith("CLOSED_"),
            );
            const seenUrgentCount = expressActive.filter((item) => Boolean(item.acknowledged_at)).length;
            const waitingUrgentCount = expressActive.length - seenUrgentCount;
            const nrcAdmittedCount = cases.filter((c) => c.status === "IN_NRC_CARE").length;
            const postDischargeCount = cases.filter(
              (c) => c.status === "POST_DISCHARGE_FOLLOWUP",
            ).length;
            const openAncAlerts = ancAlerts.filter(
              (a) => String(a.clearance_status ?? "REFERRED").toUpperCase() !== "CLEARED",
            ).length;
            const allReferrals = [
              ...inbox.express_lane,
              ...inbox.same_day_overflow,
              ...inbox.routine_referrals,
            ];

            return (
              <>
                <div className="grid grid-cols-2 gap-2.5">
                  <button
                    type="button"
                    onClick={() => setTab("express")}
                    className="card relative flex flex-col items-start gap-1 p-3 pr-14 text-left active:bg-brand-soft"
                  >
                    <img src={infantArt} alt="" className="absolute right-2 top-2 h-11 w-11 rounded-full bg-white object-cover" />
                    <span className="text-2xl font-bold text-danger">{expressActive.length}</span>
                    <span className="text-sm font-bold leading-tight">{t("doctor.card_express")}</span>
                    <span className="text-xs text-muted">
                      {expressActive.length === 0
                        ? "0/0 seen today"
                        : waitingUrgentCount > 0
                          ? `${seenUrgentCount}/${expressActive.length} seen · ${waitingUrgentCount} waiting`
                          : `${seenUrgentCount}/${expressActive.length} seen today`}
                    </span>
                  </button>
                  <Link
                    to="/doctor/nrc?tab=nrc"
                    className="card relative flex flex-col items-start gap-1 p-3 pr-14 text-left active:bg-brand-soft"
                  >
                    <img src={doctorArt} alt="" className="absolute right-2 top-2 h-11 w-11 rounded-full bg-white object-cover" />
                    <span className="text-2xl font-bold text-warn">{nrcAdmittedCount}</span>
                    <span className="text-sm font-bold leading-tight">{t("doctor.card_nrc")}</span>
                    <span className="text-xs text-muted">{t("doctor.view_nrc")}</span>
                  </Link>
                  <button
                    type="button"
                    onClick={() => setTab("anc")}
                    className="card relative flex flex-col items-start gap-1 p-3 pr-14 text-left active:bg-brand-soft"
                  >
                    <img src={pregnantArt} alt="" className="absolute right-2 top-2 h-11 w-11 rounded-full bg-white object-cover" />
                    <span className="text-2xl font-bold text-danger">{openAncAlerts}</span>
                    <span className="text-sm font-bold leading-tight">{t("doctor.card_anc")}</span>
                    <span className="text-xs text-muted">{t("doctor.anc_sub")}</span>
                  </button>
                  <Link
                    to="/doctor/nrc?tab=watch"
                    className="card relative flex flex-col items-start gap-1 p-3 pr-14 text-left active:bg-brand-soft"
                  >
                    <img src={toddlerArt} alt="" className="absolute right-2 top-2 h-11 w-11 rounded-full bg-white object-cover" />
                    <span className="text-2xl font-bold text-ok">{postDischargeCount}</span>
                    <span className="text-sm font-bold leading-tight">{t("doctor.card_watch")}</span>
                    <span className="text-xs text-muted">{t("doctor.watch_sub")}</span>
                  </Link>
                </div>

                {inbox.batch_triage_active && (
                  <Notice tone="warn" icon="warning">
                    {t("inbox.batch_on")}
                  </Notice>
                )}

                <Link to="/doctor/scan" className="btn-primary">
                  <Icon name="qr" size={20} />
                  {t("doctor.scan_slip_cta")}
                </Link>

                <div className="grid grid-cols-3 gap-1.5" role="tablist">
                  {(
                    [
                      ["express", "doctor.tab_express"],
                      ["all", "doctor.tab_all"],
                      ["anc", "doctor.tab_anc"],
                    ] as Array<[DoctorInboxTab, string]>
                  ).map(([key, labelKey]) => (
                    <button
                      key={key}
                      type="button"
                      role="tab"
                      aria-selected={tab === key}
                      className={`min-h-[48px] rounded-full border-2 px-2 text-xs font-semibold leading-tight ${
                        tab === key
                          ? "border-brand-dark bg-brand-dark text-white"
                          : "border-line bg-card text-ink"
                      }`}
                      onClick={() => setTab(key)}
                    >
                      {t(labelKey)}
                    </button>
                  ))}
                </div>

                <FieldError id="doctor-inbox-err">{submit.error}</FieldError>

                {tab === "anc" ? (
                  <>
                    <SectionTitle icon="heart">{t("doctor.card_anc")}</SectionTitle>
                    <AncManagementList />
                  </>
                ) : (
                  <ReferralList
                    title={t(tab === "express" ? "doctor.card_express" : "doctor.tab_all")}
                    items={tab === "express" ? expressActive : allReferrals}
                    busy={submit.busy}
                    onAck={markSeen}
                  />
                )}
              </>
            );
          }}
        </LoadView>
      </Main>
    </Screen>
  );
}

function ReferralList({
  title,
  items,
  busy,
  onAck,
}: {
  title: string;
  items: PhcInboxItem[];
  busy: boolean;
  onAck: (caseId: string) => void;
}) {
  const { t } = useTranslation("common");
  const now = new Date();

  return (
    <>
      <SectionTitle icon="warning">{title}</SectionTitle>
      {items.length === 0 && <Empty>{t("work.none")}</Empty>}
      {items.map((item) => {
        const redacted = item.status === "REDACTED" || item.consent_active === false;
        const due = dueState(item.sla_due_at, now);
        // Triage opens only after the referral slip is verified at the PHC.
        const arrived = statusShowsArrival(String(item.status)) || isArrivalVerified(item.case_id);
        const scanLink = `/doctor/scan?case=${encodeURIComponent(item.case_id)}`;
        return (
          <article key={item.case_id} className="card flex flex-col gap-3 p-4">
            <div>
              <p className="break-words text-lg font-bold">
                {redacted ? item.pseudonym_id : personName(item)}
              </p>
              {!redacted && item.mother_name && (
                <p className="text-sm text-muted">{t("person.mother", { name: item.mother_name })}</p>
              )}
              <p className="text-xs text-muted">
                {item.case_id} · {item.pseudonym_id} · {item.awc_id}
              </p>
              <div className="mt-2 flex flex-wrap gap-1.5">
                {redacted ? (
                  <Tag tone="grey">{t("inbox.no_consent")}</Tag>
                ) : (
                  <>
                    <Tag tone={flagTone(item.tier1_primary_flag)}>
                      {t(`flag.${item.tier1_primary_flag}`)}
                    </Tag>
                    <Tag tone={item.status === "ARRIVED_VERIFIED" || item.status === "IN_NRC_CARE" ? "ok" : "warn"}>
                      {t(`status.${item.status}`)}
                    </Tag>
                  </>
                )}
                {!item.acknowledged_at && due !== "none" && due !== "later" && (
                  <Tag tone="danger">{t(`work.due_${due}`)}</Tag>
                )}
                {item.acknowledged_at && <Tag tone="ok">{t("inbox.seen")}</Tag>}
              </div>
            </div>

            <div className="grid grid-cols-2 gap-2">
              {arrived ? (
                <Link
                  to={`/doctor/triage/${encodeURIComponent(item.case_id)}`}
                  className="btn-primary text-sm"
                >
                  {t("doctor.open_triage")}
                </Link>
              ) : (
                <Link to={scanLink} className="btn-primary text-sm">
                  {t("doctor.verify_slip")}
                </Link>
              )}
              {!item.acknowledged_at ? (
                <button
                  type="button"
                  disabled={busy}
                  className="btn-outline text-sm"
                  onClick={() => onAck(item.case_id)}
                >
                  {t("inbox.mark_seen")}
                </button>
              ) : item.status === "IN_NRC_CARE" ? (
                <Link to="/doctor/nrc?tab=nrc" className="btn-outline text-sm">
                  View in NRC &amp; Care
                </Link>
              ) : (
                <Link
                  to={`/doctor/triage/${encodeURIComponent(item.case_id)}`}
                  className="btn-outline text-sm"
                >
                  Start Clinical Triage
                </Link>
              )}
            </div>
          </article>
        );
      })}
    </>
  );
}
