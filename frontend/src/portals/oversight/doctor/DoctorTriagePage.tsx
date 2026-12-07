import { useState } from "react";
import { useTranslation } from "react-i18next";
import { useNavigate, useParams } from "react-router-dom";
import { apiClient } from "../../../api/client";
import {
  saveDoctorTriage,
  type ComplicationKey,
} from "../../../api/mocks/portalState";
import type {
  AppetiteTestResponse,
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

const COMPLICATIONS: ComplicationKey[] = [
  "ACUTE_INFECTION",
  "DEHYDRATION",
  "HYPOTHERMIA",
  "SEVERE_ANAEMIA",
];

const OEDEMA_LEVELS: Array<"NONE" | "+" | "++" | "+++"> = ["NONE", "+", "++", "+++"];
const NRC_FACILITIES = [
  "NRC Gadchiroli District Hospital",
  "NRC Aheri Sub-District Hospital",
  "NRC Armori Rural Hospital",
];

function minRequiredRutfGrams(weightKg: number): number {
  if (weightKg < 5.0) return 15;
  if (weightKg < 10.0) return 30;
  return 45;
}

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
  const [appetite, setAppetite] = useState<"PASS" | "FAIL">("FAIL");
  const [consumedG, setConsumedG] = useState("");
  const [appetiteCalc, setAppetiteCalc] = useState<AppetiteTestResponse | null>(null);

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
    const [growth, consent] = await Promise.all([
      apiClient
        .get<MeasurementListResponse>(`/api/v1/measurements?pseudonym_id=${pid}`)
        .catch(() => ({ items: [], total: 0, limit: 50, offset: 0 })),
      apiClient
        .get<ConsentHistoryResponse>(`/api/v1/consent/${pid}`)
        .catch(() => ({ pseudonym_id: detail.pseudonym_id, active_consent: null, history: [] })),
    ]);

    const pidMeasurements = growth.items.filter((m) => m.pseudonym_id === detail.pseudonym_id);
    if (pidMeasurements[0]?.weight_kg) {
      setArrivalWeight(String(pidMeasurements[0].weight_kg));
    }
    return { detail, growth: pidMeasurements, consent };
  });

  const isComplicated =
    appetite === "FAIL" || complications.length > 0 || oedema !== "NONE";

  const checkAppetiteG = (detail: CaseDetail, wtKg: number) => {
    const g = readNumber(consumedG, 0, 500);
    if (g === null || Number.isNaN(g)) return;
    void submit.run(async () => {
      const res = await apiClient.post<AppetiteTestResponse>("/api/v1/clinical/appetite-test", {
        weight_kg: wtKg,
        consumed_g: g,
        pseudonym_id: detail.pseudonym_id,
        case_id: detail.case_id,
      });
      setAppetiteCalc(res);
      setAppetite(res.passed ? "PASS" : "FAIL");
    });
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
        appetite_passed: appetite === "PASS",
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
        appetite_test: appetite,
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
        appetite_passed: appetite === "PASS",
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
        appetite_test: appetite,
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
          {({ detail, growth, consent }) => {
            const consentActive =
              detail.status !== "REDACTED" &&
              !("consent_active" in detail && detail.consent_active === false) &&
              Boolean(consent.active_consent?.phc_referral_sharing);
            const alreadyTriaged =
              detail.status === "IN_NRC_CARE" ||
              detail.status === "IN_FOLLOWUP" ||
              detail.status === "POST_DISCHARGE_FOLLOWUP" ||
              detail.status.startsWith("CLOSED_");
            const redacted = detail.status === "REDACTED" || !consentActive;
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
                      <Tag tone="grey">{t("inbox.no_consent")}</Tag>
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
                      <Row label={t("measure.swelling")} value={oedema} />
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
                    label={t("measure.swelling")}
                    value={oedema}
                    options={OEDEMA_LEVELS.map((val) => ({
                      value: val,
                      label: val === "NONE" ? t("measure.none") : val,
                    }))}
                    onChange={setOedema}
                  />
                  <Choices
                    label={t("doctor.appetite_test")}
                    value={appetite}
                    options={[
                      { value: "PASS", label: `Option A: ${t("doctor.appetite_PASS")}` },
                      { value: "FAIL", label: `Option B: ${t("doctor.appetite_FAIL")}` },
                    ]}
                    onChange={(next) => {
                      const wt = readNumber(arrivalWeight, 0.3, 50) ?? 6.4;
                      const minG = minRequiredRutfGrams(Number.isNaN(wt) ? 6.4 : wt);
                      const g = readNumber(consumedG, 0, 500);
                      if (next === "PASS" && g !== null && !Number.isNaN(g) && g < minG) {
                        setAppetite("FAIL");
                        return;
                      }
                      setAppetite(next);
                    }}
                  />
                  <div className="flex items-end gap-2">
                    <div className="flex-1">
                      <TextField
                        label={t("doctor.rutf_grams")}
                        inputMode="decimal"
                        placeholder="30"
                        value={consumedG}
                        onChange={(e) => {
                          const raw = e.target.value;
                          setConsumedG(raw);
                          const wt = readNumber(arrivalWeight, 0.3, 50) ?? 6.4;
                          const minG = minRequiredRutfGrams(Number.isNaN(wt) ? 6.4 : wt);
                          const g = readNumber(raw, 0, 500);
                          if (g !== null && !Number.isNaN(g)) {
                            setAppetite(g >= minG ? "PASS" : "FAIL");
                          }
                        }}
                      />
                    </div>
                    <button
                      type="button"
                      className="btn-outline text-xs"
                      onClick={() => {
                        const wt = readNumber(arrivalWeight, 0.3, 50) ?? 6.4;
                        checkAppetiteG(detail, Number.isNaN(wt) ? 6.4 : wt);
                      }}
                    >
                      {t("ui.check")}
                    </button>
                  </div>
                  <p className="text-xs font-semibold text-muted">
                    Protocol Min ({(() => {
                      const wt = readNumber(arrivalWeight, 0.3, 50) ?? 6.4;
                      return minRequiredRutfGrams(Number.isNaN(wt) ? 6.4 : wt);
                    })()}g for {arrivalWeight || "6.4"} kg)
                    {appetiteCalc ? ` · Server: ${appetiteCalc.required_min_dose_g}g (${appetiteCalc.passed ? t("doctor.appetite_PASS") : t("doctor.appetite_FAIL")})` : ""}
                  </p>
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
                    <div className="rounded-xl border border-brand-dark bg-brand-soft px-3 py-2 text-sm font-bold text-brand-dark">
                      Child Age: {"dob" in detail && typeof detail.dob === "string" && detail.dob ? Math.max(0, Math.floor((Date.now() - Date.parse(detail.dob)) / (30.4375 * 86_400_000))) : "—"} months · Verify antibiotic &amp; deworming dosages against age
                    </div>
                    <h3 className="font-bold">{t("doctor.option_a_title")}</h3>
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
