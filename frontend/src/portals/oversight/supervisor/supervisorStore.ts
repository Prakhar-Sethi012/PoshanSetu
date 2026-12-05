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
