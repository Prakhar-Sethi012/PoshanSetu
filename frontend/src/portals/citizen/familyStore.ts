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

/** The detail pages of the family dashboard (Stitch "Changes 2.0"). */
export type ServicePage =
  | "thr"
  | "pregnancy"
  | "anc"
  | "growth"
  | "meals"
  | "delivery"
  | "birth"
  | "visits"
  | "vaccines"
  | "ifa";

export type Tone = "ok" | "warn" | "bad";

/** A dated row in a history list: days from today (minus is past). */
export interface DatedRow {
  title: string;
  days: number;
  sub?: string;
  pill: string;
  tone: Tone;
}

export interface FamilyMember {
  pid: string;
  name: string;
  category: MemberCategory;
  /** Material icon and tile colours used for this member everywhere. */
  icon: string;
  tile: string;
  /** Short line under the name in the member strip and hero card. */
  strip: string;
  hero: string;
  kpis: Array<{ label: string; value?: string; sub: string; pct?: number; pill?: string }>;
  rows: Array<{ page: ServicePage; icon: string; tile: string; label: string; pill?: string; tone?: Tone }>;
  thr?: { packets: string; item: string; ready: boolean; nextDays: number; history: Array<{ monthsAgo: number; packets: string }> };
  pregnancy?: { eddDays: number; month: string; gain: string; hb: string; hbTag: string; history: Array<{ days: number; text: string }> };
  anc?: { next: string; dueDays: number; history: DatedRow[] };
  growth?: { banner: string; latestDays: number; weight: string; height: string; third: [string, string]; history: Array<{ days: number; text: string; pill: string }> };
  meals?: { today: string; days: string; pct: string; history: Array<{ days: number; sub: string; present: boolean }> };
  delivery?: { deliveredDays: number; month: string; untilDays: number; history: DatedRow[] };
  birth?: { name: string; age: string; bornDays: number; weight: string; gender: string; place: string };
  visits?: { next: string; dueDays: number; kind: string; history: DatedRow[] };
  vaccines?: { who: string; next: string; dueDays: number; history: DatedRow[] };
  ifa?: { taken: string; history: Array<{ monthsAgo: number; pill: string; tone: Tone }> };
}

/** Up to five members can be linked to the primary member's Aadhaar. */
export const MAX_MEMBERS = 6;

const ROSE = "bg-[#FCE7F3] text-[#9D174D]";
const VIOLET = "bg-[#EDE9FE] text-[#6D28D9]";
const TEAL = "bg-[#E6F5F6] text-[#0B7F8A]";
const AMBER = "bg-[#FEF3C7] text-[#B45309]";
const SKY = "bg-[#E0F2FE] text-[#0369A1]";
const EMERALD = "bg-[#DCFCE7] text-[#15803D]";

const THR_HISTORY = [1, 2, 3, 4].map((monthsAgo) => ({ monthsAgo, packets: "2 Packets" }));

