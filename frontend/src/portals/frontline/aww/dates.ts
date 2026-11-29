/** Dates are local calendar days ("YYYY-MM-DD"); UTC would change the day at night in India. */
export function toDateKey(date: Date): string {
  const month = String(date.getMonth() + 1).padStart(2, "0");
  const day = String(date.getDate()).padStart(2, "0");
  return `${date.getFullYear()}-${month}-${day}`;
}

export function fromDateKey(key: string): Date {
  const [year, month, day] = key.split("-").map(Number);
  return new Date(year, month - 1, day);
}

export function shiftDay(key: string, days: number): string {
  const date = fromDateKey(key);
  date.setDate(date.getDate() + days);
  return toDateKey(date);
}

/** Completed months between birth and the given day; negative for a future birth date. */
export function ageInMonths(dobKey: string, onKey: string): number {
  const dob = fromDateKey(dobKey);
  const on = fromDateKey(onKey);
  const months = (on.getFullYear() - dob.getFullYear()) * 12 + on.getMonth() - dob.getMonth();
  return on.getDate() < dob.getDate() ? months - 1 : months;
}

export type ChildCategory = "infant" | "toddler" | "preschool";

export function childCategory(dobKey: string, onKey: string): ChildCategory | null {
  if (!/^\d{4}-\d{2}-\d{2}$/.test(dobKey) || dobKey > onKey) return null;
  const months = ageInMonths(dobKey, onKey);
  if (months < 6) return "infant";
  if (months < 36) return "toddler";
  return months < 72 ? "preschool" : null;
}
