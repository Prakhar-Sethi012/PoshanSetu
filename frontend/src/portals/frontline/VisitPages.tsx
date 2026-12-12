import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { Link, useParams } from "react-router-dom";
import { apiClient } from "../../api/client";
import { phase3Client } from "../../api/phase3Client";
import { getDoNowChecklist } from "../../api/phase4Client";
import type { HomeVisitResponse } from "../../api/phase3Types";
import type { CaseDetail, CaseListResponse } from "../../api/types";
import { DoNowChecklistCard } from "../../components/DoNowChecklistCard";
import { usePrincipal } from "../../core/auth/AuthContext";
import { errorKey } from "../../core/errors";
import { CheckRow, Notice, PersonCard, Tag, TextField } from "../../core/ui/forms";
import { Icon } from "../../core/ui/Icon";
import { Header, LanguageSelect, Main, Screen, SectionTitle, Empty } from "../../core/ui/layout";
import { HoldButton, PhotoProof, type Photo } from "../../core/ui/proof";
import { LoadView, useLoad } from "../../core/ui/request";
import { useToast } from "../../core/ui/Toast";
import { whoIs } from "./CasePages";
import { toDateKey } from "./aww/dates";
import { useDateText } from "./ChildPages";
import { dueState, flagTone, matchesTab, namesOf } from "./people";

/** Days until the next home visit after the last one: sooner for very ill children. */
function visitGapDays(flag: string): number {
  if (/^SAM|URGENT|SEVERE|DAY1/.test(flag)) return 7;
  if (/MAM|MUW|SUW|FALTERING|STAGNANT/.test(flag)) return 14;
  return 30;
}

/** The case's dropout risk %, read from its Do Now checklist; shown only when known and above zero. */
function DropoutTag({ caseId }: { caseId: string }) {
  const [pct, setPct] = useState<number | null>(null);
  useEffect(() => {
    let active = true;
    void getDoNowChecklist(caseId)
      .then((data) => {
        if (active) setPct(data.dropout_risk_pct ?? null);
      })
      .catch(() => undefined);
    return () => {
      active = false;
    };
  }, [caseId]);
  if (pct === null || pct <= 0) return null;
  return (
    <span
      className={`rounded-full border px-2.5 py-0.5 text-xs font-semibold ${
        pct >= 60 ? "border-[#F8B4B4] bg-[#FDECEC] text-[#B42318]" : "border-[#C7D2FE] bg-[#EEF2FF] text-[#4338CA]"
      }`}
    >
      Dropout risk: {Math.round(pct)}%
    </span>
  );
}

// "Saw the child" is not asked: the photo with the child already proves it.
const CHECKS = ["weighed", "feeding", "danger", "ration"];

