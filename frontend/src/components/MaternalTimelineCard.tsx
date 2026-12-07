import { useEffect, useState } from "react";
import { getMaternalTimeline } from "../api/phase4Client";
import type { MaternalTimelineResponse } from "../api/phase4Types";
import { Notice, Tag } from "../core/ui/forms";

interface MaternalTimelineCardProps {
  pseudonymId: string;
  byChild?: boolean;
}

export function MaternalTimelineCard({
  pseudonymId,
  byChild = false,
}: MaternalTimelineCardProps) {
  const [data, setData] = useState<MaternalTimelineResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    setLoading(true);
    setErrorMsg(null);
    getMaternalTimeline(pseudonymId, byChild)
      .then((res) => {
        if (active) setData(res);
      })
      .catch((err: unknown) => {
        if (!active) return;
        const msg = err instanceof Error ? err.message : String(err);
        if (msg.includes("CONSENT_REQUIRED") || msg.includes("403")) {
          setErrorMsg(
            "Active DPDP consent is required to view this beneficiary's 4-Stage Care Timeline.",
          );
        } else {
          setErrorMsg("Unable to load 4-Stage Care Timeline.");
        }
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [pseudonymId, byChild]);

  if (loading) {
    return (
      <div className="rounded-lg border border-slate-200 bg-white p-4 text-sm text-slate-600">
        Loading 4-Stage Care Timeline...
      </div>
    );
  }

  if (errorMsg || !data) {
    return (
      <Notice tone="warn" icon="warning">
        {errorMsg ?? "Timeline unavailable."}
      </Notice>
    );
  }

  const s1 = data.stage_1_pregnancy_care;
  const s2 = data.stage_2_pre_delivery_watch;
  const s3 = data.stage_3_delivery_bridge;
  const s4 = data.stage_4_postpartum_joint;

  const hbTone =
    s1.hb_status === "RED"
      ? "danger"
      : s1.hb_status === "AMBER"
        ? "warn"
        : s1.hb_status === "GREEN"
          ? "ok"
          : "grey";

  return (
    <section className="space-y-4 rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-100 pb-2">
        <div>
          <h3 className="text-base font-semibold text-slate-900">
            4-Stage Pregnancy → Newborn Care Timeline
          </h3>
          <p className="text-xs text-slate-500">
            {data.display_label} · AWC {data.awc_id}
          </p>
        </div>
        {s4.transitioned_to_0_59m_growth && (
          <Tag tone="ok">Transitioned to 0–59m Growth Monitoring (Maternal History Linked)</Tag>
        )}
      </div>

      <ol className="space-y-4 border-l-2 border-slate-200 pl-4">
        {/* Stage 1 */}
        <li className="space-y-2">
          <div className="flex flex-wrap items-center gap-2">
            <span className="font-semibold text-slate-800">
              Stage 1 — Pregnancy Care (Reg → Wk 36)
            </span>
            {s1.gestational_week !== null && (
              <Tag tone="grey">Week {s1.gestational_week}</Tag>
            )}
            {s1.hb_g_dl !== null && (
              <Tag tone={hbTone}>
                Hb {s1.hb_g_dl.toFixed(1)} g/dL{" "}
                {s1.hb_status === "RED" ? "(Express Lane)" : ""}
              </Tag>
            )}
          </div>
          <div className="flex flex-wrap gap-3 text-xs text-slate-600">
            <span>LMP: {s1.lmp_date ?? "—"}</span>
            <span>EDD: {s1.edd_date ?? "—"}</span>
            <span>IFA: {s1.ifa_compliant ? "Compliant" : "Pending"}</span>
            <span>Verified THR: {s1.thr_handover_count}</span>
          </div>
          {s1.poor_weight_gain && (
            <Notice tone="warn" icon="warning">
              Poor gestational weight gain (&lt; 1.0 kg/month)
            </Notice>
          )}
          {s1.missed_anc_alert.active && (
            <Notice tone="danger" icon="warning">
              Missed ANC Silence Alert ({s1.missed_anc_alert.days_since_last_anc}d since last ANC;
              threshold {s1.missed_anc_alert.threshold_days}d)
            </Notice>
          )}
        </li>

        {/* Stage 2 */}
        <li className="space-y-2">
          <div className="flex flex-wrap items-center gap-2">
            <span className="font-semibold text-slate-800">
              Stage 2 — Pre-Delivery Watch (15–30d before EDD)
            </span>
            {s2.delivery_due_soon && <Tag tone="warn">Delivery Due Soon</Tag>}
            {s2.days_to_edd !== null && s2.days_to_edd >= 0 && (
              <Tag tone="grey">{s2.days_to_edd}d to EDD</Tag>
            )}
          </div>
          {s2.high_risk_delivery_prep && (
            <Notice tone="warn" icon="warning">
              High-Risk Delivery Prep (Institutional Delivery + 108 Ambulance Readiness)
            </Notice>
          )}
        </li>

        {/* Stage 3 */}
        <li className="space-y-2">
          <div className="flex flex-wrap items-center gap-2">
            <span className="font-semibold text-slate-800">
              Stage 3 — Delivery &amp; Auto-Bridge (Day 0)
            </span>
            {s3.delivered ? (
              <Tag tone="ok">Delivered {s3.delivery_date}</Tag>
            ) : (
              <Tag tone="grey">Awaiting Delivery</Tag>
            )}
            {s3.day1_classification && (
              <Tag
                tone={
                  s3.day1_classification === "NORMAL_BIRTH_WEIGHT" ? "ok" : "warn"
                }
              >
                {s3.day1_classification.replace(/_/g, " ")}
              </Tag>
            )}
          </div>
          {s3.delivered && (
            <div className="flex flex-wrap gap-3 text-xs text-slate-600">
              <span>Birth Weight: {s3.birth_weight_kg ?? "—"} kg</span>
              <span>GA: {s3.gestational_age_weeks ?? "—"} wks</span>
              <span>Facility: {s3.hospital_id ?? "—"}</span>
              <span>Newborn ID: {s3.child_pseudonym_id ?? "—"}</span>
            </div>
          )}
        </li>

        {/* Stage 4 */}
        <li className="space-y-2">
          <div className="flex flex-wrap items-center gap-2">
            <span className="font-semibold text-slate-800">
              Stage 4 — Joint Postpartum Mother + Newborn (Day 1–42 → 0–59m)
            </span>
            {s4.postpartum_day !== null && (
              <Tag tone="grey">Day {s4.postpartum_day}</Tag>
            )}
            {s4.muac_blocked_under_6m && (
              <Tag tone="warn">MUAC blocked under 6 months</Tag>
            )}
          </div>

          {s4.hbnc_schedule.length > 0 && (
            <div className="flex flex-wrap gap-1.5">
              {s4.hbnc_schedule.map((item) => (
                <Tag
                  key={item.day}
                  tone={
                    item.status === "COMPLETED"
                      ? "ok"
                      : item.status === "OVERDUE"
                        ? "danger"
                        : item.status === "DUE"
                          ? "warn"
                          : "grey"
                  }
                >
                  Day {item.day}: {item.status}
                </Tag>
              ))}
            </div>
          )}

          <div className="flex flex-wrap gap-3 text-xs text-slate-600">
            <span>Baby Weight: {s4.baby_latest_weight_kg ?? "—"} kg</span>
            <span>Oedema: {s4.baby_oedema_grade}</span>
            <span>
              Feeding: {s4.baby_feeding_difficulty ? "Difficulty Flagged" : "Normal"}
            </span>
            <span>Lactating THR: {s4.lactating_thr_handover_count}</span>
            <span>Postpartum IFA/Ca: {s4.postpartum_ifa_calcium_status}</span>
          </div>
        </li>
      </ol>
    </section>
  );
}

