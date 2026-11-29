import { useState } from "react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";
import { apiClient } from "../../api/client";
import type { EvaluatedMeasurement } from "../../api/types";
import { usePrincipal } from "../../core/auth/AuthContext";
import { newEventId } from "../../core/outbox";
import { Choices, Notice, readNumber, Tag, TextField } from "../../core/ui/forms";
import { FieldError, Header, LanguageSelect, Main, MockBadge, Screen } from "../../core/ui/layout";
import { useSubmit } from "../../core/ui/request";
import { useToast } from "../../core/ui/Toast";
import { toDateKey } from "./aww/dates";
import { flagTone } from "./people";

/** The server checks these values but keeps no record, so a one-time reference is enough. */
function oneTimeId(): string {
  return `CHECK-${newEventId()}`;
}

function useBack(): string {
  return usePrincipal().role === "ASHA" ? "/home" : "/beneficiaries";
}

function CheckResult({ answer }: { answer: EvaluatedMeasurement }) {
  const { t } = useTranslation("common");
  const flags = answer.tier1_flags.filter((flag) => flag !== "NORMAL");
  return (
    <section className="card flex flex-col gap-3 p-4" role="status">
      <div className="flex items-center justify-between">
        <h2 className="font-bold">{t("result.title")}</h2>
        <MockBadge />
      </div>
      {flags.length === 0 ? (
        <Tag tone="ok">{t("flag.NORMAL")}</Tag>
      ) : (
        <p className="flex flex-wrap gap-2">
          {flags.map((flag) => (
            <Tag key={flag} tone={flagTone(flag)}>
              {t(`flag.${flag}`)}
            </Tag>
          ))}
        </p>
      )}
      {answer.requires_express_lane && (
        <Notice tone="danger" icon="warning">
          {t("result.urgent")}
        </Notice>
      )}
      <p className="text-muted">{t("preg.not_saved")}</p>
    </section>
  );
}

export function PregnantPage() {
  const { t } = useTranslation(["common", "errors"]);
  const principal = usePrincipal();
  const back = useBack();
  const toast = useToast();
  const submit = useSubmit();
  const today = toDateKey(new Date());
  const [visit, setVisit] = useState(today);
  const [week, setWeek] = useState("");
  const [hb, setHb] = useState("");
  const [weight, setWeight] = useState("");
  const [lastWeight, setLastWeight] = useState("");
  const [lastVisit, setLastVisit] = useState("");
  const [ifa, setIfa] = useState<"yes" | "no" | null>(null);
  const [bad, setBad] = useState<string | null>(null);
  const [answer, setAnswer] = useState<EvaluatedMeasurement | null>(null);
  const fieldError = (field: string) => (bad === field ? t("number", { ns: "errors" }) : null);

  const check = () => {
    const weeks = readNumber(week, 1, 45);
    const hbValue = readNumber(hb, 1, 25);
    const kg = readNumber(weight, 20, 200);
    const lastKg = readNumber(lastWeight, 20, 200);
    setAnswer(null);
    if (weeks !== null && !Number.isInteger(weeks)) return setBad("week");
    if (Number.isNaN(hbValue)) return setBad("hb");
    if (Number.isNaN(kg)) return setBad("weight");
    if (Number.isNaN(lastKg)) return setBad("last");
    if (weeks === null && hbValue === null && kg === null) return setBad("hb");
    setBad(null);
    void submit.run(async () => {
      setAnswer(
        await apiClient.post<EvaluatedMeasurement>("/api/v1/clinical/evaluate-maternal", {
          mother_pseudonym_id: oneTimeId(),
          source_record_id: oneTimeId(),
          awc_id: principal.awc_id ?? "UNKNOWN",
          village_lgd_code: principal.village_lgd_code ?? "UNKNOWN",
          visit_date: visit || today,
          gestational_week: weeks,
          hb_g_dl: hbValue,
          anc_weight_kg: kg,
          prior_anc_weight_kg: lastKg,
          prior_visit_date: lastVisit || null,
          ifa_compliant: ifa === null ? null : ifa === "yes",
        }),
      );
    });
  };

  return (
    <Screen nav>
      <Header title={t("preg.title")} backTo={back} action={<LanguageSelect />} />
      <Main>
        <section className="card flex flex-col gap-4 p-4">
          <TextField
            label={t("preg.visit")}
            type="date"
            max={today}
            value={visit}
            onChange={(event) => setVisit(event.target.value)}
          />
          <TextField
            label={t("preg.week")}
            inputMode="numeric"
            value={week}
            error={fieldError("week")}
            onChange={(event) => setWeek(event.target.value)}
          />
          <TextField
            label={t("preg.hb")}
            inputMode="decimal"
            value={hb}
            error={fieldError("hb")}
            onChange={(event) => setHb(event.target.value)}
          />
          <TextField
            label={t("preg.weight")}
            inputMode="decimal"
            value={weight}
            error={fieldError("weight")}
            onChange={(event) => setWeight(event.target.value)}
          />
          <TextField
            label={t("preg.last_weight")}
            inputMode="decimal"
            value={lastWeight}
            error={fieldError("last")}
            onChange={(event) => setLastWeight(event.target.value)}
          />
          <TextField
            label={t("preg.last_visit")}
            type="date"
            max={today}
            value={lastVisit}
            onChange={(event) => setLastVisit(event.target.value)}
          />
          <Choices
            label={t("preg.ifa")}
            value={ifa}
            options={[
              { value: "yes", label: t("ui.yes") },
              { value: "no", label: t("ui.no") },
            ]}
            onChange={setIfa}
          />
          <FieldError id="preg-error">{submit.error}</FieldError>
          <button type="button" className="btn-primary" disabled={submit.busy} onClick={check}>
            {t(submit.busy ? "ui.loading" : "ui.check")}
          </button>
        </section>
        {answer && <CheckResult answer={answer} />}
        {principal.role === "AWW" && (
          <section className="card divide-y divide-line px-4">
            {["reg.periods", "reg.miscarriage", "reg.photo"].map((key) => (
              <button
                key={key}
                type="button"
                className="flex min-h-[56px] w-full items-center text-left font-semibold"
                onClick={() => toast(t("ui.coming_soon"))}
              >
                {t(key)}
              </button>
            ))}
          </section>
        )}
        <Link to="/newborn" className="btn-outline">
          {t("ben.move_lactating")}
        </Link>
      </Main>
    </Screen>
  );
}