/** The sample family from the Stitch design: one of each kind of member, linked to one Aadhaar. */
export const FAMILY_MEMBERS: FamilyMember[] = [
  {
    pid: "PS-GDC-001-8492",
    name: "Sunita Madavi",
    category: "pregnant",
    icon: "pregnant_woman",
    tile: ROSE,
    strip: "Pregnant woman",
    hero: "Pregnant woman • 7th Month",
    kpis: [
      { label: "THR Ration", value: "2 / 2", sub: "pkts this mo.", pct: 100 },
      { label: "ANC Visits", value: "2 / 4", sub: "checkups done", pct: 50 },
      { label: "Next Visit", pill: "UP TO DATE", sub: "next_anc" },
    ],
    rows: [
      { page: "thr", icon: "inventory_2", tile: TEAL, label: "Take-Home Ration (THR)", pill: "Ready", tone: "warn" },
      { page: "pregnancy", icon: "favorite", tile: ROSE, label: "Pregnancy & Health Details" },
      { page: "anc", icon: "clinical_notes", tile: SKY, label: "ANC Checkups", pill: "Due Soon", tone: "warn" },
    ],
    thr: { packets: "2 Packets", item: "Poshtik Aahar", ready: true, nextDays: 26, history: THR_HISTORY },
    pregnancy: {
      eddDays: 112,
      month: "Month 6 • 24 weeks",
      gain: "+5.2 kg",
      hb: "10.4 g/dL",
      hbTag: "Mild Anaemia",
      history: [
        { days: -47, text: "53.4 kg • Hb 10.6 g/dL" },
        { days: -110, text: "51.0 kg • Hb 10.8 g/dL" },
      ],
    },
    anc: {
      next: "ANC 3",
      dueDays: 9,
      history: [
        { title: "ANC 2", days: -47, pill: "Done", tone: "ok" },
        { title: "ANC 1", days: -110, pill: "Done", tone: "ok" },
      ],
    },
  },
  {
    pid: "PS-GDC-001-8493",
    name: "Rekha Madavi",
    category: "lactating",
    icon: "breastfeeding",
    tile: VIOLET,
    strip: "Lactating mother",
    hero: "Lactating mother",
    kpis: [
      { label: "THR Ration", value: "2 / 2", sub: "pkts this mo.", pct: 100 },
      { label: "Home Visits", value: "3 / 4", sub: "visits done", pct: 75 },
      { label: "Post-Birth", pill: "MONTH 2/6", sub: "" },
    ],
    rows: [
      { page: "delivery", icon: "breastfeeding", tile: VIOLET, label: "Delivery & Post-Birth" },
      { page: "thr", icon: "inventory_2", tile: TEAL, label: "Take-Home Ration (THR)", pill: "Ready", tone: "warn" },
      { page: "visits", icon: "home_health", tile: EMERALD, label: "Home Visits" },
    ],
    thr: { packets: "2 Packets", item: "Poshtik Aahar", ready: true, nextDays: 26, history: THR_HISTORY },
    delivery: {
      deliveredDays: -55,
      month: "Month 2 of 6",
      untilDays: 127,
      history: [
        { title: "Day 42 Check", days: -13, pill: "Done", tone: "ok" },
        { title: "Day 14 Check", days: -41, pill: "Done", tone: "ok" },
        { title: "Day 7 Check", days: -48, pill: "Done", tone: "ok" },
      ],
    },
    visits: {
      next: "Day 42 Visit",
      dueDays: 4,
      kind: "HBNC / PNC",
      history: [
        { title: "Day 28", days: -27, pill: "Done", tone: "ok" },
        { title: "Day 14", days: -41, pill: "Done", tone: "ok" },
        { title: "Day 7", days: -48, pill: "Done", tone: "ok" },
        { title: "Day 3", days: -52, pill: "Done", tone: "ok" },
      ],
    },
  },
  {
    pid: "PS-GDC-001-8494",
    name: "Rohan Madavi",
    category: "infant",
    icon: "baby_changing_station",
    tile: TEAL,
    strip: "2 months • Child (0–6m)",
    hero: "Age: 2 months • Child (0–6m)",
    kpis: [
      { label: "Home Visits", value: "4 / 5", sub: "HBNC done", pct: 80 },
      { label: "Vaccines", value: "2 / 3", sub: "doses done", pct: 66 },
      { label: "Growth", pill: "GREEN ZONE", sub: "" },
    ],
    rows: [
      { page: "birth", icon: "baby_changing_station", tile: TEAL, label: "Child Birth Details" },
      { page: "vaccines", icon: "vaccines", tile: AMBER, label: "Vaccine Schedule", pill: "Due Soon", tone: "warn" },
      { page: "growth", icon: "monitoring", tile: EMERALD, label: "Growth Monitoring", pill: "Normal", tone: "ok" },
      { page: "visits", icon: "home_health", tile: EMERALD, label: "Home Visits" },
    ],
    birth: { name: "Rohan Madavi", age: "Age: 2 months • Infant Birth Record", bornDays: -55, weight: "2.9 kg", gender: "Male", place: "District Hospital Gadchiroli" },
    vaccines: {
      who: "Rohan Madavi • Age: 2 months",
      next: "Pentavalent-2 + OPV-2",
      dueDays: 18,
      history: [
        { title: "Pentavalent-1 + OPV-1", days: -13, pill: "Done", tone: "ok" },
        { title: "BCG + OPV-0 + Hep-B", days: -55, pill: "Done", tone: "ok" },
      ],
    },
    growth: {
      banner: "Rohan Madavi • Age: 2 months",
      latestDays: -5,
      weight: "5.1 kg",
      height: "57 cm",
      third: ["Arm", "—"],
      history: [
        { days: -5, text: "5.1 kg • 57 cm", pill: "Normal" },
        { days: -34, text: "4.2 kg • 54 cm", pill: "Normal" },
      ],
    },
    visits: {
      next: "Day 42 Visit",
      dueDays: 4,
      kind: "HBNC / PNC",
      history: [
        { title: "Day 28", days: -27, pill: "Done", tone: "ok" },
        { title: "Day 14", days: -41, pill: "Done", tone: "ok" },
        { title: "Day 7", days: -48, pill: "Done", tone: "ok" },
        { title: "Day 3", days: -52, pill: "Done", tone: "ok" },
      ],
    },
  },
  {
    pid: "PS-GDC-001-8495",
    name: "Kiran Madavi",
    category: "toddler",
    icon: "cruelty_free",
    tile: AMBER,
    strip: "1 yr 4 mos • Child (6m–3y)",
    hero: "Age: 1 year 4 months • Child (6m–3y)",
    kpis: [
      { label: "THR Ration", value: "2 / 2", sub: "pkts this mo.", pct: 100 },
      { label: "Growth", value: "11.4 kg", sub: "WHO Green" },
      { label: "Vaccines", pill: "UP TO DATE", sub: "" },
    ],
    rows: [
      { page: "thr", icon: "inventory_2", tile: TEAL, label: "Take-Home Ration (THR)", pill: "Ready", tone: "warn" },
      { page: "growth", icon: "monitoring", tile: EMERALD, label: "Growth & Malnutrition Status", pill: "Green Zone", tone: "ok" },
      { page: "vaccines", icon: "vaccines", tile: AMBER, label: "Vaccination & Health Details", pill: "Up to Date", tone: "ok" },
    ],
    thr: { packets: "2 Packets", item: "Poshtik Aahar", ready: true, nextDays: 26, history: THR_HISTORY },
    growth: {
      banner: "Kiran Madavi • Age: 1 year 4 months",
      latestDays: -5,
      weight: "11.4 kg",
      height: "84.5 cm",
      third: ["Arm", "14.2 cm"],
      history: [
        { days: -5, text: "11.4 kg • 84.5 cm", pill: "Normal" },
        { days: -33, text: "11.1 kg • 83.6 cm", pill: "Normal" },
        { days: -64, text: "10.8 kg • 82.4 cm", pill: "Normal" },
      ],
    },
    vaccines: {
      who: "Kiran Madavi • Age: 1 year 4 months",
      next: "Vitamin A (dose 3)",
      dueDays: 40,
      history: [
        { title: "MR-2 + DPT booster", days: -30, pill: "Done", tone: "ok" },
        { title: "MR-1 + Vitamin A", days: -190, pill: "Done", tone: "ok" },
      ],
    },
  },
  {
    pid: "PS-GDC-001-8496",
    name: "Aarav Madavi",
    category: "preschool",
    icon: "child_care",
    tile: SKY,
    strip: "4 yrs 2 mos • Child (3y–6y)",
    hero: "Age: 4 years 2 months • Child (3y–6y)",
    kpis: [
      { label: "Attendance", value: "22 / 25", sub: "days this mo.", pct: 88 },
      { label: "HCM / Snacks", value: "22 / 25", sub: "meals served", pct: 88 },
      { label: "Growth", pill: "GREEN ZONE", sub: "15.8 kg" },
    ],
    rows: [
      { page: "meals", icon: "event_available", tile: SKY, label: "Daily Attendance", pill: "Present", tone: "ok" },
      { page: "meals", icon: "restaurant", tile: AMBER, label: "Hot Cooked Meal (HCM)", pill: "Served", tone: "ok" },
      { page: "meals", icon: "bakery_dining", tile: ROSE, label: "Morning Snacks" },
      { page: "growth", icon: "monitoring", tile: EMERALD, label: "Growth Monitoring", pill: "Normal", tone: "ok" },
    ],
    meals: {
      today: "Today: Present",
      days: "22 / 25 Days Present",
      pct: "88%",
      history: [
        { days: -1, sub: "Snack + HCM", present: true },
        { days: -2, sub: "Snack + HCM", present: true },
        { days: -3, sub: "No meals recorded", present: false },
      ],
    },
    growth: {
      banner: "Aarav Madavi • Age: 4 years 2 months",
      latestDays: -5,
      weight: "15.8 kg",
      height: "102 cm",
      third: ["BMI", "15.2"],
      history: [
        { days: -5, text: "15.8 kg • 102 cm", pill: "Normal" },
        { days: -33, text: "15.6 kg • 101 cm", pill: "Normal" },
        { days: -64, text: "15.4 kg • 101 cm", pill: "Normal" },
        { days: -92, text: "15.1 kg • 100 cm", pill: "Normal" },
      ],
    },
  },
  {
    pid: "PS-GDC-001-8497",
    name: "Meera Madavi",
    category: "adolescent",
    icon: "face_3",
    tile: EMERALD,
    strip: "14 yrs • Adolescent girl",
    hero: "Age: 14 years • Adolescent girl",
    kpis: [
      { label: "THR Ration", value: "1 / 1", sub: "pkt this mo.", pct: 100 },
      { label: "IFA Tablets", value: "4 / 4", sub: "taken this mo.", pct: 100 },
      { label: "Growth / BMI", pill: "NORMAL", sub: "" },
    ],
    rows: [
      { page: "thr", icon: "inventory_2", tile: TEAL, label: "Take-Home Ration (THR)", pill: "Received", tone: "ok" },
      { page: "growth", icon: "straighten", tile: EMERALD, label: "BMI & Growth Monitoring", pill: "Normal", tone: "ok" },
      { page: "ifa", icon: "medication", tile: VIOLET, label: "Iron & Folic Acid (IFA) Tablets", pill: "Done", tone: "ok" },
    ],
    thr: { packets: "1 Packet", item: "Poshtik Aahar", ready: false, nextDays: 22, history: [1, 2, 3, 4].map((monthsAgo) => ({ monthsAgo, packets: "1 Packet" })) },
    growth: {
      banner: "Meera Madavi • Age: 14 years",
      latestDays: -20,
      weight: "39.5 kg",
      height: "151 cm",
      third: ["BMI", "17.3"],
      history: [
        { days: -20, text: "39.5 kg • 151 cm", pill: "Normal" },
        { days: -110, text: "38.4 kg • 149 cm", pill: "Normal" },
      ],
    },
    ifa: {
      taken: "4 / 4 Weekly Tablets",
      history: [
        { monthsAgo: 1, pill: "4/4 Taken", tone: "ok" },
        { monthsAgo: 2, pill: "4/4 Taken", tone: "ok" },
        { monthsAgo: 3, pill: "3/4 Taken", tone: "warn" },
      ],
    },
  },
];

export function findMember(pid: string | null): FamilyMember {
  return FAMILY_MEMBERS.find((item) => item.pid === pid) ?? FAMILY_MEMBERS[0];
}

/** A date some days from today, as an ISO string for the date formatter. */
export function daysFromToday(days: number): string {
  return new Date(Date.now() + days * 86_400_000).toISOString();
}

/** The first day of a month some months before this one. */
export function monthsAgo(months: number): Date {
  const now = new Date();
  return new Date(now.getFullYear(), now.getMonth() - months, 1);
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
