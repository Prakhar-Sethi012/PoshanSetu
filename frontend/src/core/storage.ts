/** localStorage wrapper that never throws (private windows, blocked or full storage). */
export function readJson<T>(key: string, fallback: T): T {
  try {
    const raw = localStorage.getItem(key);
    return raw === null ? fallback : (JSON.parse(raw) as T);
  } catch {
    return fallback;
  }
}

/** Returns false when the value could not be saved, so callers never claim a save that failed. */
export function writeJson(key: string, value: unknown): boolean {
  try {
    localStorage.setItem(key, JSON.stringify(value));
    return true;
  } catch {
    return false;
  }
}

export function removeKey(key: string): void {
  try {
    localStorage.removeItem(key);
  } catch {
    // Nothing to remove when storage is unavailable.
  }
}

/** Role-clean cache: one user's records are never readable under another role or user. */
export function scopedKey(principal: { role: string; user_id: string }, name: string): string {
  return `ps:${principal.role}:${principal.user_id}:${name}`;
}
