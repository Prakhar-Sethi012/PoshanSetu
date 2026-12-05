import { useState } from "react";
import { useTranslation } from "react-i18next";
import { apiClient } from "../../../api/client";
import {
  updateAncAlert,
  usePortalState,
  type MaternalAncAlertRecord,
} from "../../../api/mocks/portalState";
import { usePrincipal } from "../../../core/auth/AuthContext";
import { Choices, Tag, TextField } from "../../../core/ui/forms";
import { Empty } from "../../../core/ui/layout";
import { useToast } from "../../../core/ui/Toast";

type AncActionType = "IV_IRON_SUCROSE" | "BLOOD_TRANSFUSION" | "FRU_REFERRAL";

export function AncManagementList() {
  const { t } = useTranslation("common");
  const principal = usePrincipal();
  const portal = usePortalState();
  const toast = useToast();

  const [editingId, setEditingId] = useState<string | null>(null);
  const [action, setAction] = useState<AncActionType>("IV_IRON_SUCROSE");
  const [clearance, setClearance] = useState<MaternalAncAlertRecord["status"]>("UNDER_STABILIZATION");
  const [note, setNote] = useState("");
  const [busy, setBusy] = useState(false);

  const openEditor = (row: MaternalAncAlertRecord, chosenAction: AncActionType) => {
    setEditingId(row.anc_id);
    setAction(chosenAction);
    setClearance(
      chosenAction === "FRU_REFERRAL"
        ? "FRU_REFERRED"
        : row.status === "REFERRED"
          ? "UNDER_STABILIZATION"
          : row.status,
    );
    setNote("");
  };

  const saveAction = async (row: MaternalAncAlertRecord) => {
    setBusy(true);
    try {
      await apiClient
        .post("/api/v1/clinical/evaluate-maternal", {
          mother_pseudonym_id: row.pseudonym_id,
          source_record_id: `MO-${row.anc_id}-${Date.now().toString(36)}`,
          awc_id: row.awc_id,
          village_lgd_code: "538401",
          visit_date: new Date().toISOString().slice(0, 10),
          gestational_week: row.gestational_weeks,
          hb_g_dl: row.hb_g_dl,
        })
        .catch(() => undefined);

      updateAncAlert(
        row.anc_id,
        action,
        note.trim() || t(`doctor.anc_${action}`),
        clearance,
        principal.user_id,
      );
      setEditingId(null);
      setNote("");
      toast(t("doctor.anc_updated"));
    } finally {
      setBusy(false);
    }
  };

  if (portal.ancAlerts.length === 0) return <Empty>{t("work.none")}</Empty>;

  return (
    <div className="flex flex-col gap-3">
      {portal.ancAlerts.map((row) => (
        <article key={row.anc_id} className="card flex flex-col gap-3 p-4">
          <div className="flex items-start justify-between gap-2">
            <div className="min-w-0">
              <p className="break-words text-lg font-bold">{row.mother_name}</p>
              <p className="text-xs text-muted">
                {row.pseudonym_id} · {row.awc_id} · {row.gestational_weeks} wks · BP {row.bp_mmhg}
              </p>
            </div>
            <Tag
              tone={
                row.status === "STABILIZED"
                  ? "ok"
                  : row.status === "FRU_REFERRED" || row.status === "REFERRED"
                    ? "danger"
                    : "warn"
              }
            >
              {t(`doctor.anc_status_${row.status}`)}
            </Tag>
          </div>

          <div className="flex flex-wrap gap-2">
            <Tag tone={row.hb_g_dl < 7 ? "danger" : "warn"}>Hb {row.hb_g_dl.toFixed(1)} g/dL</Tag>
            {row.hypertension && <Tag tone="danger">{t("asha.hypertension")}</Tag>}
          </div>

          {/* One choice first (the action), then its details: no second row of buttons. */}
          <label className="flex flex-col gap-1.5">
            <span className="font-semibold">{t("doctor.anc_choose_action")}</span>
            <select
              className="field"
              value={editingId === row.anc_id ? action : ""}
              onChange={(event) => {
                const chosen = event.target.value as AncActionType | "";
                if (chosen) openEditor(row, chosen);
                else setEditingId(null);
              }}
            >
              <option value="">{t("close.choose")}</option>
              {(["IV_IRON_SUCROSE", "BLOOD_TRANSFUSION", "FRU_REFERRAL"] as const).map((item) => (
                <option key={item} value={item}>
                  {t(`doctor.anc_${item}`)}
                </option>
              ))}
            </select>
          </label>

          {row.actions_taken.length > 0 && (
            <div className="rounded-xl bg-canvas p-2.5 text-xs">
              {row.actions_taken.slice(0, 3).map((act, idx) => (
                <p key={`${act.at}-${idx}`} className="py-0.5 text-ink">
                  <span className="font-bold">{t(`doctor.anc_${act.action}`)}:</span> {act.note}
                </p>
              ))}
            </div>
          )}

          {editingId === row.anc_id && (
            <div className="flex flex-col gap-3 rounded-xl border border-line bg-canvas p-3">
              <Choices
                label={t("doctor.anc_clearance")}
                value={clearance}
                options={[
                  { value: "UNDER_STABILIZATION", label: t("doctor.anc_status_UNDER_STABILIZATION") },
                  { value: "STABILIZED", label: t("doctor.anc_status_STABILIZED") },
                  { value: "FRU_REFERRED", label: t("doctor.anc_status_FRU_REFERRED") },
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
                  disabled={busy}
                  className="btn-primary"
                  onClick={() => void saveAction(row)}
                >
                  {t("add.save")}
                </button>
              </div>
            </div>
          )}
        </article>
      ))}
    </div>
  );
}