export function NewbornPage() {
  const { t } = useTranslation(["common", "errors"]);
  const principal = usePrincipal();
  const toast = useToast();
  const submit = useSubmit();
  const today = toDateKey(new Date());
  const [date, setDate] = useState("");
  const [weight, setWeight] = useState("");
  const [weeks, setWeeks] = useState("");
  const [place, setPlace] = useState("");
  const [bad, setBad] = useState<string | null>(null);
  const [answer, setAnswer] = useState<EvaluatedMeasurement | null>(null);

  const check = () => {
    const kg = readNumber(weight, 0.3, 7);
    const age = readNumber(weeks, 20, 45);
    setAnswer(null);
    if (!date) return setBad("date");
    if (kg === null || Number.isNaN(kg)) return setBad("weight");
    if (age !== null && !Number.isInteger(age)) return setBad("weeks");
    setBad(null);
    void submit.run(async () => {
      setAnswer(
        await apiClient.post<EvaluatedMeasurement>("/api/v1/clinical/evaluate-birth", {
          pseudonym_id: oneTimeId(),
          source_record_id: oneTimeId(),
          awc_id: principal.awc_id ?? "UNKNOWN",
          village_lgd_code: principal.village_lgd_code ?? "UNKNOWN",
          delivery_date: date,
          birth_weight_kg: kg,
          gestational_age_weeks: age,
          facility_id: place.trim().replace(/[^A-Za-z0-9_.:-]/g, "-") || null,
        }),
      );
    });
  };

  return (
    <Screen nav>
      <Header title={t("birth.title")} backTo="/pregnant" action={<LanguageSelect />} />
      <Main>
        <section className="card flex flex-col gap-4 p-4">
          <TextField
            label={t("birth.date")}
            type="date"
            max={today}
            value={date}
            error={bad === "date" ? t("date", { ns: "errors" }) : null}
            onChange={(event) => setDate(event.target.value)}
          />
          <TextField
            label={t("birth.weight")}
            inputMode="decimal"
            value={weight}
            error={bad === "weight" ? t("number", { ns: "errors" }) : null}
            onChange={(event) => setWeight(event.target.value)}
          />
          <TextField
            label={t("birth.weeks")}
            inputMode="numeric"
            value={weeks}
            error={bad === "weeks" ? t("number", { ns: "errors" }) : null}
            onChange={(event) => setWeeks(event.target.value)}
          />
          <TextField
            label={t("birth.place")}
            maxLength={64}
            value={place}
            onChange={(event) => setPlace(event.target.value)}
          />
          <FieldError id="birth-error">{submit.error}</FieldError>
          <button type="button" className="btn-primary" disabled={submit.busy} onClick={check}>
            {t(submit.busy ? "ui.loading" : "birth.check")}
          </button>
        </section>
        {answer && <CheckResult answer={answer} />}
        {principal.role === "AWW" && (
          <>
            <Link to="/beneficiaries/add/child" className="btn-outline">
              {t("birth.add")}
            </Link>
            <button type="button" className="btn-outline" onClick={() => toast(t("ui.coming_soon"))}>
              {t("ben.move_lactating")}
            </button>
          </>
        )}
      </Main>
    </Screen>
  );
}
