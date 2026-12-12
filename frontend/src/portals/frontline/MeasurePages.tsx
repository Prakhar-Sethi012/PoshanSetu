import { useEffect, useState, type FormEvent } from "react";
import { useTranslation } from "react-i18next";
import { Link, useLocation, useSearchParams } from "react-router-dom";
import { apiClient, ApiError } from "../../api/client";
import { phase3Client } from "../../api/phase3Client";
import type { CentreStatusResponse } from "../../api/phase3Types";
import type {
  BeneficiaryDetailNamedResponse,
  EvaluatedMeasurement,
  MeasurementHistoryItem,
  MeasurementListResponse,
  QualityEvaluationResult,
} from "../../api/types";
import { usePrincipal } from "../../core/auth/AuthContext";
import { discardOutboxItem, newEventId, saveEventOutcome, type OutboxState } from "../../core/outbox";
import { CheckRow, DangerSigns, Choices, Notice, PersonCard, readNumber, Row, Tag, TextField } from "../../core/ui/forms";
import { Icon, type IconName } from "../../core/ui/Icon";
import { FieldError, Header, LanguageSelect, Main, Screen } from "../../core/ui/layout";
import { LoadView, useLoad, useSubmit } from "../../core/ui/request";
import { useToast } from "../../core/ui/Toast";
import { PhotoProof, type Photo } from "../../core/ui/proof";
import { ageInMonths, toDateKey } from "./aww/dates";
import { fetchChild, useChildId } from "./ChildPages";
import {
  DANGER_SIGNS,
  flagTone,
  measureProblem,
  OEDEMA,
  personName,
  weightAgeWarning,
  type MeasureProblem,
} from "./people";

type Oedema = (typeof OEDEMA)[number];
type YesNo = "yes" | "no";

interface Prefill {
  weight_kg?: unknown;
  height_cm?: unknown;
  muac_cm?: unknown;
  oedema_grade?: unknown;
  danger_signs?: string[];
}

const text = (value: unknown) => (typeof value === "number" ? String(value) : "");

/** Swelling grades in words: + slight, ++ moderate, +++ severe. */
export const OEDEMA_WORD: Record<string, string> = {
  NONE: "measure.none",
  "+": "measure.oedema_slight",
  "++": "measure.oedema_moderate",
  "+++": "measure.oedema_severe",
};

export function useSigns() {
  const { t } = useTranslation("common");
  return {
    signs: DANGER_SIGNS.map((value) => ({ value, label: t(`sign.${value}`) })),
    oedema: OEDEMA.map((value) => ({ value, label: t(OEDEMA_WORD[value]) })),
    yesNo: [
      { value: "yes" as const, label: t("ui.yes") },
      { value: "no" as const, label: t("ui.no") },
    ],
  };
}

export function MeasurePage() {
  const { t } = useTranslation("common");
  const { pid, path } = useChildId();
  const [searchParams] = useSearchParams();
  const caseId = searchParams.get("case") ?? "";
  const [result, reload] = useLoad(pid, () => fetchChild(path));
  return (
    <Screen nav>
      <Header
        title={t("measure.title")}
        backTo={caseId ? `/cases/${encodeURIComponent(caseId)}` : `/child/${path}`}
        action={<LanguageSelect />}
      />
      <Main>
        <LoadView result={result} reload={reload}>
          {(child) => <MeasureForm key={child.pseudonym_id} child={child} path={path} caseId={caseId} />}
        </LoadView>
      </Main>
    </Screen>
  );
}

type Outcome =
  | { kind: "flagged"; cause: string | null; hint: string | null; reasons: string[]; save: () => Promise<void> }
  | { kind: "done"; evaluation: EvaluatedMeasurement | null; saved: OutboxState; flaggedReasons?: string[] };

