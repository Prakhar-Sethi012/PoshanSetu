import { useCallback, useEffect, useState, type ReactNode } from "react";
import { Link, Navigate, useParams, useSearchParams } from "react-router-dom";
import { apiClient } from "../../api/client";
import { phase3Client } from "../../api/phase3Client";
import type { ActiveOtpItem } from "../../api/phase3Types";
import { useSettings } from "../../core/settings/SettingsContext";
import { QrImage } from "../../core/ui/capture";
import { useStitch, useWords } from "../../core/ui/stitch";
import { intlLocale } from "../../i18n/languages";
import { useLocalName } from "../../i18n/names";
import { useDateText } from "../frontline/ChildPages";
import { ImmunizationSummaryCard } from "../frontline/UipSchedulePage";
import { FamilyHeader, FamilyNav } from "./CitizenPages";
import {
  ASHA_PHONE,
  callPhone,
  daysFromToday,
  FAMILY_MEMBERS,
  findMember,
  monthsAgo,
  type DatedRow,
  type FamilyMember,
  type ServicePage,
  type Tone,
} from "./familyStore";

/* Pages copied from the Stitch project "Changes 2.0" (Beneficiary dashboard and its 12 detail screens). */

const PILL: Record<Tone, string> = {
  ok: "bg-[#DCFCE7] text-[#15803D]",
  warn: "bg-[#FEF3C7] text-[#B45309]",
  bad: "bg-[#FEE2E2] text-[#B91C1C]",
};

function Pill({ text, tone = "ok" }: { text: string; tone?: Tone }) {
  const x = useWords();
  return (
    <span className={`inline-flex shrink-0 items-center rounded-full px-3 py-1 text-[12px] font-bold leading-4 ${PILL[tone]}`}>{x(text)}</span>
  );
}

function Icon({ name, className = "", fill = false }: { name: string; className?: string; fill?: boolean }) {
  return (
    <span className={`material-symbols-outlined ${className}`} aria-hidden="true" style={fill ? { fontVariationSettings: "'FILL' 1" } : undefined}>
      {name}
    </span>
  );
}

function useMonth() {
  const { language } = useSettings();
  return (months: number) => monthsAgo(months).toLocaleDateString(intlLocale(language), { month: "short", year: "numeric" });
}

/** Header, optional "back" strip with the page title, page body and the family bottom bar. */
function Shell({ title, member, children }: { title?: string; member?: FamilyMember; children: ReactNode }) {
  const x = useWords();
  return (
    <div className="mx-auto flex min-h-screen w-full max-w-[480px] flex-col bg-[#F6F7F9] text-[#191C1E]">
      <FamilyHeader />
      {title && (
        <div className="flex min-h-12 items-center gap-1 border-b border-[#E5E7EB] bg-white px-4 py-1">
          <Link
            to={`/family/services${member ? `?member=${encodeURIComponent(member.pid)}` : ""}`}
            aria-label={x("Back to Home Dashboard")}
            className="-ml-2 inline-flex h-12 w-12 items-center justify-center rounded-full hover:bg-[#F6F7F9]"
          >
            <Icon name="arrow_back" className="text-[20px]" />
          </Link>
          <h1 className="truncate text-[18px] font-bold leading-6">{x(title)}</h1>
        </div>
      )}
      <main className="flex flex-1 flex-col gap-3 px-4 py-4">{children}</main>
      <FamilyNav active={title ? null : "services"} />
    </div>
  );
}

const CARD = "flex flex-col gap-3 rounded-[12px] border border-[#E5E7EB] bg-white p-4";

function Section({ title, children }: { title: string; children: ReactNode }) {
  const x = useWords();
  return (
    <article className={CARD}>
      <h3 className="text-[14px] font-semibold leading-5">{x(title)}</h3>
      <ul className="flex flex-col gap-2 border-t border-[#E5E7EB] pt-1">{children}</ul>
    </article>
  );
}

function Line({ first, children }: { first?: boolean; children: ReactNode }) {
  return <li className={`flex items-center justify-between gap-2 py-1 ${first ? "" : "border-t border-[#E5E7EB]"}`}>{children}</li>;
}

function KeyValue({ label, value, first, valueClass = "" }: { label: string; value: ReactNode; first?: boolean; valueClass?: string }) {
  const x = useWords();
  return (
    <Line first={first}>
      <span className="text-[14px] leading-5 text-[#5C5F60]">{x(label)}</span>
      <span className={`text-right text-[14px] font-semibold leading-5 tabular-nums ${valueClass}`}>{value}</span>
    </Line>
  );
}

function TitleCard({ icon, tile, title, sub, pill, tone }: { icon: string; tile: string; title: string; sub: string; pill?: string; tone?: Tone }) {
  return (
    <article className="flex items-center justify-between gap-2 rounded-[12px] border border-[#E5E7EB] bg-white p-4">
      <div className="flex min-w-0 items-center gap-2">
        <span className={`flex h-10 w-10 shrink-0 items-center justify-center rounded-[6px] ${tile}`}>
          <Icon name={icon} className="text-[18px]" />
        </span>
        <div className="flex min-w-0 flex-col">
          <h2 className="text-[16px] font-semibold leading-[22px]">{title}</h2>
          <span className="text-[13px] leading-[18px] text-[#5C5F60] tabular-nums">{sub}</span>
        </div>
      </div>
      {pill && <Pill text={pill} tone={tone} />}
    </article>
  );
}

