import { useState } from "react";
import { useTranslation } from "react-i18next";
import { useNavigate, useParams } from "react-router-dom";
import { apiClient } from "../../../api/client";
import { saveCounterReferralNote, usePortalState } from "../../../api/mocks/portalState";
import type { CaseDetail } from "../../../api/types";
import { newEventId } from "../../../core/outbox";
import { AskBox, Notice, PersonCard, readNumber, TextField } from "../../../core/ui/forms";
import { Icon } from "../../../core/ui/Icon";
import { FieldError, Header, LanguageSelect, Main, Screen } from "../../../core/ui/layout";
import { LoadView, useLoad, useSubmit } from "../../../core/ui/request";
import { useToast } from "../../../core/ui/Toast";
import { dischargeProblem } from "../shared";

export default function DoctorDischargePage() {
  const { t } = useTranslation(["common", "errors"]);
  const { caseId = "" } = useParams();
  const portal = usePortalState();
  const navigate = useNavigate();
  const toast = useToast();
  const submit = useSubmit();

  const [admission, setAdmission] = useState("");
  const [hasLockedAdmission, setHasLockedAdmission] = useState(false);
  const [discharge, setDischarge] = useState("");
  const [target, setTarget] = useState("");
  const [feeding, setFeeding] = useState("Energy-dense local meals 5x/day + RUTF continuation");
  const [careNote, setCareNote] = useState(
    "Weigh on Day 15/30/45/60; return immediately to PHC if fever, poor feeding or swelling.",
  );
  const [signedBy, setSignedBy] = useState("Dr. Anil Kumre (PHC MO)");
  const [bad, setBad] = useState<"admission" | "discharge" | "target" | null>(null);
  const [implausibleWeight, setImplausibleWeight] = useState(false);
  const [asking, setAsking] = useState(false);
  const [key] = useState(newEventId);

  const [result, reload] = useLoad(`doctor-discharge:${caseId}`, async () => {
    const item = await apiClient.get<CaseDetail>(`/api/v1/cases/${encodeURIComponent(caseId)}`);
    const triage = portal.triages[caseId];
    const admitKg =
      ("admission_weight_kg" in item && item.admission_weight_kg) ||
      triage?.current_weight_kg ||
      null;
    if (admitKg !== null) {
      setAdmission(String(admitKg));
      setHasLockedAdmission(true);
      const rutfMin = admitKg < 5 ? "15g" : admitKg < 10 ? "30g" : "45g";
      const ageMonths =
        "age_months" in item && typeof item.age_months === "number" ? item.age_months : null;
      const agePart = ageMonths !== null ? `, age ${ageMonths}m` : "";
      setFeeding(
        `Energy-dense local meals 5x/day + RUTF continuation (min ${rutfMin}/dose for ${admitKg} kg${agePart})`,
      );
    } else {
      setAdmission("");
      setHasLockedAdmission(false);
    }
    return item;
  });

  const read = (val: string) => readNumber(val, 0.3, 50);

  const check = () => {
    const rawDis = Number(discharge);
    if (discharge.trim() !== "" && Number.isFinite(rawDis) && rawDis > 30) {
      setImplausibleWeight(true);
      setBad("discharge");
      setAsking(false);
      return;
    }
    setImplausibleWeight(false);
    const prob = dischargeProblem(read(admission), read(discharge), read(target));
    setBad(prob);
    setAsking(prob === null);
  };

  const confirmDischarge = (item: CaseDetail) =>
    void submit
      .run(async () => {
        const adm = read(admission) as number;
        const dis = read(discharge) as number;
        const tgt = read(target);
        await apiClient.post<CaseDetail>(`/api/v1/cases/${encodeURIComponent(item.case_id)}/discharge`, {
          admission_weight_kg: adm,
          discharge_weight_kg: dis,
          target_weight_kg: tgt,
          counter_referral_note: careNote.trim(),
          counter_referral_feeding_plan: feeding.trim(),
          notes: `${feeding.trim()} | ${careNote.trim()} | Signed: ${signedBy.trim()}`,
          transition_key: key,
        });
        saveCounterReferralNote({
          case_id: item.case_id,
          pseudonym_id: item.pseudonym_id,
          discharge_weight_kg: dis,
          target_weight_kg: tgt,
          feeding_instructions: feeding.trim(),
          care_note: careNote.trim(),
          signed_by: signedBy.trim(),
          signed_at: new Date().toISOString(),
        });
        toast(t("doctor.discharged_watch_toast"));
        navigate("/doctor/nrc?tab=watch", { replace: true });
      })
      .then(() => setAsking(false));

  return (
    <Screen nav>
      <Header title={t("doctor.discharge_from_nrc")} backTo="/doctor/nrc" action={<LanguageSelect />} />
      <Main>
        <LoadView result={result} reload={reload}>
          {(item) => {
            const name =
              "child_name" in item && item.child_name ? item.child_name : item.pseudonym_id;
            return (
              <>
                <PersonCard name={name} sub={item.pseudonym_id} />
                <Notice tone="grey" icon="calendar">
                  {t("officer.visits")}
                </Notice>
                <section className="card flex flex-col gap-4 p-4">
                  {hasLockedAdmission ? (
                    <div className="flex items-center justify-between gap-3 rounded-xl border border-line bg-canvas px-4 py-3">
                      <span>
                        <span className="block font-semibold">{t("officer.admission_kg")}</span>
                        <span className="text-sm text-muted">{t("doctor.admission_locked")}</span>
                      </span>
                      <span className="flex items-center gap-1 text-xl font-bold">
                        <Icon name="lock" size={18} />
                        {admission}
                      </span>
                    </div>
                  ) : (
                    <TextField
                      label={t("officer.admission_kg")}
                      inputMode="decimal"
                      value={admission}
                      error={bad === "admission" ? t("number", { ns: "errors" }) : null}
                      onChange={(e) => {
                        setAdmission(e.target.value);
                        setAsking(false);
                      }}
                    />
                  )}
                  <TextField
                    label={t("officer.discharge_kg")}
                    inputMode="decimal"
                    value={discharge}
                    error={
                      bad === "discharge"
                        ? implausibleWeight
                          ? "Implausible weight for age — check kg vs grams"
                          : t("weight_discharge", { ns: "errors" })
                        : null
                    }
                    onChange={(e) => {
                      setDischarge(e.target.value);
                      setImplausibleWeight(false);
                      setAsking(false);
                    }}
                  />
                  <TextField
                    label={t("officer.target_kg")}
                    inputMode="decimal"
                    hint={t("officer.if_any")}
                    value={target}
                    error={bad === "target" ? t("weight_target", { ns: "errors" }) : null}
                    onChange={(e) => {
                      setTarget(e.target.value);
                      setAsking(false);
                    }}
                  />
                  <label className="flex flex-col gap-1.5">
                    <span className="font-semibold">{t("doctor.feeding_instructions")}</span>
                    <textarea
                      className="field min-h-[96px] py-3 leading-snug"
                      rows={3}
                      maxLength={400}
                      value={feeding}
                      onChange={(e) => setFeeding(e.target.value)}
                    />
                  </label>
                  <label className="flex flex-col gap-1.5">
                    <span className="font-semibold">{t("asha.counter_referral_note")}</span>
                    <textarea
                      className="field min-h-[96px] py-3 leading-snug"
                      rows={3}
                      maxLength={500}
                      value={careNote}
                      onChange={(e) => setCareNote(e.target.value)}
                    />
                  </label>
                  <TextField
                    label={t("doctor.signed_by")}
                    maxLength={100}
                    value={signedBy}
                    onChange={(e) => setSignedBy(e.target.value)}
                  />
                </section>

                <FieldError id="doc-disch-err">{submit.error}</FieldError>
                {asking ? (
                  <AskBox
                    text={t("officer.discharge_ask")}
                    yes={t("doctor.discharge_from_nrc")}
                    busy={submit.busy}
                    onYes={() => confirmDischarge(item)}
                    onNo={() => setAsking(false)}
                  />
                ) : (
                  <button type="button" className="btn-primary" onClick={check}>
                    {t("doctor.discharge_from_nrc")}
                  </button>
                )}
              </>
            );
          }}
        </LoadView>
      </Main>
    </Screen>
  );
}
