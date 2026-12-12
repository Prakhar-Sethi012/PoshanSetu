import { useState } from "react";
import { useTranslation } from "react-i18next";
import { Link, useSearchParams } from "react-router-dom";
import { apiClient } from "../../api/client";
import type { EvaluatedMeasurement } from "../../api/types";
import { usePrincipal } from "../../core/auth/AuthContext";
import { newEventId } from "../../core/outbox";
import { Choices, Notice, readNumber, Tag, TextField } from "../../core/ui/forms";
import { FieldError, Header, LanguageSelect, Main, Screen } from "../../core/ui/layout";
import { useSubmit } from "../../core/ui/request";
import { useToast } from "../../core/ui/Toast";
import { HoldButton, PhotoProof, type Photo } from "../../core/ui/proof";
import { toDateKey } from "./aww/dates";
import { readWomen, writeWomen } from "./aww/women";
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
  const [bp, setBp] = useState("");
  const [weight, setWeight] = useState("");
  const [lastWeight, setLastWeight] = useState("");
  const [lastVisit, setLastVisit] = useState("");
  const [ifa, setIfa] = useState<"yes" | "no" | null>(null);
  const [bad, setBad] = useState<string | null>(null);
  const [answer, setAnswer] = useState<EvaluatedMeasurement | null>(null);
  const [params] = useSearchParams();
  const woman = readWomen(principal).find((item) => item.id === params.get("woman")) ?? null;
  const [lmp, setLmp] = useState("");
  // LMP must fall before this pregnancy began: 4 to 43 weeks before the visit date.
  const refVisit = visit || today;
  const shiftDays = (key: string, days: number) => {
    const d = new Date(`${key}T00:00:00`);
    d.setDate(d.getDate() + days);
    return toDateKey(d);
  };
  const lmpMax = shiftDays(refVisit, -28);
  const lmpMin = shiftDays(refVisit, -301);
  const lmpRangeBad = lmp !== "" && (lmp > lmpMax || lmp < lmpMin || lmp >= refVisit);
  const weeksFromLmp =
    lmp !== ""
      ? Math.round(
          (new Date(`${refVisit}T00:00:00`).getTime() - new Date(`${lmp}T00:00:00`).getTime()) /
            (7 * 86_400_000),
        )
      : null;
  const parsedWeekNow = readNumber(week, 4, 43);
  const lmpConflict =
    lmp !== "" &&
    !lmpRangeBad &&
    weeksFromLmp !== null &&
    parsedWeekNow !== null &&
    !Number.isNaN(parsedWeekNow) &&
    Math.abs(weeksFromLmp - parsedWeekNow) > 1;
  const lmpBad = lmpRangeBad || lmpConflict;
  const [lost, setLost] = useState<"yes" | "no" | null>(null);
  const [lossDate, setLossDate] = useState("");
  const [lossWeek, setLossWeek] = useState("");
  const [report, setReport] = useState<Photo | null>(null);
  const [kept, setKept] = useState(false);
  const liveKg = readNumber(weight, 30, 150);
  const liveLastKg = readNumber(lastWeight, 30, 150);
  const weightGapKg =
    liveKg !== null &&
    !Number.isNaN(liveKg) &&
    liveLastKg !== null &&
    !Number.isNaN(liveLastKg)
      ? Math.abs(liveKg - liveLastKg)
      : null;
  const fieldError = (field: string) => {
    if (bad === "weight_gap" && field === "weight") {
      return "Weight change exceeds 20 kg since last visit — re-check the scale reading";
    }
    if (bad === "weight" && field === "weight") {
      return "Enter a valid maternal weight (30–150 kg)";
    }
    if (bad === "last" && field === "last") {
      return "Enter a valid maternal weight (30–150 kg)";
    }
    if (bad === "hb" && field === "hb") {
      return "Enter a valid Hb (2.0–25.0 g/dL)";
    }
    if (bad === "bp" && field === "bp") {
      return t("preg.bp_bad");
    }
    return bad === field ? t("number", { ns: "errors" }) : null;
  };

  const handleWeekChange = (nextWeekStr: string) => {
    setWeek(nextWeekStr);
  };

  const handleLmpChange = (nextLmp: string) => {
    setLmp(nextLmp);
  };

  /** The check result is noted on the woman's row, so the list shows when she was last checked. */
  const keepCheck = () => {
    if (!woman) return;
    const list = readWomen(principal).map((item) => (item.id === woman.id ? { ...item, lastCheck: today } : item));
    if (!writeWomen(principal, list)) return toast(t("storage", { ns: "errors" }));
    setKept(true);
    toast(t("preg.kept", { name: woman.name }));
  };

  const check = () => {
    const weeks = readNumber(week, 4, 43);
    const hbValue = readNumber(hb, 2, 25);
    const kg = readNumber(weight, 30, 150);
    const lastKg = readNumber(lastWeight, 30, 150);
    setAnswer(null);
    if (weeks !== null && !Number.isInteger(weeks)) return setBad("week");
    if (Number.isNaN(hbValue)) return setBad("hb");
    // BP is optional; when given it must be systolic/diastolic within range, systolic higher.
    let bpSystolic: number | null = null;
    let bpDiastolic: number | null = null;
    if (bp.trim() !== "") {
      const parts = /^\s*(\d{2,3})\s*\/\s*(\d{2,3})\s*$/.exec(bp);
      const sys = parts ? Number(parts[1]) : NaN;
      const dia = parts ? Number(parts[2]) : NaN;
      if (!(sys >= 60 && sys <= 260 && dia >= 30 && dia <= 160 && sys > dia)) return setBad("bp");
      bpSystolic = sys;
      bpDiastolic = dia;
    }
    if (Number.isNaN(kg)) return setBad("weight");
    if (Number.isNaN(lastKg)) return setBad("last");
    if (kg !== null && lastKg !== null && Math.abs(kg - lastKg) > 20) {
      return setBad("weight_gap");
    }
    if (lmpBad) return setBad("lmp");
    if (weeks === null && hbValue === null && kg === null) return setBad("hb");
    if (lastVisit && lastVisit > refVisit) return setBad("last_visit");
    setBad(null);
    void submit.run(async () => {
      setAnswer(
        await apiClient.post<EvaluatedMeasurement>("/api/v1/clinical/evaluate-maternal", {
          mother_pseudonym_id: oneTimeId(),
          source_record_id: oneTimeId(),
          awc_id: principal.awc_id ?? "UNKNOWN",
          village_lgd_code: principal.village_lgd_code ?? "UNKNOWN",
          visit_date: refVisit,
          gestational_week: weeks,
          lmp_date: lmp || null,
          hb_g_dl: hbValue,
          bp_systolic: bpSystolic,
          bp_diastolic: bpDiastolic,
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
        {woman && (
          <section className="card flex items-center gap-3 p-4">
            <span className="flex h-12 w-12 shrink-0 items-center justify-center rounded-full bg-brand-soft text-lg font-bold">
              {woman.name[0]}
            </span>
            <span className="min-w-0 flex-1">
              <span className="block text-lg font-bold">{woman.name}</span>
              <span className="text-sm text-muted">{woman.relative}</span>
            </span>
          </section>
        )}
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
            type="number"
            min={4}
            max={43}
            inputMode="numeric"
            value={week}
            error={fieldError("week")}
            onChange={(event) => handleWeekChange(event.target.value)}
          />
          <TextField
            label={t("reg.lmp")}
            type="date"
            min={lmpMin}
            max={lmpMax}
            value={lmp}
            error={
              lmpConflict
                ? "LMP date and pregnancy week must match (within ±1 week)"
                : lmpRangeBad
                  ? t("preg.lmp_range")
                  : null
            }
            onChange={(event) => handleLmpChange(event.target.value)}
          />
          <TextField
            label={t("preg.hb")}
            type="number"
            min={2}
            max={25}
            step="0.1"
            inputMode="decimal"
            value={hb}
            error={fieldError("hb")}
            onChange={(event) => setHb(event.target.value)}
          />
          <TextField
            label={t("preg.bp")}
            type="text"
            inputMode="numeric"
            placeholder="120/80"
            value={bp}
            error={fieldError("bp")}
            onChange={(event) => setBp(event.target.value)}
          />
          <TextField
            label={t("preg.weight")}
            type="number"
            min={30}
            max={150}
            step="0.1"
            inputMode="decimal"
            value={weight}
            error={fieldError("weight")}
            onChange={(event) => setWeight(event.target.value)}
          />
          <TextField
            label={t("preg.last_weight")}
            type="number"
            min={30}
            max={150}
            step="0.1"
            inputMode="decimal"
            value={lastWeight}
            error={fieldError("last")}
            onChange={(event) => setLastWeight(event.target.value)}
          />
          {weightGapKg !== null && weightGapKg > 8 && weightGapKg <= 20 && (
            <Notice tone="warn" icon="warning">
              Sudden weight change ({weightGapKg.toFixed(1)} kg difference since last visit) — please confirm the scale reading.
            </Notice>
          )}
          <TextField
            label={t("preg.last_visit")}
            type="date"
            max={visit || today}
            value={lastVisit}
            error={bad === "last_visit" ? t("preg.last_visit_after") : null}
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
          <section className="card flex flex-col gap-4 p-4">
            <h2 className="font-bold">Pregnancy History / Miscarriage</h2>
            <Choices
              label={t("reg.miscarriage")}
              value={lost}
              options={[
                { value: "yes", label: t("ui.yes") },
                { value: "no", label: t("ui.no") },
              ]}
              onChange={setLost}
            />
            {lost === "yes" && (
              <div className="flex flex-col gap-3 rounded-xl border border-line bg-base/40 p-3">
                <TextField
                  label="Date of Pregnancy Loss / Miscarriage"
                  type="date"
                  max={today}
                  value={lossDate}
                  onChange={(event) => setLossDate(event.target.value)}
                />
                <TextField
                  label="Pregnancy Week at Loss"
                  type="number"
                  min={4}
                  max={43}
                  step={1}
                  placeholder="e.g. 14"
                  value={lossWeek}
                  onChange={(event) => setLossWeek(event.target.value)}
                />
              </div>
            )}
            <h2 className="font-bold">{t("reg.hb_report")}</h2>
            <PhotoProof label={t("reg.photo")} value={report} onChange={setReport} />
          </section>
        )}
        {woman && answer && !kept && (
          <HoldButton label={t("preg.keep")} icon="check" onDone={keepCheck} />
        )}
        {woman ? (
          <Link to="/beneficiaries/list/pregnant" className="btn-outline">
            {t("ben.view_list")}
          </Link>
        ) : (
          <Link to="/newborn" className="btn-outline">
            {t("birth.title")}
          </Link>
        )}
      </Main>
    </Screen>
  );
}

export function NewbornPage() {
  const { t } = useTranslation(["common", "errors"]);
  const principal = usePrincipal();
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
            <Link to="/move-to-lactating" className="btn-outline">
              {t("ben.move_lactating")}
            </Link>
          </>
        )}
      </Main>
    </Screen>
  );
}
