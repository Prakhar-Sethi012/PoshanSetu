import { useState } from "react";
import { useTranslation } from "react-i18next";
import { Link, useNavigate, useParams, useSearchParams } from "react-router-dom";
import { apiClient } from "../../api/client";
import type {
  CaseDetail,
  CaseReferralQrResponse,
  ConsentHistoryResponse,
  MeasurementListResponse,
  PostDischargeFollowupResponse,
  PostDischargeTimelineResponse,
} from "../../api/types";
import { usePrincipal } from "../../core/auth/AuthContext";
import { newEventId } from "../../core/outbox";
import { downloadQrPdf, QrImage } from "../../core/ui/capture";
import { AskBox, DangerSigns, Choices, Notice, PersonCard, readNumber, Row, Tag, TextField } from "../../core/ui/forms";
import { Icon } from "../../core/ui/Icon";
import { FieldError, Header, LanguageSelect, Main, Screen } from "../../core/ui/layout";
import { LoadView, useLoad, useSubmit } from "../../core/ui/request";
import { useToast } from "../../core/ui/Toast";
import { PhotoProof, type Photo } from "../../core/ui/proof";
import { toDateKey } from "./aww/dates";
import { GrowthTable, useDateText } from "./ChildPages";
import { useSigns } from "./MeasurePages";
import { useSettings } from "../../core/settings/SettingsContext";
import { intlLocale } from "../../i18n/languages";
import { closeProblem, closeProof, flagTone, needsMeasurement, onlyMeasurement, personName, type OEDEMA } from "./people";

function useCase() {
  const { caseId = "" } = useParams();
  const path = encodeURIComponent(caseId);
  return { path, api: `/api/v1/cases/${path}` };
}

/** Roles without names (CDPO) get the ID; only fields every role has are used directly. */
/** The day of the week for a date, in the chosen language (e.g. "Sun"). */
export function useWeekday() {
  const { language } = useSettings();
  return (value: string | Date) => {
    const parsed = typeof value === "string" && value.length === 10 ? new Date(`${value}T00:00:00`) : new Date(value);
    return new Intl.DateTimeFormat(intlLocale(language), { weekday: "short" }).format(parsed);
  };
}

export function whoIs(item: CaseDetail) {
  return {
    name: "child_name" in item ? personName(item) : item.pseudonym_id,
    mother: "mother_name" in item ? item.mother_name : null,
  };
}

