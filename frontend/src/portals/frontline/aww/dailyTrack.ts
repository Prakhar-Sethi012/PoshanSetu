export type TrackKind = "attendance" | "snack" | "meal";
export type Mark = "yes" | "no";
export type DayRecord = Record<TrackKind, Record<string, Mark>>;

export const TRACK_KINDS: TrackKind[] = ["attendance", "snack", "meal"];

export const EMPTY_DAY: DayRecord = { attendance: {}, snack: {}, meal: {} };

export interface DemoChild {
  id: string;
  name: string;
  age: number;
  sam?: boolean;
}

/** Demo children: the backend has no class list or attendance endpoint. */
export const DEMO_CHILDREN: DemoChild[] = (
  "Aarav M.,Riya K.,Kiran A.,Pooja D.,Rohan T.,Meera S.,Ananya G.,Vihaan P.,Isha W.,Arjun N.," +
  "Sara B.,Dev U.,Tara M.,Om K.,Nisha A.,Yash D.,Lata T.,Raju S.,Gauri G.,Sahil P.,Mina W.," +
  "Amit N.,Rupa B.,Jay U.,Kavya M.,Neel K.,Sonu A.,Asha D."
)
  .split(",")
  .map((name, index) => ({
    id: `demo-${index + 1}`,
    name,
    age: 3 + (index % 3),
    sam: index === 2,
  }));

export function dayKey(date: string): string {
  return `daily:${date}`;
}

export function setMark(day: DayRecord, kind: TrackKind, id: string, mark: Mark): DayRecord {
  const marks = { ...day[kind] };
  if (marks[id] === mark) delete marks[id]; // Tapping the same button again clears a mistake.
  else marks[id] = mark;
  return { ...day, [kind]: marks };
}

export function markAll(day: DayRecord, kind: TrackKind, ids: string[]): DayRecord {
  return { ...day, [kind]: Object.fromEntries(ids.map((id) => [id, "yes" as Mark])) };
}

export function summarize(day: DayRecord, kind: TrackKind, ids: string[]) {
  const marks = ids.map((id) => day[kind][id]);
  const yes = marks.filter((mark) => mark === "yes").length;
  const no = marks.filter((mark) => mark === "no").length;
  return { yes, no, left: ids.length - yes - no, total: ids.length };
}
