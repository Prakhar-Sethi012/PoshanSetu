/**
 * Stateful in-memory (plus session-persisted fallback) portal store for ASHA & PHC Doctor workflows.
 *
 * Notice how this cleanly complements the core backend endpoints (`/cases`, `/handovers`, `/clinical`,
 * `/consent`, `/measurements`, `/analytics`):
 * - Core clinical status transitions, arrival verification, discharge + Day 15/30/45/60 cascade,
 *   ration co-sign, consent checks, and risk evaluations always hit real endpoints first.
 * - Clinical portal metadata not yet stored in backend columns (CMAM regimen, ANC IV-Iron/transfusion/FRU,
 *   counter-referral notes, HBNC day checks, escort barriers, VHSND mobilization, new case flags, and
 *   non-overwriting community MUAC screening) persists here reactively across route changes during the session.
 */

import { useSyncExternalStore } from "react";
import { readJson, writeJson } from "../../core/storage";

const VHSND_STORAGE_KEY = "ps:shared:vhsnd-mobilized";

export type EscortStatus = "PENDING" | "ACCOMPANIED" | "DELAYED";

export type EscortBarrierReason =
  | "TRANSPORT_UNAVAILABLE"
  | "FAMILY_WAGE_WORK"
  | "REFUSAL_HESITATION"
  | "OTHER";

export interface EscortTrackingRecord {
  case_id: string;
  status: EscortStatus;
  barrier_reason?: EscortBarrierReason;
  notes?: string;
  updated_at: string;
}

export interface CounterReferralNote {
  case_id: string;
  pseudonym_id: string;
  discharge_weight_kg: number;
  target_weight_kg: number | null;
  feeding_instructions: string;
  care_note: string;
  signed_by: string;
  signed_at: string;
}

export type ComplicationKey =
  | "ACUTE_INFECTION"
  | "DEHYDRATION"
  | "HYPOTHERMIA"
  | "SEVERE_ANAEMIA";

export interface DoctorTriageRecord {
  case_id: string;
  pseudonym_id: string;
  complications: ComplicationKey[];
  oedema_grade: "NONE" | "+" | "++" | "+++";
  appetite_test: "PASS" | "FAIL";
  current_weight_kg: number;
  disposition: "OUTPATIENT_CMAM" | "INPATIENT_NRC";
  cmam_dosage?: string;
  cmam_protocol?: string;
  followup_date?: string;
  nrc_facility?: string;
  admission_date?: string;
  triaged_by: string;
  triaged_at: string;
}

export interface MaternalAncAlertRecord {
  anc_id: string;
  pseudonym_id: string;
  mother_name: string;
  awc_id: string;
  gestational_weeks: number;
  hb_g_dl: number;
  bp_mmhg: string;
  hypertension: boolean;
  risk_summary: string;
  status: "REFERRED" | "UNDER_STABILIZATION" | "STABILIZED" | "FRU_REFERRED" | "CLEARED";
  actions_taken: Array<{
    action: "IV_IRON_SUCROSE" | "BLOOD_TRANSFUSION" | "FRU_REFERRAL" | "CLINICAL_CLEARANCE";
    note: string;
    at: string;
    by: string;
  }>;
  clearance_note?: string;
  updated_at: string;
}

export interface AshaScheduledVisit {
  visit_id: string;
  kind: "HBNC" | "HIGH_RISK_ANC";
  pseudonym_id: string;
  beneficiary_name: string;
  mother_name: string | null;
  awc_id: string;
  due_date: string;
  hbnc_day?: 1 | 3 | 7 | 14 | 21 | 28 | 42;
  birth_weight_kg?: number;
  is_lbw?: boolean;
  hb_g_dl?: number;
  hypertension?: boolean;
  status: "DUE" | "COMPLETED" | "REFERRED_PHC";
  visit_log?: {
    visit_date: string;
    weight_kg: number | null;
    temperature_c: number | null;
    breastfeeding_ok: boolean;
    cord_care_ok: boolean;
    danger_signs: string[];
    pnc_danger_signs: string[];
    ifa_adherence: "REGULAR" | "MISSED" | "NOT_STARTED";
    urgent_phc_referred: boolean;
    logged_at: string;
  };
}

