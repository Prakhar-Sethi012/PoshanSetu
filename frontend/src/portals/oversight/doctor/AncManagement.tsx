import { useState } from "react";
import { useTranslation } from "react-i18next";
import { apiClient } from "../../../api/client";
import type { AncInterventionResponse, PhcAncAlertItem } from "../../../api/types";
import { usePrincipal } from "../../../core/auth/AuthContext";
import { Notice, Tag, TextField } from "../../../core/ui/forms";
import { Empty } from "../../../core/ui/layout";
import { LoadView, useLoad } from "../../../core/ui/request";
import { useToast } from "../../../core/ui/Toast";

type AncApiActionType =
  | "IV_IRON_SUCROSE"
  | "BLOOD_TRANSFUSION"
  | "FRU_REFERRAL"
  | "CLINICAL_CLEARANCE";

type Stage1Choice =
  | "IV_IRON_SUCROSE"
  | "BLOOD_TRANSFUSION"
  | "BP_ANTIHYPERTENSIVE"
  | "FRU_REFERRAL"
  | "RECHECK_CLEAR";

type AncClearanceType = "UNDER_STABILIZATION" | "STABILIZED" | "FRU_REFERRED" | "CLEARED";
type Stage2Outcome = Exclude<AncClearanceType, "UNDER_STABILIZATION">;
type AncClearanceDraft = AncClearanceType | "";
type NormalizedStage = "REFERRED" | AncClearanceType;

const STAGE1_LABELS: Record<Stage1Choice, string> = {
  IV_IRON_SUCROSE: "IV Iron Sucrose",
  BLOOD_TRANSFUSION: "Blood Transfusion",
  BP_ANTIHYPERTENSIVE: "BP / Antihypertensive Care",
  FRU_REFERRAL: "Direct FRU Referral",
  RECHECK_CLEAR: "Re-check & Clear (False Alarm)",
};

const OUTCOME_LABELS: Record<Stage2Outcome, string> = {
  STABILIZED: "Stabilized",
  CLEARED: "Cleared",
  FRU_REFERRED: "FRU Referral",
};

const FRU_ESCALATION_NOTICE =
  "FRU Referral logged — Urgent zero-PII escort alert sent to ASHA (escalates to Supervisor → CDPO if unescorted)";

function normalizeAncStatus(raw: string): NormalizedStage {
  const upper = (raw || "REFERRED").toUpperCase();
  if (upper === "UNDER_STABILISATION" || upper === "UNDER_STABILIZATION") {
    return "UNDER_STABILIZATION";
  }
  if (upper === "FRU_REFERRAL" || upper === "FRU_REFERRED") {
    return "FRU_REFERRED";
  }
  if (upper === "STABILIZED") return "STABILIZED";
  if (upper === "CLEARED") return "CLEARED";
  return "REFERRED";
}

/** Reads "154/98" into physiological numbers (60..260 / 30..160, sys > dia), or null if invalid. */
function readBp(text: string): { sys: number; dia: number } | null {
  const match = /^\s*(\d{2,3})\s*\/\s*(\d{2,3})\s*$/.exec(text);
  if (!match) return null;
  const sys = Number(match[1]);
  const dia = Number(match[2]);
  if (sys < 60 || sys > 260 || dia < 30 || dia > 160 || sys <= dia) return null;
  return { sys, dia };
}

function isValidHb(hb: number | null): hb is number {
  return hb !== null && Number.isFinite(hb) && hb >= 2.0 && hb <= 25.0;
}

/** Condition-matched Stage 1 actions when an ANC alert is newly Referred. */
function stage1ActionsFor(row: PhcAncAlertItem): Stage1Choice[] {
  const list: Stage1Choice[] = [];
  if (row.hb_g_dl !== null && row.hb_g_dl < 11) {
    list.push("IV_IRON_SUCROSE");
  }
  if (row.hb_g_dl !== null && row.hb_g_dl < 7) {
    list.push("BLOOD_TRANSFUSION");
  }
  const bp = readBp(row.bp_mmhg ?? "");
  if (row.hypertension_flag || (bp !== null && (bp.sys >= 140 || bp.dia >= 90))) {
    list.push("BP_ANTIHYPERTENSIVE");
  }
  list.push("FRU_REFERRAL", "RECHECK_CLEAR");
  return list;
}