export function CasePage() {
  const { t } = useTranslation("common");
  const { path, api } = useCase();
  const { role } = usePrincipal();
  const dateText = useDateText();
  const weekday = useWeekday();
  const toast = useToast();
  const refer = useSubmit();
  const followUp = useSubmit();
  const missSubmit = useSubmit();
  const [asking, setAsking] = useState(false);
  const [missedTaskDay, setMissedTaskDay] = useState<number | null>(null);
  const [missedReason, setMissedReason] = useState("");
  const [result, reload] = useLoad(path, async () => {
    const item = await apiClient.get<CaseDetail>(api);
    const pid = encodeURIComponent(item.pseudonym_id);
    const [growth, consent, timeline] = await Promise.all([
      apiClient.get<MeasurementListResponse>(`/api/v1/measurements?pseudonym_id=${pid}`),
      apiClient.get<ConsentHistoryResponse>(`/api/v1/consent/${pid}`),
      item.status === "POST_DISCHARGE_FOLLOWUP"
        ? apiClient.get<PostDischargeTimelineResponse>(`${api}/post-discharge-timeline`)
        : null,
    ]);
    return { item, growth, consent, timeline };
  });

  const sendToCentre = () =>
    refer.run(async () => {
      await apiClient.post(`${api}/transition`, { to_status: "REFERRED", transition_key: newEventId() });
      setAsking(false);
      toast(t("case.referred"));
      reload();
    });

  const startFollowUp = () =>
    followUp.run(async () => {
      await apiClient.post(`${api}/transition`, { to_status: "IN_FOLLOWUP", transition_key: newEventId() });
      toast("Moved to follow-up");
      reload();
    });

  return (
    <Screen nav>
      <Header
        title={t("case.title")}
        backTo={role === "ASHA" ? "/asha/referrals" : "/worklist"}
        action={<LanguageSelect />}
      />
      <Main>
        <LoadView result={result} reload={reload}>
          {({ item, growth, consent, timeline }) => {
            const who = whoIs(item);
            const child = `/child/${encodeURIComponent(item.pseudonym_id)}`;
            const closed = item.status.startsWith("CLOSED_");
            const todayKey = toDateKey(new Date());
            const nextTask = timeline?.tasks.find(
              (task) => task.status !== "COMPLETED" && task.status !== "MISSED",
            );
            const recordMissed = (dayOffset: number) => {
              const reason = missedReason.trim();
              if (reason.length < 3) {
                toast("Enter a brief reason (at least 3 characters) to mark missed");
                return;
              }
              void missSubmit.run(async () => {
                await apiClient.post(`${api}/post-discharge-followup`, {
                  action: "MARK_MISSED",
                  day_offset: dayOffset,
                  missed_reason: reason,
                });
                setMissedTaskDay(null);
                setMissedReason("");
                toast(`Day ${dayOffset} marked missed`);
                reload();
              });
            };
            return (
              <>
                <PersonCard
                  name={who.name}
                  sub={who.mother ? t("person.mother", { name: who.mother }) : undefined}
                  tag={<Tag tone={flagTone(item.tier1_primary_flag)}>{t(`flag.${item.tier1_primary_flag}`)}</Tag>}
                />
                <section className="card px-4 py-1">
                  <Row label={t("case.status")} value={t(`status.${item.status}`)} />
                  <Row label={t("case.due")} value={dateText(item.sla_due_at)} />
                </section>
                <Link to={`${child}/consent`} className="card flex min-h-[60px] items-center gap-3 px-4">
                  <span className="flex-1 font-bold">{t("consent.title")}</span>
                  <Tag tone={consent.active_consent ? "ok" : "grey"}>
                    {t(consent.active_consent ? "consent.given" : "consent.not_given")}
                  </Tag>
                  <Icon name="right" size={20} />
                </Link>
                <section className="card p-4">
                  <h2 className="mb-2 font-bold">{t("person.growth")}</h2>
                  <GrowthTable
                    items={growth.items.filter((row) => row.pseudonym_id === item.pseudonym_id)}
                  />
                </section>
                {timeline && (
                  <section className="card flex flex-col gap-2 p-4">
                    <h2 className="font-bold">{t("case.checks")}</h2>
                    <p className="mb-1 rounded-xl bg-brand-soft px-3 py-2 text-sm font-bold text-brand-dark">
                      {t("case.today", { date: dateText(new Date().toISOString()), day: weekday(new Date()) })} · Day{" "}
                      {nextTask?.day_offset ?? 60} of 60
                    </p>
                    {timeline.tasks.map((task) => {
                      const isCompleted = task.status === "COMPLETED";
                      const isRecordedMissed = task.status === "MISSED";
                      const isResolved = isCompleted || isRecordedMissed;
                      const dueKey = toDateKey(new Date(task.due_at));
                      const isPastDue = !isResolved && dueKey < todayKey;
                      const isFuture = !isResolved && dueKey > todayKey;
                      const blockedByPrior =
                        !isResolved && nextTask !== undefined && task.day_offset > nextTask.day_offset;
                      return (
                        <div key={task.task_id} className="flex flex-col gap-2 border-t border-line pt-2 first:border-0">
                          <div className="flex min-h-[56px] items-center gap-3">
                            <span
                              className={`flex h-7 w-7 shrink-0 items-center justify-center rounded-full border-2 ${
                                isCompleted
                                  ? "border-green-700 bg-green-700 text-white"
                                  : isRecordedMissed || isPastDue
                                    ? "border-red-700 bg-red-50 text-red-700"
                                    : "border-muted"
                              }`}
                            >
                              {isCompleted && <Icon name="check" size={16} />}
                              {(isRecordedMissed || isPastDue) && <Icon name="warning" size={16} />}
                            </span>
                            <span className="min-w-0 flex-1">
                              <span className="flex flex-wrap items-center gap-1.5 font-semibold">
                                <span>{t("case.day", { day: task.day_offset })}</span>
                                {isPastDue && <Tag tone="danger">Missed</Tag>}
                                {isRecordedMissed && <Tag tone="warn">Missed (Logged)</Tag>}
                              </span>
                              <span className="block text-sm text-muted">{dateText(task.due_at)}</span>
                              <span className="block text-xs text-muted">{weekday(task.due_at)}</span>
                            </span>
                            {!isResolved && (
                              blockedByPrior ? (
                                <button
                                  type="button"
                                  disabled
                                  className="shrink-0 rounded-xl border border-line bg-base/60 px-3 py-2 text-xs font-semibold text-muted"
                                >
                                  Complete Day {nextTask?.day_offset} first
                                </button>
                              ) : isFuture ? (
                                <button
                                  type="button"
                                  disabled
                                  className="shrink-0 rounded-xl border border-line bg-base/60 px-3 py-2 text-xs font-semibold text-muted"
                                >
                                  Upcoming · Unlocks on {dateText(task.due_at)}
                                </button>
                              ) : isPastDue ? (
                                <div className="flex shrink-0 flex-col gap-1">
                                  <Link
                                    to={`/cases/${path}/visit?day=${task.day_offset}`}
                                    className="btn-primary w-auto px-3 text-xs"
                                  >
                                    Log Late Visit
                                  </Link>
                                  <button
                                    type="button"
                                    className="rounded-lg border border-red-700 px-2.5 py-1 text-xs font-bold text-danger"
                                    onClick={() => {
                                      setMissedTaskDay(missedTaskDay === task.day_offset ? null : task.day_offset);
                                      setMissedReason("");
                                    }}
                                  >
                                    Mark Missed
                                  </button>
                                </div>
                              ) : (
                                <Link
                                  to={`/cases/${path}/visit?day=${task.day_offset}`}
                                  className="btn-primary w-auto"
                                >
                                  {t("case.fill")}
                                </Link>
                              )
                            )}
                          </div>
                          {isPastDue && !blockedByPrior && (
                            <p className="rounded-lg bg-red-50 px-3 py-1.5 text-xs font-semibold text-danger">
                              Day {task.day_offset} check was missed — log a late check or mark missed with reason before proceeding.
                            </p>
                          )}
                          {missedTaskDay === task.day_offset && (
                            <div className="flex flex-col gap-2 rounded-xl border border-line bg-base/50 p-3">
                              <TextField
                                label="Reason missed (required)"
                                value={missedReason}
                                maxLength={300}
                                onChange={(e) => setMissedReason(e.target.value)}
                              />
                              <FieldError id="missed-error">{missSubmit.error}</FieldError>
                              <div className="flex gap-2">
                                <button
                                  type="button"
                                  disabled={missSubmit.busy || missedReason.trim().length < 3}
                                  className="min-h-[40px] flex-1 rounded-lg bg-red-700 px-3 text-xs font-bold text-white disabled:opacity-50"
                                  onClick={() => recordMissed(task.day_offset)}
                                >
                                  Confirm Missed
                                </button>
                                <button
                                  type="button"
                                  className="min-h-[40px] rounded-lg border border-line bg-card px-3 text-xs font-semibold"
                                  onClick={() => {
                                    setMissedTaskDay(null);
                                    setMissedReason("");
                                  }}
                                >
                                  Cancel
                                </button>
                              </div>
                            </div>
                          )}
                        </div>
                      );
                    })}
                    <Notice tone="grey" icon="scale">
                      Record the child's weight at each scheduled follow-up visit (Days 15, 30, 45 & 60).
                    </Notice>
                  </section>
                )}
                {item.status === "REFERRED" && (
                  <Link to={`/cases/${path}/referral`} className="btn-primary">
                    {t("referral.title")}
                  </Link>
                )}
                {item.status === "FLAGGED" && !item.is_express_lane && (
                  <button
                    type="button"
                    className="btn-primary"
                    disabled={followUp.busy}
                    onClick={() => void startFollowUp()}
                  >
                    Start follow-up
                  </button>
                )}
                {item.status === "CONFIRMED_CASE" && !asking && (
                  <button type="button" className="btn-primary" onClick={() => setAsking(true)}>
                    {t("case.send")}
                  </button>
                )}
                {asking && (
                  <AskBox
                    text={t("case.send_ask")}
                    yes={t("case.send")}
                    busy={refer.busy}
                    onYes={() => void sendToCentre()}
                    onNo={() => setAsking(false)}
                  />
                )}
                <FieldError id="refer-error">{refer.error}</FieldError>
                {role !== "ASHA" && (
                  <Link to={`${child}/measure?case=${path}`} className="btn-outline">
                    <Icon name="scale" size={20} />
                    {t("measure.title")}
                  </Link>
                )}
                <Link to={child} className="btn-outline">
                  {t("person.open")}
                </Link>
                {!closed && (
                  role === "ASHA" &&
                  (item.status === "IN_NRC_CARE" || item.tier1_primary_flag === "SAM_COMPLICATED") ? (
                    <Notice tone="grey" icon="shield">
                      Clinical closure by PHC Doctor — log your follow-up visit above
                    </Notice>
                  ) : role === "AWW" && isAwwHospitalSamLocked(item) ? (
                    <Notice tone="grey" icon="shield">
                      Clinical SAM cases are closed by the PHC Doctor after hospital/CMAM care.
                    </Notice>
                  ) : (
                    <Link
                      to={`/cases/${path}/close`}
                      className="flex min-h-[52px] items-center justify-center rounded-xl border-2 border-red-700 font-bold text-danger"
                    >
                      {t("close.title")}
                    </Link>
                  )
                )}
              </>
            );
          }}
        </LoadView>
      </Main>
    </Screen>
  );
}

