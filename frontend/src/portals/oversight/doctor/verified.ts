/**
 * Cases whose referral slip the doctor verified on this phone. Triage opens only after the slip
 * is verified, even when the server is slow to show the "arrived" status.
 */
const KEY = "ps:doctor-verified";

function read(): string[] {
  try {
    return JSON.parse(sessionStorage.getItem(KEY) ?? "[]") as string[];
  } catch {
    return [];
  }
}

export function markArrivalVerified(caseId: string): void {
  try {
    sessionStorage.setItem(KEY, JSON.stringify([...new Set([...read(), caseId])]));
  } catch {
    // Storage blocked: the server status still decides.
  }
}

export function isArrivalVerified(caseId: string): boolean {
  return read().includes(caseId);
}

/** Statuses that mean the child already arrived at the PHC (or was triaged later). */
export function statusShowsArrival(status: string): boolean {
  return (
    status === "ARRIVED_VERIFIED" ||
    status === "IN_NRC_CARE" ||
    status === "IN_FOLLOWUP" ||
    status === "POST_DISCHARGE_FOLLOWUP" ||
    status.startsWith("CLOSED_")
  );
}
