import { useState } from "react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";
import { apiClient } from "../../../api/client";
import {
  updateEscortTracking,
  usePortalState,
  type EscortBarrierReason,
} from "../../../api/mocks/portalState";
import type {
  CaseListResponse,
  CaseReferralQrResponse,
  ConsentHistoryResponse,
  CrossPortalConvergenceResponse,
  MeasurementListResponse,
} from "../../../api/types";
import { usePrincipal } from "../../../core/auth/AuthContext";
import { readJson, scopedKey, writeJson } from "../../../core/storage";
import { Choices, Notice, Tag, TextField } from "../../../core/ui/forms";
import { Icon } from "../../../core/ui/Icon";
import { Empty, FieldError, Header, LanguageSelect, Main, Screen, SectionTitle } from "../../../core/ui/layout";
import { LoadView, useLoad, useSubmit } from "../../../core/ui/request";
import { useToast } from "../../../core/ui/Toast";
import { GrowthTable } from "../ChildPages";
import { flagTone, namesOf } from "../people";

const BARRIERS: EscortBarrierReason[] = [
  "TRANSPORT_UNAVAILABLE",
  "FAMILY_WAGE_WORK",
  "REFUSAL_HESITATION",
  "OTHER",
];

export default function AshaReferralsPage() {
  const { t } = useTranslation(["common", "errors"]);
  const principal = usePrincipal();
  const portal = usePortalState();
  const toast = useToast();
  const submit = useSubmit();

  const [delayCaseId, setDelayCaseId] = useState<string | null>(null);
  const [barrier, setBarrier] = useState<EscortBarrierReason>("TRANSPORT_UNAVAILABLE");
  const [delayNote, setDelayNote] = useState("");
  const [expandedCaseId, setExpandedCaseId] = useState<string | null>(null);

  type DropAction = "visit" | "away" | "relink";
  const dropKey = scopedKey(principal, "dropoff_actions");
  const [dropDone, setDropDone] = useState<Record<string, DropAction>>(() => readJson(dropKey, {}));
  const markDrop = (pid: string, action: DropAction) => {
    const next = { ...dropDone, [pid]: action };
    if (!writeJson(dropKey, next)) return toast(t("storage", { ns: "errors" }));
    setDropDone(next);
    toast(t(`asha.dropoff_${action}_done`));
  };

  const [dropoffsRes] = useLoad("asha-referrals-dropoffs", () =>
    apiClient
      .get<CrossPortalConvergenceResponse>("/api/v1/analytics/cross-portal-dropoffs")
      .catch(() => null),
  );
  const convergence = dropoffsRes.state === "ok" ? dropoffsRes.data : null;

  const [result, reload] = useLoad("asha-referrals", async () => {
    const casesRes = await apiClient.get<CaseListResponse>("/api/v1/cases?limit=200");
    const active = casesRes.items.filter(
      (item) =>
        !item.status.startsWith("CLOSED_") &&
        (item.status === "REFERRED" ||
          item.status === "CONFIRMED_CASE" ||
          item.status === "ARRIVED_VERIFIED" ||
          item.status === "IN_NRC_CARE" ||
          item.status === "POST_DISCHARGE_FOLLOWUP" ||
          item.is_express_lane),
    );

    const details = await Promise.all(
      active.map(async (item) => {
        const pid = encodeURIComponent(item.pseudonym_id);
        const [qr, growth, consent] = await Promise.all([
          apiClient
            .get<CaseReferralQrResponse>(`/api/v1/cases/${encodeURIComponent(item.case_id)}/referral-qr`)
            .catch(() => null),
          apiClient
            .get<MeasurementListResponse>(`/api/v1/measurements?pseudonym_id=${pid}`)
            .catch(() => ({ items: [], total: 0, limit: 50, offset: 0 })),
          apiClient
            .get<ConsentHistoryResponse>(`/api/v1/consent/${pid}`)
            .catch(() => ({ pseudonym_id: item.pseudonym_id, active_consent: null, history: [] })),
        ]);
        return {
          item,
          sig8: qr?.qr_sig8 ?? null,
          growth: growth.items.filter((m) => m.pseudonym_id === item.pseudonym_id),
          consentActive: Boolean(consent.active_consent?.phc_referral_sharing),
        };
      }),
    );

    return details;
  });

  const markAccompanied = (caseId: string) =>
    void submit.run(async () => {
      await apiClient.post(`/api/v1/cases/${encodeURIComponent(caseId)}/escort`, {
        escort_status: "ACCOMPANIED",
        escort_notes: "ASHA accompanied family to PHC/NRC",
      });
      updateEscortTracking({
        case_id: caseId,
        status: "ACCOMPANIED",
        updated_at: new Date().toISOString(),
      });
      setDelayCaseId(null);
      toast(t("asha.escort_accompanied_done"));
      reload();
    });

  const submitDelay = (caseId: string) =>
    void submit.run(async () => {
      await apiClient.post(`/api/v1/cases/${encodeURIComponent(caseId)}/escort`, {
        escort_status: "DELAYED",
        escort_barrier_reason: barrier,
        escort_notes: delayNote.trim() || undefined,
      });
      updateEscortTracking({
        case_id: caseId,
        status: "DELAYED",
        barrier_reason: barrier,
        notes: delayNote.trim() || undefined,
        updated_at: new Date().toISOString(),
      });
      setDelayCaseId(null);
      setDelayNote("");
      toast(t("asha.escort_delayed_done"));
      reload();
    });

  const homeReferrals = portal.ashaVisits.filter((v) => v.status === "REFERRED_PHC");

  return (
    <Screen nav>
      <Header title={t("asha.referrals_title")} backTo="/asha/home" action={<LanguageSelect />} />
      <Main>
        {homeReferrals.length > 0 && (
          <>
            <SectionTitle icon="warning">{t("asha.home_visit_referrals")}</SectionTitle>
            {homeReferrals.map((visit) => (
              <article key={visit.visit_id} className="card flex items-center justify-between gap-3 p-4">
                <div className="min-w-0">
                  <p className="font-bold">{visit.beneficiary_name}</p>
                  <p className="text-sm text-muted">{visit.pseudonym_id} · {visit.awc_id}</p>
                </div>
                <Tag tone="danger">{t("asha.visit_REFERRED_PHC")}</Tag>
              </article>
            ))}
          </>
        )}

        <SectionTitle icon="warning">{t("asha.active_referrals")}</SectionTitle>
        <FieldError id="escort-err">{submit.error}</FieldError>

        <LoadView result={result} reload={reload}>
          {(rows) => {
            if (rows.length === 0) return <Empty>{t("work.none")}</Empty>;
            return rows.map(({ item, sig8, growth, consentActive }) => {
              const { name, mother } = namesOf(item);
              const escortStatus =
                ("escort_status" in item && item.escort_status) ||
                portal.escorts[item.case_id]?.status ||
                null;
              const escortBarrier =
                ("escort_barrier_reason" in item && item.escort_barrier_reason) ||
                portal.escorts[item.case_id]?.barrier_reason ||
                null;
              const isDischarged =
                item.status === "POST_DISCHARGE_FOLLOWUP" || item.status.startsWith("CLOSED_");
              const careNote = portal.counterReferrals[item.case_id];
              const liveCareText =
                ("counter_referral_note" in item && item.counter_referral_note) ||
                careNote?.care_note ||
                null;
              const liveFeedText =
                ("counter_referral_feeding_plan" in item && item.counter_referral_feeding_plan) ||
                careNote?.feeding_instructions ||
                null;
              const open = expandedCaseId === item.case_id;
              return (
                <article key={item.case_id} className="card flex flex-col gap-3 p-4">
                  <div className="flex items-start justify-between gap-2">
                    <div className="min-w-0">
                      <p className="break-words text-lg font-bold">{name}</p>
                      {mother && (
                        <p className="text-sm text-muted">{t("person.mother", { name: mother })}</p>
                      )}
                      <p className="text-xs text-muted">
                        {item.pseudonym_id} · {item.awc_id}
                        {sig8 ? ` · ${t("referral.code")}: ${sig8}` : ""}
                      </p>
                    </div>
                  </div>

                  <div className="flex flex-wrap gap-2">
                    <Tag tone={flagTone(item.tier1_primary_flag)}>{t(`flag.${item.tier1_primary_flag}`)}</Tag>
                    <Tag tone={item.status === "ARRIVED_VERIFIED" || item.status === "IN_NRC_CARE" ? "ok" : "warn"}>
                      {t(`status.${item.status}`)}
                    </Tag>
                    {escortStatus === "ACCOMPANIED" && (
                      <Tag tone="ok">{t("asha.escort_status_ACCOMPANIED")}</Tag>
                    )}
                    {escortStatus === "DELAYED" && (
                      <Tag tone="danger">
                        {t("asha.escort_status_DELAYED")}:{" "}
                        {escortBarrier ? t(`asha.barrier_${escortBarrier}`) : ""}
                      </Tag>
                    )}
                  </div>

                  {/* Hide escort actions on already-discharged cases (e.g. POST_DISCHARGE_FOLLOWUP / CLOSED_*). */}
                  {!isDischarged && (
                    <div className="grid grid-cols-2 gap-2">
                      {(() => {
                        const accompanied = escortStatus === "ACCOMPANIED";
                        const delayed = escortStatus === "DELAYED" || delayCaseId === item.case_id;
                        // Only one answer per referral: once one is saved, the other is locked.
                        const savedDelayed = escortStatus === "DELAYED";
                        return (
                          <>
                            <button
                              type="button"
                              aria-pressed={accompanied}
                              className={`flex min-h-[52px] items-center justify-center gap-1.5 rounded-xl border-2 px-2 text-sm font-bold leading-tight transition-colors ${
                                accompanied ? "border-green-700 bg-green-700 text-white" : "border-brand-dark bg-card text-ink"
                              }`}
                              disabled={submit.busy || accompanied || savedDelayed}
                              onClick={() => {
                                setDelayCaseId(null);
                                markAccompanied(item.case_id);
                              }}
                            >
                              {accompanied && <Icon name="check" size={18} />}
                              {t("asha.accompanied_btn")}
                            </button>
                            <button
                              type="button"
                              aria-pressed={delayed}
                              className={`flex min-h-[52px] items-center justify-center gap-1.5 rounded-xl border-2 px-2 text-sm font-bold leading-tight transition-colors ${
                                delayed && !accompanied ? "border-red-700 bg-red-700 text-white" : "border-brand-dark bg-card text-ink"
                              }`}
                              disabled={submit.busy || accompanied || savedDelayed}
                              onClick={() => setDelayCaseId((cur) => (cur === item.case_id ? null : item.case_id))}
                            >
                              {delayed && !accompanied && <Icon name="check" size={18} />}
                              {t("asha.escort_delayed_btn")}
                            </button>
                          </>
                        );
                      })()}
                    </div>
                  )}

                  {delayCaseId === item.case_id && (
                    <div className="flex flex-col gap-3 rounded-xl border-2 border-red-700 bg-card p-4">
                      <p className="flex items-center gap-2 font-bold text-red-700">
                        <Icon name="warning" size={20} />
                        {t("asha.escort_delayed_btn")}
                      </p>
                      <Choices
                        label={t("asha.barrier_reason_label")}
                        value={barrier}
                        options={BARRIERS.map((code) => ({
                          value: code,
                          label: t(`asha.barrier_${code}`),
                        }))}
                        onChange={setBarrier}
                      />
                      <TextField
                        label={t("close.notes")}
                        maxLength={240}
                        value={delayNote}
                        onChange={(e) => setDelayNote(e.target.value)}
                      />
                      <div className="grid grid-cols-2 gap-2">
                        <button
                          type="button"
                          className="btn-outline"
                          onClick={() => setDelayCaseId(null)}
                        >
                          {t("ui.cancel")}
                        </button>
                        <button
                          type="button"
                          className="btn-primary"
                          disabled={submit.busy}
                          onClick={() => submitDelay(item.case_id)}
                        >
                          {t("asha.save_barrier")}
                        </button>
                      </div>
                    </div>
                  )}

                  <div className="flex flex-wrap gap-2">
                    <button
                      type="button"
                      className="btn-outline flex-1 text-sm"
                      onClick={() => setExpandedCaseId(open ? null : item.case_id)}
                    >
                      {t(open ? "asha.hide_growth_note" : "asha.view_growth_note")}
                    </button>
                    <Link
                      to={`/cases/${encodeURIComponent(item.case_id)}`}
                      className="btn-outline flex-1 text-sm"
                    >
                      {t("work.open")}
                    </Link>
                  </div>

                  {open && (
                    <div className="flex flex-col gap-3 border-t border-line pt-3">
                      <div>
                        <p className="mb-1 text-sm font-bold">{t("person.growth")} (Read-Only)</p>
                        <GrowthTable items={growth} />
                      </div>
                      {consentActive ? (
                        liveCareText ? (
                          <div className="rounded-xl bg-brand-soft p-3 text-sm">
                            <p className="font-bold text-brand-dark">{t("asha.counter_referral_note")}</p>
                            <p className="mt-1">{liveCareText}</p>
                            {liveFeedText && (
                              <p className="mt-1 text-xs text-muted">
                                {liveFeedText}
                                {careNote?.signed_by ? ` · ${careNote.signed_by}` : ""}
                              </p>
                            )}
                          </div>
                        ) : (
                          <p className="text-sm text-muted">{t("asha.no_counter_note")}</p>
                        )
                      ) : (
                        <Notice tone="grey" icon="lock">
                          {t("asha.counter_note_dpdp_hidden")}
                        </Notice>
                      )}
                    </div>
                  )}
                </article>
              );
            });
          }}
        </LoadView>

        {convergence && convergence.alerts.length > 0 && (
          <>
            <SectionTitle icon="warning">{t("asha.cross_portal_gaps")}</SectionTitle>
            {convergence.alerts.map((alert) => (
              <article key={alert.pseudonym_id} className="card flex flex-col gap-1.5 p-4">
                <div className="flex items-center justify-between gap-2">
                  <span className="font-bold">{alert.pseudonym_id}</span>
                  <Tag tone="danger">{alert.days_since_rch_event}d overdue</Tag>
                </div>
                <p className="text-sm text-muted">{alert.assigned_frontline_workflow}</p>
                {dropDone[alert.pseudonym_id] ? (
                  <Tag tone="ok">{t(`asha.dropoff_${dropDone[alert.pseudonym_id]}_done`)}</Tag>
                ) : (
                  <div className="mt-1 grid gap-2">
                    {(["visit", "away", "relink"] as const).map((action) => (
                      <button
                        key={action}
                        type="button"
                        className="btn-outline min-h-[44px] text-sm"
                        onClick={() => markDrop(alert.pseudonym_id, action)}
                      >
                        {t(`asha.dropoff_${action}`)}
                      </button>
                    ))}
                  </div>
                )}
              </article>
            ))}
          </>
        )}
      </Main>
    </Screen>
  );
}