export function ReferralPage() {
  const { t } = useTranslation("common");
  const { path, api } = useCase();
  const toast = useToast();
  const dateText = useDateText();
  const [result, reload] = useLoad(path, async () => {
    const [qr, item] = await Promise.all([
      apiClient.get<CaseReferralQrResponse>(`${api}/referral-qr`),
      apiClient.get<CaseDetail>(api).catch(() => null),
    ]);
    return { qr, item };
  });
  return (
    <Screen nav>
      <Header title={t("referral.title")} backTo={`/cases/${path}`} action={<LanguageSelect />} />
      <Main>
        <LoadView result={result} reload={reload}>
          {({ qr, item }) => (
            <>
              <section className="card flex flex-col items-center gap-3 p-5 text-center">
                <QrImage text={qr.qr_payload} alt={t("referral.title")} />
                <p>
                  <span className="block text-sm text-muted">{t("referral.code")}</span>
                  <span className="text-2xl font-bold tracking-widest">{qr.qr_sig8}</span>
                </p>
                <p className="text-sm text-muted">{qr.pseudonym_id} · {qr.case_id}</p>
                {item && (
                  <div className="flex flex-wrap justify-center gap-1.5 pt-1">
                    <Tag tone={flagTone(item.tier1_primary_flag)}>{t(`flag.${item.tier1_primary_flag}`)}</Tag>
                    <Tag tone="warn">{t(`status.${item.status}`)}</Tag>
                    {item.sla_due_at && (
                      <Tag tone="grey">Due {dateText(item.sla_due_at)}</Tag>
                    )}
                  </div>
                )}
              </section>
              <Notice tone="grey" icon="id">
                {t("referral.show")}
              </Notice>
              <button type="button" className="btn-primary" onClick={() => window.print()}>
                {t("referral.print")}
              </button>
              <button
                type="button"
                className="btn-outline"
                onClick={() =>
                  void downloadQrPdf(
                    `${qr.case_id}.pdf`,
                    "PoshanSetu Referral Slip",
                    [qr.case_id, qr.pseudonym_id, `Code: ${qr.qr_sig8}`],
                    qr.qr_payload,
                  ).catch(() => toast(t("card.failed")))
                }
              >
                <Icon name="download" />
                {t("card.download")}
              </button>
            </>
          )}
        </LoadView>
      </Main>
    </Screen>
  );
}

