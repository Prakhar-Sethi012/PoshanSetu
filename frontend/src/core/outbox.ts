import { apiClient, ApiError } from "../api/client";
import type { OutboxBatchResponse } from "../api/types";
import { readJson, scopedKey, writeJson } from "./storage";

export type OutboxType =
  | "CONSENT_OFFLINE_WITNESS"
  | "HANDOVER_OFFLINE_CONFIRM"
  | "MEASUREMENT_REMEASURE"
  | "CASE_CLOSURE_PROOF";

export type OutboxState = "waiting" | "sent" | "already" | "problem";

export interface OutboxItem {
  client_event_id: string;
  event_type: OutboxType;
  captured_at_device_utc: string;
  payload: Record<string, unknown>;
  label: string;
  state: OutboxState;
}

type Owner = { role: string; user_id: string };

const KEEP_FINISHED = 20;

/** crypto.randomUUID needs HTTPS; phones on a local test network do not have it. */
export function newEventId(): string {
  const bytes = crypto.getRandomValues(new Uint8Array(16));
  bytes[6] = (bytes[6] & 0x0f) | 0x40;
  bytes[8] = (bytes[8] & 0x3f) | 0x80;
  const hex = Array.from(bytes, (byte) => byte.toString(16).padStart(2, "0")).join("");
  return `${hex.slice(0, 8)}-${hex.slice(8, 12)}-${hex.slice(12, 16)}-${hex.slice(16, 20)}-${hex.slice(20)}`;
}

export function readOutbox(owner: Owner): OutboxItem[] {
  return readJson<OutboxItem[]>(scopedKey(owner, "outbox"), []);
}

function store(owner: Owner, items: OutboxItem[]): boolean {
  const open = items.filter((item) => item.state === "waiting" || item.state === "problem");
  const done = items.filter((item) => item.state === "sent" || item.state === "already");
  return writeJson(scopedKey(owner, "outbox"), [...open, ...done.slice(-KEEP_FINISHED)]);
}

/** False when the phone could not keep the record, so the caller must not say it is safe. */
export function enqueue(owner: Owner, item: Omit<OutboxItem, "state">): boolean {
  return store(owner, [...readOutbox(owner), { ...item, state: "waiting" }]);
}

function finish(owner: Owner, id: string, state: OutboxState): void {
  store(
    owner,
    readOutbox(owner).map((item) =>
      // Health details are dropped from the phone once the server has them.
      item.client_event_id === id
        ? { ...item, state, payload: state === "problem" ? item.payload : {} }
        : item,
    ),
  );
}

let flushing: Promise<void> | null = null;

/** Sends in order, one by one, so one rejected record cannot block the others. */
export function flushOutbox(owner: Owner, retryProblems = false): Promise<void> {
  flushing ??= (async () => {
    const queue = readOutbox(owner).filter(
      (item) => item.state === "waiting" || (retryProblems && item.state === "problem"),
    );
    for (const item of queue) {
      const { client_event_id, event_type, captured_at_device_utc, payload } = item;
      try {
        const response = await apiClient.post<OutboxBatchResponse>("/api/v1/sync/outbox", {
          events: [{ client_event_id, event_type, captured_at_device_utc, payload }],
        });
        const result =
          response.results.find((entry) => entry.client_event_id === client_event_id) ??
          (apiClient.getMode() === "mock" ? { status: "APPLIED" as const } : undefined);
        if (!result) continue; // No answer for this record: keep it waiting.
        const states = { APPLIED: "sent", DUPLICATE_SKIPPED: "already", CONFLICT: "problem" } as const;
        finish(owner, client_event_id, states[result.status]);
      } catch (error) {
        const rejected = error instanceof ApiError && [403, 409, 422].includes(error.status);
        if (!rejected) return; // No server or signed out: try again later.
        finish(owner, client_event_id, "problem");
      }
    }
  })().finally(() => {
    flushing = null;
  });
  return flushing;
}

/** Keeps the record on the phone first, then tries to send it. Null means it could not be kept. */
export async function saveEvent(
  owner: Owner,
  event_type: OutboxType,
  payload: Record<string, unknown>,
  label: string,
): Promise<OutboxState | null> {
  const client_event_id = newEventId();
  const captured_at_device_utc = new Date().toISOString();
  if (!enqueue(owner, { client_event_id, event_type, captured_at_device_utc, payload, label })) {
    return null;
  }
  await flushOutbox(owner);
  // A flush that was already running may have started before this record was added.
  if (stateOf(owner, client_event_id) === "waiting") await flushOutbox(owner);
  return stateOf(owner, client_event_id) ?? "waiting";
}

function stateOf(owner: Owner, id: string): OutboxState | undefined {
  return readOutbox(owner).find((item) => item.client_event_id === id)?.state;
}