function describeQualityReasons(
  quality: QualityEvaluationResult,
  current: { weightKg: number; heightCm: number | null },
  priorValid: MeasurementHistoryItem[],
): string[] {
  const codes = Array.from(
    new Set([...(quality.validation_error_codes ?? []), ...(quality.longitudinal_flags ?? [])]),
  );
  const latestWithHeight = [...priorValid]
    .sort((a, b) => b.measurement_date.localeCompare(a.measurement_date))
    .find((m) => typeof m.height_cm === "number");
  const latestWithWeight = [...priorValid]
    .sort((a, b) => b.measurement_date.localeCompare(a.measurement_date))
    .find((m) => typeof m.weight_kg === "number");

  const messages: string[] = [];
  for (const code of codes) {
    if (code === "ERR_HEIGHT_SHRINKAGE") {
      if (latestWithHeight && current.heightCm !== null) {
        messages.push(
          `Height (${current.heightCm} cm) is lower than last recorded height (${latestWithHeight.height_cm} cm) by more than 0.5 cm.`,
        );
      } else {
        messages.push("Height dropped by more than 0.5 cm compared to the last recorded height — please verify.");
      }
    } else if (code === "ERR_EXTREME_WEIGHT_DELTA") {
      messages.push(
        latestWithWeight
          ? `Weight changed by more than 15% since last visit (${latestWithWeight.weight_kg} kg) — please verify.`
          : "Weight changed by more than 15% since last visit — please verify.",
      );
    } else if (code === "ERR_UNIT_GRAMS") {
      messages.push("Weight appears to be entered in grams instead of kilograms — enter kg (1.5–40 kg).");
    } else if (code === "ERR_SWAPPED_HW") {
      messages.push("Weight and height appear to be swapped — check kg vs cm.");
    } else if (code === "ERR_MUAC_UNDER_6M") {
      messages.push("MUAC cannot be recorded for infants under 6 months — check weight, oedema, and feeding signs.");
    } else if (code === "ERR_BIV_WHZ") {
      messages.push("Weight-for-height Z-score is outside WHO plausible range (-5 to +5 SD) — verify weight and height.");
    } else if (code === "ERR_BIV_WAZ") {
      messages.push(`Weight (${current.weightKg} kg) is outside WHO weight-for-age plausible bounds (-6 to +5 SD) — verify scale reading and DOB.`);
    } else if (code === "ERR_BIV_HAZ") {
      messages.push("Height-for-age Z-score is outside WHO plausible range (-6 to +6 SD) — verify height and DOB.");
    } else if (code === "ERR_BIV_BAZ") {
      messages.push("BMI-for-age Z-score is outside WHO plausible range (-5 to +5 SD).");
    } else if (code === "ERR_IMPLAUSIBLE_RANGE") {
      messages.push("Measurement value is outside valid physiological bounds (weight 1.5–40 kg, height 35–130 cm).");
    } else if (code === "WARN_COPY_PASTE_STREAK") {
      messages.push("Weight and height exactly repeat prior visits — confirm a fresh measurement was taken.");
    }
  }
  if (messages.length === 0 && quality.biv_action_hint) {
    messages.push(quality.biv_action_hint);
  }
  return messages;
}

