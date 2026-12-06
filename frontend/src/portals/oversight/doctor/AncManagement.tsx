import { useState } from "react";
import { useTranslation } from "react-i18next";
import { apiClient } from "../../../api/client";
import type { AncInterventionResponse, PhcAncAlertItem } from "../../../api/types";
import { usePrincipal } from "../../../core/auth/AuthContext";
import { Choices, Tag, TextField } from "../../../core/ui/forms";
import { Empty } from "../../../core/ui/layout";
import { LoadView, useLoad } from "../../../core/ui/request";
import { useToast } from "../../../core/ui/Toast";

type AncActionType =
  | "IV_IRON_SUCROSE"
  | "BLOOD_TRANSFUSION"
  | "FRU_REFERRAL"
  | "CLINICAL_CLEARANCE";
type AncClearanceType = "UNDER_STABILIZATION" | "STABILIZED" | "FRU_REFERRED" | "CLEARED";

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
  const [busy, setBusy] = useState(false);

  const openEditor = (row: PhcAncAlertItem, chosenAction: AncActionType) => {
    setEditingId(row.mother_pseudonym_id);
    setAction(chosenAction);
    setClearance(
      chosenAction === "FRU_REFERRAL"
        ? "FRU_REFERRED"
        : chosenAction === "CLINICAL_CLEARANCE"
          ? "CLEARED"
          : row.clearance_status === "REFERRED"
            ? "UNDER_STABILIZATION"
            : (row.clearance_status as AncClearanceType),
    );
    setNote("");
  };

  const saveAction = async (row: PhcAncAlertItem) => {
    setBusy(true);
    try {
      const clinicalNote = note.trim().length >= 3 ? note.trim() : DEFAULT_ACTION_NOTES[action];
      await apiClient.post<AncInterventionResponse>("/api/v1/clinical/anc-interventions", {
        mother_pseudonym_id: row.mother_pseudonym_id,
        intervention_id: row.intervention_id,
        action,
        clearance_status: clearance,
        note: clinicalNote,
        gestational_week: row.gestational_week,
        hb_g_dl: row.hb_g_dl,
        bp_mmhg: row.bp_mmhg,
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
                    {(["IV_IRON_SUCROSE", "BLOOD_TRANSFUSION", "FRU_REFERRAL", "CLINICAL_CLEARANCE"] as const).map((item) => (
                      <option key={item} value={item}>
                        {item === "CLINICAL_CLEARANCE"
                          ? t("doctor.anc_CLINICAL_CLEARANCE", { defaultValue: "Mark Cleared" })
                          : t(`doctor.anc_${item}`)}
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
                      onChange={setClearance}
                    />
                    <TextField
                      label={t("close.notes")}
                      maxLength={300}
                      value={note}
                      onChange={(e) => setNote(e.target.value)}
                    />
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
                        disabled={busy}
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
