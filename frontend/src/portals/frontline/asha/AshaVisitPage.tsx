import { useState } from "react";
import { useTranslation } from "react-i18next";
import { Link, useParams } from "react-router-dom";
import { apiClient } from "../../../api/client";
import { completeAshaVisit, usePortalState } from "../../../api/mocks/portalState";
import type { EvaluatedMeasurement } from "../../../api/types";
import { usePrincipal } from "../../../core/auth/AuthContext";
import type { AshaVisitApiItem } from "../../../api/types";
import { newEventId } from "../../../core/outbox";
import { CheckRow, DangerSigns, Choices, Notice, PersonCard, readNumber, Tag, TextField } from "../../../core/ui/forms";
import { Icon } from "../../../core/ui/Icon";
import { FieldError, Header, LanguageSelect, Main, Screen } from "../../../core/ui/layout";
import { useSubmit } from "../../../core/ui/request";
import { useToast } from "../../../core/ui/Toast";
import { toDateKey } from "../aww/dates";

const NB_DANGER_KEYS = [
  "CHEST_INDRAWING",
  "LETHARGY",
  "POOR_FEEDING",
  "FAST_BREATHING",
  "HIGH_FEVER",
];

const PNC_DANGER_KEYS = [
  "EXCESSIVE_BLEEDING",
  "POSTPARTUM_FEVER",
  "SEVERE_HEADACHE_BLURRED_VISION",
  "CONVULSIONS_OEDEMA",
];

