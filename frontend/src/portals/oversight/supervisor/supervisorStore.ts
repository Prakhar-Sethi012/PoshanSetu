import { readJson, writeJson } from "../../../core/storage";

/**
 * Supervisor records kept on the phone until the server has endpoints for them.
 * Visits and notes use shared keys so the worker's home (same test phone) sees the supervisor's note.
 */

export const VISIT_ITEMS = ["clean", "water", "handwash", "stock", "scale", "height", "registers", "on_time"] as const;
export type VisitItem = (typeof VISIT_ITEMS)[number];

export interface CentreVisit {
  id: string;
  awc: string;
  at: string;
  answers: Record<VisitItem, boolean>;
  score: number;
  photo: string;
  notes: string;
  by: string;
}

export interface WorkerNote {
  id: string;
  awc: string;
  text: string;
  due: string | null;
  at: string;
  from: string;
  done: boolean;
  /** The worker the note is for; missing on notes sent before workers could be chosen. */
  to?: string;
  toName?: string;
}

export interface CentreWorker {
  id: string;
  name: string;
  role: "AWW" | "ASHA";
}

const AWW_NAMES = ["Sunita Madavi", "Meena Kumre", "Rekha Pendam", "Lata Atram", "Kavita Usendi"];
const ASHA_NAMES = ["Shanti Gawande", "Pooja Naitam", "Asha Korami", "Sarita Uikey", "Vandana Tekam"];

/** The Anganwadi worker and ASHA of a centre (sample staff list, one of each per centre). */
export function centreWorkers(awc: string): CentreWorker[] {
  const number = Number(awc.match(/(\d+)$/)?.[1] ?? 1);
  const pick = (names: string[]) => names[(number - 1) % names.length];
  const code = awc.replace(/^AWC-/, "");
  return [
    { id: `AWW-${code}`, name: pick(AWW_NAMES), role: "AWW" },
    { id: `ASHA-${code}`, name: pick(ASHA_NAMES), role: "ASHA" },
  ];
}

const VISITS = "ps:shared:centre-visits";
const NOTES = "ps:shared:worker-notes";

export function readVisits(): CentreVisit[] {
  return readJson<CentreVisit[]>(VISITS, []);
}

export function addVisit(visit: CentreVisit): boolean {
  return writeJson(VISITS, [visit, ...readVisits()].slice(0, 100));
}

/** The latest visit to a centre in a month ("YYYY-MM"), or null. */
export function visitIn(awc: string, month: string): CentreVisit | null {
  return readVisits().find((item) => item.awc === awc && item.at.startsWith(month)) ?? null;
}

export function readNotes(): WorkerNote[] {
  return readJson<WorkerNote[]>(NOTES, []);
}

export function saveNotes(list: WorkerNote[]): boolean {
  return writeJson(NOTES, list.slice(0, 100));
}

export function newId(prefix: string): string {
  return `${prefix}-${Date.now().toString(36).toUpperCase()}${Math.floor(Math.random() * 100)}`;
}
