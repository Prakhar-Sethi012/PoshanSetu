import { readJson, writeJson } from "../../../core/storage";

/** The first five problem guides for the Anganwadi worker. */
export const GUIDES = ["sam", "mam", "falter", "lbw", "diarrhoea"] as const;
export type GuideId = (typeof GUIDES)[number];

/** Card colours for each guide. */
export const GUIDE_TONE: Record<GuideId, string> = {
  sam: "bg-[#FDECEC] text-[#B42318]",
  mam: "bg-[#FEF4E6] text-[#B45309]",
  falter: "bg-[#EEF2FF] text-[#4338CA]",
  lbw: "bg-[#FCE7F3] text-[#BE185D]",
  diarrhoea: "bg-[#E6F7F8] text-[#0B7F8A]",
};

/** Days until the next home visit for each problem. */
export const GUIDE_GAP_DAYS: Record<GuideId, number> = { sam: 7, mam: 14, falter: 14, lbw: 7, diarrhoea: 2 };

/** Number of animation parts per guide (each part has its own picture and spoken line). */
export const SCENES = 4;

export function isGuide(value: string): value is GuideId {
  return (GUIDES as readonly string[]).includes(value);
}

/** Which guide fits a case flag, if any. */
export function guideForFlag(flag: string | null | undefined): GuideId | null {
  if (!flag) return null;
  if (flag.startsWith("SAM")) return "sam";
  if (flag === "MAM" || flag === "STAGNANT_MAM" || flag === "MUW" || flag === "SUW") return "mam";
  if (flag === "FALTERING_WEIGHT_2M" || flag === "ACUTE_WHZ_DROP") return "falter";
  if (flag.startsWith("DAY1_")) return "lbw";
  return null;
}

export type FollowUp = "better" | "same" | "worse";

export interface GuideRecord {
  done: number[];
  followUp: FollowUp | null;
  at: string;
}

const key = (id: GuideId, caseId: string) => `ps:guide:${caseId || "general"}:${id}`;

export function readGuide(id: GuideId, caseId: string): GuideRecord {
  return readJson<GuideRecord>(key(id, caseId), { done: [], followUp: null, at: "" });
}

export function saveGuide(id: GuideId, caseId: string, record: GuideRecord): boolean {
  return writeJson(key(id, caseId), record);
}
