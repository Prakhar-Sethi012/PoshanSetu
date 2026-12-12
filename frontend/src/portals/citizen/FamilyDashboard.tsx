import { useEffect, useState, type ReactNode } from "react";
import { Link, Navigate, useParams, useSearchParams } from "react-router-dom";
import { apiClient } from "../../api/client";
import { phase3Client } from "../../api/phase3Client";
import type { MemberDashboardCard } from "../../api/phase3Types";
import { ActiveOtpCard } from "../../components/ActiveOtpCard";
import { useSettings } from "../../core/settings/SettingsContext";
import { QrImage } from "../../core/ui/capture";
import { useStitch, useWords } from "../../core/ui/stitch";
import { intlLocale } from "../../i18n/languages";
import { useLocalName } from "../../i18n/names";
import { useDateText } from "../frontline/ChildPages";
import { ImmunizationSummaryCard } from "../frontline/UipSchedulePage";
import { FamilyHeader, FamilyNav, resolveMemberCategory } from "./CitizenPages";
import { familySignedIn } from "./FamilyLogin";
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

type LiveMemberView = FamilyMember & {
  awcId: string;
  awcName: string | null;
  workerName: string | null;
  workerRole: string | null;
  dobIso: string;
  sex: string;
  exactBirthDate?: string;
  exactEddDate?: string | null;
  exactDeliveryDate?: string | null;
  exactLatestMeasDate?: string | null;
  qrPayload?: string | null;
  liveCard?: MemberDashboardCard;
};

function formatAgeLabel(dobIso: string): string {
  const born = new Date(`${dobIso}T00:00:00`);
  if (Number.isNaN(born.getTime())) return "";
  const totalMonths = Math.max(0, Math.floor((Date.now() - born.getTime()) / (86_400_000 * 30.4375)));
  const yrs = Math.floor(totalMonths / 12);
  const mos = totalMonths % 12;
  if (yrs === 0) return `${mos} ${mos === 1 ? "mo" : "mos"}`;
  if (mos === 0) return `${yrs} ${yrs === 1 ? "yr" : "yrs"}`;
  return `${yrs}y ${mos}m`;
}