function History({ title, rows }: { title: string; rows: DatedRow[] }) {
  const x = useWords();
  const dateText = useDateText();
  return (
    <Section title={title}>
      {rows.map((row, index) => (
        <Line key={row.title + row.days} first={index === 0}>
          <div className="flex flex-col">
            <span className="text-[14px] font-semibold leading-5">{x(row.title)}</span>
            <span className="text-[13px] leading-[18px] text-[#5C5F60] tabular-nums">{row.sub ?? dateText(daysFromToday(row.days))}</span>
          </div>
          <Pill text={row.pill} tone={row.tone} />
        </Line>
      ))}
    </Section>
  );
}

function formatOtpCode(code: string): string {
  const digits = code.replace(/\s+/g, "");
  return digits.length === 6 ? `${digits.slice(0, 3)} ${digits.slice(3)}` : digits;
}

function formatCountdown(expiresAtIso: string, nowMs: number): string | null {
  const diffSec = Math.floor((new Date(expiresAtIso).getTime() - nowMs) / 1000);
  if (diffSec <= 0) return null;
  const mins = Math.floor(diffSec / 60);
  const secs = diffSec % 60;
  return `${mins}m ${String(secs).padStart(2, "0")}s`;
}

function otpPurposeText(purpose: string): string {
  if (purpose === "DPDP_CONSENT") {
    return "Read this code to your Anganwadi Worker to confirm DPDP Consent";
  }
  if (purpose === "HANDOVER_CONFIRM") {
    return "Read this code to your Anganwadi Worker to confirm Ration Handover";
  }
  return "Read this verification code to your Anganwadi Worker";
}

function ActiveVerificationCodeCard() {
  const x = useWords();
  const [otps, setOtps] = useState<ActiveOtpItem[]>([]);
  const [nowMs, setNowMs] = useState(() => Date.now());
  const [refreshing, setRefreshing] = useState(false);

  const loadOtps = useCallback(async (manual = false) => {
    if (manual) setRefreshing(true);
    try {
      if (apiClient.getMode() === "live" && !apiClient.getAccessToken()) {
        setOtps([]);
        return;
      }
      const list = await phase3Client.getActiveOtps();
      setOtps(Array.isArray(list) ? list : []);
      setNowMs(Date.now());
    } catch {
      // Silently ignore polling network failures so offline/mock views stay smooth.
    } finally {
      if (manual) setRefreshing(false);
    }
  }, []);

  useEffect(() => {
    void loadOtps(false);
    const poll = window.setInterval(() => void loadOtps(false), 5000);
    return () => window.clearInterval(poll);
  }, [loadOtps]);

  const active = otps.filter((item) => new Date(item.expires_at).getTime() > nowMs);

  useEffect(() => {
    if (active.length === 0) return;
    const tick = window.setInterval(() => setNowMs(Date.now()), 1000);
    return () => window.clearInterval(tick);
  }, [active.length]);

  if (active.length === 0) return null;

  return (
    <section aria-label={x("Verification Code")} className="flex flex-col gap-2">
      {active.map((otp) => {
        const countdown = formatCountdown(otp.expires_at, nowMs);
        if (!countdown) return null;
        return (
          <article
            key={`${otp.purpose}-${otp.code}-${otp.expires_at}`}
            role="status"
            className="flex flex-col gap-2 rounded-[14px] border-2 border-[#0B7F8A] bg-[#E6F5F6] p-4 shadow-sm"
          >
            <header className="flex items-center justify-between gap-2">
              <span className="inline-flex items-center gap-1.5 text-[12px] font-bold uppercase tracking-wide text-[#004F56]">
                <Icon name="verified_user" className="text-[18px]" />
                {x("Verification Code")}
              </span>
              <button
                type="button"
                aria-label={x("Refresh verification code")}
                onClick={() => void loadOtps(true)}
                className="inline-flex h-8 w-8 items-center justify-center rounded-full bg-white text-[#0B7F8A] hover:bg-[#F6F7F9]"
              >
                <Icon name="refresh" className={`text-[18px] ${refreshing ? "animate-spin" : ""}`} />
              </button>
            </header>
            <div className="rounded-[10px] bg-white px-4 py-3 text-center">
              <span className="font-mono text-[32px] font-extrabold tracking-[0.18em] text-[#004F56] tabular-nums">
                {formatOtpCode(otp.code)}
              </span>
            </div>
            <p className="text-[13px] font-semibold leading-5 text-[#191C1E]">
              {x(otpPurposeText(otp.purpose))}
            </p>
            <footer className="flex flex-wrap items-center justify-between gap-2 text-[12px] font-semibold text-[#5C5F60]">
              <span>{otp.requested_by}</span>
              <span className="text-[#004F56] tabular-nums">
                {x("Expires in")} {countdown}
              </span>
            </footer>
          </article>
        );
      })}
    </section>
  );
}