function MeasureForm({
  child,
  path,
  caseId,
}: {
  child: BeneficiaryDetailNamedResponse;
  path: string;
  caseId: string;
}) {
  const { t } = useTranslation(["common", "errors"]);
  const principal = usePrincipal();
  const toast = useToast();
  const { state } = useLocation() as { state: { prefill?: Prefill } | null };
  const pre = state?.prefill ?? {};
  const today = toDateKey(new Date());
  const months = ageInMonths(child.dob, today);
  const { signs, oedema, yesNo } = useSigns();
  const submit = useSubmit();
  const [serverReject, setServerReject] = useState<string | null>(null);
  const [centreStatus, setCentreStatus] = useState<CentreStatusResponse | null | undefined>(undefined);
  const [priorValid, setPriorValid] = useState<MeasurementHistoryItem[]>([]);

  useEffect(() => {
    let active = true;
    void phase3Client
      .getCentreStatus(today)
      .then((res) => {
        if (active) setCentreStatus(res);
      })
      .catch(() => {
        if (active) setCentreStatus(null);
      });
    void apiClient
      .get<MeasurementListResponse>(
        `/api/v1/measurements?quality_status=VALID&pseudonym_id=${encodeURIComponent(child.pseudonym_id)}`,
      )
      .then((res) => {
        if (active) {
          setPriorValid(
            res.items.filter((m) => m.quality_status === "VALID" && m.measurement_date < today),
          );
        }
      })
      .catch(() => null);
    return () => {
      active = false;
    };
  }, [today, child.pseudonym_id]);

  const [weight, setWeight] = useState(text(pre.weight_kg));
  const [height, setHeight] = useState(text(pre.height_cm));
  const [posture, setPosture] = useState<"RECUMBENT" | "STANDING">(months < 24 ? "RECUMBENT" : "STANDING");
  const [arm, setArm] = useState(months >= 6 ? text(pre.muac_cm) : "");
  const [swelling, setSwelling] = useState<Oedema>(
    OEDEMA.find((value) => value === pre.oedema_grade) ?? "NONE",
  );
  const [feeding, setFeeding] = useState<YesNo>("no");
  const [temperature, setTemperature] = useState("");
  const [danger, setDanger] = useState<string[]>(pre.danger_signs ?? []);
  const [appetite, setAppetite] = useState<YesNo | null>(null);
  const [bad, setBad] = useState<string | null>(null);
  const [limit, setLimit] = useState<MeasureProblem | null>(null);
  const [outcome, setOutcome] = useState<Outcome | null>(null);
  const [photo, setPhoto] = useState<Photo | null>(null);
  const [needPhoto, setNeedPhoto] = useState(false);
  const [healthDone, setHealthDone] = useState(false);
  const name = personName(child);

  const onSubmit = (event: FormEvent) => {
    event.preventDefault();
    const weightKg = readNumber(weight, 0.1, 30000);
    const heightCm = readNumber(height, 30, 150);
    const muacCm = readNumber(arm, 5, 30);
    const temperatureC = readNumber(temperature, 30, 45);
    setBad(null);
    // The photo proves the child was there for the check-up.
    if (!photo) {
      setNeedPhoto(true);
      return;
    }
    if (weightKg === null || Number.isNaN(weightKg)) return setBad("weight");
    if (Number.isNaN(heightCm)) return setBad("height");
    if (Number.isNaN(muacCm)) return setBad("arm");
    if (Number.isNaN(temperatureC)) return setBad("temperature");
    // Impossible combinations (60 kg at 60 cm, say) are stopped before anything is saved.
    const impossible = measureProblem(months, weightKg, heightCm, muacCm);
    setLimit(impossible);
    if (impossible) return setBad(impossible.field);

    const appetitePassed = appetite === null ? null : appetite === "yes";
    const common = {
      pseudonym_id: child.pseudonym_id,
      measurement_date: today,
      weight_kg: weightKg,
      height_cm: heightCm,
      posture: heightCm === null ? null : posture,
      muac_cm: muacCm,
      oedema_grade: swelling,
      feeding_difficulty_flag: feeding === "yes",
    };
    const save = async () => {
      setServerReject(null);
      const outcome = await saveEventOutcome(
        principal,
        "MEASUREMENT_REMEASURE",
        {
          ...common,
          temperature_c: temperatureC,
          danger_signs: danger,
          appetite_test_passed: appetitePassed,
        },
        name,
      );
      if (outcome === null) {
        submit.setErrorKey("storage");
        return null;
      }
      if (outcome.state === "problem") {
        // Server 4xx/validation refusal must stay visible inline instead of landing in Saved on phone.
        discardOutboxItem(principal, outcome.client_event_id);
        setServerReject(outcome.errorDetail || t("result.not_accepted"));
        return null;
      }
      if (outcome.state === "sent" || outcome.state === "already") {
        toast("Measurement saved");
      }
      return outcome.state;
    };
    const { awc_id, village_lgd_code, sex, dob } = child;

    void submit.run(async () => {
      let evaluation: EvaluatedMeasurement | null = null;
      try {
        const quality = await apiClient.post<QualityEvaluationResult>("/api/v1/quality/evaluate", {
          ...common,
          awc_id,
          sex,
          dob,
          source: "REMEASURE",
          prior_valid_measurements: priorValid
            .filter((m) => typeof m.weight_kg === "number")
            .slice(0, 120)
            .map((m) => ({
              measurement_date: m.measurement_date,
              weight_kg: Number(m.weight_kg),
              height_cm: typeof m.height_cm === "number" ? m.height_cm : null,
            })),
        });
        // A flagged measurement still answers 200, so the status decides, not the HTTP code.
        if (quality.quality_status !== "VALID") {
          const reasons = describeQualityReasons(quality, { weightKg, heightCm }, priorValid);
          setOutcome({
            kind: "flagged",
            cause: quality.biv_root_cause,
            hint: quality.biv_action_hint,
            reasons,
            save: async () => {
              const saved = await save();
              if (saved) setOutcome({ kind: "done", evaluation: null, saved, flaggedReasons: reasons });
            },
          });
          return;
        }
        evaluation = await apiClient.post<EvaluatedMeasurement>("/api/v1/clinical/evaluate", {
          ...common,
          awc_id,
          village_lgd_code,
          sex,
          dob,
          source: "REMEASURE",
          measurement_id: `CHECK-${newEventId()}`,
          danger_signs: danger,
          temperature_c: temperatureC,
          appetite_test_passed: appetitePassed,
        });
      } catch (error) {
        // With no server the measurement is kept on the phone; a refusal must be shown instead.
        if (error instanceof ApiError && error.status < 500) throw error;
      }
      const saved = await save();
      if (saved) setOutcome({ kind: "done", evaluation, saved });
    });
  };

  if (outcome?.kind === "flagged") {
    return (
      <>
        <PersonCard name={name} />
        <Notice tone="warn" icon="warning">
          <p className="text-lg">{t("result.again")}</p>
          <p className="font-normal">
            {outcome.hint ?? t(`result.${outcome.cause ?? "SUSPECT_MULTIPLE"}`)}
          </p>
          {outcome.reasons.length > 0 && (
            <ul className="mt-2 list-disc space-y-1 pl-5 text-sm font-normal">
              {outcome.reasons.map((reason) => (
                <li key={reason}>{reason}</li>
              ))}
            </ul>
          )}
        </Notice>
        <FieldError id="save-error">{submit.error}</FieldError>
        <button type="button" className="btn-primary" onClick={() => setOutcome(null)}>
          {t("result.measure_again")}
        </button>
        <button
          type="button"
          className="btn-outline"
          disabled={submit.busy}
          onClick={() => void submit.run(outcome.save)}
        >
          {t("result.save_later")}
        </button>
      </>
    );
  }

  if (outcome?.kind === "done") {
    return <MeasureResult name={name} path={path} caseId={caseId} outcome={outcome} />;
  }

  const fieldError = (field: string) =>
    bad !== field ? null : limit?.field === field ? t(limit.key, { ns: "errors", ...limit.values }) : t("number", { ns: "errors" });
  const muac = readNumber(arm, 5, 30);
  const kg = readNumber(weight, 0.3, 60);
  const lowWeightWarn = weightAgeWarning(months, kg);
  // Steps open in order: photo, then body measurements (weight at least), then health signs, then appetite.
  const bodyDone = photo !== null && kg !== null && !Number.isNaN(kg);
  const band = muac === null || Number.isNaN(muac) ? null : muac < 11.5 ? "red" : muac < 12.5 ? "yellow" : "green";
  const step = (number: number, icon: IconName, title: string) => (
    <h2 className="flex items-center gap-2 text-lg font-bold">
      <span className="flex h-9 w-9 items-center justify-center rounded-full bg-brand text-white">
        <Icon name={icon} size={20} />
      </span>
      {number}. {title}
    </h2>
  );
  const unit = (label: string) => <span className="text-sm font-semibold text-muted">{label}</span>;

  return (
    <form onSubmit={onSubmit} noValidate className="flex flex-col gap-4">
      <PersonCard name={name} sub={`${t(child.sex === "F" ? "add.girl" : "add.boy")}, ${t("measure.months", { count: months })}`} />
      {centreStatus !== undefined && (centreStatus === null || !centreStatus.is_open) && (
        <Notice tone="grey" icon="home">
          Centre not opened today — recording as home / outreach measurement.
        </Notice>
      )}

      <section className="card flex flex-col gap-3 p-4">
        {step(1, "camera", t("measure.photo_title"))}
        <PhotoProof
          label={t("measure.photo_button")}
          value={photo}
          onChange={(next) => {
            setPhoto(next);
            setNeedPhoto(false);
          }}
          error={needPhoto ? t("measure.photo_needed") : null}
        />
      </section>

      <section className={`card flex flex-col gap-4 p-4 transition-opacity ${photo ? "" : "opacity-50"}`}>
        {step(2, "scale", t("measure.step_body"))}
        {!photo && <Locked text={t("measure.locked_photo")} />}
        <fieldset disabled={!photo} className="flex flex-col gap-4">
        <div className="grid grid-cols-2 gap-3">
          <TextField
            label={t("measure.weight")}
            inputMode="decimal"
            value={weight}
            error={fieldError("weight")}
            hint={t("measure.weight_hint")}
            onChange={(event) => setWeight(event.target.value)}
          />
          <TextField
            label={t("measure.height")}
            inputMode="decimal"
            value={height}
            error={fieldError("height")}
            onChange={(event) => setHeight(event.target.value)}
          />
        </div>
        {lowWeightWarn && (
          <Notice tone="warn" icon="warning">
            {lowWeightWarn}
          </Notice>
        )}
        <div role="group" aria-labelledby="posture-label">
          <p id="posture-label" className="mb-2 font-semibold">
            {t("measure.posture")}
          </p>
          <div className="grid grid-cols-2 gap-3">
            {(["RECUMBENT", "STANDING"] as const).map((value) => (
              <button
                key={value}
                type="button"
                aria-pressed={posture === value}
                className={`flex min-h-[64px] flex-col items-center justify-center gap-1 rounded-xl border-2 font-semibold ${
                  posture === value ? "border-brand-dark bg-brand-dark text-white" : "border-line bg-card"
                }`}
                onClick={() => setPosture(value)}
              >
                {value === "RECUMBENT" ? (
                  <svg aria-hidden="true" viewBox="0 0 64 24" className="h-7 w-14 fill-current">
                    <circle cx="11" cy="11" r="4.5" />
                    <rect x="17" y="8" width="24" height="6" rx="3" />
                    <rect x="42" y="9" width="14" height="4" rx="2" />
                    <line x1="6" y1="19" x2="58" y2="19" stroke="currentColor" strokeWidth="2" strokeLinecap="round" />
                  </svg>
                ) : (
                  <svg aria-hidden="true" viewBox="0 0 32 40" className="h-9 w-8 fill-current">
                    <circle cx="16" cy="6" r="4" />
                    <rect x="13" y="11" width="6" height="13" rx="2.5" />
                    <rect x="12" y="25" width="3.2" height="11" rx="1.5" />
                    <rect x="16.8" y="25" width="3.2" height="11" rx="1.5" />
                    <line x1="7" y1="38" x2="25" y2="38" stroke="currentColor" strokeWidth="2" strokeLinecap="round" />
                  </svg>
                )}
                {t(value === "RECUMBENT" ? "measure.lying" : "measure.standing")}
              </button>
            ))}
          </div>
          <p className="mt-1 text-sm text-muted">{t(months < 24 ? "measure.lying_hint" : "measure.standing_hint")}</p>
        </div>
        <div>
          <TextField
            label={t("measure.arm")}
            inputMode="decimal"
            value={arm}
            disabled={months < 6}
            hint={t("measure.arm_hint")}
            error={fieldError("arm")}
            onChange={(event) => setArm(event.target.value)}
          />
          {months >= 6 && (
            <div className="mt-2">
              <div className="grid grid-cols-3 overflow-hidden rounded-full text-center text-sm font-bold text-white">
                <span className={`py-1 ${band === "red" ? "bg-red-700 ring-4 ring-inset ring-black/30" : "bg-red-700/40"}`}>&lt;11.5</span>
                <span className={`py-1 ${band === "yellow" ? "bg-amber-500 ring-4 ring-inset ring-black/30" : "bg-amber-500/40"}`}>11.5–12.5</span>
                <span className={`py-1 ${band === "green" ? "bg-green-700 ring-4 ring-inset ring-black/30" : "bg-green-700/40"}`}>&gt;12.5</span>
              </div>
              {band && (
                <p className={`mt-1 font-semibold ${band === "red" ? "text-danger" : band === "yellow" ? "text-warn" : "text-ok"}`} role="status">
                  {t(`measure.muac_${band}`)}
                </p>
              )}
            </div>
          )}
        </div>
        {unit(t("measure.units"))}
        </fieldset>
      </section>

      <section className={`card flex flex-col gap-4 p-4 transition-opacity ${bodyDone ? "" : "opacity-50"}`}>
        {step(3, "heart", t("measure.step_health"))}
        {!bodyDone && <Locked text={t("measure.locked_body")} />}
        <fieldset disabled={!bodyDone} className="flex flex-col gap-4">
        <Choices label={t("measure.swelling")} value={swelling} options={oedema} onChange={setSwelling} />
        <Choices label={t("measure.feeding")} value={feeding} options={yesNo} onChange={setFeeding} />
        <TextField
          label={t("measure.temperature")}
          inputMode="decimal"
          value={temperature}
          error={fieldError("temperature")}
          onChange={(event) => setTemperature(event.target.value)}
        />
        <DangerSigns label={t("measure.danger")} options={signs} values={danger} onChange={setDanger} />
        <CheckRow label={t("measure.health_done")} checked={healthDone} onChange={setHealthDone} />
        </fieldset>
      </section>

      <section className={`card flex flex-col gap-3 p-4 transition-opacity ${healthDone && bodyDone ? "" : "opacity-50"}`}>
        {step(4, "bowl", t("measure.step_appetite"))}
        {!(healthDone && bodyDone) && <Locked text={t("measure.locked_health")} />}
        <fieldset disabled={!(healthDone && bodyDone)} className="flex flex-col gap-3">
        <p className="font-semibold">{t("measure.appetite_ask")}</p>
        <div className="grid grid-cols-2 gap-3">
          {(["yes", "no"] as const).map((value) => (
            <button
              key={value}
              type="button"
              aria-pressed={appetite === value}
              className={`flex min-h-[64px] items-center justify-center gap-2 rounded-xl border-2 font-bold ${
                appetite === value
                  ? value === "yes"
                    ? "border-transparent bg-green-700 text-white"
                    : "border-transparent bg-red-700 text-white"
                  : "border-line bg-card"
              }`}
              onClick={() => setAppetite(value)}
            >
              <Icon name={value === "yes" ? "check" : "close"} />
              {t(value === "yes" ? "measure.ate" : "measure.not_ate")}
            </button>
          ))}
        </div>
        </fieldset>
      </section>

      <FieldError id="measure-error">{serverReject ?? submit.error}</FieldError>
      <button type="submit" className="btn-primary" disabled={submit.busy || !photo || !bodyDone || !healthDone || appetite === null}>
        <Icon name="check" />
        {t(submit.busy ? "ui.loading" : "add.save")}
      </button>
    </form>
  );
}

