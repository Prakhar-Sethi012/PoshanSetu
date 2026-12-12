import type { CaseWorklistItem } from "../../api/types";
import type { Tone } from "../../core/ui/forms";

export const DANGER_SIGNS = [
  "NOT_ABLE_TO_DRINK",
  "PERSISTENT_VOMITING",
  "LETHARGIC",
  "CONVULSIONS",
  "FAST_BREATHING",
  "HIGH_FEVER",
] as const;

export const OEDEMA = ["NONE", "+", "++", "+++"] as const;

/** Names are missing for roles that may not see them; the ID is shown instead. */
export function personName(item: { pseudonym_id: string; child_name?: string | null }): string {
  return item.child_name || item.pseudonym_id;
}

export function namesOf(item: CaseWorklistItem): { name: string; mother: string | null } {
  if (!("child_name" in item)) return { name: item.pseudonym_id, mother: null };
  return { name: personName(item), mother: item.mother_name ?? null };
}

export function flagTone(flag: string): Tone {
  if (flag === "SAM_UNCOMPLICATED") return "warn";
  if (/^SAM|URGENT|SEVERE|RELAPSE|FACILITY/.test(flag)) return "danger";
  return flag === "NORMAL" ? "ok" : "warn";
}

export type DueState = "overdue" | "today" | "later" | "none";

/** Calendar days on this phone, not UTC days. */
export function dueState(due: string | null, now: Date): DueState {
  if (!due) return "none";
  const date = new Date(due);
  if (date.getTime() < now.getTime()) return "overdue";
  return date.toDateString() === now.toDateString() ? "today" : "later";
}

export type WorkTab = "all" | "urgent" | "remeasure" | "discharged" | "newborn";

export function matchesTab(item: CaseWorklistItem, tab: WorkTab): boolean {
  if (item.status.startsWith("CLOSED_")) return false;
  if (tab === "urgent") return item.is_express_lane;
  if (tab === "remeasure") return item.status === "PENDING_REMEASURE";
  if (tab === "discharged") return item.status === "POST_DISCHARGE_FOLLOWUP";
  if (tab === "newborn") return item.tier1_primary_flag.startsWith("DAY1_");
  return true;
}

const MEASUREMENT_ONLY = ["RECOVERED_AT_AWC", "FALSE_POSITIVE_REMEASURED"];

export interface CloseForm {
  outcome: string;
  measurementId: string;
  place: string;
  date: string;
  verifier: string;
  notes: string;
}

/** Same rules as the server's closure proof check. Returns the missing part, or null when complete. */
export function closeProblem(form: CloseForm): "measurement" | "place" | "date" | "verifier" | "notes" | null {
  if (MEASUREMENT_ONLY.includes(form.outcome)) return form.measurementId ? null : "measurement";
  if (form.outcome === "NRC_DISCHARGED_RECOVERED" && form.measurementId) return null;
  if (!form.place.trim()) return "place";
  if (!form.date) return "date";
  if (!form.verifier.trim()) return "verifier";
  return form.outcome === "FAMILY_REFUSED_COUNSELLED" && !form.notes.trim() ? "notes" : null;
}

export function needsMeasurement(outcome: string): boolean {
  return MEASUREMENT_ONLY.includes(outcome) || outcome === "NRC_DISCHARGED_RECOVERED";
}

export function onlyMeasurement(outcome: string): boolean {
  return MEASUREMENT_ONLY.includes(outcome);
}

/** Moving away accepts a free note; every other reason needs a health-centre ID. */
export function closeProof(form: CloseForm): Record<string, string> {
  if (needsMeasurement(form.outcome) && form.measurementId) return { measurement_id: form.measurementId };
  const place = form.place.trim();
  return {
    ...(form.outcome === "MIGRATED_OUT" ? { location_note: place } : { facility_id: place }),
    outcome_date: form.date,
    verifier_id: form.verifier.trim(),
    ...(form.notes.trim() ? { counselling_notes: form.notes.trim() } : {}),
  };
}

/** Soft age-based low-weight screening thresholds for amber scale warnings (never hard-blocks SAM entry). */
const AGE_WEIGHT_WARN_MIN: Array<{ under: number; minKg: number }> = [
  { under: 1, minKg: 1.8 },
  { under: 6, minKg: 2.2 },
  { under: 12, minKg: 3.5 },
  { under: 24, minKg: 4.5 },
  { under: 36, minKg: 6.0 },
  { under: 48, minKg: 7.0 },
  { under: 60, minKg: 8.0 },
  { under: Infinity, minKg: 9.0 },
];

export interface MeasureProblem {
  field: "weight" | "height" | "arm";
  key: "weight_age" | "height_age" | "weight_height" | "arm_range";
  values?: Record<string, number>;
}

/**
 * Hard-blocks only physically impossible or typo values (< 1.5 kg, > 40 kg / gram typos,
 * swapped height/weight, out-of-range height, or MUAC < 6m / outside 7-24 cm).
 * Plausible extreme SAM weights (e.g. 4.0 kg at 17m) pass through to Quality Guardian.
 */
export function measureProblem(months: number, kg: number, cm: number | null, muac: number | null): MeasureProblem | null {
  if (kg < 1.5 || kg > 40) return { field: "weight", key: "weight_age", values: { min: 1.5, max: 40 } };
  if (cm !== null) {
    if ((kg > 30 && cm < 35) || cm < 35 || cm > 130) {
      return { field: "height", key: "height_age", values: { min: 35, max: 130 } };
    }
    const bmi = kg / (cm / 100) ** 2;
    if (bmi < 5.0 || bmi > 35.0) return { field: "weight", key: "weight_height" };
  }
  if (muac !== null && (months < 6 || muac < 7 || muac > 24)) {
    return { field: "arm", key: "arm_range", values: { min: 7, max: 24 } };
  }
  return null;
}

/** Returns a soft amber warning for plausible severe low weight (WHO -5/-6 SD zone) without blocking save. */
export function weightAgeWarning(months: number, kg: number | null): string | null {
  if (kg === null || !Number.isFinite(kg) || kg < 1.5 || kg > 40) return null;
  const band = AGE_WEIGHT_WARN_MIN.find((item) => months < item.under) ?? AGE_WEIGHT_WARN_MIN[AGE_WEIGHT_WARN_MIN.length - 1];
  if (kg < band.minKg) {
    return "Unusually low weight for age — double-check scale reading before saving";
  }
  return null;
}
