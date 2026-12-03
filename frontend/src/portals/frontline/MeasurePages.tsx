import { useEffect, useRef, useState, type FormEvent } from "react";
import { useTranslation } from "react-i18next";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { apiClient, ApiError } from "../../api/client";
import type {
  BeneficiaryDetailNamedResponse,
  EvaluatedMeasurement,
  QualityEvaluationResult,
  VoiceTriageResponse,
} from "../../api/types";
import { usePrincipal } from "../../core/auth/AuthContext";
import { newEventId, saveEvent, type OutboxState } from "../../core/outbox";
import { CheckRow, Checks, Choices, Notice, PersonCard, readNumber, Row, Tag, TextField } from "../../core/ui/forms";
import { Icon, type IconName } from "../../core/ui/Icon";
import { FieldError, Header, LanguageSelect, Main, Screen } from "../../core/ui/layout";
import { LoadView, useLoad, useSubmit } from "../../core/ui/request";
import { PhotoProof, type Photo } from "../../core/ui/proof";
import { useToast } from "../../core/ui/Toast";
import { ageInMonths, toDateKey } from "./aww/dates";
import { fetchChild, useChildId } from "./ChildPages";
import { DANGER_SIGNS, flagTone, OEDEMA, personName } from "./people";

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

export function useSigns() {
  const { t } = useTranslation("common");
  return {
    signs: DANGER_SIGNS.map((value) => ({ value, label: t(`sign.${value}`) })),
    oedema: OEDEMA.map((value) => ({ value, label: value === "NONE" ? t("measure.none") : value })),
    yesNo: [
      { value: "yes" as const, label: t("ui.yes") },
      { value: "no" as const, label: t("ui.no") },
    ],
  };
}

export function MeasurePage() {
  const { t } = useTranslation("common");
  const { pid, path } = useChildId();
  const [result, reload] = useLoad(pid, () => fetchChild(path));
  return (
    <Screen nav>
      <Header title={t("measure.title")} backTo={`/child/${path}`} action={<LanguageSelect />} />
      <Main>
        <LoadView result={result} reload={reload}>
          {(child) => <MeasureForm key={child.pseudonym_id} child={child} path={path} />}
        </LoadView>
      </Main>
    </Screen>
  );
}

type Outcome =
  | { kind: "flagged"; cause: string | null; save: () => Promise<void> }
  | { kind: "done"; evaluation: EvaluatedMeasurement | null; saved: OutboxState };

function MeasureForm({ child, path }: { child: BeneficiaryDetailNamedResponse; path: string }) {
  const { t } = useTranslation(["common", "errors"]);
  const principal = usePrincipal();
  const { state } = useLocation() as { state: { prefill?: Prefill } | null };
  const pre = state?.prefill ?? {};
  const today = toDateKey(new Date());
  const months = ageInMonths(child.dob, today);
  const { signs, oedema, yesNo } = useSigns();
  const submit = useSubmit();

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
  const [outcome, setOutcome] = useState<Outcome | null>(null);
  const [photo, setPhoto] = useState<Photo | null>(null);
  const [needPhoto, setNeedPhoto] = useState(false);
  const [healthDone, setHealthDone] = useState(false);
  const name = personName(child);

  const onSubmit = (event: FormEvent) => {
    event.preventDefault();
    const weightKg = readNumber(weight, 0.3, 60);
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
      const result = await saveEvent(
        principal,
        "MEASUREMENT_REMEASURE",
        { ...common, danger_signs: danger, appetite_test_passed: appetitePassed },
        name,
      );
      if (result === null) submit.setErrorKey("storage");
      return result;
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
        });
        // A flagged measurement still answers 200, so the status decides, not the HTTP code.
        if (quality.quality_status !== "VALID") {
          setOutcome({
            kind: "flagged",
            cause: quality.biv_root_cause,
            save: async () => {
              const saved = await save();
              if (saved) setOutcome({ kind: "done", evaluation: null, saved });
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
          <p className="font-normal">{t(`result.${outcome.cause ?? "SUSPECT_MULTIPLE"}`)}</p>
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
    return <MeasureResult name={name} path={path} outcome={outcome} />;
  }

  const fieldError = (field: string) => (bad === field ? t("number", { ns: "errors" }) : null);
  const muac = readNumber(arm, 5, 30);
  const kg = readNumber(weight, 0.3, 60);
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
                <span aria-hidden="true" className={`block h-2 rounded-full bg-current ${value === "RECUMBENT" ? "w-10" : "h-8 w-2"}`} />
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
        <Checks label={t("measure.danger")} options={signs} values={danger} onChange={setDanger} />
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

      <Link to={`/child/${path}/voice`} className="btn-outline">
        <Icon name="mic" />
        {t("measure.speak")}
      </Link>
      <FieldError id="measure-error">{submit.error}</FieldError>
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
  outcome,
}: {
  name: string;
  path: string;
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
      <Link to={`/child/${path}`} className="btn-primary">
        {t("person.open")}
      </Link>
      {saved === "waiting" && (
        <Link to="/outbox" className="btn-outline">
          {t("outbox.title")}
        </Link>
      )}
    </>
  );
}

const LANGS = [
  { value: "mr", label: "मराठी" },
  { value: "hi", label: "हिन्दी" },
  { value: "en", label: "English" },
  { value: "gon", label: "गोंडी" },
];

function toBase64(blob: Blob): Promise<string> {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve(String(reader.result).split(",")[1] ?? "");
    reader.onerror = () => reject(new Error("read failed"));
    reader.readAsDataURL(blob);
  });
}