const OUTCOMES = [
  "RECOVERED_AT_AWC",
  "NRC_DISCHARGED_RECOVERED",
  "PHC_OUTPATIENT_TREATED",
  "FALSE_POSITIVE_REMEASURED",
  "FAMILY_REFUSED_COUNSELLED",
  "MIGRATED_OUT",
  "DIED",
];

function isAwwHospitalSamLocked(item: CaseDetail): boolean {
  if (item.status === "PENDING_REMEASURE") return false;
  return Boolean(
    item.is_express_lane ||
      item.status === "IN_NRC_CARE" ||
      item.status === "REFERRED" ||
      item.status === "REFERRED_PHC" ||
      item.status === "ARRIVED_VERIFIED" ||
      item.tier1_primary_flag === "SAM_COMPLICATED" ||
      item.tier1_primary_flag === "SAM_UNCOMPLICATED" ||
      item.tier1_primary_flag === "POST_DISCHARGE_RELAPSE",
  );
}

function allowedOutcomesForCase(item: CaseDetail, role: string): string[] {
  const statusAllowed: Record<string, string[]> = {
    FLAGGED: ["FALSE_POSITIVE_REMEASURED", "MIGRATED_OUT", "DIED"],
    PENDING_REMEASURE: ["FALSE_POSITIVE_REMEASURED", "MIGRATED_OUT", "DIED"],
    CONFIRMED_CASE: ["PHC_OUTPATIENT_TREATED", "FAMILY_REFUSED_COUNSELLED", "MIGRATED_OUT", "DIED"],
    REFERRED: ["PHC_OUTPATIENT_TREATED", "FAMILY_REFUSED_COUNSELLED", "MIGRATED_OUT", "DIED"],
    ARRIVED_VERIFIED: OUTCOMES.filter((o) => o !== "FALSE_POSITIVE_REMEASURED"),
    IN_NRC_CARE: ["MIGRATED_OUT", "DIED"],
    IN_FOLLOWUP: OUTCOMES,
    POST_DISCHARGE_FOLLOWUP: OUTCOMES,
  };
  const candidates = statusAllowed[item.status] ?? OUTCOMES;
  if (role === "AWW" && isAwwHospitalSamLocked(item)) {
    return [];
  }
  if (role === "ASHA") {
    if (item.status === "IN_NRC_CARE") return [];
    if (item.tier1_primary_flag === "SAM_COMPLICATED") {
      return candidates.filter(
        (o) =>
          o !== "RECOVERED_AT_AWC" &&
          o !== "NRC_DISCHARGED_RECOVERED" &&
          o !== "FALSE_POSITIVE_REMEASURED",
      );
    }
  }
  return candidates;
}

