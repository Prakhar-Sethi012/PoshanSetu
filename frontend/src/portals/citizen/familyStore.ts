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
