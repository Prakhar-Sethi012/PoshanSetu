import { useState } from "react";
import { useTranslation } from "react-i18next";
import { Link, useParams } from "react-router-dom";
import { apiClient } from "../../api/client";
import type { CaseDetail, CaseListResponse } from "../../api/types";
import { usePrincipal } from "../../core/auth/AuthContext";
import { readJson, scopedKey, writeJson } from "../../core/storage";
import { Notice, PersonCard, Tag, TextField } from "../../core/ui/forms";
import { Icon } from "../../core/ui/Icon";
import { Header, LanguageSelect, Main, Screen, SectionTitle, Empty } from "../../core/ui/layout";
import { HoldButton, PhotoProof, type Photo } from "../../core/ui/proof";
import { LoadView, useLoad } from "../../core/ui/request";
import { useToast } from "../../core/ui/Toast";
import { whoIs } from "./CasePages";
import { useDateText } from "./ChildPages";
import { dueState, flagTone, matchesTab, namesOf } from "./people";

export interface HomeVisit {
  caseId: string;
  name: string;
  at: string;
  photo: Photo;
  place: { lat: number; lng: number } | null;
  checks: string[];
  notes: string;
}

// "Saw the child" is not asked: the photo with the child already proves it.
const CHECKS = ["weighed", "feeding", "danger", "ration"];

function visitsKey(owner: { role: string; user_id: string }) {
  return scopedKey(owner, "home-visits");
}

export function readVisits(owner: { role: string; user_id: string }): HomeVisit[] {
  return readJson<HomeVisit[]>(visitsKey(owner), []);
}

/** Children to visit at home, most urgent first, and the visits already done with their photo proof. */
export function HomeVisitsPage() {
  const { t } = useTranslation("common");
  const principal = usePrincipal();
  const dateText = useDateText();
  const done = readVisits(principal);
  const [result, reload] = useLoad(`${principal.user_id}:visits`, () =>
    apiClient.get<CaseListResponse>("/api/v1/cases?limit=200"),
  );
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
          {(cases) => {
            const now = new Date();
            const open = cases.items
              .filter((item) => matchesTab(item, "all"))
              .sort((a, b) => order[dueState(a.sla_due_at, now)] - order[dueState(b.sla_due_at, now)]);
            if (open.length === 0) return <Empty>{t("work.none")}</Empty>;
            return open.map((item) => {
              const { name, mother } = namesOf(item);
              const due = dueState(item.sla_due_at, now);
              const last = done.find((visit) => visit.caseId === item.case_id);
              return (
                <article key={item.case_id} className="card flex items-center gap-3 p-3">
                  <span className="min-w-0 flex-1">
                    <span className="block font-bold">{name}</span>
                    {mother && <span className="block text-sm text-muted">{t("person.mother", { name: mother })}</span>}
                    <span className="mt-1 flex flex-wrap gap-1">
                      <Tag tone={flagTone(item.tier1_primary_flag)}>{t(`flag.${item.tier1_primary_flag}`)}</Tag>
                      {due !== "none" && <Tag tone={due === "later" ? "grey" : "danger"}>{t(`work.due_${due}`)}</Tag>}
                      {last && <Tag tone="ok">{t("visit.last", { date: dateText(last.at) })}</Tag>}
                    </span>
                  </span>
                  <Link
                    to={`/home-visit/${encodeURIComponent(item.case_id)}`}
                    className="flex min-h-[48px] shrink-0 items-center gap-1 rounded-xl bg-brand-dark px-3 font-semibold text-white"
                  >
                    <Icon name="home" size={20} />
                    {t("visit.start")}
                  </Link>
                </article>
              );
            });
          }}
        </LoadView>
        {done.length > 0 && (
          <>
            <SectionTitle icon="check">{t("visit.done")}</SectionTitle>
            {done.slice(0, 10).map((visit) => (
              <div key={visit.at} className="card flex items-center gap-3 p-3">
                <img src={visit.photo.dataUrl} alt="" className="h-14 w-14 rounded-lg object-cover" />
                <span className="min-w-0 flex-1">
                  <span className="block font-bold">{visit.name}</span>
                  <span className="block text-sm text-muted">
                    {dateText(visit.at)} · {visit.place ? t("visit.place_yes") : t("visit.place_no")}
                  </span>
                </span>
                <Icon name="check" />
              </div>
            ))}
          </>
        )}
      </Main>
    </Screen>
  );
}

/** One home visit. The photo taken at the home proves the visit; the phone's location is added when it allows. */
export function HomeVisitPage() {
  const { t } = useTranslation(["common", "errors"]);
  const principal = usePrincipal();
  const toast = useToast();
  const { caseId = "" } = useParams();
  const [photo, setPhoto] = useState<Photo | null>(null);
  const [place, setPlace] = useState<HomeVisit["place"] | "asking" | "no">(null);
  const [checks, setChecks] = useState<string[]>([]);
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

  const save = (name: string) => {
    if (!photo) return setNeedPhoto(true);
    const visit: HomeVisit = {
      caseId,
      name,
      at: new Date().toISOString(),
      photo,
      place: place && typeof place === "object" ? place : null,
      checks,
      notes: notes.trim(),
    };
    if (!writeJson(visitsKey(principal), [visit, ...readVisits(principal)].slice(0, 40))) {
      return toast(t("storage", { ns: "errors" }));
    }
    setSaved(true);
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
                          // A step opens only after every step before it is ticked.
                          const open = CHECKS.slice(0, index).every((before) => checks.includes(before));
                          const ticked = checks.includes(value);
                          return (
                            <label
                              key={value}
                              className={`flex min-h-[52px] items-center gap-3 rounded-xl border px-3 transition-opacity ${
                                open ? "border-line" : "border-line opacity-40"
                              } ${ticked ? "bg-ok-soft" : ""}`}
                            >
                              <input
                                type="checkbox"
                                className="h-6 w-6 accent-[var(--brand-dark)]"
                                checked={ticked}
                                disabled={!open}
                                onChange={(event) =>
                                  // Unticking a step also unticks the steps after it.
                                  setChecks(event.target.checked ? CHECKS.slice(0, index + 1) : CHECKS.slice(0, index))
                                }
                              />
                              <span className="flex-1 font-semibold">
                                {index + 1}. {t(`visit.c_${value}`)}
                              </span>
                              {!open && <Icon name="lock" size={18} />}
                            </label>
                          );
                        })}
                      </div>
                    </fieldset>
                    <TextField label={t("close.notes")} maxLength={500} value={notes} onChange={(event) => setNotes(event.target.value)} />
                  </fieldset>
                </section>
                <HoldButton
                  label={t("case.save_visit")}
                  icon="check"
                  disabled={!photo || checks.length < CHECKS.length}
                  onDone={() => save(who.name)}
                />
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
