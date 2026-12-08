import { useState } from "react";
import { useTranslation } from "react-i18next";
import { apiClient } from "../../../api/client";
import type { AncInterventionResponse, PhcAncAlertItem } from "../../../api/types";
import { usePrincipal } from "../../../core/auth/AuthContext";
import { Choices, Notice, Tag, TextField } from "../../../core/ui/forms";
import { Empty } from "../../../core/ui/layout";
import { LoadView, useLoad } from "../../../core/ui/request";
import { useToast } from "../../../core/ui/Toast";

type AncActionType =
  | "IV_IRON_SUCROSE"
  | "BLOOD_TRANSFUSION"
  | "FRU_REFERRAL"
  | "CLINICAL_CLEARANCE";
type AncClearanceType = "UNDER_STABILIZATION" | "STABILIZED" | "FRU_REFERRED" | "CLEARED";

/** Treatment actions the doctor can start; "Cleared" is a status the doctor reaches later, not an action. */
type TreatAction = Exclude<AncActionType, "CLINICAL_CLEARANCE">;

/** Which actions fit the mother's red warning pills: very low Hb, low Hb, high BP. */
function actionsFor(row: PhcAncAlertItem): TreatAction[] {
  const hb = row.hb_g_dl;
  const list: TreatAction[] = [];
  if (hb !== null && hb < 7) list.push("BLOOD_TRANSFUSION", "IV_IRON_SUCROSE");
  else if (hb !== null && hb < 11) list.push("IV_IRON_SUCROSE");
  list.push("FRU_REFERRAL");
  return [...new Set(list)];
}

/** Reads "154/98" into numbers, or null when it is not a blood pressure. */
function readBp(text: string): { sys: number; dia: number } | null {
  const match = /^\s*(\d{2,3})\s*\/\s*(\d{2,3})\s*$/.exec(text);
  return match ? { sys: Number(match[1]), dia: Number(match[2]) } : null;
}

/** What is still missing before a status can be saved; empty when it can be saved. */
export function clearanceProblems(
  status: AncClearanceType,
  input: { hb: string; bp: string; notes: string; reason: string; confirmed: boolean },
): string[] {
  const hb = input.hb.trim() === "" ? null : Number(input.hb);
  const bp = readBp(input.bp);
  const notes = input.notes.trim().length >= 5;
  const problems: string[] = [];
  if (status === "STABILIZED" || status === "CLEARED") {
    if (hb === null || Number.isNaN(hb) || hb <= 0 || hb > 20) problems.push("hb");
    if (!bp) problems.push("bp");
    if (!notes) problems.push("notes");
  }
  if (status === "FRU_REFERRED") {
    if (!notes) problems.push("notes");
    if (input.reason.trim().length < 5) problems.push("reason");
  }
  if (status === "CLEARED") {
    if (hb !== null && !Number.isNaN(hb) && hb < 7) problems.push("hb_low");
    if (bp && (bp.sys >= 140 || bp.dia >= 90)) problems.push("bp_high");
    if (!input.confirmed) problems.push("confirm");
  }
  return problems;
}

const DEFAULT_ACTION_NOTES: Record<AncActionType, string> = {
  IV_IRON_SUCROSE: "IV Iron Sucrose 200mg initiated; repeat Hb in 14 days.",
  BLOOD_TRANSFUSION: "Packed cell transfusion ordered; monitor vitals closely.",
  FRU_REFERRAL: "Referred to District FRU for emergency obstetric stabilisation.",
  CLINICAL_CLEARANCE: "Maternal parameters stabilised; cleared for routine AWC/ASHA follow-up.",
};