function hbTone(hb: number): "danger" | "warn" | "ok" {
  if (hb < 7.0) return "danger";
  if (hb < 11.0) return "warn";
  return "ok";
}

function bpTone(
  bp: { sys: number; dia: number } | null,
  hypertensionFlag: boolean,
): "danger" | "warn" | "ok" | "grey" {
  if (!bp) return hypertensionFlag ? "danger" : "grey";
  if (bp.sys >= 140 || bp.dia >= 90) return "danger";
  if (bp.sys >= 130 || bp.dia >= 85) return "warn";
  return "ok";
}

/** True when entered reassessment vitals cross into critical or worsening territory requiring FRU Referral. */
export function isCriticalOrWorseningVitals(
  hbText: string,
  bpText: string,
  baselineHb: number | null,
  baselineBp: { sys: number; dia: number } | null,
): boolean {
  const hb = hbText.trim() === "" ? null : Number(hbText);
  const bp = readBp(bpText);
  if (hb !== null && !Number.isNaN(hb)) {
    if (hb < 7.0) return true;
    if (baselineHb !== null && hb < baselineHb && hb < 7.0) return true;
  }
  if (bp !== null) {
    if (bp.sys >= 160 || bp.dia >= 110) return true;
    if (
      baselineBp !== null &&
      ((bp.sys > baselineBp.sys && bp.sys >= 140) ||
        (bp.dia > baselineBp.dia && bp.dia >= 90))
    ) {
      return true;
    }
  }
  return false;
}

/** What is still missing before a status can be saved; empty when it can be saved. */
export function clearanceProblems(
  status: AncClearanceDraft,
  input: {
    hb: string;
    bp: string;
    notes: string;
    reason: string;
    confirmed: boolean;
    criticalVitals?: boolean;
  },
): string[] {
  if (status === "") {
    return ["outcome"];
  }
  const hb = input.hb.trim() === "" ? null : Number(input.hb);
  const bp = readBp(input.bp);
  const notesOk = input.notes.trim().length >= 5;
  const problems: string[] = [];
  if (status === "UNDER_STABILIZATION") {
    if (!notesOk) problems.push("notes");
    return problems;
  }
  if (status === "STABILIZED" || status === "CLEARED") {
    if (input.criticalVitals) problems.push("critical_fru");
    if (!isValidHb(hb)) problems.push("hb");
    if (!bp) problems.push("bp");
    if (!notesOk) problems.push("notes");
  }
  if (status === "FRU_REFERRED") {
    if (input.hb.trim() !== "" && !isValidHb(hb)) problems.push("hb");
    if (input.bp.trim() !== "" && !bp) problems.push("bp");
    if (!notesOk) problems.push("notes");
    if (input.reason.trim().length < 5) problems.push("reason");
  }
  if (status === "CLEARED") {
    if (hb !== null && !Number.isNaN(hb) && hb < 7) problems.push("hb_low");
    if (bp && (bp.sys >= 140 || bp.dia >= 90)) problems.push("bp_high");
    if (!input.confirmed) problems.push("confirm");
  }
  return problems;
}

const DEFAULT_STAGE1_NOTES: Record<Stage1Choice, string> = {
  IV_IRON_SUCROSE: "IV Iron Sucrose 200mg initiated; repeat Hb in 14 days.",
  BLOOD_TRANSFUSION: "Packed cell transfusion ordered; monitor vitals closely.",
  BP_ANTIHYPERTENSIVE: "Antihypertensive stabilisation initiated; serial BP monitoring.",
  FRU_REFERRAL: "Referred to District FRU for emergency obstetric stabilisation.",
  RECHECK_CLEAR: "Repeat Hb and BP within safe limits; cleared after verification.",
};