export interface VhsndDueItem {
  id: string;
  pseudonym_id: string;
  name: string;
  mother_name: string;
  awc_id: string;
  category: "MISSED_VACCINE" | "OVERDUE_WEIGHING" | "ANC_CHECK";
  detail: string;
  due_date: string;
  mobilized: boolean;
}

export interface AwwNewCaseFlag {
  flag_id: string;
  kind: "NEW_PREGNANCY" | "HOME_BIRTH";
  mother_name: string;
  guardian_name: string;
  village: string;
  event_date: string;
  birth_weight_kg: number | null;
  notes: string;
  urgent: boolean;
  flagged_by: string;
  created_at: string;
}

export interface CommunityMuacRecord {
  screening_id: string;
  pseudonym_id: string;
  child_name: string;
  muac_cm: number;
  band: "RED" | "AMBER" | "GREEN";
  urgent_aww_flag_raised: boolean;
  screened_by: string;
  screened_at: string;
}

export interface PortalSessionState {
  escorts: Record<string, EscortTrackingRecord>;
  counterReferrals: Record<string, CounterReferralNote>;
  triages: Record<string, DoctorTriageRecord>;
  ancAlerts: MaternalAncAlertRecord[];
  ashaVisits: AshaScheduledVisit[];
  vhsndDue: VhsndDueItem[];
  awwFlags: AwwNewCaseFlag[];
  muacScreenings: CommunityMuacRecord[];
}

function createInitialState(): PortalSessionState {
  const savedMobilized = readJson<Record<string, boolean>>(VHSND_STORAGE_KEY, {});
  const initial: PortalSessionState = {
    escorts: {
      "CASE-GDC-001": {
        case_id: "CASE-GDC-001",
        status: "PENDING",
        updated_at: "2026-11-28T10:00:00Z",
      },
    },
    counterReferrals: {
      "CASE-HOOK-NRC-DISCHARGE-001": {
        case_id: "CASE-HOOK-NRC-DISCHARGE-001",
        pseudonym_id: "PS-GDC-309D4E",
        discharge_weight_kg: 7.1,
        target_weight_kg: 7.4,
        feeding_instructions: "Energy-dense home food 5x/day + F-100 catch-up feeding.",
        care_note: "Monitor weight every 15 days; return immediately if fever or appetite drops.",
        signed_by: "Dr. Anil Kumre",
        signed_at: "2026-11-28T08:00:00Z",
      },
    },
    triages: {},
    ancAlerts: [
      {
        anc_id: "ANC-GDC-001",
        pseudonym_id: "PS-GDC-900MMM",
        mother_name: "Sunita Atram",
        awc_id: "AWC-GDC-001",
        gestational_weeks: 30,
        hb_g_dl: 6.2,
        bp_mmhg: "154/98",
        hypertension: true,
        risk_summary: "Hb 6.2 g/dL (<7) · Severe hypertension",
        status: "REFERRED",
        actions_taken: [],
        updated_at: "2026-11-28T09:10:00Z",
      },
      {
        anc_id: "ANC-GDC-002",
        pseudonym_id: "PS-GDC-901KKM",
        mother_name: "Kavita Uikey",
        awc_id: "AWC-GDC-002",
        gestational_weeks: 28,
        hb_g_dl: 6.7,
        bp_mmhg: "126/82",
        hypertension: false,
        risk_summary: "Hb 6.7 g/dL (<7) · Poor gestational weight gain",
        status: "UNDER_STABILIZATION",
        actions_taken: [
          {
            action: "IV_IRON_SUCROSE",
            note: "Dose 1 IV Iron Sucrose 200mg administered safely",
            at: "2026-11-28T08:30:00Z",
            by: "Dr. Anil Kumre",
          },
        ],
        updated_at: "2026-11-28T08:30:00Z",
      },
    ],
    ashaVisits: [
      {
        visit_id: "HBNC-GDC-001",
        kind: "HBNC",
        pseudonym_id: "PS-GDC-412F9A",
        beneficiary_name: "Ananya Gedam",
        mother_name: "Savita Gedam",
        awc_id: "AWC-GDC-002",
        due_date: "2026-12-05",
        hbnc_day: 3,
        birth_weight_kg: 1.9,
        is_lbw: true,
        status: "DUE",
      },
      {
        visit_id: "HBNC-GDC-002",
        kind: "HBNC",
        pseudonym_id: "PS-GDC-NB02",
        beneficiary_name: "Rohan Madavi",
        mother_name: "Poonam Madavi",
        awc_id: "AWC-GDC-001",
        due_date: "2026-12-05",
        hbnc_day: 7,
        birth_weight_kg: 2.8,
        is_lbw: false,
        status: "DUE",
      },
      {
        visit_id: "ANC-VISIT-001",
        kind: "HIGH_RISK_ANC",
        pseudonym_id: "PS-GDC-900MMM",
        beneficiary_name: "Sunita Atram",
        mother_name: "Sunita Atram",
        awc_id: "AWC-GDC-001",
        due_date: "2026-12-05",
        hb_g_dl: 6.2,
        hypertension: true,
        status: "DUE",
      },
    ],
    vhsndDue: [
      {
        id: "VHSND-001",
        pseudonym_id: "PS-GDC-515A1C",
        name: "Om Kumre",
        mother_name: "Rekha Kumre",
        awc_id: "AWC-GDC-001",
        category: "OVERDUE_WEIGHING",
        detail: "Monthly growth check overdue by 18 days",
        due_date: "2026-12-05",
        mobilized: false,
      },
      {
        id: "VHSND-002",
        pseudonym_id: "PS-GDC-717C3E",
        name: "Dev Uikey",
        mother_name: "Savita Uikey",
        awc_id: "AWC-GDC-001",
        category: "MISSED_VACCINE",
        detail: "Pentavalent-3 + Rotavirus-3 due",
        due_date: "2026-12-05",
        mobilized: false,
      },
      {
        id: "VHSND-003",
        pseudonym_id: "PS-GDC-901KKM",
        name: "Kavita Uikey",
        mother_name: "Kavita Uikey",
        awc_id: "AWC-GDC-002",
        category: "ANC_CHECK",
        detail: "Td-2 + Hb repeat due at VHSND",
        due_date: "2026-12-05",
        mobilized: false,
      },
    ],
    awwFlags: [],
    muacScreenings: [],
  };
  return {
    ...initial,
    vhsndDue: initial.vhsndDue.map((row) =>
      row.id in savedMobilized ? { ...row, mobilized: Boolean(savedMobilized[row.id]) } : row,
    ),
  };
}

