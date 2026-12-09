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
import { ImmunizationPanel, useDateText } from "../ChildPages";
import { MaternalTimelineCard } from "../../../components/MaternalTimelineCard";
import { toDateKey } from "./dates";
import { ageYears, readWomen, writeWomen } from "./women";
import { usePrincipal } from "../../../core/auth/AuthContext";
import { shiftDay } from "./dates";

/** One woman's or girl's details, with the options that come after registration. */
export default function WomanPage() {
  const { t } = useTranslation(["common", "errors"]);
  const { id = "" } = useParams();
  const navigate = useNavigate();
  const toast = useToast();
  const dateText = useDateText();
  const today = toDateKey(new Date());
  const principal = usePrincipal();
  // A move to lactating is for a delivery in the last 6 months, never a future date.
  const moveMin = shiftDay(today, -183);

  const [woman, setWoman] = useState<WomanAdolescentRecord | null>(null);
  const [loading, setLoading] = useState(true);
  const [moving, setMoving] = useState(false);
  const [babyDob, setBabyDob] = useState("");
  const [babyName, setBabyName] = useState("");
  const [babySex, setBabySex] = useState<"M" | "F">("F");
  const [bad, setBad] = useState(false);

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

  const move = async () => {
    if (!babyDob || babyDob > today || babyDob < moveMin) return setBad(true);
    try {
      await phase3Client.moveToLactating(woman.pseudonym_id, {
        delivery_date: babyDob,
        baby_name: babyName.trim() || undefined,
        baby_sex: babyName.trim() ? babySex : undefined,
      });
      writeWomen(
        principal,
        readWomen(principal).map((item) =>
          item.id === woman.pseudonym_id ? { ...item, category: "lactating" as const, babyDob } : item,
        ),
      );
      setMoving(false);
      toast(t("ben.moved", { name: woman.full_name }));
      await loadWoman();
    } catch {
      toast(t("unknown", { ns: "errors" }));
    }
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
    try {
      const saved = await recordMaternalExit(woman.pseudonym_id, {
        outcome,
        event_date: eventDate,
        outcome_notes: outcomeNotes.trim(),
      });
      setOutcomeOpen(false);
      setEventDate("");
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
              <button
                type="button"
                className="btn-outline px-2"
                aria-expanded={moving}
                onClick={() => setMoving(!moving)}
              >
                <Icon name="right" size={20} />
                {t("ben.move_lactating")}
              </button>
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
                <TextField label="Event date" type="date" max={today} value={eventDate}
                  onChange={(event) => setEventDate(event.currentTarget.value)} />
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

        {moving && (
          <section className="card flex flex-col gap-3 p-4">
            <p className="font-bold">{t("ben.move_ask", { name: woman.full_name })}</p>
            <TextField
              label={t("birth.date")}
              type="date"
              min={moveMin}
              max={today}
              value={babyDob}
              error={
                bad
                  ? "Delivery date must be within the last 6 months (cannot be future or > 6 months ago)"
                  : null
              }
              onChange={(event) => {
                setBabyDob(event.target.value);
                setBad(false);
              }}
            />
            <TextField
              label={t("reg.baby")}
              value={babyName}
              onChange={(event) => setBabyName(event.target.value)}
            />
            <div className="flex gap-2">
              {(["F", "M"] as const).map((sx) => (
                <button
                  key={sx}
                  type="button"
                  className={`min-h-[40px] flex-1 rounded-xl border font-bold ${
                    babySex === sx ? "border-brand-dark bg-brand-soft" : "border-line"
                  }`}
                  onClick={() => setBabySex(sx)}
                >
                  {sx === "F" ? "Girl" : "Boy"}
                </button>
              ))}
            </div>
            <HoldButton label={t("ben.move_lactating")} icon="check" onDone={() => void move()} />
          </section>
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
                step="0.1"
                value={hbGDl}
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