export function CloseCasePage() {
  const { t } = useTranslation(["common", "errors"]);
  const { path, api } = useCase();
  const principal = usePrincipal();
  const navigate = useNavigate();
  const toast = useToast();
  const dateText = useDateText();
  const submit = useSubmit();
  const [key] = useState(newEventId);
  const [outcome, setOutcome] = useState("");
  const [measurementId, setMeasurementId] = useState("");
  const [place, setPlace] = useState("");
  const [date, setDate] = useState("");
  const [verifier, setVerifier] = useState(principal.user_id);
  const [notes, setNotes] = useState("");
  const [asking, setAsking] = useState(false);
  const [result, reload] = useLoad(path, async () => {
    const item = await apiClient.get<CaseDetail>(api);
    const growth = await apiClient.get<MeasurementListResponse>(
      `/api/v1/measurements?quality_status=VALID&pseudonym_id=${encodeURIComponent(item.pseudonym_id)}`,
    );
    return {
      item,
      valid: growth.items.filter(
        (row) => row.pseudonym_id === item.pseudonym_id && row.quality_status === "VALID",
      ),
    };
  });

  const form = { outcome, measurementId, place, date, verifier, notes };
  const check = () => {
    if (!outcome) return submit.setErrorKey("close_reason");
    const problem = closeProblem(form);
    if (problem) return submit.setErrorKey(`close_${problem}`);
    submit.setErrorKey(null);
    setAsking(true);
  };

  const close = () =>
    submit.run(async () => {
      await apiClient.post(`${api}/close`, {
        closure_outcome: outcome,
        closure_proof: closeProof(form),
        transition_key: key,
      });
      toast(t("close.done"));
      navigate(principal.role === "ASHA" ? "/asha/referrals" : "/worklist", { replace: true });
    }).then(() => setAsking(false));

  return (
    <Screen nav>
      <Header title={t("close.title")} backTo={`/cases/${path}`} action={<LanguageSelect />} />
      <Main>
        <LoadView result={result} reload={reload}>
          {({ item, valid }) => (
            <>
              <PersonCard name={whoIs(item).name} />
              {(() => {
                const eligibleOutcomes = allowedOutcomesForCase(item, principal.role);
                return eligibleOutcomes.length === 0 ? (
                  <Notice tone="warn" icon="warning">
                    Clinical SAM/NRC cases must be discharged or closed by a PHC Medical Officer.
                  </Notice>
                ) : (
                  <fieldset className="card flex flex-col gap-2 p-4">
                    <legend className="sr-only">{t("close.why")}</legend>
                    <p className="font-bold">{t("close.why")}</p>
                    {eligibleOutcomes.map((value) => (
                      <label
                        key={value}
                        className="flex min-h-[52px] items-center gap-3 rounded-xl border border-line px-3"
                      >
                        <input
                          type="radio"
                          name="outcome"
                          className="h-6 w-6 accent-[var(--brand-dark)]"
                          checked={outcome === value}
                          onChange={() => {
                            setOutcome(value);
                            setAsking(false);
                          }}
                        />
                        <span className="font-semibold">{t(`close.${value}`)}</span>
                      </label>
                    ))}
                  </fieldset>
                );
              })()}
              {outcome && (
                <section className="card flex flex-col gap-4 p-4">
                  <h2 className="font-bold">{t("close.proof")}</h2>
                  {needsMeasurement(outcome) && (
                    <label className="block">
                      <span className="mb-2 block font-semibold">{t("close.measurement")}</span>
                      <select
                        className="field"
                        value={measurementId}
                        onChange={(event) => setMeasurementId(event.target.value)}
                      >
                        <option value="">{t("close.choose")}</option>
                        {valid.map((row) => (
                          <option key={row.measurement_id} value={row.measurement_id}>
                            {dateText(row.measurement_date)} · {row.weight_kg ?? "—"} kg
                          </option>
                        ))}
                      </select>
                    </label>
                  )}
                  {!onlyMeasurement(outcome) && !(needsMeasurement(outcome) && measurementId) && (
                    <>
                      <TextField
                        label={t(outcome === "MIGRATED_OUT" ? "close.where" : "close.place")}
                        maxLength={64}
                        value={place}
                        onChange={(event) => setPlace(event.target.value)}
                      />
                      <TextField
                        label={t("person.date")}
                        type="date"
                        max={toDateKey(new Date())}
                        value={date}
                        onChange={(event) => setDate(event.target.value)}
                      />
                      <TextField
                        label={t("close.verifier")}
                        maxLength={64}
                        value={verifier}
                        onChange={(event) => setVerifier(event.target.value)}
                      />
                      <TextField
                        label={t("close.notes")}
                        maxLength={1000}
                        value={notes}
                        onChange={(event) => setNotes(event.target.value)}
                      />
                    </>
                  )}
                </section>
              )}
              <FieldError id="close-error">{submit.error}</FieldError>
              {asking ? (
                <AskBox
                  text={t("close.ask")}
                  yes={t("close.title")}
                  busy={submit.busy}
                  onYes={() => void close()}
                  onNo={() => setAsking(false)}
                />
              ) : (
                <button type="button" className="btn-primary" onClick={check}>
                  {t("close.title")}
                </button>
              )}
              <Link to={`/cases/${path}`} className="btn-outline">
                {t("ui.cancel")}
              </Link>
            </>
          )}
        </LoadView>
      </Main>
    </Screen>
  );
}

