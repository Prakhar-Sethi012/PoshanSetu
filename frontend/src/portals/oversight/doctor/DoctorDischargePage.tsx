import { useState } from "react";
import { useTranslation } from "react-i18next";
import { useNavigate, useParams } from "react-router-dom";
import { apiClient } from "../../../api/client";
import { saveCounterReferralNote, usePortalState } from "../../../api/mocks/portalState";
import type { BeneficiaryDetailResponse, CaseDetail } from "../../../api/types";
import { newEventId } from "../../../core/outbox";
import { AskBox, Notice, PersonCard, readNumber, TextField } from "../../../core/ui/forms";
import { Icon } from "../../../core/ui/Icon";
import { FieldError, Header, LanguageSelect, Main, Screen } from "../../../core/ui/layout";
import { LoadView, useLoad, useSubmit } from "../../../core/ui/request";
import { useToast } from "../../../core/ui/Toast";

/** RUTF sachets a day for a child's weight (about 200 kcal per kg a day; one 92 g sachet = 500 kcal), to the nearest half. */
export function rutfSachets(weightKg: number): number {
  return Math.max(1, Math.round(((weightKg * 200) / 500) * 2) / 2);
}

/** Plain-words home feeding plan built from the child's real weight and age; the doctor can edit it. */
function feedingPlan(weightKg: number | null, months: number | null): string {
  if (weightKg === null) return "Energy-dense local meals 5x/day + RUTF continuation";
  const sachets = rutfSachets(weightKg);
  const age = months !== null ? `, age ${months} months` : "";
  return `RUTF ${sachets} sachets/day (92 g each, for ${weightKg} kg${age}) + energy-dense local meals 5x/day; continue breastfeeding.`;
}

function ageMonths(dob: string | null | undefined): number | null {
  if (!dob) return null;
  const born = new Date(`${dob.slice(0, 10)}T00:00:00`);
  if (Number.isNaN(born.getTime())) return null;
  const now = new Date();
  return Math.max(0, (now.getFullYear() - born.getFullYear()) * 12 + (now.getMonth() - born.getMonth()) - (now.getDate() < born.getDate() ? 1 : 0));
}

/** A discharge weight above 30 kg or 0 and below is a typing mistake (kg vs grams), never a real child. */
const IMPLAUSIBLE_KG = 30;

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
  const [feeding, setFeeding] = useState(feedingPlan(null, null));
  /** Once the doctor edits the plan, it is no longer rewritten from the weight. */
  const [feedingEdited, setFeedingEdited] = useState(false);
  const [childAge, setChildAge] = useState<number | null>(null);
  const [lossReviewed, setLossReviewed] = useState(false);
  const [careNote, setCareNote] = useState(
    "Weigh on Day 15/30/45/60; return immediately to PHC if fever, poor feeding or swelling.",
  );
  const [signedBy, setSignedBy] = useState("Dr. Anil Kumre (PHC MO)");
  const [bad, setBad] = useState<"admission" | "discharge" | "implausible" | "target" | "review" | null>(null);
  const [asking, setAsking] = useState(false);
  const [key] = useState(newEventId);

  const [result, reload] = useLoad(`doctor-discharge:${caseId}`, async () => {
    const item = await apiClient.get<CaseDetail>(`/api/v1/cases/${encodeURIComponent(caseId)}`);
    const child = await apiClient
      .get<BeneficiaryDetailResponse>(`/api/v1/identity/beneficiaries/${encodeURIComponent(item.pseudonym_id)}`)
      .catch(() => null);
    const months = ageMonths(child && "dob" in child ? child.dob : null);
    setChildAge(months);
    const triage = portal.triages[caseId];
    const admitKg =
      ("admission_weight_kg" in item && item.admission_weight_kg) ||
      triage?.current_weight_kg ||
      null;
    if (admitKg !== null) {
      setAdmission(String(admitKg));
      setHasLockedAdmission(true);
      if (!feedingEdited) setFeeding(feedingPlan(admitKg, months));
    } else {
      setAdmission("");
      setHasLockedAdmission(false);
    }
    return item;
  });

  const read = (val: string) => readNumber(val, 0.3, 50);
  const disRaw = discharge.trim() === "" ? null : Number(discharge.trim());
  const implausible = disRaw !== null && (Number.isNaN(disRaw) || disRaw <= 0 || disRaw > IMPLAUSIBLE_KG);
  const adm = read(admission);
  const lostWeight = !implausible && disRaw !== null && adm !== null && !Number.isNaN(adm) && disRaw < adm;

  const updateDischarge = (value: string) => {
    setDischarge(value);
    setAsking(false);
    setBad(null);
    setLossReviewed(false);
    const kg = Number(value);
    if (!feedingEdited && value.trim() && kg > 0 && kg <= IMPLAUSIBLE_KG) setFeeding(feedingPlan(kg, childAge));
  };

  const check = () => {
    if (adm === null || Number.isNaN(adm)) return setBad("admission");
    if (disRaw === null) return setBad("discharge");
    if (implausible) return setBad("implausible");
    // A plausible weight loss is allowed only after the doctor confirms the review and writes why.
    if (lostWeight && (!lossReviewed || careNote.trim().length < 5)) return setBad("review");
    const tgt = read(target);
    if (tgt !== null && (Number.isNaN(tgt) || tgt < disRaw)) return setBad("target");
    setBad(null);
    setAsking(true);
  };

  const confirmDischarge = (item: CaseDetail) =>
    void submit
      .run(async () => {
        const adm = read(admission) as number;
        const dis = Number(discharge.trim());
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
                <PersonCard
                  name={name}
                  sub={childAge !== null ? `${item.pseudonym_id} · ${t("doctor.child_age", { months: childAge })}` : item.pseudonym_id}
                />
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
                      bad === "implausible" || implausible
                        ? t("doctor.weight_implausible")
                        : bad === "discharge"
                          ? t("number", { ns: "errors" })
                          : null
                    }
                    onChange={(e) => updateDischarge(e.target.value)}
                  />
                  {lostWeight && (
                    <div className="flex flex-col gap-2 rounded-xl border-2 border-warn bg-warn-soft p-3" role="alert">
                      <p className="font-bold">{t("doctor.weight_loss_title", { from: adm, to: disRaw })}</p>
                      <p className="text-sm">{t("doctor.weight_loss_body")}</p>
                      <label className="flex min-h-[44px] items-center gap-3">
                        <input
                          type="checkbox"
                          className="h-6 w-6"
                          checked={lossReviewed}
                          onChange={() => {
                            setLossReviewed(!lossReviewed);
                            setBad(null);
                          }}
                        />
                        <span className="font-semibold">{t("doctor.weight_loss_confirm")}</span>
                      </label>
                      {bad === "review" && <p className="text-sm font-bold text-danger">{t("doctor.weight_loss_needed")}</p>}
                    </div>
                  )}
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
                    <span className="text-sm text-muted">{t("doctor.feeding_auto")}</span>
                    <textarea
                      className="field min-h-[96px] py-3 leading-snug"
                      rows={3}
                      maxLength={400}
                      value={feeding}
                      onChange={(e) => {
                        setFeeding(e.target.value);
                        setFeedingEdited(true);
                      }}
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
                  <button type="button" className="btn-primary" disabled={implausible} onClick={check}>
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
