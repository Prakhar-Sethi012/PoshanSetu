import { useState } from "react";
import { useTranslation } from "react-i18next";
import { Link, useNavigate, useParams } from "react-router-dom";
import { apiClient } from "../../../api/client";
import {
  saveDoctorTriage,
  type ComplicationKey,
} from "../../../api/mocks/portalState";
import type {
  BeneficiaryDetailResponse,
  CaseDetail,
  ConsentHistoryResponse,
  MeasurementListResponse,
} from "../../../api/types";
import { usePrincipal } from "../../../core/auth/AuthContext";
import { newEventId } from "../../../core/outbox";
import { Checks, Choices, Notice, PersonCard, readNumber, Row, Tag, TextField } from "../../../core/ui/forms";
import { FieldError, Header, LanguageSelect, Main, Screen } from "../../../core/ui/layout";
import { LoadView, useLoad, useSubmit } from "../../../core/ui/request";
import { useToast } from "../../../core/ui/Toast";
import { toDateKey } from "../../frontline/aww/dates";
import { GrowthTable } from "../../frontline/ChildPages";
import { flagTone } from "../../frontline/people";
import { isArrivalVerified, isDpdpRestricted, statusShowsArrival } from "./verified";

const COMPLICATIONS: ComplicationKey[] = [
  "ACUTE_INFECTION",
  "DEHYDRATION",
  "HYPOTHERMIA",
  "SEVERE_ANAEMIA",
];

const OEDEMA_LEVELS: Array<"NONE" | "+" | "++" | "+++"> = ["NONE", "+", "++", "+++"];
const OEDEMA_KEY = { NONE: "none", "+": "slight", "++": "moderate", "+++": "severe" } as const;

/** RUTF appetite test by arrival weight: feed offered, and the 75% the child must eat to pass. */
export function appetiteRule(weightKg: number): { offered: number; min: number } {
  const offered = weightKg < 5 ? 15 : weightKg < 10 ? 30 : 45;
  return { offered, min: offered * 0.75 };
}

/** Whole months between a date of birth and today. */
function ageMonths(dob: string | null | undefined): number | null {
  if (!dob) return null;
  const born = new Date(`${dob.slice(0, 10)}T00:00:00`);
  if (Number.isNaN(born.getTime())) return null;
  const now = new Date();
  const months = (now.getFullYear() - born.getFullYear()) * 12 + (now.getMonth() - born.getMonth()) - (now.getDate() < born.getDate() ? 1 : 0);
  return Math.max(0, months);
}
const NRC_FACILITIES = [
  "NRC Gadchiroli District Hospital",
  "NRC Aheri Sub-District Hospital",
  "NRC Armori Rural Hospital",
];

