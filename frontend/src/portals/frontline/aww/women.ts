import { readJson, scopedKey, writeJson } from "../../../core/storage";
import { normalizeLoginId } from "../../entry/loginRules";
import { ageInMonths } from "./dates";

export type WomanCategory = "pregnant" | "lactating" | "adolescent";

export interface Woman {
  id: string;
  category: WomanCategory;
  name: string;
  dob: string;
  phone: string;
  abha: string;
  relative: string;
  lives: "RESIDENT" | "MIGRANT_IN";
  school?: "yes" | "no" | null;
  babyDob?: string;
  babyName?: string;
  lastCheck?: string;
  addedAt: string;
}

type Owner = { role: string; user_id: string };

/** Women and girls are kept on this phone; the first time a few sample names are shown. */
const SAMPLE: Woman[] = [
  ["pregnant", "Sunita Meshram", "1999-04-12", "Ramesh Meshram"],
  ["pregnant", "Kavita Atram", "2001-08-03", "Suresh Atram"],
  ["pregnant", "Rekha Kumre", "1997-01-21", "Mahesh Kumre"],
  ["lactating", "Pooja Madavi", "2000-06-30", "Anil Madavi", "2026-09-14"],
  ["lactating", "Savita Uikey", "1998-11-09", "Vijay Uikey", "2026-07-02"],
  ["adolescent", "Komal Netam", "2011-03-17", "Lata Netam"],
  ["adolescent", "Priya Gedam", "2012-10-05", "Sarita Gedam"],
].map(([category, name, dob, relative, babyDob], index) => ({
  id: `W-${index + 1}`,
  category: category as WomanCategory,
  name,
  dob,
  phone: "",
  abha: "",
  relative,
  lives: "RESIDENT" as const,
  school: category === "adolescent" ? ("yes" as const) : null,
  ...(babyDob ? { babyDob } : {}),
  addedAt: "2026-11-01",
}));

function key(owner: Owner) {
  return scopedKey(owner, "women");
}

export function readWomen(owner: Owner): Woman[] {
  return readJson<Woman[]>(key(owner), SAMPLE);
}

export function writeWomen(owner: Owner, list: Woman[]): boolean {
  return writeJson(key(owner), list);
}

export function newWomanId(): string {
  return `W-${Date.now().toString(36).toUpperCase()}`;
}

/** Letters of any Indian script, spaces, dots and hyphens; 2 to 80 characters. */
export function nameProblem(value: string): "name" | "name_letters" | null {
  const name = value.trim();
  if (!name) return "name";
  if (name.length < 2 || name.length > 80 || !/^[\p{L}\p{M}][\p{L}\p{M} .'-]*$/u.test(name)) return "name_letters";
  return null;
}

/** Optional phone: 10 digits starting 6-9 once spaces and +91 are removed. */
export function phoneProblem(value: string): "phone" | null {
  if (!value.trim()) return null;
  return /^[6-9]\d{9}$/.test(normalizeLoginId(value)) ? null : "phone";
}

/** Optional ABHA: 14 digits; spaces and hyphens are allowed. */
export function abhaProblem(value: string): "abha" | null {
  const digits = value.replace(/[\s-]/g, "");
  return !digits || /^\d{14}$/.test(digits) ? null : "abha";
}

/** Age in whole years on the given day; null for an empty or future date. */
export function ageYears(dob: string, today: string): number | null {
  if (!/^\d{4}-\d{2}-\d{2}$/.test(dob) || dob > today) return null;
  return Math.floor(ageInMonths(dob, today) / 12);
}

/** Allowed age for each group: pregnant and lactating 15-49, adolescent girls 10-19. */
export function ageProblem(category: WomanCategory, dob: string, today: string): string | null {
  const years = ageYears(dob, today);
  if (years === null) return "date";
  if (category === "adolescent") return years >= 10 && years <= 19 ? null : "age_adolescent";
  return years >= 15 && years <= 49 ? null : "age_mother";
}