export default function AshaVisitPage() {
  const { t } = useTranslation(["common", "errors"]);
  const { visitId = "" } = useParams();
  const principal = usePrincipal();
  const portal = usePortalState();
  const toast = useToast();
  const submit = useSubmit();
  const today = toDateKey(new Date());

  const visit = portal.ashaVisits.find((item) => item.visit_id === visitId);
  const existing = visit?.visit_log;

  const [visitDate, setVisitDate] = useState(existing?.visit_date ?? today);
  const [weight, setWeight] = useState(
    existing?.weight_kg !== undefined && existing.weight_kg !== null
      ? String(existing.weight_kg)
      : visit?.birth_weight_kg
        ? String(visit.birth_weight_kg)
        : "",
  );
  const [temp, setTemp] = useState(
    existing?.temperature_c !== undefined && existing.temperature_c !== null
      ? String(existing.temperature_c)
      : "36.8",
  );
  const [breastfeeding, setBreastfeeding] = useState(existing?.breastfeeding_ok ?? true);
  const [cordCare, setCordCare] = useState(existing?.cord_care_ok ?? true);
  const [dangerSigns, setDangerSigns] = useState<string[]>(existing?.danger_signs ?? []);
  const [pncDanger, setPncDanger] = useState<string[]>(existing?.pnc_danger_signs ?? []);
  const [ifa, setIfa] = useState<"REGULAR" | "MISSED" | "NOT_STARTED">(
    existing?.ifa_adherence ?? "REGULAR",
  );
  const [bad, setBad] = useState<"weight" | "temp" | null>(null);
  const [evaluation, setEvaluation] = useState<EvaluatedMeasurement | null>(null);
  const [savedNotice, setSavedNotice] = useState<"saved" | "referred" | null>(null);

  if (!visit) {
    return (
      <Screen nav>
        <Header title={t("visit.one")} backTo="/asha/home" action={<LanguageSelect />} />
        <Main>
          <Notice tone="grey" icon="warning">
            {t("not_found", { ns: "errors" })}
          </Notice>
          <Link to="/asha/home" className="btn-primary">
            {t("nav.home")}
          </Link>
        </Main>
      </Screen>
    );
  }

  const persist = (urgentPhcReferred: boolean) => {
    const kg = readNumber(weight, 0.3, 120);
    const tc = readNumber(temp, 30, 44);
    if (weight.trim() && (kg === null || Number.isNaN(kg))) return setBad("weight");
    if (temp.trim() && (tc === null || Number.isNaN(tc))) return setBad("temp");
    setBad(null);

    void submit.run(async () => {
      let evalRes: EvaluatedMeasurement | null = null;
      if (visit.kind === "HBNC" && kg !== null && !Number.isNaN(kg)) {
        evalRes = await apiClient.post<EvaluatedMeasurement>("/api/v1/clinical/evaluate-birth", {
          pseudonym_id: visit.pseudonym_id,
          source_record_id: `ASHA-${newEventId()}`,
          awc_id: visit.awc_id,
          village_lgd_code: principal.village_lgd_code ?? "538401",
          delivery_date: visitDate || today,
          birth_weight_kg: Math.min(7, kg),
        });
      } else if (visit.kind === "HIGH_RISK_ANC") {
        evalRes = await apiClient.post<EvaluatedMeasurement>("/api/v1/clinical/evaluate-maternal", {
          mother_pseudonym_id: visit.pseudonym_id,
          source_record_id: `ANC-${newEventId()}`,
          awc_id: visit.awc_id,
          village_lgd_code: principal.village_lgd_code ?? "538401",
          visit_date: visitDate || today,
          hb_g_dl: visit.hb_g_dl ?? null,
          anc_weight_kg: kg !== null && !Number.isNaN(kg) ? Math.max(20, kg) : null,
          ifa_compliant: ifa === "REGULAR",
        });
      }

      const visitRes = await apiClient.post<AshaVisitApiItem>(
        `/api/v1/asha/visits/${encodeURIComponent(visit.visit_id)}/complete`,
        {
          vitals: {
            ...(kg !== null && !Number.isNaN(kg) ? { weight_kg: kg } : {}),
            ...(tc !== null && !Number.isNaN(tc) ? { temperature_c: tc } : {}),
          },
          breastfeeding_ok: breastfeeding,
          cord_care_ok: cordCare,
          danger_signs: dangerSigns,
          pnc_danger_signs: pncDanger,
          ifa_adherence: ifa === "MISSED" ? "MISSED_DOSES" : ifa,
          urgent_phc_referred: urgentPhcReferred,
        },
      );
      void visitRes;

      completeAshaVisit(visit.visit_id, {
        visit_date: visitDate || today,
        weight_kg: kg !== null && !Number.isNaN(kg) ? kg : null,
        temperature_c: tc !== null && !Number.isNaN(tc) ? tc : null,
        breastfeeding_ok: breastfeeding,
        cord_care_ok: cordCare,
        danger_signs: dangerSigns,
        pnc_danger_signs: pncDanger,
        ifa_adherence: ifa,
        urgent_phc_referred: urgentPhcReferred,
        logged_at: new Date().toISOString(),
      });

      setEvaluation(evalRes);
      setSavedNotice(urgentPhcReferred ? "referred" : "saved");
      toast(t(urgentPhcReferred ? "asha.urgent_referral_sent" : "case.visit_saved"));
    });
  };

  return (
    <Screen nav>
      <Header title={t("visit.one")} backTo="/asha/home" action={<LanguageSelect />} />
      <Main>
        <PersonCard
          name={visit.beneficiary_name}
          sub={
            visit.mother_name
              ? `${t("person.mother", { name: visit.mother_name })} · ${visit.awc_id}`
              : visit.awc_id
          }
          tag={
            visit.is_lbw ? (
              <Tag tone="danger">
                {t("asha.lbw_priority", { kg: visit.birth_weight_kg?.toFixed(1) ?? "—" })}
              </Tag>
            ) : visit.hb_g_dl && visit.hb_g_dl < 7 ? (
              <Tag tone="danger">{t("asha.hb_severe", { hb: visit.hb_g_dl })}</Tag>
            ) : undefined
          }
        />

        {savedNotice ? (
          /* After saving, the form gives way to a clear confirmation. */
          <>
            <section className="card flex flex-col items-center gap-3 p-6 text-center" role="status">
              <span
                className={`flex h-16 w-16 items-center justify-center rounded-full ${
                  savedNotice === "referred" ? "bg-red-100 text-danger" : "bg-ok-soft text-ok"
                }`}
              >
                <Icon name={savedNotice === "referred" ? "warning" : "check"} size={36} />
              </span>
              <p className="text-lg font-bold">
                {t(savedNotice === "referred" ? "asha.urgent_referral_sent" : "case.visit_saved")}
              </p>
              <p className="text-sm text-muted">{visit.beneficiary_name}</p>
              {evaluation && evaluation.tier1_flags.filter((flag) => flag !== "NORMAL").length > 0 && (
                <p className="flex flex-wrap justify-center gap-1">
                  {evaluation.tier1_flags
                    .filter((flag) => flag !== "NORMAL")
                    .map((flag) => (
                      <Tag key={flag} tone="danger">
                        {t(`flag.${flag}`, { defaultValue: flag })}
                      </Tag>
                    ))}
                </p>
              )}
            </section>
            {savedNotice === "referred" && (
              <Link to="/asha/referrals" className="btn-primary">
                {t("asha.referrals_title")}
              </Link>
            )}
            <Link to="/asha/home" className={savedNotice === "referred" ? "btn-outline" : "btn-primary"}>
              {t("asha.back_to_visits")}
            </Link>
          </>
        ) : (
          <>
        <section className="card flex flex-col gap-4 p-4">
          <h2 className="font-bold">{t("asha.visit_measurements")}</h2>
          <TextField
            label={t("person.date")}
            type="date"
            max={today}
            value={visitDate}
            onChange={(e) => setVisitDate(e.target.value)}
          />
          <TextField
            label={t("asha.weight_kg")}
            inputMode="decimal"
            value={weight}
            error={bad === "weight" ? t("number", { ns: "errors" }) : null}
            onChange={(e) => setWeight(e.target.value)}
          />
          <TextField
            label={t("measure.temperature")}
            inputMode="decimal"
            value={temp}
            error={bad === "temp" ? t("number", { ns: "errors" }) : null}
            onChange={(e) => setTemp(e.target.value)}
          />
          {visit.kind === "HBNC" && (
            <>
              <CheckRow
                label={t("asha.breastfeeding_check")}
                checked={breastfeeding}
                onChange={setBreastfeeding}
              />
              <CheckRow
                label={t("asha.cord_care_check")}
                checked={cordCare}
                onChange={setCordCare}
              />
            </>
          )}
          <DangerSigns
            label={t("asha.danger_signs")}
            options={NB_DANGER_KEYS.map((key) => ({ value: key, label: t(`asha.nb_${key}`) }))}
            values={dangerSigns}
            onChange={setDangerSigns}
          />
        </section>

        <section className="card flex flex-col gap-4 p-4">
          <h2 className="font-bold">{t("asha.pnc_ifa_title")}</h2>
          <DangerSigns
            label={t("asha.pnc_danger_signs")}
            options={PNC_DANGER_KEYS.map((key) => ({ value: key, label: t(`asha.pnc_${key}`) }))}
            values={pncDanger}
            onChange={setPncDanger}
          />
          <Choices
            label={t("asha.ifa_adherence")}
            value={ifa}
            options={[
              { value: "REGULAR", label: t("asha.ifa_regular") },
              { value: "MISSED", label: t("asha.ifa_missed") },
              { value: "NOT_STARTED", label: t("asha.ifa_not_started") },
            ]}
            onChange={setIfa}
          />
        </section>

        <FieldError id="asha-visit-err">{submit.error}</FieldError>
        <button
          type="button"
          className="btn-primary"
          disabled={submit.busy}
          onClick={() => persist(false)}
        >
          {t(submit.busy ? "ui.loading" : "case.save_visit")}
        </button>
        <button
          type="button"
          disabled={submit.busy}
          className="flex min-h-[52px] w-full items-center justify-center gap-2 rounded-xl border-2 border-red-700 bg-red-50 px-4 font-bold text-danger active:scale-[0.98] disabled:opacity-50"
          onClick={() => persist(true)}
        >
          <Icon name="warning" size={20} />
          {t("asha.save_and_refer")}
        </button>
          </>
        )}
      </Main>
    </Screen>
  );
}