let state: PortalSessionState = createInitialState();
const listeners = new Set<() => void>();

function notify() {
  for (const fn of listeners) fn();
}

export function getPortalState(): PortalSessionState {
  return state;
}

export function subscribePortalState(fn: () => void): () => void {
  listeners.add(fn);
  return () => listeners.delete(fn);
}

export function usePortalState(): PortalSessionState {
  return useSyncExternalStore(subscribePortalState, getPortalState, getPortalState);
}

export function resetPortalState(): void {
  state = createInitialState();
  notify();
}

export function updateEscortTracking(record: EscortTrackingRecord): void {
  state = {
    ...state,
    escorts: { ...state.escorts, [record.case_id]: record },
  };
  notify();
}

export function saveCounterReferralNote(note: CounterReferralNote): void {
  state = {
    ...state,
    counterReferrals: { ...state.counterReferrals, [note.case_id]: note },
  };
  notify();
}

export function saveDoctorTriage(record: DoctorTriageRecord): void {
  state = {
    ...state,
    triages: { ...state.triages, [record.case_id]: record },
  };
  notify();
}

export function updateAncAlert(
  ancId: string,
  action: "IV_IRON_SUCROSE" | "BLOOD_TRANSFUSION" | "FRU_REFERRAL" | "CLINICAL_CLEARANCE",
  note: string,
  clearanceStatus: MaternalAncAlertRecord["status"],
  doctorName: string,
  vitals?: { hb_g_dl?: number | null; bp_mmhg?: string | null },
): void {
  const now = new Date().toISOString();
  const bpMatch = vitals?.bp_mmhg ? /^(\d{2,3})\/(\d{2,3})$/.exec(vitals.bp_mmhg) : null;
  const bpHypertensive = bpMatch
    ? Number(bpMatch[1]) >= 140 || Number(bpMatch[2]) >= 90
    : undefined;
  state = {
    ...state,
    ancAlerts: state.ancAlerts.map((item) =>
      item.anc_id === ancId
        ? {
            ...item,
            status: clearanceStatus,
            clearance_note: note || item.clearance_note,
            ...(vitals?.hb_g_dl != null ? { hb_g_dl: vitals.hb_g_dl } : {}),
            ...(vitals?.bp_mmhg ? { bp_mmhg: vitals.bp_mmhg } : {}),
            ...(clearanceStatus === "CLEARED"
              ? { hypertension: false }
              : bpHypertensive !== undefined
                ? { hypertension: bpHypertensive }
                : {}),
            updated_at: now,
            actions_taken: [{ action, note, at: now, by: doctorName }, ...item.actions_taken],
          }
        : item,
    ),
  };
  notify();
}