/** Stitch: "PoshanSetu — Beneficiary Home Dashboard". */
export function FamilyDashboardPage() {
  const x = useWords();
  const local = useLocalName();
  const dateText = useDateText();
  const [params, setParams] = useSearchParams();
  const member = findMember(params.get("member"));
  const link = (page: ServicePage) => `/family/s/${page}?member=${encodeURIComponent(member.pid)}`;
  return (
    <Shell>
      <ActiveVerificationCodeCard />
      <section className="flex flex-col gap-2">
        <h2 className="text-[16px] font-semibold leading-[22px]">{x("Family members")}</h2>
        <div role="tablist" aria-label={x("Linked family beneficiaries")} className="-mx-4 flex items-stretch gap-2 overflow-x-auto px-4 pb-1">
          {FAMILY_MEMBERS.map((item) => {
            const active = item.pid === member.pid;
            return (
              <button
                key={item.pid}
                type="button"
                role="tab"
                aria-selected={active}
                onClick={() => setParams({ member: item.pid }, { replace: true })}
                className={`flex min-h-12 shrink-0 items-center gap-2 rounded-[12px] px-3 py-2 text-left ${
                  active ? "border-2 border-[#0E9AA7] bg-[#E6F5F6]" : "border border-[#E5E7EB] bg-white"
                }`}
              >
                <span className={`flex h-9 w-9 shrink-0 items-center justify-center rounded-full ${item.tile}`}>
                  <Icon name={item.icon} className="text-[18px]" />
                </span>
                <span className="flex flex-col">
                  <span className="whitespace-nowrap text-[14px] font-semibold leading-5">{local(item.name.split(" ")[0])}</span>
                  <span className={`whitespace-nowrap text-[12px] font-bold leading-4 ${active ? "text-[#004F56]" : "text-[#5C5F60]"}`}>{x(item.strip)}</span>
                </span>
              </button>
            );
          })}
        </div>
      </section>

      <section aria-label={x("Quick glance metrics")} className="grid grid-cols-3 gap-2">
        {member.kpis.map((kpi) => (
          <div key={kpi.label} className="flex flex-col justify-between gap-1 rounded-[12px] border border-[#E5E7EB] bg-white p-2">
            <span className="text-[12px] font-bold uppercase leading-tight text-[#5C5F60]">{x(kpi.label)}</span>
            {kpi.pill ? (
              <span className="inline-flex w-fit items-center rounded-full bg-[#DCFCE7] px-1.5 py-0.5 text-[12px] font-bold leading-tight text-[#15803D]">{x(kpi.pill)}</span>
            ) : (
              <span className="flex flex-col">
                <span className="text-[16px] font-semibold leading-tight tabular-nums">{kpi.value}</span>
                <span className="text-[13px] leading-tight text-[#5C5F60]">{x(kpi.sub)}</span>
              </span>
            )}
            {kpi.pill && kpi.sub && (
              <span className="text-[13px] leading-tight text-[#5C5F60]">
                {kpi.sub === "next_anc" && member.anc ? `${x("Next:")} ${dateText(daysFromToday(member.anc.dueDays))}` : x(kpi.sub)}
              </span>
            )}
            {kpi.pct !== undefined && (
              <div className="mt-0.5 h-1 w-full overflow-hidden rounded-full bg-[#E6F5F6]">
                <div className="h-full rounded-full bg-[#0B7F8A]" style={{ width: `${kpi.pct}%` }} />
              </div>
            )}
          </div>
        ))}
      </section>

      <article className="flex items-center justify-between gap-2 rounded-[12px] border border-[#E5E7EB] bg-white p-4">
        <div className="flex min-w-0 items-center gap-3">
          <div className={`flex h-12 w-12 shrink-0 items-center justify-center rounded-full ${member.tile}`}>
            <Icon name={member.icon} className="text-[20px]" fill />
          </div>
          <div className="flex min-w-0 flex-col">
            <div className="flex flex-wrap items-center gap-1">
              <h2 className="text-[18px] font-bold leading-6">{local(member.name)}</h2>
              <span role="status" className="inline-flex items-center rounded-full bg-[#DCFCE7] px-2 py-0.5 text-[12px] font-bold text-[#15803D]">
                {x("Active")}
              </span>
            </div>
            <span className="text-[13px] text-[#5C5F60]">{x(member.hero)}</span>
          </div>
        </div>
        <Link
          to={`/family/qr?member=${encodeURIComponent(member.pid)}`}
          className="inline-flex min-h-12 shrink-0 items-center gap-1 rounded-[12px] border border-[#0E9AA7] bg-[#E6F5F6] px-3 text-[12px] font-bold text-[#004F56]"
        >
          <Icon name="qr_code_2" className="text-[16px]" />
          {x("My QR")}
        </Link>
      </article>

      <section aria-label={x("Services & Tracking")} className="flex flex-col gap-2">
        <h3 className="text-[12px] font-bold uppercase tracking-wide text-[#5C5F60]">{x("Services & Tracking")}</h3>
        {member.rows.map((row) => (
          <Link
            key={row.label}
            to={link(row.page)}
            className="flex min-h-14 items-center justify-between gap-2 rounded-[12px] border border-[#E5E7EB] bg-white px-3 py-2 hover:bg-[#E6F5F6]"
          >
            <div className="flex min-w-0 items-center gap-3">
              <span className={`flex h-10 w-10 shrink-0 items-center justify-center rounded-[6px] ${row.tile}`}>
                <Icon name={row.icon} className="text-[18px]" />
              </span>
              <span className="text-[14px] font-semibold leading-5">{x(row.label)}</span>
            </div>
            <div className="flex shrink-0 items-center gap-1">
              {row.pill && <Pill text={row.pill} tone={row.tone} />}
              <Icon name="chevron_right" className="text-[18px] text-[#5C5F60]" />
            </div>
          </Link>
        ))}
      </section>

      <article className="flex items-center justify-between gap-2 rounded-[12px] border border-[#E5E7EB] bg-[#E6F5F6] p-3">
        <div className="flex min-w-0 items-center gap-3">
          <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-full bg-white text-[#0B7F8A]">
            <Icon name="support_agent" className="text-[18px]" />
          </span>
          <div className="flex min-w-0 flex-col">
            <span className="text-[14px] font-semibold">{local("Shanti")} {x("Tai")}</span>
            <span className="text-[13px] text-[#5C5F60]">{x("ASHA / AWW • Sector Gadchiroli")}</span>
          </div>
        </div>
        <button
          type="button"
          onClick={() => callPhone(ASHA_PHONE)}
          className="inline-flex min-h-12 shrink-0 items-center gap-1 rounded-[12px] bg-white px-3 text-[12px] font-bold text-[#0B7F8A]"
        >
          <Icon name="call" className="text-[16px]" />
          {x("Call Worker")}
        </button>
      </article>
    </Shell>
  );
}

const TITLES: Record<ServicePage, string> = {
  thr: "Take-Home Ration",
  pregnancy: "Health Details",
  anc: "ANC Checkups",
  growth: "Growth & Nutrition",
  meals: "Meals & Attendance",
  delivery: "Delivery & Post-Birth",
  birth: "Birth Details",
  visits: "Home Visits",
  vaccines: "Vaccine Schedule",
  ifa: "Iron & Folic Acid",
};

/** "What happens" on each service page: a few plain lines, text only. */
const WHAT_HAPPENS: Record<ServicePage, string[]> = {
  thr: [
    "Every month the Anganwadi worker gives take-home ration packets.",
    "The packets are for the beneficiary only, not for the whole family.",
    "Bring your QR card or ID when you collect the ration.",
  ],
  pregnancy: [
    "The worker records your weight, Hb (blood) and pregnancy month.",
    "Low Hb or slow weight gain is shown here so you can get help early.",
    "Eat one extra meal a day and take your iron tablets.",
  ],
  anc: [
    "At an ANC (antenatal care) check-up your weight, blood pressure and Hb are checked.",
    "The baby's growth is checked and iron and calcium tablets are given.",
    "Go for at least 4 check-ups during pregnancy. Bring your MCP card.",
  ],
  growth: [
    "The child is weighed and measured at the Anganwadi every month.",
    "The result is compared with the WHO growth chart.",
    "If growth is slow, the worker will tell you what extra food to give.",
  ],
  meals: [
    "Children 3–6 years get a morning snack and a hot cooked meal at the Anganwadi.",
    "Their attendance is marked every day.",
    "Send the child every day so they do not miss a meal.",
  ],
  delivery: [
    "After delivery the worker and ASHA check the mother and baby at home.",
    "The mother gets take-home ration for 6 months after delivery.",
    "Breastfeed the baby only, for the first 6 months.",
  ],
  birth: [
    "The baby's birth date, weight and place of birth are recorded here.",
    "A baby under 2.5 kg needs extra care and more home visits.",
    "Register the birth to get the birth certificate.",
  ],
  visits: [
    "The Anganwadi worker or ASHA visits your home on fixed days.",
    "They check the baby's weight, feeding and danger signs.",
    "Ask them any question about the baby or mother.",
  ],
  vaccines: [
    "Vaccines protect the child from serious diseases.",
    "Each vaccine is given on its due date at the Anganwadi or health centre.",
    "Mild fever after a vaccine is normal. Keep breastfeeding.",
  ],
  ifa: [
    "Adolescent girls get one iron and folic acid (IFA) tablet every week.",
    "The tablet prevents anaemia (low blood).",
    "Take it after food, with water, not with tea.",
  ],
};

/** The 10 Stitch detail screens, one per service, for the member in ?member=. */
export function FamilyServicePage() {
  const { page = "" } = useParams();
  const [params] = useSearchParams();
  const member = findMember(params.get("member"));
  if (!(page in TITLES)) return <Navigate to="/family/services" replace />;
  const key = page as ServicePage;
  return (
    <Shell title={TITLES[key]} member={member}>
      <ServiceBody page={key} member={member} />
      <WhatHappens page={key} />
    </Shell>
  );
}

function WhatHappens({ page }: { page: ServicePage }) {
  const x = useWords();
  return (
    <section className={CARD}>
      <h2 className="text-[14px] font-semibold uppercase">{x("What happens")}</h2>
      <ul className="flex flex-col gap-1.5">
        {WHAT_HAPPENS[page].map((line) => (
          <li key={line} className="text-[14px] leading-snug">
            • {x(line)}
          </li>
        ))}
      </ul>
    </section>
  );
}

function ServiceBody({ page, member }: { page: ServicePage; member: FamilyMember }) {
  const x = useWords();
  const local = useLocalName();
  const dateText = useDateText();
  const month = useMonth();
  const [ifaDone, setIfaDone] = useState(false);
  const none = <p className="text-[14px] text-[#5C5F60]">{x("Nothing recorded yet.")}</p>;

  switch (page) {
    case "thr": {
      const thr = member.thr;
      if (!thr) return none;
      return (
        <>
          <article className={CARD}>
            <header className="flex items-center justify-between gap-2">
              <div className="flex items-center gap-2">
                <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-[6px] bg-[#E6F5F6] text-[#0B7F8A]">
                  <Icon name="inventory_2" className="text-[18px]" />
                </span>
                <div className="flex flex-col">
                  <h2 className="text-[16px] font-semibold">{x(thr.packets)}</h2>
                  <span className="text-[13px] text-[#5C5F60]">
                    {month(0)} • {x(thr.item)}
                  </span>
                </div>
              </div>
              {thr.ready ? <Pill text="Ready" tone="warn" /> : <Pill text="Received" />}
            </header>
            <div className="flex items-center justify-between border-t border-[#E5E7EB] pt-2">
              <span className="text-[14px] text-[#5C5F60]">{x("Next ration")}</span>
              <span className="text-[14px] font-semibold tabular-nums">{dateText(daysFromToday(thr.nextDays))}</span>
            </div>
          </article>
          <Section title="HISTORY">
            {thr.history.map((row, index) => (
              <Line key={row.monthsAgo} first={index === 0}>
                <div className="flex flex-col">
                  <span className="text-[14px] font-semibold">{month(row.monthsAgo)}</span>
                  <span className="text-[13px] text-[#5C5F60]">{x(row.packets)}</span>
                </div>
                <Pill text="Received" />
              </Line>
            ))}
          </Section>
        </>
      );
    }
    case "pregnancy": {
      const p = member.pregnancy;
      if (!p) return none;
      return (
        <>
          <article className={CARD}>
            <header className="flex items-center justify-between gap-2">
              <div className="flex items-center gap-2">
                <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-[6px] bg-[#FCE7F3] text-[#9D174D]">
                  <Icon name="favorite" className="text-[18px]" />
                </span>
                <div className="flex flex-col">
                  <h2 className="text-[16px] font-semibold">{local(member.name)}</h2>
                  <span className="text-[13px] text-[#5C5F60]">{x("Current Pregnancy")}</span>
                </div>
              </div>
              <Pill text="Active" />
            </header>
            <ul className="flex flex-col gap-2 border-t border-[#E5E7EB] pt-1">
              <KeyValue first label="Expected Delivery Date" value={dateText(daysFromToday(p.eddDays))} />
              <KeyValue label="Pregnancy Month" value={x(p.month)} />
              <KeyValue label="Weight Gained" value={p.gain} valueClass="text-[#15803D]" />
              <KeyValue
                label="Haemoglobin"
                value={
                  <span className="flex items-center gap-1">
                    {p.hb} <Pill text={p.hbTag} tone="warn" />
                  </span>
                }
              />
            </ul>
          </article>
          <Section title="WEIGHT & HB HISTORY">
            {p.history.map((row, index) => (
              <Line key={row.days} first={index === 0}>
                <span className="text-[14px] font-semibold tabular-nums">{dateText(daysFromToday(row.days))}</span>
                <span className="text-[14px] text-[#5C5F60] tabular-nums">{row.text}</span>
              </Line>
            ))}
          </Section>
        </>
      );
    }
    case "anc": {
      const anc = member.anc;
      if (!anc) return none;
      return (
        <>
          <TitleCard icon="clinical_notes" tile="bg-[#E0F2FE] text-[#0369A1]" title={x(anc.next)} sub={`${x("Due")} ${dateText(daysFromToday(anc.dueDays))}`} pill="Upcoming" tone="warn" />
          <History title="CHECKUP HISTORY" rows={anc.history} />
        </>
      );
    }
    case "growth": {
      const g = member.growth;
      if (!g) return none;
      return (
        <>
          <article className="flex items-center gap-3 rounded-[12px] border border-[#E5E7EB] bg-[#DCFCE7] p-4">
            <Icon name="check_circle" className="shrink-0 text-[20px] text-[#15803D]" fill />
            <div className="flex flex-col text-[#15803D]">
              <span className="text-[12px] font-bold">{x(g.banner)}</span>
              <h2 className="text-[16px] font-semibold">{x("Normal Growth — WHO Green Zone")}</h2>
              <p className="text-[13px]">
                {x("Latest check")} • {dateText(daysFromToday(g.latestDays))}
              </p>
            </div>
          </article>
          <article className={CARD}>
            <h3 className="text-[14px] font-semibold">{x("LATEST CHECK")}</h3>
            <div className="grid grid-cols-3 gap-2 border-t border-[#E5E7EB] pt-1">
              {[
                ["Weight", g.weight, ""],
                ["Height", g.height, ""],
                [g.third[0], g.third[1], "text-[#15803D]"],
              ].map(([label, value, colour]) => (
                <div key={label} className="flex flex-col">
                  <span className="text-[13px] text-[#5C5F60]">{x(label)}</span>
                  <span className={`text-[18px] font-bold tabular-nums ${colour}`}>{value}</span>
                </div>
              ))}
            </div>
          </article>
          <Section title="GROWTH HISTORY">
            {g.history.map((row, index) => (
              <Line key={row.days} first={index === 0}>
                <div className="flex flex-col">
                  <span className="text-[14px] font-semibold tabular-nums">{dateText(daysFromToday(row.days))}</span>
                  <span className="text-[13px] text-[#5C5F60] tabular-nums">{row.text}</span>
                </div>
                <Pill text={row.pill} />
              </Line>
            ))}
          </Section>
        </>
      );
    }
    case "meals": {
      const m = member.meals;
      if (!m) return none;
      return (
        <>
          <article className={CARD}>
            <header className="flex items-center justify-between gap-2">
              <div className="flex flex-col">
                <span className="text-[12px] font-bold text-[#5C5F60]">
                  {local(member.name)} • {x(member.hero.replace(/ • Child.*$/, ""))}
                </span>
                <h2 className="text-[16px] font-semibold">{x(m.today)}</h2>
                <span className="text-[13px] text-[#5C5F60] tabular-nums">{x(m.days)}</span>
              </div>
              <Pill text={m.pct} />
            </header>
            <div className="flex flex-col gap-2 border-t border-[#E5E7EB] pt-2">
              <div className="flex items-center justify-between">
                <span className="text-[14px] text-[#5C5F60]">{x("Morning Snack")}</span>
                <Pill text="Served" />
              </div>
              <div className="flex items-center justify-between border-t border-[#E5E7EB] pt-1">
                <span className="text-[14px] text-[#5C5F60]">{x("Hot Cooked Meal")}</span>
                <Pill text="Served" />
              </div>
            </div>
          </article>
          <Section title="ATTENDANCE & MEAL HISTORY">
            {m.history.map((row, index) => (
              <Line key={row.days} first={index === 0}>
                <div className="flex flex-col">
                  <span className="text-[14px] font-semibold tabular-nums">{dateText(daysFromToday(row.days))}</span>
                  <span className="text-[13px] text-[#5C5F60]">{x(row.sub)}</span>
                </div>
                <Pill text={row.present ? "Present" : "Absent"} tone={row.present ? "ok" : "warn"} />
              </Line>
            ))}
          </Section>
        </>
      );
    }
    case "delivery": {
      const d = member.delivery;
      if (!d) return none;
      return (
        <>
          <article className={CARD}>
            <header className="flex items-center justify-between gap-2">
              <div className="flex items-center gap-2">
                <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-[6px] bg-[#EDE9FE] text-[#6D28D9]">
                  <Icon name="breastfeeding" className="text-[18px]" />
                </span>
                <div className="flex flex-col">
                  <h2 className="text-[16px] font-semibold">{local(member.name)}</h2>
                  <span className="text-[13px] text-[#5C5F60]">{x("Post-Delivery Status")}</span>
                </div>
              </div>
              <Pill text="Normal • Done" />
            </header>
            <ul className="flex flex-col gap-2 border-t border-[#E5E7EB] pt-1">
              <KeyValue first label="Delivery Date" value={dateText(daysFromToday(d.deliveredDays))} />
              <KeyValue label="Post-Delivery Month" value={x(d.month)} />
              <KeyValue
                label="Lactation THR Eligibility"
                value={`${x("Active till")} ${dateText(daysFromToday(d.untilDays))}`}
                valueClass="text-[#15803D]"
              />
              <KeyValue label="Mother Postnatal Check" value={<Pill text="Normal • Done" />} />
            </ul>
          </article>
          <History title="POSTNATAL HISTORY" rows={d.history} />
        </>
      );
    }
function classifyBirthWeight(weightText: string): {
  kg: number | null;
  label: string;
  pillClass: string;
  markerPct: number;
} {
  const parsed = Number.parseFloat(weightText.replace(/[^\d.]/g, ""));
  if (!Number.isFinite(parsed) || parsed <= 0) {
    return {
      kg: null,
      label: "Not Recorded",
      pillClass: "bg-[#F3F4F6] text-[#4B5563]",
      markerPct: 50,
    };
  }
  const mapBand = (min: number, max: number, startPct: number, endPct: number) => {
    const ratio = Math.min(1, Math.max(0, (parsed - min) / Math.max(0.01, max - min)));
    return Math.round(startPct + ratio * (endPct - startPct));
  };
  if (parsed < 1.5) {
    return {
      kg: parsed,
      label: "Very Low Birth Weight",
      pillClass: "bg-[#FEE2E2] text-[#B91C1C]",
      markerPct: mapBand(0.5, 1.5, 0, 20),
    };
  }
  if (parsed < 2.5) {
    return {
      kg: parsed,
      label: "Low Birth Weight",
      pillClass: "bg-[#FFEDD5] text-[#C2410C]",
      markerPct: mapBand(1.5, 2.5, 20, 40),
    };
  }
  if (parsed < 2.8) {
    return {
      kg: parsed,
      label: "Borderline — Watch Closely",
      pillClass: "bg-[#FEF3C7] text-[#B45309]",
      markerPct: mapBand(2.5, 2.8, 40, 60),
    };
  }
  if (parsed <= 4.0) {
    return {
      kg: parsed,
      label: "Normal Birth Weight",
      pillClass: "bg-[#DCFCE7] text-[#15803D]",
      markerPct: mapBand(2.8, 4.0, 60, 80),
    };
  }
  return {
    kg: parsed,
    label: "High Birth Weight",
    pillClass: "bg-[#FEF3C7] text-[#B45309]",
    markerPct: mapBand(4.0, 5.0, 80, 100),
  };
}

function BirthWeightScale({ weightText }: { weightText: string }) {
  const tier = classifyBirthWeight(weightText);
  return (
    <div className="mt-2 flex flex-col gap-2 rounded-[10px] border border-[#E5E7EB] bg-[#F8FAFC] p-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <span className="text-[14px] font-bold text-[#191C1E] tabular-nums">{weightText}</span>
        <span className={`inline-flex items-center rounded-full px-2.5 py-0.5 text-[12px] font-bold ${tier.pillClass}`}>
          {tier.label}
        </span>
      </div>
      <div className="relative pt-1 pb-1">
        <div
          className="grid h-3 w-full grid-cols-5 overflow-hidden rounded-full"
          aria-label="Birth weight clinical range scale"
        >
          <span className="bg-[#DC2626]" title="< 1.5 kg Very Low" />
          <span className="bg-[#EA580C]" title="1.5–2.49 kg Low" />
          <span className="bg-[#D97706]" title="2.5–2.79 kg Borderline" />
          <span className="bg-[#16A34A]" title="2.8–4.0 kg Normal" />
          <span className="bg-[#D97706]" title="> 4.0 kg High" />
        </div>
        {tier.kg !== null && (
          <span
            className="absolute top-0 h-5 w-1 -translate-x-1/2 rounded-full bg-[#111827] ring-2 ring-white"
            style={{ left: `${tier.markerPct}%` }}
            aria-hidden="true"
          />
        )}
      </div>
      <div className="grid grid-cols-5 text-center text-[10px] font-semibold leading-tight text-[#5C5F60]">
        <span>&lt;1.5</span>
        <span>1.5–2.49</span>
        <span>2.5–2.79</span>
        <span>2.8–4.0</span>
        <span>&gt;4.0 kg</span>
      </div>
    </div>
  );
}

    case "birth": {
      const b = member.birth;
      if (!b) return none;
      return (
        <article className={CARD}>
          <header className="flex items-center justify-between gap-2">
            <div className="flex items-center gap-2">
              <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-[6px] bg-[#E6F5F6] text-[#0B7F8A]">
                <Icon name="baby_changing_station" className="text-[18px]" />
              </span>
              <div className="flex flex-col">
                <h2 className="text-[16px] font-semibold">{local(b.name)}</h2>
                <span className="text-[13px] text-[#5C5F60]">{x(b.age)}</span>
              </div>
            </div>
            <Pill text="Verified" />
          </header>
          <ul className="flex flex-col gap-2 border-t border-[#E5E7EB] pt-1">
            <KeyValue first label="Child Name" value={local(b.name)} />
            <KeyValue label="Date of Birth" value={dateText(daysFromToday(b.bornDays))} />
            <li className="flex flex-col border-t border-[#E5E7EB] pt-2">
              <span className="text-[13px] font-semibold text-[#5C5F60]">Birth Weight Clinical Scale</span>
              <BirthWeightScale weightText={b.weight} />
            </li>
            <KeyValue label="Gender" value={x(b.gender)} />
            <KeyValue label="Birth Place" value={x(b.place)} />
          </ul>
        </article>
      );
    }
    case "visits": {
      const v = member.visits;
      if (!v) return none;
      return (
        <>
          <TitleCard
            icon="home_health"
            tile="bg-[#DCFCE7] text-[#15803D]"
            title={x(v.next)}
            sub={`${x("Due")} ${dateText(daysFromToday(v.dueDays))} • ${v.kind}`}
            pill="Upcoming"
            tone="warn"
          />
          <History title="VISIT HISTORY" rows={v.history} />
        </>
      );
    }
    case "vaccines": {
      const v = member.vaccines;
      if (!v) return none;
      const derivedDob = member.birth
        ? daysFromToday(member.birth.bornDays).slice(0, 10)
        : member.category === "toddler"
          ? daysFromToday(-485).slice(0, 10)
          : daysFromToday(-60).slice(0, 10);
      return (
        <>
          <ImmunizationSummaryCard
            pseudonymId={member.pid}
            dob={derivedDob}
            schedulePath={`/family/children/${encodeURIComponent(member.pid)}/immunizations`}
          />
          <article className="flex items-center justify-between gap-2 rounded-[12px] border border-[#E5E7EB] bg-white p-4">
            <div className="flex min-w-0 items-center gap-2">
              <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-[6px] bg-[#FEF3C7] text-[#B45309]">
                <Icon name="vaccines" className="text-[18px]" />
              </span>
              <div className="flex min-w-0 flex-col">
                <span className="text-[12px] font-bold text-[#5C5F60]">{x(v.who)}</span>
                <h2 className="text-[16px] font-semibold">{v.next}</h2>
                <span className="text-[13px] text-[#5C5F60] tabular-nums">
                  {x("Due")} {dateText(daysFromToday(v.dueDays))}
                </span>
              </div>
            </div>
            <Pill text="Due Soon" tone="warn" />
          </article>
          <History title="VACCINE HISTORY" rows={v.history} />
        </>
      );
    }
    case "ifa": {
      const ifa = member.ifa;
      if (!ifa) return none;
      return (
        <>
          <article className={CARD}>
            <header className="flex items-center justify-between gap-2">
              <div className="flex items-center gap-2">
                <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-[6px] bg-[#EDE9FE] text-[#6D28D9]">
                  <Icon name="medication" className="text-[18px]" />
                </span>
                <div className="flex flex-col">
                  <h2 className="text-[16px] font-semibold tabular-nums">{x(ifa.taken)}</h2>
                  <span className="text-[13px] text-[#5C5F60]">
                    {local(member.name)} • {month(0)}
                  </span>
                </div>
              </div>
              <Pill text="On Track" />
            </header>
            <button
              type="button"
              disabled={ifaDone}
              className={`min-h-12 w-full rounded-[10px] px-4 text-[15px] font-bold text-white ${ifaDone ? "bg-[#15803D]" : "bg-[#0B7F8A]"}`}
              onClick={() => setIfaDone(true)}
            >
              {x(ifaDone ? "Weekly Tablet Confirmed" : "Confirm Weekly Tablet")}
            </button>
          </article>
          <Section title="TABLET HISTORY">
            {ifa.history.map((row, index) => (
              <Line key={row.monthsAgo} first={index === 0}>
                <span className="text-[14px] font-semibold">{month(row.monthsAgo)}</span>
                <Pill text={row.pill} tone={row.tone} />
              </Line>
            ))}
          </Section>
        </>
      );
    }
  }
}

/** Stitch: "PoshanSetu — Verification QR". */
export function FamilyQrPage() {
  const x = useWords();
  const local = useLocalName();
  const { toast } = useStitch();
  const [params, setParams] = useSearchParams();
  const member = findMember(params.get("member"));
  const [copied, setCopied] = useState(false);
  const payload = `PS:C:${member.pid}:AWC-GDC-001:CAFEBABE`;
  const share = async () => {
    const text = `${member.name} — ${member.pid}`;
    if (navigator.share) await navigator.share({ title: "PoshanSetu", text }).catch(() => undefined);
    else toast(x("Sharing is not available on this phone."));
  };
  const download = async () => {
    const { default: QRCode } = await import("qrcode");
    const url = await QRCode.toDataURL(payload, { width: 600, margin: 2 });
    const a = document.createElement("a");
    a.href = url;
    a.download = `${member.pid}.png`;
    a.click();
  };
  return (
    <Shell title="Verification QR" member={member}>
      <div role="tablist" aria-label={x("Select family member QR pass")} className="flex items-stretch gap-2 overflow-x-auto pb-1">
        {FAMILY_MEMBERS.map((item) => {
          const active = item.pid === member.pid;
          return (
            <button
              key={item.pid}
              type="button"
              role="tab"
              aria-selected={active}
              onClick={() => setParams({ member: item.pid }, { replace: true })}
              className={`flex min-h-12 shrink-0 items-center gap-2 rounded-[12px] px-3 py-2 text-left ${
                active ? "border-2 border-[#0E9AA7] bg-[#E6F5F6]" : "border border-[#E5E7EB] bg-white"
              }`}
            >
              <span className={`flex h-8 w-8 shrink-0 items-center justify-center rounded-full ${item.tile}`}>
                <Icon name={item.icon} className="text-[16px]" />
              </span>
              <span className="text-[14px] font-semibold">{local(item.name.split(" ")[0])}</span>
            </button>
          );
        })}
      </div>

      <article className="flex flex-col items-center gap-3 rounded-[16px] border border-[#E5E7EB] bg-white p-4">
        <header className="flex w-full items-center justify-between gap-2">
          <div className="flex min-w-0 items-center gap-3">
            <div className={`flex h-12 w-12 shrink-0 items-center justify-center rounded-full ${member.tile}`}>
              <Icon name={member.icon} className="text-[20px]" fill />
            </div>
            <div className="flex min-w-0 flex-col">
              <h2 className="text-[18px] font-bold">{local(member.name)}</h2>
              <span className="text-[13px] text-[#5C5F60]">{x(member.strip)}</span>
            </div>
          </div>
          <Pill text="Verified" />
        </header>
        <div className="relative flex items-center justify-center rounded-[12px] bg-[#F6F7F9] p-3">
          {["left-0 top-0 border-l-2 border-t-2 rounded-tl-[12px]", "right-0 top-0 border-r-2 border-t-2 rounded-tr-[12px]", "bottom-0 left-0 border-b-2 border-l-2 rounded-bl-[12px]", "bottom-0 right-0 border-b-2 border-r-2 rounded-br-[12px]"].map(
            (corner) => (
              <span key={corner} className={`absolute h-5 w-5 border-[#0E9AA7] ${corner}`} aria-hidden="true" />
            ),
          )}
          <div className="h-[200px] w-[200px] overflow-hidden rounded-[6px] bg-white p-2 [&_img]:h-full [&_img]:w-full [&_img]:max-w-full">
            <QrImage text={payload} alt={x("Beneficiary Verification QR Code")} />
          </div>
        </div>
        <div className="flex w-full flex-col items-center gap-1">
          <div className="flex items-center gap-2">
            <span className="font-mono text-[14px] font-semibold tabular-nums">{member.pid}</span>
            <button
              type="button"
              aria-label={x("Copy Beneficiary ID")}
              className="inline-flex min-h-12 min-w-12 items-center justify-center rounded-full text-[#0B7F8A] hover:bg-[#E6F5F6]"
              onClick={() => {
                void navigator.clipboard?.writeText(member.pid);
                setCopied(true);
                window.setTimeout(() => setCopied(false), 1500);
              }}
            >
              <Icon name={copied ? "check" : "content_copy"} className="text-[16px]" />
            </button>
          </div>
          <span className="text-[13px] text-[#5C5F60]">{x("AWC-GDC-001 • Gadchiroli")}</span>
        </div>
        <div className="flex w-full items-center justify-center gap-1 rounded-[12px] bg-[#DCFCE7] px-3 py-2 text-center text-[#15803D]">
          <Icon name="offline_pin" className="shrink-0 text-[16px]" />
          <span className="text-[12px] font-bold">{x("Works offline • Show at AWC, clinic, or ration pickup")}</span>
        </div>
      </article>

      <div className="flex flex-col gap-2">
        <button type="button" onClick={() => void download()} className="inline-flex min-h-12 w-full items-center justify-center gap-2 rounded-[10px] bg-[#0B7F8A] px-4 text-[15px] font-bold text-white">
          <Icon name="download" className="text-[16px]" />
          {x("Download / Save QR Card")}
        </button>
        <button
          type="button"
          onClick={() => void share()}
          className="inline-flex min-h-12 w-full items-center justify-center gap-2 rounded-[10px] border border-[#D1D5DB] bg-white px-4 text-[15px] font-bold text-[#0B7F8A]"
        >
          <Icon name="share" className="text-[16px]" />
          {x("Share with Family")}
        </button>
      </div>
    </Shell>
  );
}