const MAX_AUDIO = 7_000_000;

export function VoicePage() {
  const { t } = useTranslation(["common", "errors"]);
  const { pid, path } = useChildId();
  const principal = usePrincipal();
  const navigate = useNavigate();
  const toast = useToast();
  const submit = useSubmit();
  const [lang, setLang] = useState("mr");
  const [words, setWords] = useState("");
  const [recording, setRecording] = useState(false);
  const [answer, setAnswer] = useState<VoiceTriageResponse | null>(null);
  const recorder = useRef<MediaRecorder | null>(null);
  const gone = useRef(false);

  useEffect(() => {
    gone.current = false;
    return () => {
      gone.current = true;
      if (recorder.current?.state === "recording") recorder.current.stop();
    };
  }, []);

  const send = (extra: { transcript_text?: string; audio_base64?: string }) =>
    submit.run(async () => {
      setAnswer(
        await apiClient.post<VoiceTriageResponse>("/api/v1/voice/triage", {
          pseudonym_id: pid,
          awc_id: principal.awc_id,
          language: lang,
          ...extra,
        }),
      );
    });

  const toggle = async () => {
    if (recorder.current?.state === "recording") return recorder.current.stop();
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      if (gone.current) return stream.getTracks().forEach((track) => track.stop());
      const parts: Blob[] = [];
      const media = new MediaRecorder(stream);
      recorder.current = media;
      media.ondataavailable = (event) => parts.push(event.data);
      media.onstop = () => {
        stream.getTracks().forEach((track) => track.stop());
        if (gone.current) return;
        setRecording(false);
        void toBase64(new Blob(parts)).then((audio) =>
          audio.length > MAX_AUDIO ? toast(t("voice.too_long")) : send({ audio_base64: audio }),
        );
      };
      media.start();
      setRecording(true);
    } catch {
      toast(t("voice.no_mic"));
    }
  };

  const found = answer?.extracted_measurements ?? {};
  const show = (key: string) =>
    typeof found[key] === "number" || typeof found[key] === "string" ? String(found[key]) : "—";

  return (
    <Screen nav>
      <Header title={t("voice.title")} backTo={`/child/${path}/measure`} action={<LanguageSelect />} />
      <Main>
        <Choices label={t("language")} value={lang} options={LANGS} onChange={setLang} />
        <div className="flex flex-col items-center gap-2">
          <button
            type="button"
            aria-pressed={recording}
            aria-label={t(recording ? "voice.stop" : "voice.tap")}
            disabled={submit.busy}
            className={`flex h-28 w-28 items-center justify-center rounded-full text-white disabled:opacity-50 ${
              recording ? "bg-red-700" : "bg-brand-dark"
            }`}
            onClick={() => void toggle()}
          >
            <Icon name="mic" size={48} />
          </button>
          <p className="font-semibold">{t(recording ? "voice.stop" : "voice.tap")}</p>
        </div>
        <section className="card flex flex-col gap-3 p-4">
          <TextField
            label={t("voice.type")}
            value={words}
            maxLength={4000}
            onChange={(event) => setWords(event.target.value)}
          />
          <button
            type="button"
            className="btn-outline"
            disabled={submit.busy || !words.trim()}
            onClick={() => void send({ transcript_text: words.trim() })}
          >
            {t(submit.busy ? "ui.loading" : "ui.check")}
          </button>
          <FieldError id="voice-error">{submit.error}</FieldError>
        </section>
        {answer && (
          <section className="card p-4">
            <div className="mb-2 flex items-center justify-between">
              <h2 className="font-bold">{t("voice.please_check")}</h2>
            </div>
            <Row label={t("measure.weight")} value={show("weight_kg")} />
            <Row label={t("measure.height")} value={show("height_cm")} />
            <Row label={t("measure.arm")} value={show("muac_cm")} />
            <Row label={t("measure.swelling")} value={show("oedema_grade")} />
            <Row
              label={t("measure.danger")}
              value={answer.extracted_danger_signs.map((sign) => t(`sign.${sign}`)).join(", ") || "—"}
            />
          </section>
        )}
        {answer && (
          <>
            <button
              type="button"
              className="btn-primary"
              onClick={() =>
                navigate(`/child/${path}/measure`, {
                  replace: true,
                  state: { prefill: { ...found, danger_signs: answer.extracted_danger_signs } },
                })
              }
            >
              {t("voice.use")}
            </button>
            <button type="button" className="btn-outline" onClick={() => setAnswer(null)}>
              {t("ui.retry")}
            </button>
          </>
        )}
      </Main>
    </Screen>
  );
}
