import { useCallback, useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { Link, useNavigate, useParams } from "react-router-dom";
import { phase3Client } from "../../../api/phase3Client";
import {
  recordMaternalExit,
} from "../../../api/phase4Client";
import type {
  MaternalExitOutcome,
} from "../../../api/phase4Types";
import type {
  AdolescentAssessmentResponse,
  WomanAdolescentRecord,
} from "../../../api/phase3Types";
import { Notice, Row, Tag, TextField } from "../../../core/ui/forms";
import { Icon } from "../../../core/ui/Icon";
import { Header, LanguageSelect, Main, Screen } from "../../../core/ui/layout";
import { HoldButton } from "../../../core/ui/proof";
import { useToast } from "../../../core/ui/Toast";
import { useDateText } from "../ChildPages";
import { ImmunizationPanel } from "../UipSchedulePage";
import { MaternalTimelineCard } from "../../../components/MaternalTimelineCard";
import { toDateKey } from "./dates";
import { ageYears, readWomen, writeWomen } from "./women";
import { usePrincipal } from "../../../core/auth/AuthContext";

/** One woman's or girl's details, with the options that come after registration. */
export default function WomanPage() {
  const { t } = useTranslation(["common", "errors"]);
  const { id = "" } = useParams();
  const navigate = useNavigate();
  const toast = useToast();
  const dateText = useDateText();
  const today = toDateKey(new Date());
  const principal = usePrincipal();

  const [woman, setWoman] = useState<WomanAdolescentRecord | null>(null);
  const [loading, setLoading] = useState(true);
  const [lossWeek, setLossWeek] = useState("");
  const [pncOpen, setPncOpen] = useState(false);
  const [pncWeight, setPncWeight] = useState("");
  const [pncPrevWeight, setPncPrevWeight] = useState("");
  const [pncHb, setPncHb] = useState("");
  const [pncNotes, setPncNotes] = useState("");
  const [pncError, setPncError] = useState("");
  const [savingPnc, setSavingPnc] = useState(false);

  // Adolescent BMI & IFA state
  const [weightKg, setWeightKg] = useState("");
  const [heightCm, setHeightCm] = useState("");
  const [hbGDl, setHbGDl] = useState("");
  const [ifaTablets, setIfaTablets] = useState("4");
  const [schoolGoing, setSchoolGoing] = useState(true);
  const [savingAssess, setSavingAssess] = useState(false);
  const [lastAssess, setLastAssess] = useState<AdolescentAssessmentResponse | null>(null);
  const [outcomeOpen, setOutcomeOpen] = useState(false);
  const [outcome, setOutcome] = useState<MaternalExitOutcome>("MISCARRIAGE");
  const [eventDate, setEventDate] = useState("");
  const [outcomeNotes, setOutcomeNotes] = useState("");
  const [outcomeError, setOutcomeError] = useState("");
  const [savingOutcome, setSavingOutcome] = useState(false);

  const loadWoman = useCallback(async () => {
    setLoading(true);
    try {
      const list = await phase3Client.listWomen();
      const local = readWomen(principal).find((item) => item.id === id);
      // Women and girls kept on this phone are shown from the phone when the server list does not have them.
      const found =
        list.find((item) => item.pseudonym_id === id) ??
        (local
          ? {
              pseudonym_id: local.id,
              category: local.category.toUpperCase(),
              full_name: local.name,
              dob: local.dob,
              awc_id: principal.awc_id ?? "",
              village_lgd_code: principal.village_lgd_code ?? "",
              status: "ACTIVE",
              school_going_flag: local.school !== "no",
            }
          : null);
      setWoman(found);
      if (found) setSchoolGoing(found.school_going_flag);
    } catch {
      setWoman(null);
    } finally {
      setLoading(false);
    }
  }, [id, principal]);

  useEffect(() => {
    void loadWoman();
  }, [loadWoman]);

  if (loading) {
    return (
      <Screen nav>
        <Header title={t("ben.title")} backTo="/beneficiaries" action={<LanguageSelect />} />
        <Main>
          <p role="status">{t("ui.loading")}</p>
        </Main>
      </Screen>
    );
  }

  if (!woman) {
    return (
      <Screen nav>
        <Header title={t("ben.title")} backTo="/beneficiaries" action={<LanguageSelect />} />
        <Main>
          <Notice tone="warn" icon="warning">
            Beneficiary record not found.
          </Notice>
          <button type="button" className="btn-outline" onClick={() => navigate("/beneficiaries")}>
            {t("ben.title")}
          </button>
        </Main>
      </Screen>
    );
  }

  const catLower = woman.category.toLowerCase();
  const years = ageYears(woman.dob, today);
  const girl = woman.category === "ADOLESCENT";

  const submitPncCheckup = () => {
    const w = pncWeight.trim() ? Number(pncWeight) : null;
    const prevW = pncPrevWeight.trim() ? Number(pncPrevWeight) : null;
    const hb = pncHb.trim() ? Number(pncHb) : null;
    if (w !== null && (!Number.isFinite(w) || w < 30 || w > 150)) {
      setPncError("Enter a valid maternal weight (30–150 kg)");
      return;
    }
    if (prevW !== null && (!Number.isFinite(prevW) || prevW < 30 || prevW > 150)) {
      setPncError("Enter a valid previous weight (30–150 kg)");
      return;
    }
    if (w !== null && prevW !== null && Math.abs(w - prevW) > 20) {
      setPncError("Weight jump exceeds 20 kg since last visit — re-check the scale reading");
      return;
    }
    if (hb !== null && (!Number.isFinite(hb) || hb < 2.0 || hb > 25.0)) {
      setPncError("Enter a valid Hb (2.0–25.0 g/dL)");
      return;
    }
    if (w === null && hb === null && !pncNotes.trim()) {
      setPncError("Enter weight, Hb, or checkup notes before saving.");
      return;
    }
    setSavingPnc(true);
    setPncError("");
    writeWomen(
      principal,
      readWomen(principal).map((item) => (item.id === woman.pseudonym_id ? { ...item, lastCheck: today } : item)),
    );
    setSavingPnc(false);
    setPncOpen(false);
    setPncWeight("");
    setPncPrevWeight("");
    setPncHb("");
    setPncNotes("");
    toast("Lactating mother checkup (PNC) saved");
  };

  const submitAssessment = async () => {
    const w = Number(weightKg);
    const h = Number(heightCm);
    const hb = hbGDl.trim() ? Number(hbGDl) : undefined;
    const ifa = Number(ifaTablets || "0");
    if (!Number.isFinite(w) || w <= 10 || !Number.isFinite(h) || h <= 80) {
      toast("Enter valid weight (kg) and height (cm)");
      return;
    }
    if (hb !== undefined && (!Number.isFinite(hb) || hb < 2.0 || hb > 25.0)) {
      toast("Enter a valid Hb (2.0–25.0 g/dL)");
      return;
    }
    setSavingAssess(true);
    try {
      const res = await phase3Client.saveAdolescentAssessment(woman.pseudonym_id, {
        weight_kg: w,
        height_cm: h,
        hb_g_dl: hb,
        ifa_tablets_given: ifa,
        school_going_flag: schoolGoing,
      });
      setLastAssess(res);
      toast(`Saved assessment (BMI ${res.bmi})`);
      await loadWoman();
    } catch {
      toast(t("unknown", { ns: "errors" }));
    } finally {
      setSavingAssess(false);
    }
  };

  const submitOutcome = async () => {
    if (!eventDate || eventDate > today) {
      setOutcomeError("Select an event date that is not in the future.");
      return;
    }
    if (!outcomeNotes.trim()) {
      setOutcomeError("Outcome notes are required.");
      return;
    }
    setSavingOutcome(true);
    setOutcomeError("");
    const fullNotes =
      outcome === "MISCARRIAGE" && lossWeek.trim()
        ? `${outcomeNotes.trim()} (Pregnancy Week at Loss: ${lossWeek.trim()}w)`
        : outcomeNotes.trim();
    try {
      const saved = await recordMaternalExit(woman.pseudonym_id, {
        outcome,
        event_date: eventDate,
        outcome_notes: fullNotes,
      });
      setOutcomeOpen(false);
      setEventDate("");
      setLossWeek("");
      setOutcomeNotes("");
      toast(`${saved.status} recorded. ${saved.cancelled_followups} follow-up tasks closed.`);
      await loadWoman();
    } catch (error) {
      setOutcomeError(error instanceof Error ? error.message : "Could not record the outcome.");
    } finally {
      setSavingOutcome(false);
    }
  };

  return (
    <Screen nav>
      <Header
        title={t(`cat.${catLower}`)}
        backTo={`/beneficiaries/list/${catLower}`}
        action={<LanguageSelect />}
      />
      <Main>
        <section className="card flex items-center gap-4 p-4">
          <span className="flex h-16 w-16 shrink-0 items-center justify-center rounded-full bg-brand-soft text-2xl font-bold">
            {woman.full_name[0] ?? "?"}
          </span>
          <span className="min-w-0 flex-1">
            <span className="block break-words text-xl font-bold">{woman.full_name}</span>
            <span className="block text-muted">
              {years !== null && t("daily.age", { years })}
            </span>
            <Tag tone="ok">{t(`cat.${catLower}`)}</Tag>
          </span>
        </section>

        <section className="card px-4 py-1">
          <Row label={t("add.dob")} value={dateText(woman.dob)} />
          <Row label="AWC" value={woman.awc_id} />
          {girl && (
            <>
              <Row
                label={t("add.school")}
                value={woman.school_going_flag ? t("ui.yes") : t("ui.no")}
              />
              <Row
                label="Latest BMI"
                value={woman.latest_bmi !== null && woman.latest_bmi !== undefined ? String(woman.latest_bmi) : "—"}
              />
              <Row
                label="Hb (g/dL)"
                value={woman.hb_g_dl !== null && woman.hb_g_dl !== undefined ? String(woman.hb_g_dl) : "—"}
              />
            </>
          )}
          {woman.category === "PREGNANT" && (
            <>
              <Row
                label="Gestational Week"
                value={woman.gestational_week ? `${woman.gestational_week}w` : "—"}
              />
              <Row
                label="Hb (g/dL)"
                value={woman.hb_g_dl !== null && woman.hb_g_dl !== undefined ? String(woman.hb_g_dl) : "—"}
              />
            </>
          )}
        </section>

        {woman.category === "PREGNANT" && (
          <>
            <div className="grid grid-cols-2 gap-2">
              <Link
                to={`/pregnant?woman=${encodeURIComponent(woman.pseudonym_id)}`}
                className="btn-primary px-2"
              >
                <Icon name="heart" size={20} />
                {t("preg.title")}
              </Link>
              <Link
                to={`/move-to-lactating?woman=${encodeURIComponent(woman.pseudonym_id)}`}
                className="btn-outline px-2"
              >
                <Icon name="right" size={20} />
                {t("ben.move_lactating")}
              </Link>
            </div>
            <button type="button" className="btn-outline w-full" aria-expanded={outcomeOpen}
              onClick={() => setOutcomeOpen(!outcomeOpen)}>
              Record Outcome / Exit
            </button>
            {outcomeOpen && (
              <section className="card flex flex-col gap-3 p-4">
                <h2 className="font-bold">Confirm maternal outcome</h2>
                <label className="text-sm font-semibold">Outcome
                  <select className="mt-1 w-full rounded-lg border border-line bg-card p-3" value={outcome}
                    onChange={(event) => setOutcome(event.currentTarget.value as MaternalExitOutcome)}>
                    <option value="MISCARRIAGE">MISCARRIAGE</option>
                    <option value="STILLBIRTH">STILLBIRTH</option>
                    <option value="MATERNAL_DEATH">MATERNAL_DEATH</option>
                  </select>
                </label>
                <TextField
                  label={outcome === "MISCARRIAGE" ? "Date of Pregnancy Loss / Miscarriage" : "Event date"}
                  type="date"
                  max={today}
                  value={eventDate}
                  onChange={(event) => setEventDate(event.currentTarget.value)}
                />
                {outcome === "MISCARRIAGE" && (
                  <TextField
                    label="Pregnancy Week at Loss"
                    type="number"
                    min={4}
                    max={43}
                    step={1}
                    placeholder="e.g. 14"
                    value={lossWeek}
                    onChange={(event) => setLossWeek(event.currentTarget.value)}
                  />
                )}
                <label className="text-sm font-semibold">Outcome notes (required)
                  <textarea className="mt-1 w-full rounded-lg border border-line bg-card p-3" rows={3}
                    value={outcomeNotes} onChange={(event) => setOutcomeNotes(event.currentTarget.value)} />
                </label>
                {outcomeError && <p role="alert" className="text-sm text-danger">{outcomeError}</p>}
                <div className="flex gap-2">
                  <button type="button" className="btn-outline flex-1" onClick={() => setOutcomeOpen(false)}>Cancel</button>
                  <HoldButton label={savingOutcome ? "Saving…" : "Confirm outcome and exit"} icon="check"
                    disabled={savingOutcome} onDone={() => void submitOutcome()} />
                </div>
              </section>
            )}
          </>
        )}

        {woman.category === "PREGNANT" && <ImmunizationPanel pseudonymId={woman.pseudonym_id} />}

        {woman.category === "LACTATING" && (
          <>
            <div className="grid grid-cols-2 gap-2">
              <button
                type="button"
                className="btn-primary px-2"
                aria-expanded={pncOpen}
                onClick={() => {
                  setPncOpen(!pncOpen);
                  setPncError("");
                }}
              >
                <Icon name="heart" size={20} />
                Record Checkup (PNC)
              </button>
              <Link
                to={`/ration?child=${encodeURIComponent(woman.pseudonym_id)}`}
                className="btn-outline px-2"
              >
                <Icon name="box" size={20} />
                Give Ration (THR)
              </Link>
            </div>
            {pncOpen && (
              <section className="card flex flex-col gap-3 p-4">
                <h2 className="font-bold">Postnatal Checkup (PNC)</h2>
                <div className="grid grid-cols-2 gap-2">
                  <TextField
                    label="Weight (kg)"
                    type="number"
                    min={30}
                    max={150}
                    step="0.1"
                    value={pncWeight}
                    onChange={(e) => setPncWeight(e.target.value)}
                  />
                  <TextField
                    label="Previous weight (kg)"
                    type="number"
                    min={30}
                    max={150}
                    step="0.1"
                    value={pncPrevWeight}
                    onChange={(e) => setPncPrevWeight(e.target.value)}
                  />
                </div>
                {pncWeight.trim() !== "" &&
                  pncPrevWeight.trim() !== "" &&
                  Math.abs(Number(pncWeight) - Number(pncPrevWeight)) > 8 &&
                  Math.abs(Number(pncWeight) - Number(pncPrevWeight)) <= 20 && (
                    <Notice tone="warn" icon="warning">
                      Sudden weight shift (&gt;8 kg) since previous visit — re-check scale reading.
                    </Notice>
                  )}
                <TextField
                  label="Hb (g/dL)"
                  type="number"
                  min={2}
                  max={25}
                  step="0.1"
                  value={pncHb}
                  onChange={(e) => setPncHb(e.target.value)}
                />
                <TextField
                  label="Checkup notes"
                  value={pncNotes}
                  placeholder="Counselled on breastfeeding, IFA & nutrition"
                  onChange={(e) => setPncNotes(e.target.value)}
                />
                {pncError && <p role="alert" className="text-sm text-danger">{pncError}</p>}
                <button type="button" className="btn-primary" disabled={savingPnc} onClick={submitPncCheckup}>
                  Save Checkup (PNC)
                </button>
              </section>
            )}
          </>
        )}

        {girl && (
          <section className="card flex flex-col gap-3 p-4">
            <h2 className="font-bold">Record BMI &amp; IFA</h2>
            {lastAssess?.severe_anaemia_flag && (
              <Notice tone="danger" icon="warning">
                Severe Anaemia Alert (Hb {lastAssess.hb_g_dl} g/dL &lt; 7.0) — refer to PHC!
              </Notice>
            )}
            <div className="grid grid-cols-2 gap-2">
              <TextField
                label="Weight (kg)"
                type="number"
                step="0.1"
                value={weightKg}
                onChange={(e) => setWeightKg(e.target.value)}
              />
              <TextField
                label="Height (cm)"
                type="number"
                step="0.1"
                value={heightCm}
                onChange={(e) => setHeightCm(e.target.value)}
              />
              <TextField
                label="Hb (g/dL)"
                type="number"
                min={2}
                max={25}
                step="0.1"
                value={hbGDl}
                error={
                  hbGDl.trim() !== "" &&
                  (!Number.isFinite(Number(hbGDl)) || Number(hbGDl) < 2 || Number(hbGDl) > 25)
                    ? "Enter Hb (2.0–25.0 g/dL)"
                    : null
                }
                onChange={(e) => setHbGDl(e.target.value)}
              />
              <TextField
                label="IFA Tablets"
                type="number"
                value={ifaTablets}
                onChange={(e) => setIfaTablets(e.target.value)}
              />
            </div>
            <label className="flex items-center gap-2 font-semibold">
              <input
                type="checkbox"
                className="h-5 w-5"
                checked={schoolGoing}
                onChange={(e) => setSchoolGoing(e.target.checked)}
              />
              {t("add.school")}
            </label>
            <button
              type="button"
              disabled={savingAssess}
              className="btn-primary"
              onClick={() => void submitAssessment()}
            >
              {savingAssess ? t("ui.loading") : "Save BMI & IFA"}
            </button>
          </section>
        )}
        {!girl && (
          <MaternalTimelineCard pseudonymId={woman.pseudonym_id} />
        )}
      </Main>
    </Screen>
  );
}