const DAYS = ["15", "30", "45", "60"];

export function VisitPage() {
  const dateText = useDateText();
  const weekday = useWeekday();
  const now = new Date().toISOString();
  const { t } = useTranslation(["common", "errors"]);
  const { path, api } = useCase();
  const [params] = useSearchParams();
  const { signs, oedema } = useSigns();
  const submit = useSubmit();
  const wanted = params.get("day") ?? "";
  const [weight, setWeight] = useState("");
  const [swelling, setSwelling] = useState<(typeof OEDEMA)[number]>("NONE");
  const [danger, setDanger] = useState<string[]>([]);
  const [bad, setBad] = useState(false);
  const [done, setDone] = useState<PostDischargeFollowupResponse | null>(null);
  const [photo, setPhoto] = useState<Photo | null>(null);
  const [needPhoto, setNeedPhoto] = useState(false);
  const [result, reload] = useLoad(path, async () => {
    const item = await apiClient.get<CaseDetail>(api);
    // The consent state and post-discharge schedule are loaded together so visit day auto-locks.
    const [consent, timeline] = await Promise.all([
      apiClient
        .get<ConsentHistoryResponse>(`/api/v1/consent/${encodeURIComponent(item.pseudonym_id)}`)
        .catch(() => null),
      apiClient
        .get<PostDischargeTimelineResponse>(`${api}/post-discharge-timeline`)
        .catch(() => null),
    ]);
    const tasks = timeline?.tasks ?? [];
    const todayKey = toDateKey(new Date());
    const nextIdx = tasks.findIndex(
      (task) => task.status !== "COMPLETED" && task.status !== "MISSED",
    );
    const requestedTask = wanted ? tasks.find((task) => String(task.day_offset) === wanted) : undefined;
    const activeTask = requestedTask ?? (nextIdx >= 0 ? tasks[nextIdx] : undefined);
    const autoDay = activeTask
      ? String(activeTask.day_offset)
      : wanted && DAYS.includes(wanted)
        ? wanted
        : "15";
    const activeTaskIdx = activeTask ? tasks.findIndex((task) => task.task_id === activeTask.task_id) : nextIdx;
    const visitNumber = activeTaskIdx >= 0 ? activeTaskIdx + 1 : Math.max(1, DAYS.indexOf(autoDay) + 1);
    const nextTask = nextIdx >= 0 ? tasks[nextIdx] : undefined;
    const lockMessage = (() => {
      if (!activeTask) return null;
      if (activeTask.status === "COMPLETED" || activeTask.status === "MISSED") {
        return `Day ${activeTask.day_offset} follow-up has already been recorded.`;
      }
      if (nextTask && activeTask.day_offset > nextTask.day_offset) {
        return `Complete Day ${nextTask.day_offset} first before recording Day ${activeTask.day_offset}.`;
      }
      if (toDateKey(new Date(activeTask.due_at)) > todayKey) {
        return `Upcoming milestone — unlocks on ${dateText(activeTask.due_at)}.`;
      }
      return null;
    })();
    return Object.assign(item, {
      consentGiven: consent ? consent.active_consent !== null : null,
      autoDay,
      visitNumber,
      allVisitsDone: tasks.length > 0 && nextIdx === -1,
      lockMessage,
    });
  });

  const save = (autoDay: string) => {
    if (!photo) return setNeedPhoto(true);
    const weightKg = readNumber(weight, 0.3, 50);
    setBad(weightKg === null || Number.isNaN(weightKg));
    if (weightKg === null || Number.isNaN(weightKg)) return;
    void submit.run(async () => {
      setDone(
        await apiClient.post<PostDischargeFollowupResponse>(`${api}/post-discharge-followup`, {
          day_offset: Number(autoDay),
          weight_kg: weightKg,
          oedema_grade: swelling,
          danger_signs: danger,
        }),
      );
    });
  };

  return (
    <Screen nav>
      <Header title={t("work.visit")} backTo={`/cases/${path}`} action={<LanguageSelect />} />
      <Main>
        <LoadView result={result} reload={reload}>
          {(item) => {
            const who = whoIs(item);
            return (
              <>
                <PersonCard
                  name={who.name}
                  sub={who.mother ? t("person.mother", { name: who.mother }) : undefined}
                />
                <div className="rounded-xl bg-brand-soft px-4 py-2.5 text-brand-dark">
                  <p className="font-bold">
                    {item.allVisitsDone
                      ? `All 4 post-discharge visits completed · Day ${item.autoDay}`
                      : `Visit ${item.visitNumber} of 4 · Day ${item.autoDay} Post-Discharge`}
                  </p>
                  <p className="mt-0.5 text-xs font-medium text-brand-dark/90">
                    {t("case.today", { date: dateText(now), day: weekday(now) })} · NRC 60-day recovery check: 4 fortnightly visits (Days 15, 30, 45, 60) after hospital discharge.
                  </p>
                </div>
                {done ? (
                  <>
                    <Notice
                      tone={done.relapse_detected ? "danger" : "ok"}
                      icon={done.relapse_detected ? "warning" : "check"}
                    >
                      {t(done.relapse_detected ? "case.relapse" : "case.visit_saved")}
                    </Notice>
                    <Link to={`/cases/${path}`} className="btn-primary">
                      {t("work.open")}
                    </Link>
                  </>
                ) : item.lockMessage ? (
                  <>
                    <Notice tone="warn" icon="lock">
                      {item.lockMessage}
                    </Notice>
                    <Link to={`/cases/${path}`} className="btn-outline">
                      Back to Case
                    </Link>
                  </>
                ) : (
                  <>
                    <section className="card flex flex-col gap-3 p-4">
                      <h2 className="font-bold">{t("visit.photo_title")}</h2>
                      <PhotoProof
                        label={t("visit.photo_button")}
                        value={photo}
                        onChange={(next) => {
                          setPhoto(next);
                          setNeedPhoto(false);
                        }}
                        error={needPhoto ? t("visit.photo_needed") : null}
                      />
                    </section>
                    {/* Nothing else can be filled before the photo at the home is taken. */}
                    <fieldset disabled={!photo} className={`flex flex-col gap-4 transition-opacity ${photo ? "" : "opacity-50"}`}>
                    {!photo && (
                      <p className="flex items-center gap-2 rounded-lg bg-line/60 px-3 py-2 text-sm font-semibold text-muted">
                        <Icon name="lock" size={16} />
                        {t("visit.photo_needed")}
                      </p>
                    )}
                    <section className="card flex flex-col gap-4 p-4">
                      <TextField
                        label={t("measure.weight")}
                        inputMode="decimal"
                        value={weight}
                        error={bad ? t("number", { ns: "errors" }) : null}
                        onChange={(event) => setWeight(event.target.value)}
                      />
                      <Choices
                        label={t("measure.swelling")}
                        value={swelling}
                        options={oedema}
                        onChange={setSwelling}
                      />
                      <DangerSigns label={t("measure.danger")} options={signs} values={danger} onChange={setDanger} />
                    </section>
                    <FieldError id="visit-error">{submit.error}</FieldError>
                    <button type="button" className="btn-primary" disabled={submit.busy || !photo} onClick={() => save(item.autoDay)}>
                      {t(submit.busy ? "ui.loading" : "case.save_visit")}
                    </button>
                    </fieldset>
                    <Link
                      to={`/child/${encodeURIComponent(item.pseudonym_id)}/consent`}
                      className="card flex min-h-[60px] items-center gap-3 px-4"
                    >
                      <Icon name="shield" size={20} />
                      <span className="flex-1 font-bold">{t("consent.title")}</span>
                      {item.consentGiven !== null && (
                        <Tag tone={item.consentGiven ? "ok" : "grey"}>
                          {t(item.consentGiven ? "consent.given" : "consent.not_given")}
                        </Tag>
                      )}
                      <Icon name="right" size={20} />
                    </Link>
                  </>
                )}
              </>
            );
          }}
        </LoadView>
      </Main>
    </Screen>
  );
}
