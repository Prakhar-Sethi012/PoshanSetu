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

/** Possible weight (kg) and height (cm) for a child's age in months: wide WHO-based limits that only stop impossible values. */
const AGE_LIMITS: Array<{ under: number; kg: [number, number]; cm: [number, number] }> = [
  { under: 1, kg: [1, 6.5], cm: [40, 62] },
  { under: 6, kg: [1.5, 11], cm: [42, 75] },
  { under: 12, kg: [3, 14], cm: [55, 85] },
  { under: 24, kg: [4.5, 18], cm: [62, 98] },
  { under: 36, kg: [6, 21], cm: [70, 107] },
  { under: 48, kg: [7, 24], cm: [75, 115] },
  { under: 60, kg: [8, 28], cm: [80, 123] },
  { under: Infinity, kg: [9, 32], cm: [85, 130] },
];

export interface MeasureProblem {
  field: "weight" | "height" | "arm";
  key: "weight_age" | "height_age" | "weight_height" | "arm_range";
  values?: Record<string, number>;
}

/**
 * Stops measurements that cannot be true for a child of this age: weight and height must each fit the age,
 * weight must fit the height (body-mass index 8.5–25), and the arm must be 7–24 cm.
 */
export function measureProblem(months: number, kg: number, cm: number | null, muac: number | null): MeasureProblem | null {
  const limits = AGE_LIMITS.find((item) => months < item.under) ?? AGE_LIMITS[AGE_LIMITS.length - 1];
  const [minKg, maxKg] = limits.kg;
  if (kg < minKg || kg > maxKg) return { field: "weight", key: "weight_age", values: { min: minKg, max: maxKg } };
  if (cm !== null) {
    const [minCm, maxCm] = limits.cm;
    if (cm < minCm || cm > maxCm) return { field: "height", key: "height_age", values: { min: minCm, max: maxCm } };
    const bmi = kg / (cm / 100) ** 2;
    if (bmi < 8.5 || bmi > 25) return { field: "weight", key: "weight_height" };
  }
  if (muac !== null && (muac < 7 || muac > 24)) return { field: "arm", key: "arm_range", values: { min: 7, max: 24 } };
  return null;
}
