/** Phone numbers lose spaces and +91; user IDs such as "aww-gdc-001" are only trimmed. */
export function normalizeLoginId(raw: string): string {
  const trimmed = raw.trim();
  const compact = trimmed.replace(/[\s-]/g, "");
  return /^(\+?91)?\d{10}$/.test(compact) ? compact.slice(-10) : trimmed;
}

/** The backend accepts exactly four digits. */
export function isMpin(value: string): boolean {
  return /^\d{4}$/.test(value);
}

export function isPhone(value: string): boolean {
  return /^\d{10}$/.test(normalizeLoginId(value));
}