export function AncManagementList() {
  const { t } = useTranslation("common");
  const principal = usePrincipal();
  const toast = useToast();

  const [alertsResult, reload] = useLoad(`phc-anc-alerts:${principal.user_id}`, () =>
    apiClient.get<PhcAncAlertItem[]>("/api/v1/phc/anc-alerts"),
  );

  const [editingId, setEditingId] = useState<string | null>(null);
  const [action, setAction] = useState<AncActionType>("IV_IRON_SUCROSE");
  const [clearance, setClearance] = useState<AncClearanceType>("UNDER_STABILIZATION");
  const [note, setNote] = useState("");
  const [hbNow, setHbNow] = useState("");
  const [bpNow, setBpNow] = useState("");
  const [reason, setReason] = useState("");
  const [confirmed, setConfirmed] = useState(false);
  const [busy, setBusy] = useState(false);

  const openEditor = (row: PhcAncAlertItem, chosenAction: AncActionType) => {
    setEditingId(row.mother_pseudonym_id);
    setAction(chosenAction);
    // A new treatment always starts as "Under stabilisation"; a referral starts as "FRU referral".
    setClearance(chosenAction === "FRU_REFERRAL" ? "FRU_REFERRED" : "UNDER_STABILIZATION");
    setNote("");
    setHbNow("");
    setBpNow("");
    setReason("");
    setConfirmed(false);
  };

  const saveAction = async (row: PhcAncAlertItem) => {
    setBusy(true);
    try {
      if (clearanceProblems(clearance, { hb: hbNow, bp: bpNow, notes: note, reason, confirmed }).length) return;
      const clinicalNote = note.trim() || DEFAULT_ACTION_NOTES[action];
      const hb = hbNow.trim() === "" ? row.hb_g_dl : Number(hbNow);
      const bp = readBp(bpNow);
      await apiClient.post<AncInterventionResponse>("/api/v1/clinical/anc-interventions", {
        mother_pseudonym_id: row.mother_pseudonym_id,
        intervention_id: row.intervention_id,
        action: clearance === "CLEARED" ? "CLINICAL_CLEARANCE" : action,
        clearance_status: clearance,
        note: clearance === "FRU_REFERRED" ? `${clinicalNote} | Reason: ${reason.trim()}` : clinicalNote,
        referral_reason: clearance === "FRU_REFERRED" ? reason.trim() : null,
        doctor_confirmed: clearance === "CLEARED" ? confirmed : null,
        gestational_week: row.gestational_week,
        hb_g_dl: hb,
        bp_mmhg: bp ? `${bp.sys}/${bp.dia}` : row.bp_mmhg,
      });
      setEditingId(null);
      setNote("");
      toast(t("doctor.anc_updated"));
      reload();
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
            {alerts.map((row) => (
              <article key={row.mother_pseudonym_id} className="card flex flex-col gap-3 p-4">
                <div className="flex items-start justify-between gap-2">
                  <div className="min-w-0">
                    <p className="break-words text-lg font-bold">{row.mother_pseudonym_id}</p>
                    <p className="text-xs text-muted">
                      {row.awc_id} · {row.gestational_week ?? "—"} wks · BP {row.bp_mmhg ?? "—"}
                    </p>
                  </div>
                  <Tag
                    tone={
                      row.clearance_status === "STABILIZED" || row.clearance_status === "CLEARED"
                        ? "ok"
                        : row.clearance_status === "FRU_REFERRED" || row.clearance_status === "REFERRED"
                          ? "danger"
                          : "warn"
                    }
                  >
                    {t(`doctor.anc_status_${row.clearance_status}`, { defaultValue: row.clearance_status })}
                  </Tag>
                </div>

                <div className="flex flex-wrap gap-2">
                  {row.hb_g_dl !== null && (
                    <Tag tone={row.hb_g_dl < 7 ? "danger" : "warn"}>Hb {row.hb_g_dl.toFixed(1)} g/dL</Tag>
                  )}
                  {row.bp_mmhg && <Tag tone={row.hypertension_flag ? "danger" : "grey"}>BP {row.bp_mmhg}</Tag>}
                  {row.hypertension_flag && <Tag tone="danger">{t("asha.hypertension")}</Tag>}
                </div>

                <label className="flex flex-col gap-1.5">
                  <span className="font-semibold">{t("doctor.anc_choose_action")}</span>
                  <select
                    className="field"
                    value={editingId === row.mother_pseudonym_id ? action : ""}
                    onChange={(event) => {
                      const chosen = event.target.value as AncActionType | "";
                      if (chosen) openEditor(row, chosen);
                      else setEditingId(null);
                    }}
                  >
                    <option value="">{t("close.choose")}</option>
                    {actionsFor(row).map((item) => (
                      <option key={item} value={item}>
                        {t(`doctor.anc_${item}`)}
                      </option>
                    ))}
                  </select>
                </label>

                {row.history.length > 0 && (
                  <div className="rounded-xl bg-canvas p-2.5 text-xs">
                    {row.history.slice(0, 3).map((act, idx) => (
                      <p key={`${act.intervention_id}-${idx}`} className="py-0.5 text-ink">
                        <span className="font-bold">
                          {act.action === "CLINICAL_CLEARANCE"
                            ? t("doctor.anc_CLINICAL_CLEARANCE", { defaultValue: "Mark Cleared" })
                            : t(`doctor.anc_${act.action}`)}:
                        </span>{" "}
                        {act.note}
                      </p>
                    ))}
                  </div>
                )}

                {editingId === row.mother_pseudonym_id && (
                  <div className="flex flex-col gap-3 rounded-xl border border-line bg-canvas p-3">
                    <Choices
                      label={t("doctor.anc_clearance")}
                      value={clearance}
                      options={[
                        { value: "UNDER_STABILIZATION", label: t("doctor.anc_status_UNDER_STABILIZATION") },
                        { value: "STABILIZED", label: t("doctor.anc_status_STABILIZED") },
                        { value: "FRU_REFERRED", label: t("doctor.anc_status_FRU_REFERRED") },
                        { value: "CLEARED", label: t("doctor.anc_status_CLEARED", { defaultValue: "Cleared" }) },
                      ]}
                      onChange={(value) => {
                        setClearance(value);
                        setConfirmed(false);
                      }}
                    />
                    <div className="grid grid-cols-2 gap-2">
                      <TextField
                        label={t("doctor.anc_hb_now")}
                        inputMode="decimal"
                        placeholder={row.hb_g_dl !== null ? String(row.hb_g_dl) : ""}
                        value={hbNow}
                        onChange={(e) => setHbNow(e.target.value)}
                      />
                      <TextField
                        label={t("doctor.anc_bp_now")}
                        placeholder={row.bp_mmhg ?? "120/80"}
                        value={bpNow}
                        onChange={(e) => setBpNow(e.target.value)}
                      />
                    </div>
                    <label className="flex flex-col gap-1.5">
                      <span className="font-semibold">{t("doctor.anc_clinical_notes")}</span>
                      <textarea
                        className="field min-h-[88px] py-3 leading-snug"
                        rows={3}
                        maxLength={500}
                        placeholder={DEFAULT_ACTION_NOTES[action]}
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
                    {clearance === "STABILIZED" && (
                      <Notice tone="warn" icon="heart">
                        {t("doctor.anc_still_monitored")}
                      </Notice>
                    )}
                    {clearance === "CLEARED" && (
                      <label className="flex min-h-[44px] items-start gap-3">
                        <input type="checkbox" className="mt-1 h-6 w-6" checked={confirmed} onChange={() => setConfirmed(!confirmed)} />
                        <span className="font-semibold">{t("doctor.anc_confirm_clear")}</span>
                      </label>
                    )}
                    {(() => {
                      const problems = clearanceProblems(clearance, { hb: hbNow, bp: bpNow, notes: note, reason, confirmed });
                      return problems.length ? (
                        <ul className="flex flex-col gap-1 rounded-lg bg-[#FEF2F2] p-2.5 text-sm font-semibold text-danger" role="alert">
                          {problems.map((key) => (
                            <li key={key}>• {t(`doctor.anc_need_${key}`)}</li>
                          ))}
                        </ul>
                      ) : null;
                    })()}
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
                        disabled={busy || clearanceProblems(clearance, { hb: hbNow, bp: bpNow, notes: note, reason, confirmed }).length > 0}
                        onClick={() => void saveAction(row)}
                      >
                        {t("ui.save")}
                      </button>
                    </div>
                  </div>
                )}
              </article>
            ))}
          </div>
        );
      }}
    </LoadView>
  );
}