export function completeAshaVisit(
  visitId: string,
  log: NonNullable<AshaScheduledVisit["visit_log"]>,
): void {
  state = {
    ...state,
    ashaVisits: state.ashaVisits.map((visit) =>
      visit.visit_id === visitId
        ? {
            ...visit,
            status: log.urgent_phc_referred ? "REFERRED_PHC" : "COMPLETED",
            visit_log: log,
          }
        : visit,
    ),
  };
  if (log.urgent_phc_referred) {
    const visit = state.ashaVisits.find((v) => v.visit_id === visitId);
    if (visit?.kind === "HIGH_RISK_ANC") {
      const existing = state.ancAlerts.some((a) => a.pseudonym_id === visit.pseudonym_id);
      if (!existing) {
        state = {
          ...state,
          ancAlerts: [
            {
              anc_id: `ANC-${Date.now().toString(36).toUpperCase()}`,
              pseudonym_id: visit.pseudonym_id,
              mother_name: visit.beneficiary_name,
              awc_id: visit.awc_id,
              gestational_weeks: 32,
              hb_g_dl: visit.hb_g_dl ?? 6.8,
              bp_mmhg: visit.hypertension ? "150/96" : "120/80",
              hypertension: Boolean(visit.hypertension),
              risk_summary: "Urgent ASHA home-visit referral",
              status: "REFERRED",
              actions_taken: [],
              updated_at: log.logged_at,
            },
            ...state.ancAlerts,
          ],
        };
      }
    }
  }
  notify();
}

export function toggleVhsndMobilized(id: string, explicitValue?: boolean): void {
  const nextDue = state.vhsndDue.map((row) =>
    row.id === id
      ? { ...row, mobilized: explicitValue !== undefined ? explicitValue : !row.mobilized }
      : row,
  );
  const stored = readJson<Record<string, boolean>>(VHSND_STORAGE_KEY, {});
  const target = nextDue.find((row) => row.id === id);
  const nextValue = explicitValue !== undefined ? explicitValue : target ? target.mobilized : !stored[id];
  writeJson(VHSND_STORAGE_KEY, { ...stored, [id]: nextValue });
  state = {
    ...state,
    vhsndDue: nextDue,
  };
  notify();
}

export function getStoredVhsndMobilizedMap(): Record<string, boolean> {
  return readJson<Record<string, boolean>>(VHSND_STORAGE_KEY, {});
}

export function addAwwNewCaseFlag(item: Omit<AwwNewCaseFlag, "flag_id" | "created_at">): AwwNewCaseFlag {
  const created: AwwNewCaseFlag = {
    ...item,
    flag_id: `FLG-${Date.now().toString(36).toUpperCase()}`,
    created_at: new Date().toISOString(),
  };
  state = {
    ...state,
    awwFlags: [created, ...state.awwFlags],
  };
  notify();
  return created;
}

export function addCommunityMuac(
  entry: Omit<CommunityMuacRecord, "screening_id" | "band" | "urgent_aww_flag_raised" | "screened_at">,
): CommunityMuacRecord {
  const band: CommunityMuacRecord["band"] =
    entry.muac_cm < 11.5 ? "RED" : entry.muac_cm <= 12.5 ? "AMBER" : "GREEN";
  const record: CommunityMuacRecord = {
    ...entry,
    screening_id: `MUAC-${Date.now().toString(36).toUpperCase()}`,
    band,
    urgent_aww_flag_raised: band === "RED",
    screened_at: new Date().toISOString(),
  };
  state = {
    ...state,
    muacScreenings: [record, ...state.muacScreenings],
  };
  notify();
  return record;
}
