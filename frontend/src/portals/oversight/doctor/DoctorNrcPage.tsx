import { useState } from "react";
import { useTranslation } from "react-i18next";
import { Link, useSearchParams } from "react-router-dom";
import { apiClient } from "../../../api/client";
import { saveDoctorTriage, usePortalState } from "../../../api/mocks/portalState";
import type {
  CaseDetail,
  CaseListResponse,
  CaseWorklistItem,
  PostDischargeTimelineResponse,
} from "../../../api/types";
import { usePrincipal } from "../../../core/auth/AuthContext";
import { newEventId } from "../../../core/outbox";
import { readNumber, Tag, TextField } from "../../../core/ui/forms";
import { Icon } from "../../../core/ui/Icon";
import { Empty, FieldError, Header, LanguageSelect, Main, Screen, SectionTitle } from "../../../core/ui/layout";
import { LoadView, useLoad, useSubmit } from "../../../core/ui/request";
import { useToast } from "../../../core/ui/Toast";
import { useDateText } from "../../frontline/ChildPages";
import { namesOf } from "../../frontline/people";
import { AncManagementList } from "./AncManagement";

type NrcTab = "nrc" | "cmam" | "watch" | "anc";

export default function DoctorNrcPage() {
  const { t } = useTranslation("common");
  const [params] = useSearchParams();
  const initialTab = (params.get("tab") as NrcTab | null) ?? "nrc";
  const [tab, setTab] = useState<NrcTab>(
    ["nrc", "cmam", "watch", "anc"].includes(initialTab) ? initialTab : "nrc",
  );

  const principal = usePrincipal();
  const portal = usePortalState();
  const dateText = useDateText();
  const toast = useToast();
  const submit = useSubmit();

  const [escalateId, setEscalateId] = useState<string | null>(null);
  const [escalateWt, setEscalateWt] = useState("6.2");
  const [cureId, setCureId] = useState<string | null>(null);
  const [cureWt, setCureWt] = useState("7.4");
  const [cureMuac, setCureMuac] = useState("12.8");

  const [cureNextVisit, setCureNextVisit] = useState("");

  const [result, reload] = useLoad(`doctor-nrc:${principal.user_id}`, async () => {
    const casesRes = await apiClient.get<CaseListResponse>("/api/v1/cases?limit=200");
    const nrcDetails = await Promise.all(
      casesRes.items
        .filter((c) => c.status === "IN_NRC_CARE")
        .map((c) =>
          apiClient.get<CaseDetail>(`/api/v1/cases/${encodeURIComponent(c.case_id)}`).catch(() => null),
        ),
    );
    const timelines = await Promise.all(
      casesRes.items
        .filter((c) => c.status === "POST_DISCHARGE_FOLLOWUP")
        .map(async (c) => ({
          caseItem: c,
          timeline: await apiClient
            .get<PostDischargeTimelineResponse>(
              `/api/v1/cases/${encodeURIComponent(c.case_id)}/post-discharge-timeline`,
            )
            .catch(() => null),
        })),
    );
    return {
      cases: casesRes.items,
      nrcDetails: nrcDetails.filter(Boolean) as CaseDetail[],
      timelines,
    };
  });

  const escalateOutpatient = (caseItem: CaseWorklistItem) => {
    const wt = readNumber(escalateWt, 0.3, 50) ?? 6.2;
    void submit.run(async () => {
      await apiClient.post(`/api/v1/cases/${encodeURIComponent(caseItem.case_id)}/cmam-exit`, {
        final_weight_kg: Number.isNaN(wt) ? 6.2 : wt,
        outcome: "ESCALATE_NRC",
        nrc_facility_id: "NRC Gadchiroli District Hospital",
        notes: "Non-responding Outpatient SAM escalated to NRC Admission",
        transition_key: newEventId(),
      });
      saveDoctorTriage({
        case_id: caseItem.case_id,
        pseudonym_id: caseItem.pseudonym_id,
        complications: [],
        oedema_grade: "NONE",
        appetite_test: "FAIL",
        current_weight_kg: Number.isNaN(wt) ? 6.2 : wt,
        disposition: "INPATIENT_NRC",
        nrc_facility: "NRC Gadchiroli District Hospital",
        admission_date: new Date().toISOString().slice(0, 10),
        triaged_by: principal.user_id,
        triaged_at: new Date().toISOString(),
      });
      setEscalateId(null);
      setTab("nrc");
      toast(t("officer.admitted"));
      reload();
    });
  };

  const cureOutpatient = (caseItem: CaseWorklistItem) => {
    const wt = readNumber(cureWt, 0.3, 50) ?? 7.4;
    const muac = readNumber(cureMuac, 5, 30);
    void submit.run(async () => {
      await apiClient.post(`/api/v1/cases/${encodeURIComponent(caseItem.case_id)}/cmam-exit`, {
        final_weight_kg: Number.isNaN(wt) ? 7.4 : wt,
        ...(muac !== null && !Number.isNaN(muac) ? { final_muac_cm: muac } : {}),
        outcome: "CURED",
        notes: "Outpatient SAM cured and closed",
        transition_key: newEventId(),
      });
      setCureId(null);
      toast(t("close.done"));
      reload();
    });
  };

  return (
    <Screen nav>
      <Header title={t("doctor.nrc_page_title")} backTo="/doctor/inbox" action={<LanguageSelect />} />
      <Main>
        <div className="grid grid-cols-4 gap-1" role="tablist">
          {(
            [
              ["nrc", "doctor.tab_nrc"],
              ["cmam", "doctor.tab_cmam"],
              ["watch", "doctor.tab_watch"],
              ["anc", "doctor.tab_anc"],
            ] as Array<[NrcTab, string]>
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
              {t(labelKey)}
            </button>
          ))}
        </div>

        <FieldError id="doctor-nrc-err">{submit.error}</FieldError>

        <LoadView result={result} reload={reload}>
          {({ cases, nrcDetails, timelines }) => {
            const admitted = cases.filter(
              (c) =>
                c.status === "IN_NRC_CARE" &&
                !("case_type" in c && c.case_type === "HIGH_RISK_ANC") &&
                !("beneficiary_type" in c && c.beneficiary_type === "PREGNANT_WOMAN"),
            );
            const cmamCases = cases.filter((c) => c.status === "IN_FOLLOWUP");
            const detailById = new Map(nrcDetails.map((d) => [d.case_id, d]));

            if (tab === "nrc") {
              return (
                <>
                  <SectionTitle icon="heart">{t("doctor.card_nrc")}</SectionTitle>
                  {admitted.length === 0 && <Empty>{t("work.none")}</Empty>}
                  {admitted.map((item) => {
                    const { name, mother } = namesOf(item);
                    const triage = portal.triages[item.case_id];
                    const detail = detailById.get(item.case_id);
                    const admitKg =
                      detail && "admission_weight_kg" in detail
                        ? detail.admission_weight_kg
                        : triage?.current_weight_kg;
                    return (
                      <article key={item.case_id} className="card flex flex-col gap-3 p-4">
                        <div className="flex items-start justify-between gap-2">
                          <div>
                            <p className="text-lg font-bold">{name}</p>
                            {mother && (
                              <p className="text-sm text-muted">{t("person.mother", { name: mother })}</p>
                            )}
                            <p className="text-xs text-muted">
                              {item.pseudonym_id}
                              {triage?.nrc_facility ? ` · ${triage.nrc_facility}` : ""}
                              {admitKg ? ` · ${admitKg} kg` : ""}
                            </p>
                          </div>
                          <Tag tone="warn">{t("status.IN_NRC_CARE")}</Tag>
                        </div>
                        <Link
                          to={`/doctor/discharge/${encodeURIComponent(item.case_id)}`}
                          className="btn-primary"
                        >
                          {t("doctor.discharge_from_nrc")}
                        </Link>
                      </article>
                    );
                  })}
                </>
              );
            }

            if (tab === "cmam") {
              return (
                <>
                  <SectionTitle icon="list">{t("doctor.tab_cmam")}</SectionTitle>
                  {cmamCases.length === 0 && <Empty>{t("work.none")}</Empty>}
                  {cmamCases.map((item) => {
                    const { name, mother } = namesOf(item);
                    const triage = portal.triages[item.case_id];
                    return (
                      <article key={item.case_id} className="card flex flex-col gap-3 p-4">
                        <div className="flex items-start justify-between gap-2">
                          <div>
                            <p className="text-lg font-bold">{name}</p>
                            {mother && (
                              <p className="text-sm text-muted">{t("person.mother", { name: mother })}</p>
                            )}
                            <p className="text-xs text-muted">
                              {triage?.cmam_dosage ?? "Outpatient CMAM"}
                              {triage?.followup_date ? ` · Next visit: ${triage.followup_date}` : ""}
                            </p>
                            <div className="mt-2 grid grid-cols-3 gap-2 rounded-xl bg-canvas p-2 text-xs">
                              <div>
                                <span className="block text-muted">Weight Trend</span>
                                <span className="font-semibold text-ink">
                                  {triage?.current_weight_kg ? `${triage.current_weight_kg} kg` : "—"}
                                </span>
                              </div>
                              <div>
                                <span className="block text-muted">MUAC (cm)</span>
                                <span className="font-semibold text-ink">
                                  {"muac_cm" in (triage ?? {}) && (triage as { muac_cm?: number }).muac_cm
                                    ? `${(triage as { muac_cm?: number }).muac_cm} cm`
                                    : "—"}
                                </span>
                              </div>
                              <div>
                                <span className="block text-muted">Last Visit</span>
                                <span className="font-semibold text-ink">
                                  {triage?.triaged_at ? dateText(triage.triaged_at) : "—"}
                                </span>
                              </div>
                            </div>
                          </div>
                          <Tag tone="grey">{t("status.IN_FOLLOWUP")}</Tag>
                        </div>

                        {cureId === item.case_id ? (
                          <div className="flex flex-col gap-3 rounded-xl border border-line bg-canvas p-3">
                            <div className="grid grid-cols-2 gap-2">
                              <TextField
                                label={t("measure.weight")}
                                inputMode="decimal"
                                value={cureWt}
                                onChange={(e) => setCureWt(e.target.value)}
                              />
                              <TextField
                                label={t("measure.muac")}
                                inputMode="decimal"
                                value={cureMuac}
                                onChange={(e) => setCureMuac(e.target.value)}
                              />
                            </div>
                            <TextField
                              label="Next Visit Date"
                              type="date"
                              value={cureNextVisit}
                              onChange={(e) => setCureNextVisit(e.target.value)}
                            />
                            <div className="grid grid-cols-2 gap-2">
                              <button
                                type="button"
                                className="btn-outline"
                                onClick={() => setCureId(null)}
                              >
                                {t("ui.cancel")}
                              </button>
                              <button
                                type="button"
                                className="btn-primary text-xs"
                                disabled={submit.busy || !cureNextVisit.trim()}
                                onClick={() => cureOutpatient(item)}
                              >
                                {t("doctor.mark_cured_cmam", { defaultValue: "Mark Cured" })}
                              </button>
                            </div>
                          </div>
                        ) : escalateId === item.case_id ? (
                          <div className="flex flex-col gap-3 rounded-xl border border-line bg-canvas p-3">
                            <TextField
                              label={t("officer.admission_kg")}
                              inputMode="decimal"
                              value={escalateWt}
                              onChange={(e) => setEscalateWt(e.target.value)}
                            />
                            <div className="grid grid-cols-2 gap-2">
                              <button
                                type="button"
                                className="btn-outline"
                                onClick={() => setEscalateId(null)}
                              >
                                {t("ui.cancel")}
                              </button>
                              <button
                                type="button"
                                className="btn-primary text-xs"
                                disabled={submit.busy}
                                onClick={() => escalateOutpatient(item)}
                              >
                                {t("doctor.admit_to_nrc")}
                              </button>
                            </div>
                          </div>
                        ) : (
                          <div className="grid grid-cols-2 gap-2">
                            <button
                              type="button"
                              className="btn-primary text-xs"
                              onClick={() => setCureId(item.case_id)}
                            >
                              {t("doctor.mark_cured_cmam", { defaultValue: "Mark Cured / Close CMAM" })}
                            </button>
                            <button
                              type="button"
                              className="btn-outline text-xs"
                              onClick={() => setEscalateId(item.case_id)}
                            >
                              {t("doctor.escalate_to_nrc")}
                            </button>
                          </div>
                        )}
                      </article>
                    );
                  })}
                </>
              );
            }

            if (tab === "watch") {
              return (
                <>
                  <SectionTitle icon="calendar">{t("doctor.card_watch")}</SectionTitle>
                  {timelines.length === 0 && <Empty>{t("work.none")}</Empty>}
                  {timelines.map(({ caseItem, timeline }) => {
                    const { name, mother } = namesOf(caseItem);
                    const careNote = portal.counterReferrals[caseItem.case_id];
                    // Which day of the 60-day watch the child is on, counted from discharge (Day 15 visit minus 15 days).
                    const first = timeline?.tasks[0];
                    const sentHome = first ? Date.parse(first.due_at) - first.day_offset * 86_400_000 : NaN;
                    const watchDay = Number.isNaN(sentHome) ? null : Math.min(60, Math.max(1, Math.floor((Date.now() - sentHome) / 86_400_000) + 1));
                    return (
                      <article key={caseItem.case_id} className="card flex flex-col gap-3 p-4">
                        <div className="flex items-start justify-between gap-2">
                          <div className="min-w-0">
                            <p className="text-lg font-bold">{name}</p>
                            {mother && (
                              <p className="text-sm text-muted">{t("person.mother", { name: mother })}</p>
                            )}
                          </div>
                          <span className="flex shrink-0 flex-col items-end gap-1">
                            {watchDay !== null && (
                              <span className="rounded-full bg-brand-dark px-3 py-1 text-sm font-bold text-white">
                                {t("doctor.watch_day", { day: watchDay })}
                              </span>
                            )}
                          </span>
                        </div>

                        {timeline?.discharge_weight_kg && (
                          <div className="grid grid-cols-2 gap-2 text-center">
                            <span className="rounded-xl bg-canvas p-2">
                              <span className="block text-sm text-muted">{t("officer.discharge_kg")}</span>
                              <span className="block text-lg font-bold">{timeline.discharge_weight_kg} kg</span>
                            </span>
                            <span className="rounded-xl bg-canvas p-2">
                              <span className="block text-sm text-muted">{t("officer.target_kg")}</span>
                              <span className="block text-lg font-bold">
                                {timeline.target_weight_kg ? `${timeline.target_weight_kg} kg` : "—"}
                              </span>
                            </span>
                          </div>
                        )}

                        {timeline && (
                          /* Day 15 / 30 / 45 / 60 as one line: done (green), late (red), next (bold), later (grey). */
                          <ol className="grid grid-cols-4 gap-1">
                            {timeline.tasks.map((task, index) => {
                              const done = task.status === "COMPLETED";
                              const late = !done && new Date(task.due_at).getTime() < Date.now();
                              const next = !done && !late && timeline.tasks.slice(0, index).every((before) => before.status === "COMPLETED" || new Date(before.due_at).getTime() < Date.now());
                              const colour = done ? "bg-green-700 text-white" : late ? "bg-red-700 text-white" : next ? "bg-brand-dark text-white" : "bg-line text-muted";
                              return (
                                <li key={task.task_id} className="flex flex-col items-center gap-1 text-center">
                                  <span className={`flex h-9 w-9 items-center justify-center rounded-full text-sm font-bold ${colour}`}>
                                    {done ? <Icon name="check" size={18} /> : task.day_offset}
                                  </span>
                                  <span className="text-[13px] font-semibold leading-tight">{t("case.day", { day: task.day_offset })}</span>
                                  <span className={`text-[12px] leading-tight ${late ? "font-bold text-danger" : "text-muted"}`}>
                                    {done ? t("doctor.watch_done") : late ? t("doctor.watch_late") : `· ${dateText(task.due_at)}`}
                                  </span>
                                </li>
                              );
                            })}
                          </ol>
                        )}

                        {careNote && (
                          <div className="rounded-xl border-l-4 border-l-brand-dark bg-brand-soft p-3 text-sm">
                            <p className="font-bold text-brand-dark">{t("asha.counter_referral_note")}</p>
                            <p className="mt-1 text-ink">{careNote.care_note}</p>
                            <p className="mt-1 text-muted">{careNote.feeding_instructions}</p>
                            <p className="mt-1 text-right text-[13px] font-semibold text-muted">— {careNote.signed_by}</p>
                          </div>
                        )}
                      </article>
                    );
                  })}
                </>
              );
            }

            return (
              <>
                <SectionTitle icon="warning">{t("doctor.card_anc")}</SectionTitle>
                <AncManagementList />
              </>
            );
          }}
        </LoadView>
      </Main>
    </Screen>
  );
}
