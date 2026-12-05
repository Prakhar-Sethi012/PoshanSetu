import { useState } from "react";
import { readJson, writeJson } from "../../core/storage";

/** Family records kept on this phone: e-KYC, face photo, nominee and grievance tickets. */
export interface FamilyKyc {
  idLast4: string;
  verified: boolean;
  faceAt: string | null;
  nominee: { name: string; phone: string; relation: number } | null;
}

export interface Ticket {
  id: string;
  category: string;
  text: string;
  at: string;
  sms: boolean;
}

const KYC = "ps:family-kyc";
const TICKETS = "ps:family-tickets";
const START: FamilyKyc = { idLast4: "4821", verified: false, faceAt: null, nominee: null };

/** Phone numbers used by the call buttons. */
export const ASHA_PHONE = "+919876500011";
export const SUPERVISOR_PHONE = "+919876500021";
/** The sample OTP shown on screen, since no SMS is sent from this phone. */
export const SAMPLE_OTP = "123456";

export function useFamilyKyc(): [FamilyKyc, (change: Partial<FamilyKyc>) => void] {
  const [kyc, setKyc] = useState<FamilyKyc>(() => ({ ...START, ...readJson<Partial<FamilyKyc>>(KYC, {}) }));
  const update = (change: Partial<FamilyKyc>) => {
    const next = { ...kyc, ...change };
    writeJson(KYC, next);
    setKyc(next);
  };
  return [kyc, update];
}

export function readTickets(): Ticket[] {
  return readJson<Ticket[]>(TICKETS, []);
}

export function addTicket(ticket: Ticket): boolean {
  return writeJson(TICKETS, [ticket, ...readTickets()].slice(0, 50));
}

export function callPhone(phone: string) {
  window.location.href = `tel:${phone}`;
}

/** The categories a family member can be in; each shows its own services on the dashboard. */
export type MemberCategory = "pregnant" | "lactating" | "infant" | "toddler" | "preschool" | "adolescent";

/** A dated step (checkup, vaccine, visit): days from today, minus is past. */
export interface Step {
  name: string;
  days: number;
  done: boolean;
}

export interface FamilyMember {
  pid: string;
  name: string;
  category: MemberCategory;
  /** Age or stage shown under the name, already worded. */
  stage: string;
  thr?: { packets: number; received: boolean; receivedDays: number; nextDays: number; untilDays?: number };
  pregnancy?: { weeks: number; eddDays: number; weightGainKg: number; hb: number; anc: Step[] };
  birth?: { baby: string; bornDays: number; weightKg: number; place: string; type: string };
  vaccines?: Step[];
  visits?: Step[];
  growth?: { weightKg: number; heightCm: number; status: "normal" | "mam" | "sam"; measuredDays: number; bmi?: number };
  ifa?: { given: number; due: number; lastDays: number };
  meals?: { hcm: number; snacks: number; present: number; days: number; week: boolean[] };
}

/** Up to five members can be linked to one Aadhaar. */
export const MAX_MEMBERS = 5;

/** The sample family: one of each kind of member, linked to the same Aadhaar. */
export const FAMILY_MEMBERS: FamilyMember[] = [
  {
    pid: "PS-GDC-PW0451",
    name: "Sunita Madavi",
    category: "pregnant",
    stage: "24",
    thr: { packets: 2, received: true, receivedDays: -4, nextDays: 26 },
    pregnancy: {
      weeks: 24,
      eddDays: 112,
      weightGainKg: 5.2,
      hb: 10.4,
      anc: [
        { name: "ANC 1", days: -110, done: true },
        { name: "ANC 2", days: -52, done: true },
        { name: "ANC 3", days: 9, done: false },
        { name: "ANC 4", days: 60, done: false },
      ],
    },
  },
  {
    pid: "PS-GDC-LM0287",
    name: "Rekha Madavi",
    category: "lactating",
    stage: "Anvi",
    thr: { packets: 2, received: false, receivedDays: -33, nextDays: 2, untilDays: 88 },
    birth: { baby: "Anvi", bornDays: -94, weightKg: 2.9, place: "PHC Aheri", type: "normal" },
    vaccines: [
      { name: "BCG, OPV-0, Hep-B", days: -94, done: true },
      { name: "Penta-1, OPV-1, Rota-1", days: -52, done: true },
      { name: "Penta-2, OPV-2, Rota-2", days: -24, done: true },
      { name: "Penta-3, OPV-3, Rota-3, IPV", days: 4, done: false },
    ],
    visits: [
      { name: "Day 3", days: -91, done: true },
      { name: "Day 7", days: -87, done: true },
      { name: "Day 42", days: -52, done: true },
      { name: "Month 3", days: -2, done: true },
      { name: "Month 6", days: 88, done: false },
    ],
  },
  {
    pid: "PS-GDC-104A2B",
    name: "Kiran Madavi",
    category: "toddler",
    stage: "2y 4m",
    thr: { packets: 2, received: true, receivedDays: -3, nextDays: 27 },
    growth: { weightKg: 11.4, heightCm: 84.5, status: "normal", measuredDays: -6 },
    vaccines: [
      { name: "MR-2, DPT booster", days: -280, done: true },
      { name: "Vitamin A (dose 4)", days: -25, done: true },
      { name: "Deworming", days: 12, done: false },
      { name: "Vitamin A (dose 5)", days: 155, done: false },
    ],
  },
  {
    pid: "PS-GDC-818D4F",
    name: "Aarav Madavi",
    category: "preschool",
    stage: "4y 2m",
    growth: { weightKg: 14.1, heightCm: 99.8, status: "mam", measuredDays: -6 },
    meals: { hcm: 19, snacks: 20, present: 20, days: 22, week: [true, true, false, true, true, true] },
  },
  {
    pid: "PS-GDC-AG0119",
    name: "Pooja Madavi",
    category: "adolescent",
    stage: "14y",
    thr: { packets: 1, received: true, receivedDays: -8, nextDays: 22 },
    growth: { weightKg: 39.5, heightCm: 151, status: "normal", measuredDays: -20, bmi: 17.3 },
    ifa: { given: 3, due: 4, lastDays: -2 },
  },
];

export function findMember(pid: string | null): FamilyMember {
  return FAMILY_MEMBERS.find((item) => item.pid === pid) ?? FAMILY_MEMBERS[0];
}

/** A date some days from today, as an ISO string for the date formatter. */
export function daysFromToday(days: number): string {
  return new Date(Date.now() + days * 86_400_000).toISOString();
}

/** Which SMS messages the family wants. */
export type SmsPrefs = { grievance: boolean; ration: boolean; vaccine: boolean; checkup: boolean };
const SMS = "ps:family-sms";
export function readSmsPrefs(): SmsPrefs {
  return { grievance: true, ration: true, vaccine: true, checkup: false, ...readJson<Partial<SmsPrefs>>(SMS, {}) };
}
export function saveSmsPrefs(prefs: SmsPrefs): boolean {
  return writeJson(SMS, prefs);
}