export default function DoctorTriagePage() {
  const { t } = useTranslation(["common", "errors"]);
  const { caseId = "" } = useParams();
  const principal = usePrincipal();
  const navigate = useNavigate();
  const toast = useToast();
  const submit = useSubmit();
  const today = toDateKey(new Date());

  const [complications, setComplications] = useState<ComplicationKey[]>([]);
  const [oedema, setOedema] = useState<"NONE" | "+" | "++" | "+++">("NONE");
  /** The doctor may still choose Fail after a pass result (e.g. the child ate but vomited). */
  const [failChosen, setFailChosen] = useState(false);
  const [consumedG, setConsumedG] = useState("");

  const [arrivalWeight, setArrivalWeight] = useState("6.4");
  const [dosage, setDosage] = useState("RUTF 2 sachets / day");
  const [protocolText, setProtocolText] = useState("Amoxicillin 7 days + Albendazole 400mg");
  const [followupDate, setFollowupDate] = useState(
    new Date(Date.now() + 7 * 86_400_000).toISOString().slice(0, 10),
  );
  const [nrcFacility, setNrcFacility] = useState(NRC_FACILITIES[0]);
  const [admissionDate, setAdmissionDate] = useState(today);
  const [weightErr, setWeightErr] = useState<string | null>(null);

  const [result, reload] = useLoad(`doctor-triage:${caseId}`, async () => {
    const encoded = encodeURIComponent(caseId);
    const detail = await apiClient.get<CaseDetail>(`/api/v1/cases/${encoded}`);
    const pid = encodeURIComponent(detail.pseudonym_id);
    const [growth, consent, child] = await Promise.all([
      apiClient
        .get<MeasurementListResponse>(`/api/v1/measurements?pseudonym_id=${pid}`)
        .catch(() => ({ items: [], total: 0, limit: 50, offset: 0 })),
      apiClient
        .get<ConsentHistoryResponse>(`/api/v1/consent/${pid}`)
        .catch(() => ({ pseudonym_id: detail.pseudonym_id, active_consent: null, history: [] })),
      apiClient.get<BeneficiaryDetailResponse>(`/api/v1/identity/beneficiaries/${pid}`).catch(() => null),
    ]);

    const pidMeasurements = growth.items.filter((m) => m.pseudonym_id === detail.pseudonym_id);
    if (pidMeasurements[0]?.weight_kg) {
      setArrivalWeight(String(pidMeasurements[0].weight_kg));
    }
    const dob = child && "dob" in child ? child.dob : null;
    return { detail, growth: pidMeasurements, consent, ageMonths: ageMonths(dob) };
  });

  // The appetite test decides from the grams eaten: below 75% of the feed offered is a fail,
  // and a fail cannot be switched back to pass.
  const weightNow = readNumber(arrivalWeight, 0.3, 50);
  const rule = weightNow !== null && !Number.isNaN(weightNow) ? appetiteRule(weightNow) : null;
  const eaten = consumedG.trim() === "" ? null : readNumber(consumedG, 0, 92);
  const eatenValid = eaten !== null && !Number.isNaN(eaten);
  const eatenError =
    consumedG.trim() !== "" && !eatenValid
      ? "Enter consumed RUTF between 0 and 92 g (max 1 sachet)"
      : null;
  const appetiteResult: "PASS" | "FAIL" | null = rule && eatenValid ? (eaten >= rule.min ? "PASS" : "FAIL") : null;
  const appetiteNow: "PASS" | "FAIL" = appetiteResult === "PASS" && !failChosen ? "PASS" : "FAIL";

  const isComplicated =
    appetiteNow === "FAIL" || complications.length > 0 || oedema !== "NONE";

  /** Keeps the record on the server; the pass/fail on screen is worked out here. */
  const recordAppetite = (detail: CaseDetail) => {
    if (!rule || !eatenValid) return;
    void apiClient
      .post("/api/v1/clinical/appetite-test", {
        weight_kg: weightNow,
        consumed_g: eaten,
        pseudonym_id: detail.pseudonym_id,
        case_id: detail.case_id,
      })
      .catch(() => undefined);
    setFailChosen(false);
  };

  const startOutpatient = (detail: CaseDetail) => {
    const wt = readNumber(arrivalWeight, 0.3, 50);
    if (wt === null || Number.isNaN(wt)) return setWeightErr(t("number", { ns: "errors" }));
    setWeightErr(null);

    void submit.run(async () => {
      await apiClient.post(`/api/v1/cases/${encodeURIComponent(detail.case_id)}/triage`, {
        disposition: "OUTPATIENT_CMAM",
        arrival_weight_kg: wt,
        oedema_grade: oedema,
        complications,
        appetite_passed: appetiteNow === "PASS",
        cmam_regimen: {
          dosage: dosage.trim(),
          protocol: protocolText.trim(),
          followup_date: followupDate,
        },
        cmam_next_followup_at: `${followupDate}T10:00:00Z`,
        notes: `OUTPATIENT_CMAM: ${dosage} | ${protocolText} | Follow-up: ${followupDate}`,
        transition_key: newEventId(),
      });
      saveDoctorTriage({
        case_id: detail.case_id,
        pseudonym_id: detail.pseudonym_id,
        complications,
        oedema_grade: oedema,
        appetite_test: appetiteNow,
        current_weight_kg: wt,
        disposition: "OUTPATIENT_CMAM",
        cmam_dosage: dosage.trim(),
        cmam_protocol: protocolText.trim(),
        followup_date: followupDate,
        triaged_by: principal.user_id,
        triaged_at: new Date().toISOString(),
      });
      toast(t("doctor.outpatient_started"));
      navigate("/doctor/nrc?tab=cmam");
    });
  };

  const admitNrc = (detail: CaseDetail) => {
    const wt = readNumber(arrivalWeight, 0.3, 50);
    if (wt === null || Number.isNaN(wt)) return setWeightErr(t("number", { ns: "errors" }));
    setWeightErr(null);

    void submit.run(async () => {
      await apiClient.post(`/api/v1/cases/${encodeURIComponent(detail.case_id)}/triage`, {
        disposition: "INPATIENT_NRC",
        arrival_weight_kg: wt,
        oedema_grade: oedema,
        complications,
        appetite_passed: appetiteNow === "PASS",
        nrc_facility_id: nrcFacility,
        nrc_admission_date: admissionDate,
        notes: `Admitted to ${nrcFacility} on ${admissionDate}`,
        transition_key: newEventId(),
      });
      saveDoctorTriage({
        case_id: detail.case_id,
        pseudonym_id: detail.pseudonym_id,
        complications,
        oedema_grade: oedema,
        appetite_test: appetiteNow,
        current_weight_kg: wt,
        disposition: "INPATIENT_NRC",
        nrc_facility: nrcFacility,
        admission_date: admissionDate,
        triaged_by: principal.user_id,
        triaged_at: new Date().toISOString(),
      });
      toast(t("officer.admitted"));
      navigate("/doctor/nrc?tab=nrc");
    });
  };

  return (
    <Screen nav>
      <Header title={t("doctor.triage_title")} backTo="/doctor/inbox" action={<LanguageSelect />} />
      <Main>
        <LoadView result={result} reload={reload}>
          {({ detail, growth, consent, ageMonths: childAge }) => {
            const dpdpRestricted = isDpdpRestricted(detail);
            const consentActive =
              !dpdpRestricted &&
              Boolean(consent.active_consent?.phc_referral_sharing);
            const alreadyTriaged =
              detail.status === "IN_NRC_CARE" ||
              detail.status === "IN_FOLLOWUP" ||
              detail.status === "POST_DISCHARGE_FOLLOWUP" ||
              detail.status.startsWith("CLOSED_");
            const redacted = dpdpRestricted || !consentActive;
            const arrived = statusShowsArrival(String(detail.status)) || isArrivalVerified(detail.case_id);
            if (!arrived) {
              return (
                <>
                  <Notice tone="warn" icon="qr">
                    {t("doctor.verify_first")}
                  </Notice>
                  <Link to={`/doctor/scan?case=${encodeURIComponent(detail.case_id)}`} className="btn-primary">
                    {t("doctor.verify_slip")}
                  </Link>
                </>
              );
            }
            const latest = growth[0] ?? null;
            const name =
              !redacted && "child_name" in detail && detail.child_name
                ? detail.child_name
                : detail.pseudonym_id;
            const mother =
              !redacted && "mother_name" in detail ? detail.mother_name : null;

            return (
              <>
                <PersonCard
                  name={name}
                  sub={
                    mother
                      ? `${t("person.mother", { name: mother })} · ${detail.pseudonym_id}`
                      : `${detail.pseudonym_id} · ${detail.awc_id}`
                  }
                  tag={
                    detail.status === "ARRIVED_VERIFIED" ? (
                      <Tag tone="ok">{t("doctor.arrived_at_phc")}</Tag>
                    ) : !redacted ? (
                      <Tag tone={flagTone(detail.tier1_primary_flag)}>
                        {t(`flag.${detail.tier1_primary_flag}`)}
                      </Tag>
                    ) : (
                      <Tag tone="grey">DPDP Restricted</Tag>
                    )
                  }
                />

                {redacted ? (
                  <>
                    <Notice tone="warn" icon="lock">
                      {t("doctor.dpdp_revoked_banner")}
                    </Notice>
                    <section className="card flex flex-col gap-1 p-4">
                      <h2 className="font-bold">{t("doctor.current_referral_vitals")}</h2>
                      <Row label={t("measure.weight")} value={`${arrivalWeight} kg`} />
                      <Row label={t("doctor.pedal_oedema")} value={t(`doctor.oedema_${OEDEMA_KEY[oedema]}`)} />
                      <Row label={t("ack.centre")} value={detail.awc_id} />
                    </section>
                  </>
                ) : (
                  <section className="card flex flex-col gap-3 p-4">
                    <div className="flex items-center justify-between">
                      <h2 className="font-bold">{t("person.growth")}</h2>
                      <Tag tone="ok">{t("consent.phc_referral_sharing")}: ON</Tag>
                    </div>
                    {latest && (
                      <div className="flex flex-wrap gap-1.5">
                        {latest.whz !== null && <Tag tone="danger">WHZ {latest.whz}</Tag>}
                        {latest.waz !== null && <Tag tone="warn">WAZ {latest.waz}</Tag>}
                        {latest.haz !== null && <Tag tone="grey">HAZ {latest.haz}</Tag>}
                        {latest.muac_cm !== null && <Tag tone="warn">MUAC {latest.muac_cm} cm</Tag>}
                      </div>
                    )}
                    <GrowthTable items={growth} />
                  </section>
                )}

                {/* A doctor sees consent but never changes it: only the family or the AWW (with proof) can. */}

                <section className="card flex flex-col gap-4 p-4">
                  <h2 className="font-bold">{t("doctor.clinical_triage_form")}</h2>
                  <TextField
                    label={t("doctor.current_weight_kg")}
                    inputMode="decimal"
                    value={arrivalWeight}
                    error={weightErr}
                    onChange={(e) => setArrivalWeight(e.target.value)}
                  />
                  <Checks
                    label={t("doctor.complications")}
                    options={COMPLICATIONS.map((key) => ({
                      value: key,
                      label: t(`doctor.comp_${key}`),
                    }))}
                    values={complications}
                    onChange={(vals) => setComplications(vals as ComplicationKey[])}
                  />
                  <Choices
                    label={t("doctor.pedal_oedema")}
                    value={oedema}
                    options={OEDEMA_LEVELS.map((val) => ({
                      value: val,
                      label: t(`doctor.oedema_${OEDEMA_KEY[val]}`),
                    }))}
                    onChange={setOedema}
                  />
                  <div className="flex flex-col gap-2">
                    <span className="font-semibold">{t("doctor.appetite_test")}</span>
                    <p className="rounded-lg bg-brand-soft px-3 py-2 text-sm font-semibold text-brand-dark">
                      {rule
                        ? t("doctor.appetite_offered", { offered: rule.offered, min: rule.min })
                        : t("doctor.appetite_need_weight")}
                    </p>
                    <div className="flex items-end gap-2">
                      <div className="flex-1">
                        <TextField
                          label={t("doctor.rutf_grams", { defaultValue: "Consumed RUTF (g)" })}
                          type="number"
                          min={0}
                          max={92}
                          step="0.25"
                          inputMode="decimal"
                          placeholder={rule ? String(rule.offered) : ""}
                          value={consumedG}
                          error={eatenError}
                          onChange={(e) => {
                            setConsumedG(e.target.value);
                            setFailChosen(false);
                          }}
                        />
                      </div>
                      <button type="button" className="btn-outline text-xs" disabled={!rule || !eatenValid} onClick={() => recordAppetite(detail)}>
                        {t("ui.check")}
                      </button>
                    </div>
                    <div className="grid grid-cols-2 gap-2" role="radiogroup" aria-label={t("doctor.appetite_test")}>
                      {(["PASS", "FAIL"] as const).map((value) => {
                        const locked = value === "PASS" && appetiteResult !== "PASS";
                        const on = appetiteNow === value;
                        return (
                          <button
                            key={value}
                            type="button"
                            role="radio"
                            aria-checked={on}
                            disabled={locked}
                            onClick={() => setFailChosen(value === "FAIL")}
                            className={`min-h-[52px] rounded-xl border-2 px-2 text-sm font-bold leading-tight disabled:cursor-not-allowed disabled:opacity-40 ${
                              on ? (value === "PASS" ? "border-ok bg-ok-soft" : "border-danger bg-[#FEF2F2] text-danger") : "border-line bg-card"
                            }`}
                          >
                            {t(value === "PASS" ? "doctor.option_a_pass" : "doctor.option_b_fail")}
                          </button>
                        );
                      })}
                    </div>
                    {rule && eatenValid && (
                      <p role="status" className={`text-sm font-semibold ${appetiteResult === "FAIL" ? "text-danger" : "text-ok"}`}>
                        {t(appetiteResult === "FAIL" ? "doctor.appetite_failed_locked" : "doctor.appetite_passed_note", { g: eaten, min: rule.min })}
                      </p>
                    )}
                    {rule && !eatenValid && <p className="text-sm text-muted">{t("doctor.appetite_enter_g")}</p>}
                  </div>
                </section>

                <Notice
                  tone={isComplicated ? "danger" : "ok"}
                  icon={isComplicated ? "warning" : "check"}
                >
                  {t(isComplicated ? "doctor.disposition_inpatient" : "doctor.disposition_outpatient")}
                </Notice>

                <FieldError id="triage-err">{submit.error}</FieldError>

                {!isComplicated ? (
                  <section className="card flex flex-col gap-4 p-4">
                    <h3 className="font-bold">{t("doctor.option_a_title")}</h3>
                    <p className="rounded-lg bg-[#FEF3C7] px-3 py-2 text-base font-bold text-[#92400E]">
                      {childAge !== null ? t("doctor.child_age", { months: childAge }) : t("doctor.child_age_unknown")}
                    </p>
                    <TextField
                      label={t("doctor.cmam_dosage")}
                      value={dosage}
                      onChange={(e) => setDosage(e.target.value)}
                    />
                    <TextField
                      label={t("doctor.cmam_protocol")}
                      value={protocolText}
                      onChange={(e) => setProtocolText(e.target.value)}
                    />
                    <TextField
                      label={t("doctor.weekly_followup")}
                      type="date"
                      min={today}
                      value={followupDate}
                      onChange={(e) => setFollowupDate(e.target.value)}
                    />
                    <button
                      type="button"
                      className="btn-primary"
                      disabled={submit.busy || alreadyTriaged}
                      onClick={() => startOutpatient(detail)}
                    >
                      {t("doctor.start_outpatient_sam")}
                    </button>
                  </section>
                ) : (
                  <section className="card flex flex-col gap-4 p-4">
                    <h3 className="font-bold">{t("doctor.option_b_title")}</h3>
                    <label className="flex flex-col gap-1.5 font-semibold">
                      <span>{t("doctor.nrc_facility")}</span>
                      <select
                        className="field"
                        value={nrcFacility}
                        onChange={(e) => setNrcFacility(e.target.value)}
                      >
                        {NRC_FACILITIES.map((fac) => (
                          <option key={fac} value={fac}>
                            {fac}
                          </option>
                        ))}
                      </select>
                    </label>
                    <TextField
                      label={t("doctor.admission_date")}
                      type="date"
                      max={today}
                      value={admissionDate}
                      onChange={(e) => setAdmissionDate(e.target.value)}
                    />
                    <button
                      type="button"
                      className="btn-primary"
                      disabled={submit.busy || alreadyTriaged}
                      onClick={() => admitNrc(detail)}
                    >
                      {t("doctor.admit_to_nrc")}
                    </button>
                  </section>
                )}
              </>
            );
          }}
        </LoadView>
      </Main>
    </Screen>
  );
}