function mapDashboardCardToView(card: MemberDashboardCard): LiveMemberView {
  const cat = resolveMemberCategory(card.category, card.dob);
  const ageText = formatAgeLabel(card.dob);
  const meta: Record<FamilyMember["category"], { icon: string; tile: string; label: string }> = {
    pregnant: { icon: "pregnant_woman", tile: "bg-[#FCE7F3] text-[#9D174D]", label: "Pregnant woman" },
    lactating: { icon: "breastfeeding", tile: "bg-[#EDE9FE] text-[#6D28D9]", label: "Lactating mother" },
    infant: { icon: "baby_changing_station", tile: "bg-[#E6F5F6] text-[#0B7F8A]", label: "Child (0–6m)" },
    toddler: { icon: "cruelty_free", tile: "bg-[#FEF3C7] text-[#B45309]", label: "Child (6m–3y)" },
    preschool: { icon: "child_care", tile: "bg-[#E0F2FE] text-[#0369A1]", label: "Child (3y–6y)" },
    adolescent: { icon: "face_3", tile: "bg-[#DCFCE7] text-[#15803D]", label: "Adolescent girl" },
  };
  const m = meta[cat];
  const mat = card.maternal_profile ?? null;
  const gestWeek = typeof mat?.gestational_week === "number" ? mat.gestational_week : null;
  const hbVal = typeof mat?.hb_g_dl === "number" ? mat.hb_g_dl : null;
  const eddIso = typeof mat?.edd_date === "string" ? mat.edd_date : null;
  const deliveryIso = typeof mat?.delivery_date === "string" ? mat.delivery_date : null;
  const latestMeas = card.latest_measurement ?? null;
  const weightKg = typeof latestMeas?.weight_kg === "number" ? latestMeas.weight_kg : null;
  const heightCm = typeof latestMeas?.height_cm === "number" ? latestMeas.height_cm : null;
  const muacCm = typeof latestMeas?.muac_cm === "number" ? latestMeas.muac_cm : null;
  const whzVal = typeof latestMeas?.whz === "number" ? latestMeas.whz : null;
  const measDateIso = typeof latestMeas?.measurement_date === "string" ? latestMeas.measurement_date : null;
  const allMeas = (card.recent_measurements && card.recent_measurements.length > 0
    ? card.recent_measurements
    : latestMeas
      ? [latestMeas]
      : []) as Array<Record<string, unknown>>;

  const handovers = card.recent_handovers ?? [];
  const verifiedHandovers = handovers.filter((h) => String(h.status ?? "").includes("VERIFIED")).length;
  const latestHandover = handovers[0] ?? null;
  const thrReady = latestHandover ? String(latestHandover.status ?? "") === "PENDING_BENEFICIARY_ACK" : false;

  const strip =
    cat === "pregnant"
      ? gestWeek
        ? `${gestWeek}w • Pregnant`
        : m.label
      : ageText
        ? `${ageText} • ${m.label}`
        : m.label;

  const hero = `${card.pseudonym_id} • ${card.awc_name ?? card.awc_id}`;

  const kpis: FamilyMember["kpis"] =
    cat === "pregnant"
      ? [
          {
            label: "Haemoglobin",
            value: hbVal !== null ? `${hbVal.toFixed(1)} g/dL` : "—",
            sub: hbVal !== null ? (hbVal < 7 ? "Severe" : hbVal < 11 ? "Anaemia" : "Normal") : "Not tested",
          },
          {
            label: "ANC Visits",
            value: `${card.recent_anc_visits.length}`,
            sub: "recorded",
          },
          {
            label: "THR Ration",
            value: `${verifiedHandovers} / ${handovers.length}`,
            sub: "confirmed",
          },
        ]
      : cat === "preschool"
        ? [
            {
              label: "Days Present",
              value: `${card.daily_track_summary?.days_present ?? 0}`,
              sub: "this month",
            },
            {
              label: "Meals Served",
              value: `${card.daily_track_summary?.hot_cooked_meals ?? 0}`,
              sub: "hot meals",
            },
            {
              label: "Latest Weight",
              value: weightKg !== null ? `${weightKg.toFixed(1)} kg` : "—",
              sub: measDateIso ?? "Not weighed",
            },
          ]
        : cat === "adolescent"
          ? [
              {
                label: "Haemoglobin",
                value:
                  typeof card.latest_adolescent_assessment?.hb_g_dl === "number"
                    ? `${Number(card.latest_adolescent_assessment.hb_g_dl).toFixed(1)} g/dL`
                    : "—",
                sub: "latest check",
              },
              {
                label: "BMI",
                value:
                  typeof card.latest_adolescent_assessment?.bmi === "number"
                    ? `${Number(card.latest_adolescent_assessment.bmi).toFixed(1)}`
                    : "—",
                sub: "assessment",
              },
              {
                label: "IFA Tablets",
                value: `${Number(card.latest_adolescent_assessment?.ifa_tablets_given ?? 0)}`,
                sub: "given",
              },
            ]
          : [
              {
                label: "Latest Weight",
                value: weightKg !== null ? `${weightKg.toFixed(1)} kg` : "—",
                sub: whzVal !== null ? `WHZ ${whzVal.toFixed(1)}` : measDateIso ?? "Not weighed",
              },
              {
                label: "THR Ration",
                value: `${handovers.length}`,
                sub: handovers.length ? (thrReady ? "Action needed" : "Recorded") : "None yet",
              },
              {
                label: "Cases",
                value: `${card.recent_cases.length}`,
                sub: card.recent_cases.length ? String(card.recent_cases[0]?.status ?? "Active") : "Normal",
              },
            ];

  const rows: FamilyMember["rows"] =
    cat === "pregnant"
      ? [
          { page: "thr", icon: "inventory_2", tile: "bg-[#E6F5F6] text-[#0B7F8A]", label: "Take-Home Ration (THR)", pill: handovers.length ? (thrReady ? "Ready" : "Recorded") : undefined, tone: thrReady ? "warn" : "ok" },
          { page: "pregnancy", icon: "favorite", tile: "bg-[#FCE7F3] text-[#9D174D]", label: "Pregnancy & Health Details" },
          { page: "anc", icon: "clinical_notes", tile: "bg-[#E0F2FE] text-[#0369A1]", label: "ANC Checkups", pill: `${card.recent_anc_visits.length}`, tone: "ok" },
        ]
      : cat === "lactating"
        ? [
            { page: "thr", icon: "inventory_2", tile: "bg-[#E6F5F6] text-[#0B7F8A]", label: "Take-Home Ration (THR)", pill: handovers.length ? "Recorded" : undefined, tone: "ok" },
            { page: "delivery", icon: "breastfeeding", tile: "bg-[#EDE9FE] text-[#6D28D9]", label: "Delivery & Post-Birth" },
            { page: "visits", icon: "home_health", tile: "bg-[#DCFCE7] text-[#15803D]", label: "Home Visits", pill: `${card.post_discharge_tasks.length}` },
          ]
        : cat === "preschool"
          ? [
              { page: "meals", icon: "restaurant", tile: "bg-[#FEF3C7] text-[#B45309]", label: "Attendance & Hot Cooked Meal", pill: `${card.daily_track_summary?.days_present ?? 0}d`, tone: "ok" },
              { page: "growth", icon: "monitoring", tile: "bg-[#DCFCE7] text-[#15803D]", label: "Growth Monitoring", pill: weightKg !== null ? `${weightKg.toFixed(1)} kg` : undefined, tone: "ok" },
              { page: "vaccines", icon: "vaccines", tile: "bg-[#E0F2FE] text-[#0369A1]", label: "Vaccination Schedule" },
            ]
          : cat === "adolescent"
            ? [
                { page: "ifa", icon: "medication", tile: "bg-[#EDE9FE] text-[#6D28D9]", label: "Iron & Folic Acid (IFA)" },
                { page: "growth", icon: "monitoring", tile: "bg-[#DCFCE7] text-[#15803D]", label: "Health & Growth Details" },
              ]
            : [
                { page: "thr", icon: "inventory_2", tile: "bg-[#E6F5F6] text-[#0B7F8A]", label: "Take-Home Ration (THR)", pill: handovers.length ? (thrReady ? "Ready" : "Recorded") : undefined, tone: thrReady ? "warn" : "ok" },
                { page: "growth", icon: "monitoring", tile: "bg-[#DCFCE7] text-[#15803D]", label: "Growth & Malnutrition Status", pill: weightKg !== null ? `${weightKg.toFixed(1)} kg` : undefined, tone: "ok" },
                { page: "vaccines", icon: "vaccines", tile: "bg-[#FEF3C7] text-[#B45309]", label: "Vaccination & Health Details" },
                ...(card.birth_records.length > 0
                  ? [{ page: "birth" as const, icon: "baby_changing_station", tile: "bg-[#E6F5F6] text-[#0B7F8A]", label: "Birth Details" }]
                  : []),
                ...(card.post_discharge_tasks.length > 0
                  ? [{ page: "visits" as const, icon: "home_health", tile: "bg-[#DCFCE7] text-[#15803D]", label: "Follow-Up Visits", pill: `${card.post_discharge_tasks.length}`, tone: "warn" as const }]
                  : []),
              ];

  const firstBirth = card.birth_records[0] ?? null;

  return {
    pid: card.pseudonym_id,
    name: card.full_name,
    category: cat,
    icon: m.icon,
    tile: m.tile,
    strip,
    hero,
    kpis,
    rows,
    awcId: card.awc_id,
    awcName: card.awc_name ?? null,
    workerName: card.worker_name ?? null,
    workerRole: card.worker_role ?? null,
    dobIso: card.dob,
    sex: card.sex,
    exactEddDate: eddIso,
    exactDeliveryDate: deliveryIso,
    exactLatestMeasDate: measDateIso,
    qrPayload: card.qr_payload ?? null,
    liveCard: card,
    thr: {
      packets: handovers.length ? `${handovers.length} recorded` : "No THR record yet",
      item: "Poshtik Aahar / THR",
      ready: thrReady,
      nextDays: 0,
      history: [],
    },
    pregnancy:
      cat === "pregnant"
        ? {
            eddDays: 0,
            month: gestWeek ? `Week ${gestWeek}` : "Recorded",
            gain: weightKg !== null ? `${weightKg.toFixed(1)} kg` : "—",
            hb: hbVal !== null ? `${hbVal.toFixed(1)} g/dL` : "—",
            hbTag: hbVal !== null ? (hbVal < 7 ? "Severe Anaemia" : hbVal < 11 ? "Anaemia" : "Normal") : "Pending",
            history: card.recent_anc_visits.map((v, i) => ({
              days: -(i + 1),
              text: `${String(v.visit_date ?? "")} · ${v.hb_g_dl ? `Hb ${v.hb_g_dl} g/dL` : "ANC visit"}${v.bp_mmhg ? ` · BP ${v.bp_mmhg}` : ""}`,
            })),
          }
        : undefined,
    anc:
      cat === "pregnant"
        ? {
            next: card.recent_anc_visits.length > 0 ? "Latest ANC Checkup" : "ANC Checkup",
            dueDays: 0,
            history: card.recent_anc_visits.map((v, i) => ({
              title: `ANC Visit (${String(v.visit_date ?? "")})`,
              days: -(i + 1),
              sub: String(v.visit_date ?? ""),
              pill: v.hb_g_dl ? `Hb ${v.hb_g_dl}` : "Done",
              tone: typeof v.hb_g_dl === "number" && v.hb_g_dl < 11 ? "warn" : "ok",
            })),
          }
        : undefined,
    growth: {
      banner: `${card.full_name} • ${card.pseudonym_id}`,
      latestDays: 0,
      weight: weightKg !== null ? `${weightKg.toFixed(1)} kg` : "—",
      height: heightCm !== null ? `${heightCm.toFixed(1)} cm` : "—",
      third: [
        muacCm !== null ? "MUAC" : "WHZ",
        muacCm !== null ? `${muacCm.toFixed(1)} cm` : whzVal !== null ? `${whzVal.toFixed(2)}` : "—",
      ],
      history: allMeas.map((mr, idx) => ({
        days: -(idx + 1),
        text: `${String(mr.measurement_date ?? "")} • ${typeof mr.weight_kg === "number" ? `${Number(mr.weight_kg).toFixed(1)} kg` : "—"}${typeof mr.height_cm === "number" ? ` • ${Number(mr.height_cm).toFixed(1)} cm` : ""}`,
        pill: String(mr.quality_status ?? "VALID"),
      })),
    },
    meals:
      cat === "preschool"
        ? {
            today: `Present ${card.daily_track_summary?.days_present ?? 0} days this month`,
            days: `Snacks ${card.daily_track_summary?.morning_snacks ?? 0} · Hot meals ${card.daily_track_summary?.hot_cooked_meals ?? 0}`,
            pct: `${card.daily_track_summary?.days_present ?? 0}d`,
            history: [],
          }
        : undefined,
    delivery:
      cat === "lactating"
        ? {
            deliveredDays: 0,
            month: "Lactating Mother",
            untilDays: 0,
            history: [],
          }
        : undefined,
    birth: firstBirth
      ? {
          name: card.full_name,
          age: ageText ? `Age: ${ageText}` : card.pseudonym_id,
          bornDays: 0,
          weight: typeof firstBirth.birth_weight_kg === "number" ? `${Number(firstBirth.birth_weight_kg).toFixed(2)} kg` : "Not Recorded",
          gender: card.sex === "F" ? "Female" : card.sex === "M" ? "Male" : card.sex,
          place: card.awc_name ?? card.awc_id,
        }
      : undefined,
    visits: {
      next: card.post_discharge_tasks.length ? "Post-Discharge Follow-up" : "Home Visits",
      dueDays: 0,
      kind: card.awc_id,
      history: card.post_discharge_tasks.map((task, idx) => ({
        title: `Day-${String(task.day_offset ?? "")} Follow-up`,
        days: -(idx + 1),
        sub: String(task.due_date ?? ""),
        pill: String(task.status ?? "PENDING"),
        tone: String(task.status ?? "") === "COMPLETED" ? "ok" : "warn",
      })),
    },
    vaccines: {
      who: `${card.full_name} • ${ageText || card.pseudonym_id}`,
      next: "View UIP Immunization Schedule",
      dueDays: 0,
      history: [],
    },
    ifa:
      cat === "adolescent"
        ? {
            taken: `${Number(card.latest_adolescent_assessment?.ifa_tablets_given ?? 0)} tablets recorded`,
            history: [],
          }
        : undefined,
  };
}