/** Says what must be done first before a step opens. */
function Locked({ text }: { text: string }) {
  return (
    <p className="flex items-center gap-2 rounded-lg bg-line/60 px-3 py-2 text-sm font-semibold text-muted">
      <Icon name="lock" size={16} />
      {text}
    </p>
  );
}

function MeasureResult({
  name,
  path,
  caseId,
  outcome,
}: {
  name: string;
  path: string;
  caseId: string;
  outcome: Extract<Outcome, { kind: "done" }>;
}) {
  const { t } = useTranslation("common");
  const { evaluation, saved } = outcome;
  return (
    <>
      <PersonCard name={name} />
      {saved === "problem" ? (
        <Notice tone="danger" icon="warning">
          {t("result.not_accepted")}
        </Notice>
      ) : outcome.flaggedReasons && outcome.flaggedReasons.length > 0 ? (
        <Notice tone="warn" icon="warning">
          <p className="font-bold">Saved with quality flag — not counted as valid clinical growth until re-measured</p>
          <ul className="mt-1 list-disc space-y-0.5 pl-5 text-sm font-normal">
            {outcome.flaggedReasons.map((r) => (
              <li key={r}>{r}</li>
            ))}
          </ul>
        </Notice>
      ) : (
        <Notice tone={saved === "waiting" ? "warn" : "ok"} icon={saved === "waiting" ? "cloud" : "check"}>
          {t(saved === "waiting" ? "result.saved_phone" : "result.saved")}
        </Notice>
      )}
      {evaluation && (
        <>
          <section className="card p-4">
            <h2 className="mb-2 font-bold">{t("result.growth")}</h2>
            <p className="mb-2 flex flex-wrap gap-2">
              {evaluation.tier1_flags.map((flag) => (
                <Tag key={flag} tone={flagTone(flag)}>
                  {t(`flag.${flag}`)}
                </Tag>
              ))}
            </p>
            <Row label={t("result.whz")} value={evaluation.whz ?? "—"} />
            <Row label={t("result.waz")} value={evaluation.waz ?? "—"} />
            <Row label={t("result.haz")} value={evaluation.haz ?? "—"} />
          </section>
          {evaluation.requires_express_lane && (
            <Notice tone="danger" icon="warning">
              {t("result.urgent")}
            </Notice>
          )}
        </>
      )}
      {caseId ? (
        <>
          <Link to={`/cases/${encodeURIComponent(caseId)}`} className="btn-primary">
            Back to Case
          </Link>
          <Link to={`/child/${path}`} className="btn-outline">
            {t("person.open")}
          </Link>
        </>
      ) : (
        <Link to={`/child/${path}`} className="btn-primary">
          {t("person.open")}
        </Link>
      )}
      {saved === "waiting" && (
        <Link to="/outbox" className="btn-outline">
          {t("outbox.title")}
        </Link>
      )}
    </>
  );
}