export function AncManagementList() {
  const { t } = useTranslation("common");
  const principal = usePrincipal();
  const toast = useToast();

  const [alertsResult, reload] = useLoad(`phc-anc-alerts:${principal.user_id}`, () =>
    apiClient.get<PhcAncAlertItem[]>("/api/v1/phc/anc-alerts"),
  );

  const [editingId, setEditingId] = useState<string | null>(null);
  const [editorMode, setEditorMode] = useState<"STAGE1" | "STAGE2">("STAGE1");
  const [stage1Choice, setStage1Choice] = useState<Stage1Choice>("IV_IRON_SUCROSE");
  const [clearance, setClearance] = useState<AncClearanceDraft>("");
  const [note, setNote] = useState("");
  const [hbNow, setHbNow] = useState("");
  const [bpNow, setBpNow] = useState("");
  const [reason, setReason] = useState("");
  const [confirmed, setConfirmed] = useState(false);
  const [busy, setBusy] = useState(false);
  const [submitError, setSubmitError] = useState("");
  const [fruConfirmBanner, setFruConfirmBanner] = useState<Record<string, boolean>>({});

  const resetDraftFields = () => {
    setNote("");
    setHbNow("");
    setBpNow("");
    setReason("");
    setConfirmed(false);
    setSubmitError("");
  };

  const openStage1Editor = (row: PhcAncAlertItem, choice: Stage1Choice) => {
    setEditingId(row.mother_pseudonym_id);
    setEditorMode("STAGE1");
    setStage1Choice(choice);
    if (choice === "FRU_REFERRAL") {
      setClearance("FRU_REFERRED");
    } else if (choice === "RECHECK_CLEAR") {
      setClearance("CLEARED");
    } else {
      setClearance("UNDER_STABILIZATION");
    }
    resetDraftFields();
  };

  const openStage2Reassess = (row: PhcAncAlertItem) => {
    setEditingId(row.mother_pseudonym_id);
    setEditorMode("STAGE2");
    // Leave outcome unselected until reassessment vitals are evaluated (or auto-select FRU if vitals are critical).
    setClearance("");
    resetDraftFields();
  };

  const handleVitalsChange = (row: PhcAncAlertItem, nextHb: string, nextBp: string) => {
    setHbNow(nextHb);
    setBpNow(nextBp);
    setSubmitError("");
    if (editorMode === "STAGE2") {
      const critical = isCriticalOrWorseningVitals(
        nextHb,
        nextBp,
        row.hb_g_dl,
        readBp(row.bp_mmhg ?? ""),
      );
      if (critical) {
        setClearance("FRU_REFERRED");
        setConfirmed(false);
      }
    }
  };

  const resolveApiAction = (row: PhcAncAlertItem): AncApiActionType => {
    if (clearance === "CLEARED") return "CLINICAL_CLEARANCE";
    if (clearance === "FRU_REFERRED") return "FRU_REFERRAL";
    if (editorMode === "STAGE1") {
      if (stage1Choice === "BLOOD_TRANSFUSION") return "BLOOD_TRANSFUSION";
      if (stage1Choice === "BP_ANTIHYPERTENSIVE") {
        return row.hb_g_dl !== null && row.hb_g_dl < 7 ? "BLOOD_TRANSFUSION" : "IV_IRON_SUCROSE";
      }
      if (stage1Choice === "IV_IRON_SUCROSE") return "IV_IRON_SUCROSE";
    }
    if (row.action === "BLOOD_TRANSFUSION" || row.action === "IV_IRON_SUCROSE") {
      return row.action;
    }
    return "IV_IRON_SUCROSE";
  };

  const saveAction = async (row: PhcAncAlertItem, criticalVitals: boolean) => {
    if (clearance === "") return;
    const problems = clearanceProblems(clearance, {
      hb: hbNow,
      bp: bpNow,
      notes: note,
      reason,
      confirmed,
      criticalVitals,
    });
    if (problems.length > 0) return;

    setBusy(true);
    setSubmitError("");
    try {
      const apiAction = resolveApiAction(row);
      const trimmedNote = note.trim();
      const clinicalNote =
        editorMode === "STAGE1" && stage1Choice === "BP_ANTIHYPERTENSIVE"
          ? `[BP / Antihypertensive Care] ${trimmedNote}`
          : trimmedNote;
      const hb = hbNow.trim() === "" ? null : Number(hbNow);
      const bp = readBp(bpNow);

      const payload: Record<string, unknown> = {
        mother_pseudonym_id: row.mother_pseudonym_id,
        intervention_id: row.intervention_id,
        action: apiAction,
        clearance_status: clearance,
        note: clinicalNote,
        clinical_notes: clinicalNote,
        gestational_week: row.gestational_week,
      };

      if (clearance === "FRU_REFERRED") {
        payload.referral_reason = reason.trim();
        payload.note = `${clinicalNote} | Reason: ${reason.trim()}`;
      }
      if (hb !== null) {
        payload.hb_g_dl = hb;
      }
      if (bp !== null) {
        payload.bp_mmhg = `${bp.sys}/${bp.dia}`;
      }
      if (clearance === "CLEARED") {
        payload.doctor_confirmed = confirmed;
      }

      await apiClient.post<AncInterventionResponse>("/api/v1/clinical/anc-interventions", payload);
      setEditingId(null);
      resetDraftFields();
      if (clearance === "FRU_REFERRED") {
        setFruConfirmBanner((prev) => ({ ...prev, [row.mother_pseudonym_id]: true }));
        toast(FRU_ESCALATION_NOTICE);
      } else {
        setFruConfirmBanner((prev) => ({ ...prev, [row.mother_pseudonym_id]: false }));
        toast(t("doctor.anc_updated"));
      }
      reload();
    } catch (err) {
      setSubmitError(err instanceof Error ? err.message : "Could not save ANC update.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <LoadView result={alertsResult} reload={reload}>
      {(alerts) => {
        if (alerts.length === 0) return <Empty>{t("work.none")}</Empty>;

        return (
          <div className="flex flex-col gap-3">
            {alerts.map((row) => {
              const stage = normalizeAncStatus(row.clearance_status);
              const parsedBp = readBp(row.bp_mmhg ?? "");
              const isHypertensiveBp =
                parsedBp !== null ? parsedBp.sys >= 140 || parsedBp.dia >= 90 : row.hypertension_flag;
              const isStage1 = stage === "REFERRED";
              const isStage2 = stage === "UNDER_STABILIZATION" || stage === "STABILIZED";
              const isEditingThis = editingId === row.mother_pseudonym_id;
              const stage2Options: Stage2Outcome[] =
                stage === "STABILIZED"
                  ? ["CLEARED", "FRU_REFERRED"]
                  : ["STABILIZED", "CLEARED", "FRU_REFERRED"];

              const showVitalsInputs =
                isEditingThis &&
                (editorMode === "STAGE2" ||
                  clearance === "CLEARED" ||
                  clearance === "FRU_REFERRED");
              const vitalsOptional = clearance === "FRU_REFERRED";
              const criticalVitals = isEditingThis
                ? isCriticalOrWorseningVitals(hbNow, bpNow, row.hb_g_dl, parsedBp)
                : false;

              const problems = clearanceProblems(clearance, {
                hb: hbNow,
                bp: bpNow,
                notes: note,
                reason,
                confirmed,
                criticalVitals,
              });

              const statusBadge =
                stage === "STABILIZED" ? (
                  <span className="inline-block whitespace-nowrap rounded-full bg-sky-100 px-2.5 py-0.5 text-sm font-bold text-sky-900">
                    {t("doctor.anc_status_STABILIZED")}
                  </span>
                ) : (
                  <Tag
                    tone={
                      stage === "CLEARED"
                        ? "ok"
                        : stage === "FRU_REFERRED" || stage === "REFERRED"
                          ? "danger"
                          : "warn"
                    }
                  >
                    <span className="whitespace-nowrap">
                      {t(`doctor.anc_status_${stage}`, { defaultValue: stage })}
                    </span>
                  </Tag>
                );

              return (
                <article key={row.mother_pseudonym_id} className="card flex flex-col gap-3 p-4">
                  <div className="flex flex-wrap items-start justify-between gap-2">
                    <div className="min-w-0 flex-1">
                      <p className="break-words text-lg font-bold">{row.mother_pseudonym_id}</p>
                      <p className="text-xs text-muted">
                        {row.awc_id} · {row.gestational_week ?? "—"} wks
                      </p>
                    </div>
                    {statusBadge}
                  </div>

                  <div className="flex flex-wrap gap-2">
                    {row.hb_g_dl !== null && (
                      <Tag tone={hbTone(row.hb_g_dl)}>Hb {row.hb_g_dl.toFixed(1)} g/dL</Tag>
                    )}
                    {row.bp_mmhg && (
                      <Tag tone={bpTone(parsedBp, row.hypertension_flag)}>BP {row.bp_mmhg}</Tag>
                    )}
                    {parsedBp !== null ? (
                      isHypertensiveBp ? (
                        <Tag tone="danger">{t("asha.hypertension")}</Tag>
                      ) : (
                        <Tag tone="ok">BP Controlled</Tag>
                      )
                    ) : (
                      row.hypertension_flag && <Tag tone="danger">{t("asha.hypertension")}</Tag>
                    )}
                  </div>

                  {fruConfirmBanner[row.mother_pseudonym_id] && stage === "FRU_REFERRED" && (
                    <Notice tone="warn" icon="warning">
                      {FRU_ESCALATION_NOTICE}
                    </Notice>
                  )}

                  {isStage1 && (
                    <label className="flex flex-col gap-1.5">
                      <span className="font-semibold">{t("doctor.anc_choose_action")}</span>
                      <select
                        className="field"
                        value={isEditingThis && editorMode === "STAGE1" ? stage1Choice : ""}
                        onChange={(event) => {
                          const chosen = event.target.value as Stage1Choice | "";
                          if (chosen) openStage1Editor(row, chosen);
                          else setEditingId(null);
                        }}
                      >
                        <option value="">{t("close.choose")}</option>
                        {stage1ActionsFor(row).map((choice) => (
                          <option key={choice} value={choice}>
                            {STAGE1_LABELS[choice]}
                          </option>
                        ))}
                      </select>
                    </label>
                  )}

                  {row.history.length > 0 ? (
                    <div className="rounded-xl bg-canvas p-2.5 text-xs">
                      {row.history.slice(0, 3).map((act, idx) => (
                        <p key={`${act.intervention_id}-${idx}`} className="py-0.5 text-ink">
                          <span className="font-bold">
                            {act.action === "CLINICAL_CLEARANCE"
                              ? "Cleared"
                              : t(`doctor.anc_${act.action}`, { defaultValue: act.action })}:
                          </span>{" "}
                          {act.note}
                        </p>
                      ))}
                    </div>
                  ) : (
                    row.note && (
                      <div className="rounded-xl bg-canvas p-2.5 text-xs text-ink">
                        <span className="font-bold">Recorded note:</span> {row.note}
                      </div>
                    )
                  )}

                  {isStage2 && !(isEditingThis && editorMode === "STAGE2") && (
                    <button
                      type="button"
                      className="btn-primary w-full"
                      onClick={() => openStage2Reassess(row)}
                    >
                      Reassess &amp; Update Outcome
                    </button>
                  )}

                  {isEditingThis && (
                    <div className="flex flex-col gap-3 rounded-xl border border-line bg-canvas p-3">
                      {editorMode === "STAGE1" ? (
                        <div className="flex items-center justify-between gap-2">
                          <span className="text-sm font-bold text-ink">
                            {STAGE1_LABELS[stage1Choice]}
                          </span>
                          <Tag
                            tone={
                              clearance === "CLEARED"
                                ? "ok"
                                : clearance === "FRU_REFERRED"
                                  ? "danger"
                                  : "warn"
                            }
                          >
                            {clearance ? t(`doctor.anc_status_${clearance}`) : ""}
                          </Tag>
                        </div>
                      ) : null}

                      {showVitalsInputs && (
                        <div className="grid grid-cols-2 gap-2">
                          <TextField
                            label={
                              vitalsOptional
                                ? `${t("doctor.anc_hb_now")} (optional)`
                                : t("doctor.anc_hb_now")
                            }
                            type="number"
                            min={2}
                            max={25}
                            step="0.1"
                            inputMode="decimal"
                            placeholder={row.hb_g_dl !== null ? String(row.hb_g_dl) : ""}
                            value={hbNow}
                            error={
                              hbNow.trim() !== "" &&
                              !isValidHb(Number(hbNow))
                                ? "Hb must be 2.0–25.0 g/dL"
                                : null
                            }
                            onChange={(e) => handleVitalsChange(row, e.target.value, bpNow)}
                          />
                          <TextField
                            label={
                              vitalsOptional
                                ? `${t("doctor.anc_bp_now")} (optional)`
                                : t("doctor.anc_bp_now")
                            }
                            placeholder={row.bp_mmhg ?? "120/80"}
                            value={bpNow}
                            error={
                              bpNow.trim() !== "" && !readBp(bpNow)
                                ? "Enter valid BP (60–260 / 30–160, sys > dia)"
                                : null
                            }
                            onChange={(e) => handleVitalsChange(row, hbNow, e.target.value)}
                          />
                        </div>
                      )}

                      {criticalVitals && (
                        <div
                          role="alert"
                          className="rounded-xl border border-danger bg-[#FEF2F2] p-3 text-sm font-bold text-danger"
                        >
                          Critical / worsening vitals detected — patient cannot be marked Stabilized or Cleared. Immediate FRU Referral is required.
                        </div>
                      )}

                      {editorMode === "STAGE2" && (
                        <div className="flex flex-col gap-1.5">
                          <span className="text-sm font-semibold">Next Clinical Outcome</span>
                          <div className="flex flex-wrap gap-2">
                            {stage2Options.map((opt) => {
                              const active = clearance === opt;
                              const blockedByCritical =
                                criticalVitals && (opt === "STABILIZED" || opt === "CLEARED");
                              return (
                                <button
                                  key={opt}
                                  type="button"
                                  aria-pressed={active}
                                  disabled={blockedByCritical}
                                  className={`min-h-[46px] flex-1 basis-[110px] rounded-xl border-2 px-3 py-2 text-center text-sm font-semibold leading-tight whitespace-normal disabled:cursor-not-allowed disabled:opacity-40 ${
                                    active
                                      ? "border-brand-dark bg-brand-dark text-white"
                                      : "border-line bg-card text-ink"
                                  }`}
                                  onClick={() => {
                                    if (blockedByCritical) return;
                                    setClearance(opt);
                                    setConfirmed(false);
                                    setSubmitError("");
                                  }}
                                >
                                  {OUTCOME_LABELS[opt]}
                                </button>
                              );
                            })}
                          </div>
                        </div>
                      )}

                      <label className="flex flex-col gap-1.5">
                        <span className="font-semibold">{t("doctor.anc_clinical_notes")}</span>
                        <textarea
                          className="field min-h-[88px] py-3 leading-snug"
                          rows={3}
                          maxLength={500}
                          placeholder={
                            editorMode === "STAGE1"
                              ? DEFAULT_STAGE1_NOTES[stage1Choice]
                              : "Document reassessment findings and clinical plan…"
                          }
                          value={note}
                          onChange={(e) => setNote(e.target.value)}
                        />
                      </label>

                      {clearance === "FRU_REFERRED" && (
                        <TextField
                          label={t("doctor.anc_referral_reason")}
                          maxLength={200}
                          value={reason}
                          onChange={(e) => setReason(e.target.value)}
                        />
                      )}

                      {clearance === "STABILIZED" && !criticalVitals && (
                        <Notice tone="warn" icon="heart">
                          {t("doctor.anc_still_monitored")}
                        </Notice>
                      )}

                      {clearance === "CLEARED" && !criticalVitals && (
                        <label className="flex min-h-[44px] items-start gap-3">
                          <input
                            type="checkbox"
                            className="mt-1 h-6 w-6"
                            checked={confirmed}
                            onChange={() => setConfirmed(!confirmed)}
                          />
                          <span className="font-semibold">{t("doctor.anc_confirm_clear")}</span>
                        </label>
                      )}

                      {problems.length > 0 && (
                        <ul
                          className="flex flex-col gap-1 rounded-lg bg-[#FEF2F2] p-2.5 text-sm font-semibold text-danger"
                          role="alert"
                        >
                          {problems.map((key) => (
                            <li key={key}>
                              •{" "}
                              {key === "outcome"
                                ? "Select Next Clinical Outcome above."
                                : key === "critical_fru"
                                  ? "Critical / worsening vitals require Immediate FRU Referral."
                                  : t(`doctor.anc_need_${key}`)}
                            </li>
                          ))}
                        </ul>
                      )}

                      {submitError && (
                        <p role="alert" className="rounded-lg bg-[#FEF2F2] p-2.5 text-sm font-semibold text-danger">
                          {submitError}
                        </p>
                      )}

                      <div className="grid grid-cols-2 gap-2">
                        <button
                          type="button"
                          className="btn-outline"
                          onClick={() => setEditingId(null)}
                        >
                          {t("ui.cancel")}
                        </button>
                        <button
                          type="button"
                          className="btn-primary"
                          disabled={busy || problems.length > 0}
                          onClick={() => void saveAction(row, criticalVitals)}
                        >
                          {t("ui.save")}
                        </button>
                      </div>
                    </div>
                  )}
                </article>
              );
            })}
          </div>
        );
      }}
    </LoadView>
  );
}