function useFamilyMembersData(requestedPid: string | null): {
  isLive: boolean;
  members: LiveMemberView[];
  active: LiveMemberView | null;
  loading: boolean;
  error: boolean;
} {
  const isLive = apiClient.getMode() === "live";
  const [liveCards, setLiveCards] = useState<LiveMemberView[]>([]);
  const [loading, setLoading] = useState(isLive);
  const [error, setError] = useState(false);

  useEffect(() => {
    if (!isLive || !familySignedIn()) {
      setLoading(false);
      return;
    }
    let active = true;
    setLoading(true);
    setError(false);
    void phase3Client
      .getBeneficiaryDashboard()
      .then((res) => {
        if (active) setLiveCards(res.members.map(mapDashboardCardToView));
      })
      .catch(() => {
        if (active) setError(true);
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [isLive]);

  if (!isLive) {
    const mockViews: LiveMemberView[] = FAMILY_MEMBERS.map((m) => ({
      ...m,
      awcId: "AWC-GDC-001",
      awcName: "Gadchiroli",
      workerName: null,
      workerRole: null,
      dobIso: m.birth
        ? daysFromToday(m.birth.bornDays).slice(0, 10)
        : m.category === "toddler"
          ? daysFromToday(-485).slice(0, 10)
          : daysFromToday(-60).slice(0, 10),
      sex: m.birth?.gender ?? "M",
    }));
    const activeMock = findMember(requestedPid);
    const activeView = mockViews.find((v) => v.pid === activeMock.pid) ?? mockViews[0];
    return { isLive: false, members: mockViews, active: activeView, loading: false, error: false };
  }

  const matched = requestedPid ? liveCards.find((m) => m.pid === requestedPid) : null;
  return {
    isLive: true,
    members: liveCards,
    active: matched ?? liveCards[0] ?? null,
    loading,
    error,
  };
}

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
function Shell({
  title,
  member,
  awcId,
  children,
}: {
  title?: string;
  member?: LiveMemberView | null;
  awcId?: string | null;
  children: ReactNode;
}) {
  const x = useWords();
  return (
    <div className="mx-auto flex min-h-screen w-full max-w-[480px] flex-col bg-[#F6F7F9] text-[#191C1E]">
      <FamilyHeader awcId={awcId ?? member?.awcId} />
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

export function FamilyDashboardPage() {
  const x = useWords();
  const local = useLocalName();
  const dateText = useDateText();
  const { toast } = useStitch();
  const [params, setParams] = useSearchParams();
  const { isLive, members, active: member, loading, error } = useFamilyMembersData(params.get("member"));

  if (isLive && loading) {
    return (
      <Shell>
        <ActiveOtpCard />
        <p role="status" className="py-8 text-center text-[14px] text-[#5C5F60]">{x("Loading family dashboard...")}</p>
      </Shell>
    );
  }

  if (!member) {
    return (
      <Shell>
        <ActiveOtpCard />
        <article className={CARD}>
          <p className="text-[14px] font-semibold">
            {error ? x("Could not load your family records.") : x("No beneficiaries are linked to this phone number yet.")}
          </p>
          <Link to="/family/consent" className="text-[14px] font-bold text-[#0B7F8A] underline">
            {x("Open My Consents")}
          </Link>
        </article>
      </Shell>
    );
  }

  const link = (page: ServicePage) => `/family/s/${page}?member=${encodeURIComponent(member.pid)}`;
  const workerTitle = isLive
    ? member.workerName ?? x("Anganwadi Worker")
    : `${local("Shanti")} ${x("Tai")}`;
  const workerSub = isLive
    ? `${member.workerRole ?? "AWW"} • ${member.awcName ? `${member.awcName} (${member.awcId})` : member.awcId}`
    : x("ASHA / AWW • Sector Gadchiroli");

  return (
    <Shell awcId={member.awcId}>
      <ActiveOtpCard />
      <section className="flex flex-col gap-2">
        <h2 className="text-[16px] font-semibold leading-[22px]">{x("Family members")}</h2>
        <div role="tablist" aria-label={x("Linked family beneficiaries")} className="-mx-4 flex items-stretch gap-2 overflow-x-auto px-4 pb-1">
          {members.map((item) => {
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
                  <span className="whitespace-nowrap text-[14px] font-semibold leading-5">
                    {isLive ? item.name : local(item.name.split(" ")[0])}
                  </span>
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
              <h2 className="text-[18px] font-bold leading-6">{isLive ? member.name : local(member.name)}</h2>
              <span role="status" className="inline-flex items-center rounded-full bg-[#DCFCE7] px-2 py-0.5 text-[12px] font-bold text-[#15803D]">
                {x("Active")}
              </span>
            </div>
            <span className="text-[13px] text-[#5C5F60]">{isLive ? member.hero : x(member.hero)}</span>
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
        <Link
          to={`/family/consent?member=${encodeURIComponent(member.pid)}`}
          className="flex min-h-14 items-center justify-between gap-2 rounded-[12px] border border-[#E5E7EB] bg-white px-3 py-2 hover:bg-[#E6F5F6]"
        >
          <div className="flex min-w-0 items-center gap-3">
            <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-[6px] bg-[#E6F5F6] text-[#0B7F8A]">
              <Icon name="shield" className="text-[18px]" />
            </span>
            <span className="text-[14px] font-semibold leading-5">{x("My Consents (DPDP)")}</span>
          </div>
          <Icon name="chevron_right" className="text-[18px] text-[#5C5F60]" />
        </Link>
      </section>

      <article className="flex items-center justify-between gap-2 rounded-[12px] border border-[#E5E7EB] bg-[#E6F5F6] p-3">
        <div className="flex min-w-0 items-center gap-3">
          <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-full bg-white text-[#0B7F8A]">
            <Icon name="support_agent" className="text-[18px]" />
          </span>
          <div className="flex min-w-0 flex-col">
            <span className="text-[14px] font-semibold">{workerTitle}</span>
            <span className="text-[13px] text-[#5C5F60]">{workerSub}</span>
          </div>
        </div>
        <button
          type="button"
          onClick={() => {
            if (isLive) {
              toast(`${workerTitle} · ${member.awcId}`);
            } else {
              callPhone(ASHA_PHONE);
            }
          }}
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
  const x = useWords();
  const { isLive, active: member, loading } = useFamilyMembersData(params.get("member"));
  if (!(page in TITLES)) return <Navigate to="/family/services" replace />;
  const key = page as ServicePage;
  if (isLive && loading) {
    return (
      <Shell title={TITLES[key]}>
        <p role="status" className="py-6 text-center text-[14px] text-[#5C5F60]">{x("Loading...")}</p>
      </Shell>
    );
  }
  if (!member) {
    return (
      <Shell title={TITLES[key]}>
        <p className="text-[14px] text-[#5C5F60]">{x("Nothing recorded yet.")}</p>
      </Shell>
    );
  }
  return (
    <Shell title={TITLES[key]} member={member}>
      <ServiceBody page={key} member={member} isLive={isLive} />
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

function ServiceBody({ page, member, isLive }: { page: ServicePage; member: LiveMemberView; isLive: boolean }) {
  const x = useWords();
  const local = useLocalName();
  const dateText = useDateText();
  const month = useMonth();
  const [ifaDone, setIfaDone] = useState(false);
  const none = <p className="text-[14px] text-[#5C5F60]">{x("Nothing recorded yet.")}</p>;

  switch (page) {
    case "thr": {
      if (isLive) {
        const handovers = member.liveCard?.recent_handovers ?? [];
        if (handovers.length === 0) return none;
        return (
          <Section title="THR HANDOVER HISTORY">
            {handovers.map((h, index) => (
              <Line key={String(h.handover_id ?? index)} first={index === 0}>
                <div className="flex flex-col">
                  <span className="text-[14px] font-semibold">{String(h.item_type ?? "THR")}</span>
                  <span className="text-[13px] text-[#5C5F60]">
                    {typeof h.initiated_at === "string" ? dateText(h.initiated_at) : ""}
                  </span>
                </div>
                <Pill
                  text={String(h.status ?? "RECORDED").replace(/_/g, " ")}
                  tone={String(h.status ?? "").includes("VERIFIED") ? "ok" : "warn"}
                />
              </Line>
            ))}
          </Section>
        );
      }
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
                  <h2 className="text-[16px] font-semibold">{isLive ? member.name : local(member.name)}</h2>
                  <span className="text-[13px] text-[#5C5F60]">{x("Current Pregnancy")}</span>
                </div>
              </div>
              <Pill text="Active" />
            </header>
            <ul className="flex flex-col gap-2 border-t border-[#E5E7EB] pt-1">
              <KeyValue
                first
                label="Expected Delivery Date"
                value={isLive ? (member.exactEddDate ? dateText(member.exactEddDate) : "—") : dateText(daysFromToday(p.eddDays))}
              />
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
            {p.history.length === 0 ? (
              <p className="py-2 text-[14px] text-[#5C5F60]">{x("Nothing recorded yet.")}</p>
            ) : (
              p.history.map((row, index) => (
                <Line key={row.text + index} first={index === 0}>
                  <span className="text-[14px] font-semibold tabular-nums">
                    {isLive ? "" : dateText(daysFromToday(row.days))}
                  </span>
                  <span className="text-[14px] text-[#5C5F60] tabular-nums">{row.text}</span>
                </Line>
              ))
            )}
          </Section>
        </>
      );
    }
    case "anc": {
      const anc = member.anc;
      if (!anc) return none;
      return (
        <>
          <TitleCard
            icon="clinical_notes"
            tile="bg-[#E0F2FE] text-[#0369A1]"
            title={x(anc.next)}
            sub={
              isLive
                ? anc.history[0]?.sub
                  ? `${dateText(anc.history[0].sub)} • ${member.awcId}`
                  : member.awcId
                : `${x("Due")} ${dateText(daysFromToday(anc.dueDays))}`
            }
            pill={isLive ? `${anc.history.length} recorded` : "Upcoming"}
            tone={isLive ? "ok" : "warn"}
          />
          {anc.history.length === 0 ? (
            <Section title="CHECKUP HISTORY">
              <p className="py-2 text-[14px] text-[#5C5F60]">{x("Nothing recorded yet.")}</p>
            </Section>
          ) : (
            <History title="CHECKUP HISTORY" rows={anc.history} />
          )}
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
              <span className="text-[12px] font-bold">{isLive ? g.banner : x(g.banner)}</span>
              <h2 className="text-[16px] font-semibold">{x("Growth Monitoring")}</h2>
              <p className="text-[13px]">
                {x("Latest check")} • {isLive ? (member.exactLatestMeasDate ? dateText(member.exactLatestMeasDate) : "—") : dateText(daysFromToday(g.latestDays))}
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
            {g.history.length === 0 ? (
              <p className="py-2 text-[14px] text-[#5C5F60]">{x("Nothing recorded yet.")}</p>
            ) : (
              g.history.map((row, index) => (
                <Line key={row.text + index} first={index === 0}>
                  <div className="flex flex-col">
                    {!isLive && <span className="text-[14px] font-semibold tabular-nums">{dateText(daysFromToday(row.days))}</span>}
                    <span className="text-[13px] text-[#5C5F60] tabular-nums">{row.text}</span>
                  </div>
                  <Pill text={row.pill} />
                </Line>
              ))
            )}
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
                  <h2 className="text-[16px] font-semibold">{isLive ? member.name : local(member.name)}</h2>
                  <span className="text-[13px] text-[#5C5F60]">{x("Post-Delivery Status")}</span>
                </div>
              </div>
              <Pill text="Normal • Done" />
            </header>
            <ul className="flex flex-col gap-2 border-t border-[#E5E7EB] pt-1">
              <KeyValue
                first
                label="Delivery Date"
                value={isLive ? (member.exactDeliveryDate ? dateText(member.exactDeliveryDate) : "—") : dateText(daysFromToday(d.deliveredDays))}
              />
              <KeyValue label="Post-Delivery Month" value={x(d.month)} />
              {!isLive && (
                <KeyValue
                  label="Lactation THR Eligibility"
                  value={`${x("Active till")} ${dateText(daysFromToday(d.untilDays))}`}
                  valueClass="text-[#15803D]"
                />
              )}
              <KeyValue label="Mother Postnatal Check" value={<Pill text="Normal • Done" />} />
            </ul>
          </article>
          {d.history.length > 0 && <History title="POSTNATAL HISTORY" rows={d.history} />}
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
                <h2 className="text-[16px] font-semibold">{isLive ? b.name : local(b.name)}</h2>
                <span className="text-[13px] text-[#5C5F60]">{x(b.age)}</span>
              </div>
            </div>
            <Pill text="Verified" />
          </header>
          <ul className="flex flex-col gap-2 border-t border-[#E5E7EB] pt-1">
            <KeyValue first label="Child Name" value={isLive ? b.name : local(b.name)} />
            <KeyValue label="Date of Birth" value={isLive ? dateText(member.dobIso) : dateText(daysFromToday(b.bornDays))} />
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
            sub={isLive ? `${v.kind} • ${v.history.length} scheduled` : `${x("Due")} ${dateText(daysFromToday(v.dueDays))} • ${v.kind}`}
            pill={isLive ? `${v.history.length}` : "Upcoming"}
            tone={isLive ? "ok" : "warn"}
          />
          {v.history.length === 0 ? (
            <Section title="VISIT HISTORY">
              <p className="py-2 text-[14px] text-[#5C5F60]">{x("Nothing recorded yet.")}</p>
            </Section>
          ) : (
            <History title="VISIT HISTORY" rows={v.history} />
          )}
        </>
      );
    }
    case "vaccines": {
      const v = member.vaccines;
      if (!v) return none;
      const derivedDob = isLive
        ? member.dobIso
        : member.birth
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
          {!isLive && (
            <>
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
          )}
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
  const { isLive, members, active: member, loading } = useFamilyMembersData(params.get("member"));
  const [copied, setCopied] = useState(false);

  if (isLive && loading) {
    return (
      <Shell title="Verification QR">
        <p role="status" className="py-6 text-center text-[14px] text-[#5C5F60]">{x("Loading...")}</p>
      </Shell>
    );
  }
  if (!member) {
    return (
      <Shell title="Verification QR">
        <p className="text-[14px] text-[#5C5F60]">{x("No linked beneficiary QR pass found.")}</p>
      </Shell>
    );
  }

  const qrAwc = isLive ? member.awcId : "AWC-GDC-001";
  const qrCentreLabel = isLive
    ? `${member.awcId}${member.awcName ? ` • ${member.awcName}` : ""}`
    : x("AWC-GDC-001 • Gadchiroli");
  const liveQrPayload = (member.qrPayload ?? member.liveCard?.qr_payload ?? "").trim();
  const payload = isLive ? liveQrPayload : `PS:C:${member.pid}:${qrAwc}:CAFEBABE`;
  const share = async () => {
    const text = `${member.name} — ${member.pid}`;
    if (navigator.share) await navigator.share({ title: "PoshanSetu", text }).catch(() => undefined);
    else toast(x("Sharing is not available on this phone."));
  };
  const download = async () => {
    if (!payload) {
      toast(x("Signed QR pass is not ready yet."));
      return;
    }
    const { default: QRCode } = await import("qrcode");
    const url = await QRCode.toDataURL(payload, { width: 600, margin: 2 });
    const a = document.createElement("a");
    a.href = url;
    a.download = `${member.pid}.png`;
    a.click();
  };
  return (
    <Shell title="Verification QR" member={member} awcId={qrAwc}>
      <div role="tablist" aria-label={x("Select family member QR pass")} className="flex items-stretch gap-2 overflow-x-auto pb-1">
        {members.map((item) => {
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
              <span className="text-[14px] font-semibold">{isLive ? item.name : local(item.name.split(" ")[0])}</span>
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
              <h2 className="text-[18px] font-bold">{isLive ? member.name : local(member.name)}</h2>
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
          <div className="flex h-[200px] w-[200px] items-center justify-center overflow-hidden rounded-[6px] bg-white p-2 [&_img]:h-full [&_img]:w-full [&_img]:max-w-full">
            {payload ? (
              <QrImage text={payload} alt={x("Beneficiary Verification QR Code")} />
            ) : (
              <p className="px-3 text-center text-[12px] text-[#5C5F60]">{x("Signed QR pass unavailable — refresh or contact your AWW.")}</p>
            )}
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
          <span className="text-[13px] text-[#5C5F60]">{qrCentreLabel}</span>
        </div>
        <div className="flex w-full items-center justify-center gap-1 rounded-[12px] bg-[#DCFCE7] px-3 py-2 text-center text-[#15803D]">
          <Icon name="offline_pin" className="shrink-0 text-[16px]" />
          <span className="text-[12px] font-bold">{x("Works offline • Show at AWC, clinic, or ration pickup")}</span>
        </div>
      </article>

      <div className="flex flex-col gap-2">
        <button
          type="button"
          disabled={!payload}
          onClick={() => void download()}
          className="inline-flex min-h-12 w-full items-center justify-center gap-2 rounded-[10px] bg-[#0B7F8A] px-4 text-[15px] font-bold text-white disabled:opacity-45"
        >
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