/** Children to visit at home, most urgent first, and the visits already done with their photo proof. */
export function HomeVisitsPage() {
  const { t } = useTranslation("common");
  const principal = usePrincipal();
  const dateText = useDateText();
  const [result, reload] = useLoad(`${principal.user_id}:visits`, async () => {
    const [cases, done] = await Promise.all([
      apiClient.get<CaseListResponse>("/api/v1/cases?limit=200"),
      phase3Client.getHomeVisits().catch(() => [] as HomeVisitResponse[]),
    ]);
    return { cases, done };
  });
  useEffect(() => {
    const onSaved = () => reload();
    window.addEventListener("poshan:home-visit-saved", onSaved);
    return () => window.removeEventListener("poshan:home-visit-saved", onSaved);
  }, [reload]);
  const order = { overdue: 0, today: 1, later: 2, none: 3 } as const;

  return (
    <Screen nav>
      <Header title={t("visit.title")} backTo="/home" action={<LanguageSelect />} />
      <Main>
        <Notice tone="grey" icon="camera">
          {t("visit.photo_rule")}
        </Notice>
        <SectionTitle icon="home">{t("visit.to_do")}</SectionTitle>
        <LoadView result={result} reload={reload}>
          {({ cases, done }) => {
            const now = new Date();
            const todayKey = toDateKey(now);
            const open = cases.items
              .filter((item) => matchesTab(item, "all"))
              .sort((a, b) => {
                const aVisit = done.find(
                  (visit) => visit.case_id === a.case_id || visit.pseudonym_id === a.pseudonym_id,
                );
                const bVisit = done.find(
                  (visit) => visit.case_id === b.case_id || visit.pseudonym_id === b.pseudonym_id,
                );
                const aDoneToday = aVisit ? toDateKey(new Date(aVisit.visited_at)) === todayKey : false;
                const bDoneToday = bVisit ? toDateKey(new Date(bVisit.visited_at)) === todayKey : false;
                if (aDoneToday !== bDoneToday) return aDoneToday ? 1 : -1;
                return order[dueState(a.sla_due_at, now)] - order[dueState(b.sla_due_at, now)];
              });
            return (
              <>
                {open.length === 0 && <Empty>{t("work.none")}</Empty>}
                {open.map((item) => {
                  const { name, mother } = namesOf(item);
                  const due = dueState(item.sla_due_at, now);
                  const last = done.find(
                    (visit) => visit.case_id === item.case_id || visit.pseudonym_id === item.pseudonym_id,
                  );
                  const visitedToday = last ? toDateKey(new Date(last.visited_at)) === todayKey : false;
                  // Next visit: the gap after the last visit, or the case's own due date before the first visit.
                  const nextDue = last
                    ? new Date(Date.parse(last.visited_at) + visitGapDays(item.tier1_primary_flag) * 86_400_000).toISOString()
                    : item.sla_due_at;
                  return (
                    <article key={item.case_id} className="card flex items-center gap-3 p-3">
                      <span className="min-w-0 flex-1">
                        <span className="block font-bold">{name}</span>
                        {mother && <span className="block text-sm text-muted">{t("person.mother", { name: mother })}</span>}
                        <span className="mt-1 flex flex-wrap gap-1">
                          <Tag tone={flagTone(item.tier1_primary_flag)}>{t(`flag.${item.tier1_primary_flag}`)}</Tag>
                          {!visitedToday && due !== "none" && (
                            <Tag tone={due === "later" ? "grey" : "danger"}>{t(`work.due_${due}`)}</Tag>
                          )}
                          {visitedToday ? (
                            <Tag tone="ok">Visited today ✓</Tag>
                          ) : (
                            last && <Tag tone="ok">{t("visit.last", { date: dateText(last.visited_at) })}</Tag>
                          )}
                          <DropoutTag caseId={item.case_id} />
                        </span>
                        {nextDue && (
                          <span className={`mt-1 block text-sm font-semibold ${!visitedToday && Date.parse(nextDue) < now.getTime() ? "text-danger" : "text-brand-dark"}`}>
                            {t("visit.next_due", { date: dateText(nextDue) })}
                          </span>
                        )}
                      </span>
                      {visitedToday ? (
                        <span className="inline-flex min-h-[40px] shrink-0 items-center gap-1 rounded-xl bg-ok-soft px-3 text-sm font-bold text-ok">
                          <Icon name="check" size={18} />
                          Visited today ✓
                        </span>
                      ) : (
                        <Link
                          to={`/home-visit/${encodeURIComponent(item.case_id)}`}
                          className="flex min-h-[48px] shrink-0 items-center gap-1 rounded-xl bg-brand-dark px-3 font-semibold text-white"
                        >
                          <Icon name="home" size={20} />
                          {t("visit.start")}
                        </Link>
                      )}
                    </article>
                  );
                })}
                {done.length > 0 && (
                  <>
                    <SectionTitle icon="check">{t("visit.done")}</SectionTitle>
                    {done.slice(0, 10).map((visit) => (
                      <div key={visit.visit_id} className="card flex items-center gap-3 p-3">
                        <span className="flex h-12 w-12 shrink-0 items-center justify-center rounded-lg bg-ok-soft text-ok">
                          <Icon name="check" />
                        </span>
                        <span className="min-w-0 flex-1">
                          <span className="block font-bold">{visit.pseudonym_id}</span>
                          <span className="block text-sm text-muted">
                            {dateText(visit.visited_at)} · {visit.gps_lat !== null && visit.gps_lat !== undefined ? t("visit.place_yes") : t("visit.place_no")}
                          </span>
                        </span>
                        <Icon name="check" />
                      </div>
                    ))}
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

const VISIT_SYMPTOMS = [
  "Fever / hypothermia",
  "Fast breathing / chest indrawing",
  "Poor feeding / refusal to breastfeed",
  "Diarrhoea / vomiting",
  "Visible swelling / lethargy",
];

/** One home visit. The photo taken at the home proves the visit; the phone's location is added when it allows. */
export function HomeVisitPage() {
  const { t } = useTranslation(["common", "errors"]);
  const toast = useToast();
  const { caseId = "" } = useParams();
  const [photo, setPhoto] = useState<Photo | null>(null);
  const [place, setPlace] = useState<{ lat: number; lng: number } | "asking" | "no" | null>(null);
  const [checks, setChecks] = useState<string[]>([]);
  // One photo at the home is enough; the weight is typed, never filled in.
  const [weight, setWeight] = useState("");
  const [issueStatus, setIssueStatus] = useState<"none" | "issue" | null>(null);
  const [noIssueConfirmed, setNoIssueConfirmed] = useState(false);
  const [selectedSymptoms, setSelectedSymptoms] = useState<string[]>([]);
  const [notes, setNotes] = useState("");
  const [needPhoto, setNeedPhoto] = useState(false);
  const [saved, setSaved] = useState(false);
  const [result, reload] = useLoad(caseId, () =>
    apiClient.get<CaseDetail>(`/api/v1/cases/${encodeURIComponent(caseId)}`),
  );

  const takePhoto = (next: Photo | null) => {
    setPhoto(next);
    setNeedPhoto(false);
    if (!next || !navigator.geolocation) return;
    setPlace("asking");
    navigator.geolocation.getCurrentPosition(
      (spot) => setPlace({ lat: spot.coords.latitude, lng: spot.coords.longitude }),
      () => setPlace("no"),
      { timeout: 8000, maximumAge: 60000 },
    );
  };

  const save = async (pseudonymId: string) => {
    if (!photo) return setNeedPhoto(true);
    try {
      let photoMediaId = "MED-HOME-VISIT";
      if (apiClient.getMode() === "live") {
        const b64 = photo.dataUrl.includes(",") ? photo.dataUrl.split(",")[1] : photo.dataUrl;
        const uploaded = await apiClient.post<{ media_id: string }>("/api/v1/media/upload", {
          purpose: "VISIT",
          entity_type: "HOME_VISIT",
          entity_id: caseId,
          pseudonym_id: pseudonymId,
          content_type: "image/jpeg",
          data_base64: b64,
        });
        photoMediaId = uploaded.media_id;
      }
      const checklistJson = Object.fromEntries(CHECKS.map((c) => [c, checks.includes(c)]));
      const coords = place && typeof place === "object" ? place : null;
      const issueSummary =
        issueStatus === "issue"
          ? [
              selectedSymptoms.length > 0 ? `Symptoms: ${selectedSymptoms.join(", ")}` : "",
              notes.trim(),
            ]
              .filter(Boolean)
              .join(" · ")
          : issueStatus === "none"
            ? "No issues confirmed"
            : null;
      const parsedWeight = Number(weight);
      const validWeight =
        checks.includes("weighed") &&
        weight.trim().length > 0 &&
        !Number.isNaN(parsedWeight) &&
        parsedWeight >= 0.3 &&
        parsedWeight <= 60
          ? parsedWeight
          : null;
      await phase3Client.saveHomeVisit({
        pseudonym_id: pseudonymId,
        case_id: caseId,
        checklist_json: checklistJson,
        weight_kg: validWeight,
        photo_media_id: photoMediaId,
        gps_lat: coords?.lat ?? null,
        gps_lon: coords?.lng ?? null,
        notes: issueSummary,
      });
      window.dispatchEvent(new CustomEvent("poshan:home-visit-saved"));
      if (validWeight !== null) {
        window.dispatchEvent(new CustomEvent("poshan:measurement-saved"));
      }
      setSaved(true);
    } catch (error) {
      toast(t(errorKey(error), { ns: "errors" }));
    }
  };

  return (
    <Screen nav>
      <Header title={t("visit.one")} backTo="/visits" action={<LanguageSelect />} />
      <Main>
        <LoadView result={result} reload={reload}>
          {(item) => {
            const who = whoIs(item);
            if (saved) {
              return (
                <>
                  <Notice tone="ok" icon="check">
                    <p className="text-lg font-bold">{t("visit.saved", { name: who.name })}</p>
                  </Notice>
                  <Link to="/visits" className="btn-primary">
                    {t("visit.title")}
                  </Link>
                </>
              );
            }
            return (
              <>
                <PersonCard name={who.name} sub={who.mother ? t("person.mother", { name: who.mother }) : undefined} />
                <DoNowChecklistCard idOrPseudonym={caseId} subjectName={who.name} />
                <section className="card flex flex-col gap-3 p-4">
                  <h2 className="font-bold">1. {t("visit.photo_title")}</h2>
                  <p className="text-sm text-muted">{t("visit.photo_sub")}</p>
                  <PhotoProof
                    label={t("visit.photo_button")}
                    value={photo}
                    onChange={takePhoto}
                    error={needPhoto ? t("visit.photo_needed") : null}
                  />
                  {photo && (
                    <p className="flex items-center gap-2 text-sm text-muted" role="status">
                      <Icon name={place && typeof place === "object" ? "check" : "home"} size={18} />
                      {place === "asking"
                        ? t("ui.loading")
                        : place && typeof place === "object"
                          ? t("visit.place_yes")
                          : t("visit.place_no")}
                    </p>
                  )}
                </section>
                <section className={`card flex flex-col gap-4 p-4 ${photo ? "" : "opacity-50"}`}>
                  <h2 className="font-bold">2. {t("visit.checked")}</h2>
                  <fieldset disabled={!photo} className="flex flex-col gap-4">
                    <fieldset>
                      <legend className="mb-2 font-semibold">{t("visit.checked_sub")}</legend>
                      <div className="flex flex-col gap-2">
                        {CHECKS.map((value, index) => {
                          // A step opens only after every step before it is done.
                          const open = CHECKS.slice(0, index).every((before) => checks.includes(before));
                          const ticked = checks.includes(value);
                          const weightOk = value !== "weighed" || (Number(weight) >= 0.5 && Number(weight) <= 60);
                          return (
                            <div
                              key={value}
                              className={`flex flex-col gap-2 rounded-xl border px-3 py-2 transition-opacity ${
                                open ? "border-line" : "border-line opacity-40"
                              } ${ticked ? "bg-ok-soft" : ""}`}
                            >
                              <span className="flex min-h-[40px] items-center gap-2 font-semibold">
                                <span className={`flex h-7 w-7 shrink-0 items-center justify-center rounded-full ${ticked ? "bg-green-700 text-white" : "bg-line"}`}>
                                  {ticked ? <Icon name="check" size={16} /> : index + 1}
                                </span>
                                <span className="flex-1">{t(`visit.c_${value}`)}</span>
                                {!open && <Icon name="lock" size={18} />}
                              </span>
                              {open && !ticked && (
                                <>
                                  {value === "weighed" && (
                                    <TextField
                                      label={t("asha.weight_kg")}
                                      inputMode="decimal"
                                      autoComplete="off"
                                      value={weight}
                                      onChange={(event) => setWeight(event.target.value.replace(/[^\d.]/g, ""))}
                                    />
                                  )}
                                  <button
                                    type="button"
                                    className="btn-primary"
                                    disabled={!weightOk}
                                    onClick={() => setChecks(CHECKS.slice(0, index + 1))}
                                  >
                                    <Icon name="check" />
                                    {t("visit.step_done")}
                                  </button>
                                </>
                              )}
                              {ticked && (
                                <button
                                  type="button"
                                  className="self-start text-sm font-semibold underline"
                                  onClick={() => {
                                    // Undoing a step also undoes the steps after it.
                                    setChecks(CHECKS.slice(0, index));
                                  }}
                                >
                                  {t("visit.step_redo")}
                                </button>
                              )}
                            </div>
                          );
                        })}
                      </div>
                    </fieldset>
                    <div className="flex flex-col gap-3 rounded-xl border border-line bg-surface p-3">
                      <p className="font-semibold">Health Check Outcome</p>
                      <div className="grid grid-cols-2 gap-2">
                        <button
                          type="button"
                          aria-pressed={issueStatus === "none"}
                          className={`flex min-h-[48px] items-center justify-center gap-1.5 rounded-xl border-2 px-2 font-semibold ${
                            issueStatus === "none"
                              ? "border-transparent bg-green-700 text-white"
                              : "border-line bg-card"
                          }`}
                          onClick={() => {
                            setIssueStatus("none");
                            setNoIssueConfirmed(false);
                            setSelectedSymptoms([]);
                            setNotes("");
                          }}
                        >
                          <Icon name="check" size={18} />
                          No issues
                        </button>
                        <button
                          type="button"
                          aria-pressed={issueStatus === "issue"}
                          className={`flex min-h-[48px] items-center justify-center gap-1.5 rounded-xl border-2 px-2 font-semibold ${
                            issueStatus === "issue"
                              ? "border-transparent bg-red-700 text-white"
                              : "border-line bg-card"
                          }`}
                          onClick={() => {
                            setIssueStatus("issue");
                            setNoIssueConfirmed(false);
                          }}
                        >
                          <Icon name="warning" size={18} />
                          Issues found
                        </button>
                      </div>
                      {issueStatus === "none" && (
                        noIssueConfirmed ? (
                          <p className="flex items-center gap-2 text-sm font-semibold text-ok">
                            <Icon name="check" size={18} />
                            No issues — confirmed.
                          </p>
                        ) : (
                          <button
                            type="button"
                            className="btn-primary"
                            onClick={() => setNoIssueConfirmed(true)}
                          >
                            <Icon name="check" size={18} />
                            Confirm No Issues
                          </button>
                        )
                      )}
                      {issueStatus === "issue" && (
                        <div className="flex flex-col gap-2">
                          <div className="flex flex-col gap-1.5">
                            {VISIT_SYMPTOMS.map((symptom) => (
                              <CheckRow
                                key={symptom}
                                label={symptom}
                                checked={selectedSymptoms.includes(symptom)}
                                onChange={(checked) =>
                                  setSelectedSymptoms((prev) =>
                                    checked
                                      ? [...prev, symptom]
                                      : prev.filter((item) => item !== symptom),
                                  )
                                }
                              />
                            ))}
                          </div>
                          <label className="flex flex-col gap-1 text-sm font-semibold">
                            <span>
                              Issues description <span className="text-danger">*</span>
                            </span>
                            <textarea
                              required
                              className="field min-h-[80px] py-2"
                              maxLength={500}
                              placeholder="Describe the issues found during the home visit..."
                              value={notes}
                              onChange={(event) => setNotes(event.target.value)}
                            />
                          </label>
                        </div>
                      )}
                    </div>
                  </fieldset>
                </section>
                <HoldButton
                  label={t("case.save_visit")}
                  icon="check"
                  disabled={
                    !photo ||
                    checks.length < CHECKS.length ||
                    (issueStatus === "none" && !noIssueConfirmed) ||
                    (issueStatus === "issue" && notes.trim().length === 0)
                  }
                  onDone={() => void save(item.pseudonym_id)}
                />
                {photo && issueStatus === "issue" && notes.trim().length === 0 && (
                  <p className="text-center text-sm font-semibold text-danger">
                    Enter an issues description before saving.
                  </p>
                )}
                {photo && issueStatus === "none" && !noIssueConfirmed && (
                  <p className="text-center text-sm text-muted">
                    Tap Confirm No Issues before saving.
                  </p>
                )}
                {photo && checks.length < CHECKS.length && (
                  <p className="text-center text-sm text-muted">{t("visit.tick_all")}</p>
                )}
                {!photo && <p className="text-center text-sm text-muted">{t("visit.photo_needed")}</p>}
              </>
            );
          }}
        </LoadView>
      </Main>
    </Screen>
  );
}
