import { useEffect, useState, type ReactNode } from "react";
import { MEMBER_ART } from "./familyArt";
import { useLocalName } from "../../i18n/names";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";
import { apiClient } from "../../api/client";
import { phase3Client } from "../../api/phase3Client";
import type { BeneficiaryProfileResponse, GrievanceTicketResponse, HouseholdMemberSummary } from "../../api/phase3Types";
import infantArt from "../../assets/art/cat-infant.jpg";
import pregnantArt from "../../assets/art/cat-pregnant.jpg";
import lactatingArt from "../../assets/art/cat-lactating.jpg";
import adolescentArt from "../../assets/art/cat-adolescent.jpg";
import toddlerArt from "../../assets/art/cat-toddler.jpg";
import preschoolArt from "../../assets/art/cat-preschool.jpg";
import { familyPhone, familySignedIn, familySignOut } from "./FamilyLogin";
import { addTicket, FAMILY_MEMBERS, MAX_MEMBERS, readSmsPrefs, saveSmsPrefs, ASHA_PHONE, callPhone, readTickets, SUPERVISOR_PHONE, useFamilyKyc, type MemberCategory, type Ticket } from "./familyStore";
import { useDateText } from "../frontline/ChildPages";
import { Empty, Header, LanguageSelect, Main, OnlinePill, SectionTitle } from "../../core/ui/layout";
import { Icon, type IconName } from "../../core/ui/Icon";
import beneficiaryArt from "../../assets/art/role-beneficiary.jpg";
import { PhotoButton, useStitch, useWords } from "../../core/ui/stitch";

/** The browser's speech-to-text, where the phone has it. */
interface SpeechLike {
  lang: string;
  onresult: (event: { results: ArrayLike<ArrayLike<{ transcript: string }>> }) => void;
  start: () => void;
}

const CENTRES = [
  { id: "AWC-GDC-001", name: "Aheri Central AWC" },
  { id: "AWC-GDC-002", name: "Aheri Pada AWC" },
  { id: "AWC-GDC-007", name: "Mulchera AWC" },
];

/** Registration categories in the order shown; 2–4 are children. */
const CATEGORIES = [
  { label: "Pregnant Woman", art: pregnantArt },
  { label: "Lactating Mother", art: lactatingArt },
  { label: "Children (0–6 M)", art: infantArt },
  { label: "Children (6M–3Y)", art: toddlerArt },
  { label: "Children (3–6 Y)", art: preschoolArt },
  { label: "Adolescent Girls", art: adolescentArt },
];
const isChild = (category: number) => category >= 2 && category <= 4;

/** Expected delivery date from the current week of pregnancy (40 weeks in all). */
function eddFromWeek(week: number): string {
  return new Date(Date.now() + (40 - week) * 7 * 86_400_000).toISOString().slice(0, 10);
}

/** A Girl / Boy pair of buttons. */
function SexChoice({ label, value, onChange }: { label: string; value: "F" | "M" | null; onChange: (value: "F" | "M") => void }) {
  const { t } = useTranslation("common");
  return (
    <div className="flex flex-col gap-1.5">
      <span className="font-noto text-a-label-md text-on-surface">{label} <span className="font-bold text-error">*</span></span>
      <div className="grid grid-cols-2 gap-2" role="radiogroup" aria-label={label}>
        {(["F", "M"] as const).map((one) => (
          <button
            key={one}
            type="button"
            role="radio"
            aria-checked={value === one}
            className={`min-h-[52px] rounded-lg border font-noto text-a-label-lg font-semibold transition-all ${
              value === one ? "border-[#00666f] bg-[#00666f] text-on-primary" : "border-[#E5E7EB] bg-surface-container-lowest text-on-surface"
            }`}
            onClick={() => onChange(one)}
          >
            {t(one === "F" ? "family.girl" : "family.boy")}
          </button>
        ))}
      </div>
    </div>
  );
}

/** One labelled input in the registration form's style. */
function RegField({ label, icon, required = true, children }: { label: string; icon: string; required?: boolean; children: ReactNode }) {
  return (
    <label className="flex flex-col gap-1.5">
      <span className="font-noto text-a-label-md text-on-surface">
        {label} {required && <span className="font-bold text-error">*</span>}
      </span>
      <span className="h-13 min-h-[52px] px-3.5 bg-surface-container-lowest rounded-lg shadow-sm flex items-center gap-2.5 focus-within:bg-white focus-within:ring-2 focus-within:ring-primary transition-all border border-[#E5E7EB]">
        <span className="material-symbols-outlined text-on-surface-variant text-[20px]" aria-hidden="true">{icon}</span>
        {children}
      </span>
    </label>
  );
}

const REG_INPUT = "w-full bg-transparent font-noto text-a-body-md text-on-surface outline-none placeholder:text-outline";

export function resolveMemberCategory(category: string, dob?: string | null): MemberCategory {
  const upper = category.toUpperCase();
  if (upper === "PREGNANT") return "pregnant";
  if (upper === "LACTATING") return "lactating";
  if (upper === "ADOLESCENT") return "adolescent";
  if (dob) {
    const birth = new Date(`${dob}T00:00:00`);
    if (!Number.isNaN(birth.getTime())) {
      const days = Math.floor((Date.now() - birth.getTime()) / 86_400_000);
      const months = days / 30.4375;
      if (months < 6) return "infant";
      if (months < 36) return "toddler";
      return "preschool";
    }
  }
  return "toddler";
}

export function useLiveBeneficiaryMe(enabled = true): {
  me: BeneficiaryProfileResponse | null;
  loading: boolean;
  error: boolean;
  reload: () => void;
} {
  const isLive = apiClient.getMode() === "live" && familySignedIn();
  const [me, setMe] = useState<BeneficiaryProfileResponse | null>(null);
  const [loading, setLoading] = useState(enabled && isLive);
  const [error, setError] = useState(false);
  const [tick, setTick] = useState(0);

  useEffect(() => {
    if (!enabled || !isLive) {
      setLoading(false);
      return;
    }
    let active = true;
    setLoading(true);
    setError(false);
    void phase3Client
      .getBeneficiaryMe()
      .then((res) => {
        if (active) setMe(res);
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
  }, [enabled, isLive, tick]);

  return { me, loading, error, reload: () => setTick((n) => n + 1) };
}

/** The same heading bar as the worker's home: app name, online dot, centre, language and help. */
export function FamilyHeader({ awcId }: { awcId?: string | null }) {
  const { t } = useTranslation("common");
  const isLive = apiClient.getMode() === "live";
  const { me } = useLiveBeneficiaryMe(!awcId && isLive);
  const resolvedAwc = awcId ?? (isLive ? (me?.primary_awc_id ?? me?.members[0]?.awc_id ?? null) : FAMILY_AWC);
  return (
    <Header
      title={t("app_name")}
      subtitle={resolvedAwc ? t("dash.centre", { id: resolvedAwc }) : t("roles.beneficiary")}
      beside={<OnlinePill />}
      action={<LanguageSelect />}
    />
  );
}

const FAMILY_AWC = "AWC-GDC-001";

const FAMILY_TABS = [
  { key: "services", to: "/family/services", icon: "home", label: "" },
  { key: "verify", to: "/family/verify", icon: "badge", label: "Verify/KYC" },
  { key: "help", to: "/family/help", icon: "support_agent", label: "Support" },
  { key: "profile", to: "/family/profile", icon: "person", label: "" },
] as const;

/** The family bottom bar: Services, Verify/KYC, Support and Profile, like the other roles' bars. */
export function FamilyNav({ active }: { active: (typeof FAMILY_TABS)[number]["key"] | null }) {
  const { t } = useTranslation("common");
  const x = useWords();
  return (
    <nav className="sticky bottom-0 w-full z-50 pb-safe bg-white shadow-[0_-2px_10px_rgba(0,0,0,0.04)]">
      <div className="flex justify-around items-center h-16 px-1">
        {FAMILY_TABS.map((tab) => (
          <Link
            key={tab.key}
            to={tab.to}
            aria-current={active === tab.key ? "page" : undefined}
            className={`flex flex-col items-center justify-center gap-0.5 min-w-[64px] h-12 transition-colors ${
              active === tab.key ? "text-[#0E9AA7] font-semibold" : "text-on-surface-variant hover:text-on-surface"
            }`}
          >
            <span className="material-symbols-outlined text-[22px]" aria-hidden="true">{tab.icon}</span>
            <span className="font-noto text-a-label-sm leading-tight text-center">
              {tab.label ? x(tab.label) : t(tab.key === "services" ? "nav.home" : "nav.profile")}
            </span>
          </Link>
        ))}
      </div>
    </nav>
  );
}

/** The family's profile, laid out like the staff profile page: who they are, details, and account. */
/** Settings: SMS and notification choices (moved here from the Support page). */
function SmsSettings() {
  const { t } = useTranslation("common");
  const x = useWords();
  const { toast } = useStitch();
  const [smsOpen, setSmsOpen] = useState(false);
  const [smsPrefs, setSmsPrefs] = useState(readSmsPrefs);
  return (
    <>
      <SectionTitle icon="settings">{t("settings.title")}</SectionTitle>
      <div className="space-y-2">
        <button type="button" className="w-full text-left h-16 px-3 bg-surface-container-lowest rounded-lg shadow-sm flex items-center justify-between gap-3 active:bg-surface-container-low transition-colors" aria-expanded={smsOpen} onClick={() => setSmsOpen(!smsOpen)}>
          <div className="flex items-center gap-3 min-w-0">
            <div className="w-10 h-10 rounded-lg bg-surface-container-high flex items-center justify-center shrink-0">
              <span className="material-symbols-outlined text-primary text-[22px]" aria-hidden="true">chat</span>
            </div>
            <div className="min-w-0">
              <h4 className="font-noto text-a-body-md-medium text-on-surface truncate">
                {x("SMS Notification Preferences")}
              </h4>
            </div>
          </div>
          <span className="material-symbols-outlined text-outline text-[20px]" aria-hidden="true">{smsOpen ? "expand_less" : "expand_more"}</span>
        </button>
        {smsOpen && (
          <div className="rounded-lg border border-[#E5E7EB] bg-surface-container-lowest divide-y divide-[#E5E7EB]">
            {(["grievance", "ration", "vaccine", "checkup"] as const).map((key) => (
              <div key={key} className="flex min-h-[56px] items-center justify-between gap-3 px-3">
                <span className="font-noto text-a-body-md-medium text-on-surface">{t(`sms.${key}`)}</span>
                <span className="grid shrink-0 grid-cols-2 overflow-hidden rounded-lg border border-[#E5E7EB]" role="group" aria-label={t(`sms.${key}`)}>
                  {[true, false].map((on) => (
                    <button
                      key={String(on)}
                      type="button"
                      aria-pressed={smsPrefs[key] === on}
                      className={`min-h-[40px] px-3 font-noto text-a-label-md font-semibold ${
                        smsPrefs[key] === on ? (on ? "bg-[#00666f] text-white" : "bg-[#64748b] text-white") : "bg-white text-on-surface-variant"
                      }`}
                      onClick={() => {
                        const next = { ...smsPrefs, [key]: on };
                        if (!saveSmsPrefs(next)) return;
                        setSmsPrefs(next);
                        toast(t(on ? "sms.on" : "sms.off", { name: t(`sms.${key}`) }));
                      }}
                    >
                      {t(on ? "sms.enable" : "sms.disable")}
                    </button>
                  ))}
                </span>
              </div>
            ))}
          </div>
        )}
      </div>
    </>
  );
}

export function FamilyProfilePage() {
  const x = useWords();
  const local = useLocalName();
  const { t } = useTranslation("common");
  const { navigate, toast } = useStitch();
  const isLive = apiClient.getMode() === "live";
  const { me, loading } = useLiveBeneficiaryMe(isLive);

  const liveMembers = (me?.members ?? []).map((m: HouseholdMemberSummary) => ({
    pid: m.pseudonym_id,
    name: m.full_name ?? m.pseudonym_id,
    category: resolveMemberCategory(m.category, m.dob),
    awcId: m.awc_id ?? me?.primary_awc_id ?? null,
    awcName: m.awc_name ?? me?.primary_awc_name ?? null,
    workerName: m.worker_name ?? me?.primary_worker_name ?? null,
    workerRole: m.worker_role ?? null,
  }));
  const mockMembers = FAMILY_MEMBERS.map((m) => ({
    pid: m.pid,
    name: m.name,
    category: m.category,
    awcId: FAMILY_AWC,
    awcName: null as string | null,
    workerName: `${local("Shanti")} ${x("Tai")}`,
    workerRole: "ASHA / AWW",
  }));
  const displayMembers = isLive ? liveMembers : mockMembers;
  const primary = displayMembers[0] ?? null;

  const rawPhone = isLive
    ? me?.mobile_phone ?? (me?.phone_last4 ? `XXXXXX${me.phone_last4}` : familyPhone() ?? "")
    : familyPhone() ?? "";
  const phone = rawPhone.replace(/^\+?91/, "");
  const formattedPhone = phone
    ? phone.length === 10
      ? `+91 ${phone.slice(0, 5)} ${phone.slice(5)}`
      : `+91 ${phone}`
    : "—";
  const details: Array<{ key: string; icon: IconName; label: string; value: string; update?: string }> = [
    { key: "mobile", icon: "phone", label: t("profile.mobile"), value: formattedPhone, update: "/family/mobile" },
  ];
  const row = "flex min-h-[64px] items-center gap-3 px-4 font-semibold";
  const primaryAwc = primary?.awcId ?? me?.primary_awc_id ?? null;
  const primaryAwcName = primary?.awcName ?? me?.primary_awc_name ?? null;
  const centreDisplay = primaryAwc
    ? primaryAwcName && primaryAwcName !== primaryAwc
      ? `${primaryAwcName} (${primaryAwc})`
      : primaryAwc
    : "—";
  const workerDisplay = primary?.workerName
    ? primaryAwc
      ? `${primary.workerName} · ${primaryAwc}`
      : primary.workerName
    : primaryAwc
      ? `Anganwadi Worker · ${primaryAwc}`
      : x("Anganwadi Worker");
  const maxMembers = isLive ? (me?.max_members ?? 5) : MAX_MEMBERS;
  const consentPath = primary ? `/family/consent?member=${encodeURIComponent(primary.pid)}` : "/family/consent";
  const qrPath = primary ? `/family/qr?member=${encodeURIComponent(primary.pid)}` : "/family/qr";

  return (
    <div className="mx-auto w-full max-w-[480px] bg-canvas flex flex-col min-h-screen">
      <FamilyHeader awcId={primaryAwc} />
      <Main>
        {isLive && loading && !me ? (
          <p role="status" className="py-6 text-center text-muted">{t("ui.loading")}</p>
        ) : (
          <>
            <section className="card flex flex-col items-center gap-2 p-5 text-center">
              <img src={beneficiaryArt} alt="" className="h-24 w-24 rounded-full border-4 border-brand-soft bg-white object-cover" />
              <p className="break-words text-xl font-bold">
                {primary ? t("fprofile.family_of", { name: isLive ? primary.name : local(primary.name) }) : t("roles.beneficiary")}
              </p>
              <p className="font-semibold text-muted">{t("roles.beneficiary")}</p>
            </section>
            {primary && (
              <article className="flex items-center justify-between gap-2 rounded-[12px] border-2 border-[#0E9AA7] bg-white p-4">
                <div className="flex min-w-0 items-center gap-3">
                  <span className="flex h-12 w-12 shrink-0 items-center justify-center rounded-[12px] bg-[#E6F5F6] text-[#004F56]">
                    <span className="material-symbols-outlined text-[20px]" aria-hidden="true">qr_code_2</span>
                  </span>
                  <div className="flex min-w-0 flex-col">
                    <h2 className="text-[16px] font-semibold">{x("Beneficiary QR Pass")}</h2>
                    <span className="font-mono text-[12px] text-[#5C5F60]">{primary.pid}</span>
                  </div>
                </div>
                <Link to={qrPath} className="inline-flex min-h-12 shrink-0 items-center rounded-[10px] bg-[#0B7F8A] px-3 text-[12px] font-bold text-white">
                  {x("Show QR")}
                </Link>
              </article>
            )}
            <article className="flex flex-col gap-3 rounded-[12px] border border-[#E5E7EB] bg-white p-4">
              <h3 className="text-[14px] font-semibold">{x("HOUSEHOLD DETAILS")}</h3>
              <ul className="flex flex-col gap-2 border-t border-[#E5E7EB] pt-1">
                {[
                  ["Primary Member", primary ? (isLive ? primary.name : local(primary.name)) : "—"],
                  ["Linked Members", `${displayMembers.length} ${x("Beneficiaries")}`],
                  ["Anganwadi Centre", centreDisplay],
                  ["ASHA / AWW", workerDisplay],
                ].map(([label, value], index) => (
                  <li key={label} className={`flex items-center justify-between gap-2 py-1 ${index ? "border-t border-[#E5E7EB]" : ""}`}>
                    <span className="text-[14px] text-[#5C5F60]">{x(label)}</span>
                    <span className="text-right text-[14px] font-semibold">{value}</span>
                  </li>
                ))}
              </ul>
            </article>

            <SectionTitle icon="user">{t("profile.details")}</SectionTitle>
            <div className="card divide-y divide-line">
              {details.map((item) => (
                <div key={item.key} className="flex min-h-[64px] items-center gap-3 px-4 py-2">
                  <span className="rounded-xl bg-brand-soft p-2.5">
                    <Icon name={item.icon} size={22} />
                  </span>
                  <span className="min-w-0 flex-1">
                    <span className="block text-sm text-muted">{item.label}</span>
                    <span className="block break-words font-bold">{item.value}</span>
                  </span>
                  {item.update && (
                    <Link to={item.update} className="tap shrink-0 font-semibold underline" aria-label={`${t("profile.update")}: ${item.label}`}>
                      {t("profile.update")}
                    </Link>
                  )}
                </div>
              ))}
            </div>

            <SectionTitle icon="people">{t("fprofile.members", { count: displayMembers.length, max: maxMembers })}</SectionTitle>
            {displayMembers.length === 0 ? (
              <Empty>{t("fconsent.no_children")}</Empty>
            ) : (
              <div className="card divide-y divide-line">
                {displayMembers.map((member) => (
                  <Link key={member.pid} to={`/family/services?member=${encodeURIComponent(member.pid)}`} className={row}>
                    <img src={MEMBER_ART[member.category]} alt="" className="h-11 w-11 shrink-0 rounded-full bg-white object-cover" />
                    <span className="min-w-0 flex-1">
                      <span className="block">{isLive ? member.name : local(member.name)}</span>
                      <span className="block text-sm font-normal text-muted">
                        {t(`fdash.cat_${member.category}`)} · <span className="font-mono text-xs">{member.pid}</span>
                      </span>
                    </span>
                    <Icon name="right" size={20} />
                  </Link>
                ))}
              </div>
            )}

            <SmsSettings />

            <SectionTitle icon="settings">{t("profile.account")}</SectionTitle>
            <div className="card divide-y divide-line">
              <Link to={consentPath} className={row}>
                <Icon name="shield" />
                <span className="flex-1">{t("fconsent.title")}</span>
                <Icon name="right" size={20} />
              </Link>
              <button
                type="button"
                className="flex min-h-[64px] w-full items-center gap-3 px-4 text-left font-bold text-danger"
                onClick={() => {
                  familySignOut();
                  toast(t("family.logged_out"));
                  navigate("/", { replace: true });
                }}
              >
                <Icon name="logout" />
                {t("profile.logout")}
              </button>
            </div>
          </>
        )}
      </Main>
      <FamilyNav active="profile" />
    </div>
  );
}

export function FamilyRegisterPage() {
  const { t } = useTranslation("common");
  const x = useWords();
  const { toast } = useStitch();
  const [category, setCategory] = useState(0);
  const [week, setWeek] = useState("");
  const [edd, setEdd] = useState("");
  const [delivered, setDelivered] = useState("");
  const [babyName, setBabyName] = useState("");
  const [babySex, setBabySex] = useState<"F" | "M" | null>(null);
  const [dob, setDob] = useState("");
  const [mobile, setMobile] = useState("");
  const [otpOpen, setOtpOpen] = useState(false);
  const [otp, setOtp] = useState("");
  const [mobileOk, setMobileOk] = useState(false);
  const [awc, setAwc] = useState(0);
  const [awcInput, setAwcInput] = useState("");
  const [awcOpen, setAwcOpen] = useState(false);
  const sendOtp = () => {
    if (mobile.length !== 10) return toast(t("phone", { ns: "errors" }));
    setOtpOpen(true);
  };
  const checkOtp = () => {
    if (!/^\d{6}$/.test(otp)) return toast(t("otp", { ns: "errors" }));
    setMobileOk(true);
    setOtpOpen(false);
    toast(t("family.mobile_ok"));
  };
  const [sex, setSex] = useState<"F" | "M" | null>(null);
  const [name, setName] = useState("");
  return (
    <div className="mx-auto w-full max-w-[480px] bg-[#F7F5F2] font-noto text-on-surface flex flex-col min-h-screen selection:bg-secondary-container">
      <FamilyHeader />
      <main className="flex-1 flex flex-col relative w-full flex-1 pt-0 pb-8 bg-[#F7F5F2]">
        <div className="flex flex-col w-full pb-8">
          <div className="px-4 flex flex-col gap-6 mt-3">
            <section className="flex flex-col gap-2.5">
              <div className="flex items-center justify-between">
                <h2 className="font-outfit text-a-section-indicator uppercase tracking-wider text-on-surface-variant">
                  {x("Select Category")}
                </h2>
              </div>
              <div className="grid grid-cols-2 gap-3">
                {CATEGORIES.map((item, index) => (
                  <button
                    key={item.label}
                    type="button"
                    className={`relative rounded-xl p-3 shadow-sm flex flex-col items-center text-center transition-all ${
                      category === index ? "bg-[#F7F5F2] ring-2 ring-[#00666f]" : "bg-surface-container-lowest"
                    }`}
                    aria-pressed={category === index}
                    onClick={() => setCategory(index)}
                  >
                    <div className="w-14 h-14 rounded-full bg-[#FCE7E3] flex items-center justify-center overflow-hidden mb-2 relative">
                      <img className="w-full h-full object-cover" alt="" src={item.art} />
                    </div>
                    <span className="font-noto text-a-label-lg text-on-surface font-semibold leading-tight">{x(item.label)}</span>
                    {category === index && (
                      <div className="badge-check absolute top-2 right-2 w-5 h-5 rounded-full bg-primary text-on-primary flex items-center justify-center">
                        <span className="material-symbols-outlined text-[14px]" aria-hidden="true">check</span>
                      </div>
                    )}
                  </button>
                ))}
              </div>
            </section>
            <section className="flex flex-col gap-3">
              <h2 className="font-outfit text-a-section-indicator uppercase tracking-wider text-on-surface-variant">
                {x("Personal & Family Details")}
              </h2>
              <div className="flex flex-col gap-3.5">
                <div className="flex flex-col gap-1.5">
                  <label className="font-noto text-a-label-md text-on-surface flex items-center justify-between">
                    <span>
                      {x("Beneficiary Full Name")}{" "}
                      <span className="text-error font-bold">
                        *
                      </span>
                    </span>
                  </label>
                  <div className="h-13 min-h-[52px] px-3.5 bg-surface-container-lowest rounded-lg shadow-sm flex items-center gap-2.5 focus-within:bg-white focus-within:ring-2 focus-within:ring-primary transition-all border border-[#E5E7EB]">
                    <span className="material-symbols-outlined text-on-surface-variant text-[20px]" aria-hidden="true">person</span>
                    <input className="w-full bg-transparent font-noto text-a-body-md text-on-surface outline-none placeholder:text-outline" placeholder={x("e.g. Savita Ramesh Madavi")} type="text" value={name} onChange={(event) => setName(event.target.value)} />
                  </div>
                </div>
                {category === 0 && (
                  <>
                    <RegField label={t("reg.week")} icon="pregnant_woman">
                      <input
                        className={REG_INPUT}
                        inputMode="numeric"
                        maxLength={2}
                        placeholder={t("reg.week_example")}
                        value={week}
                        onChange={(event) => {
                          const value = event.target.value.replace(/\D/g, "");
                          setWeek(value);
                          const number = Number(value);
                          if (number >= 4 && number <= 42) setEdd(eddFromWeek(number));
                        }}
                      />
                    </RegField>
                    <RegField label={x("Expected Delivery Date (EDD)")} icon="calendar_today">
                      <input className={REG_INPUT} type="date" value={edd} onChange={(event) => setEdd(event.target.value)} />
                    </RegField>
                  </>
                )}
                {category === 1 && (
                  <>
                    <RegField label={t("reg.delivery_date")} icon="calendar_today">
                      <input className={REG_INPUT} type="date" max={new Date().toISOString().slice(0, 10)} value={delivered} onChange={(event) => setDelivered(event.target.value)} />
                    </RegField>
                    <h3 className="font-outfit text-a-section-indicator uppercase tracking-wider text-on-surface-variant pt-1">{t("reg.baby")}</h3>
                    <RegField label={t("reg.baby_name")} icon="child_care" required={false}>
                      <input className={REG_INPUT} placeholder={t("reg.baby_example")} value={babyName} onChange={(event) => setBabyName(event.target.value)} />
                    </RegField>
                    <SexChoice label={t("reg.baby_sex")} value={babySex} onChange={setBabySex} />
                  </>
                )}
                {isChild(category) && <SexChoice label={t("family.sex")} value={sex} onChange={setSex} />}
                {(isChild(category) || category === 5) && (
                  <RegField label={x(category === 5 ? "Date of Birth" : "Child Date of Birth")} icon="calendar_today">
                    <input className={REG_INPUT} type="date" max={new Date().toISOString().slice(0, 10)} value={dob} onChange={(event) => setDob(event.target.value)} />
                  </RegField>
                )}
                <div className="flex flex-col gap-1.5">
                  <label className="font-noto text-a-label-md text-on-surface">
                    {t(category <= 1 ? "reg.husband_name" : category === 5 ? "reg.parent_name" : "family.mother_name")}{" "}
                    <span className="text-error font-bold">
                      *
                    </span>
                  </label>
                  <div className="h-13 min-h-[52px] px-3.5 bg-surface-container-lowest rounded-lg shadow-sm flex items-center gap-2.5 focus-within:bg-white focus-within:ring-2 focus-within:ring-primary transition-all border border-[#E5E7EB]">
                    <span className="material-symbols-outlined text-on-surface-variant text-[20px]" aria-hidden="true">group</span>
                    <input className="w-full bg-transparent font-noto text-a-body-md text-on-surface outline-none placeholder:text-outline" placeholder={t("family.mother_example")} type="text" />
                  </div>
                </div>
                <div className="flex flex-col gap-1.5">
                  <label className="font-noto text-a-label-md text-on-surface flex items-center justify-between">
                    <span>
                      {x("Registered Mobile Number")}{" "}
                      <span className="text-error font-bold">
                        *
                      </span>
                    </span>
                    {mobileOk && (
                    <span className="font-noto text-a-label-sm flex items-center gap-0.5 text-[#15803D]">
                      <span className="material-symbols-outlined text-[13px]" aria-hidden="true">verified</span>
                      {" "}{t("family.mobile_ok")}
                    </span>
                    )}
                  </label>
                  <div className="h-13 min-h-[52px] px-3.5 bg-surface-container-lowest rounded-lg shadow-sm flex items-center gap-2.5 focus-within:bg-white focus-within:ring-2 focus-within:ring-primary transition-all border border-[#E5E7EB]">
                    <span className="font-noto text-a-body-md-medium text-on-surface-variant shrink-0">
                      +91
                    </span>
                    <span className="w-[1px] h-5 bg-surface-container-highest shrink-0" />
                    <input className="w-full bg-transparent font-noto text-a-body-md text-on-surface outline-none placeholder:text-outline tracking-wider" maxLength={10} placeholder={x("10-digit mobile number")} type="tel" value={mobile} onChange={(event) => {
                      setMobile(event.target.value.replace(/\D/g, ""));
                      setMobileOk(false);
                    }} />
                    {!mobileOk && (
                    <button type="button" className="font-noto text-a-label-sm text-primary font-bold px-2 py-1 rounded hover:bg-surface-container-high transition-colors" aria-label={x("Verify OTP")} onClick={sendOtp}>
                      {x("VERIFY")}
                    </button>
                    )}
                  </div>
                  {otpOpen && !mobileOk && (
                    <div className="flex flex-col gap-2">
                      <div className="flex gap-2">
                        <input className="h-12 min-w-0 flex-1 rounded-lg border border-[#E5E7EB] bg-surface-container-lowest px-3 font-mono tracking-[0.4em] outline-none focus:ring-2 focus:ring-primary" inputMode="numeric" autoComplete="one-time-code" maxLength={6} aria-label={t("fconsent.otp")} value={otp} onChange={(event) => setOtp(event.target.value.replace(/\D/g, ""))} />
                        <button type="button" className="h-12 px-4 rounded-lg bg-[#00666f] text-on-primary font-noto text-a-label-md font-semibold" onClick={checkOtp}>
                          {t("family.verify")}
                        </button>
                      </div>
                    </div>
                  )}
                </div>
              </div>
            </section>
            {apiClient.getMode() === "live" ? (
              <section className="flex flex-col gap-2.5">
                <div className="flex items-center justify-between">
                  <h2 className="font-outfit text-a-section-indicator uppercase tracking-wider text-on-surface-variant">
                    {x("Anganwadi Centre ID (AWC)")}
                  </h2>
                </div>
                <RegField label={x("Assigned Anganwadi Centre ID")} icon="storefront">
                  <input
                    className={REG_INPUT}
                    placeholder="e.g. AWC-SB1-001"
                    type="text"
                    value={awcInput}
                    onChange={(event) => setAwcInput(event.target.value)}
                  />
                </RegField>
              </section>
            ) : (
              <section className="flex flex-col gap-2.5">
                <div className="flex items-center justify-between">
                  <h2 className="font-outfit text-a-section-indicator uppercase tracking-wider text-on-surface-variant">
                    {x("Select Anganwadi Centre (AWC)")}
                  </h2>
                </div>
                <div className="bg-surface-container-lowest rounded-xl p-3.5 shadow-sm flex items-center justify-between cursor-pointer active:bg-surface-container-low transition-colors border border-[#E5E7EB]" role="button" tabIndex={0} aria-expanded={awcOpen} onClick={() => setAwcOpen(!awcOpen)}>
                  <div className="flex items-center gap-3 min-w-0">
                    <div className="w-10 h-10 rounded-full bg-[#D5F0F1] flex items-center justify-center shrink-0">
                      <span className="material-symbols-outlined text-primary text-[22px]" aria-hidden="true">storefront</span>
                    </div>
                    <div className="min-w-0 flex flex-col">
                      <div className="flex items-center gap-1.5 flex-wrap">
                        <span className="font-noto text-a-label-lg text-on-surface font-semibold truncate">
                          {x(CENTRES[awc].name)}
                        </span>
                        <span className="font-noto text-a-label-sm bg-surface-container text-on-surface-variant px-1.5 py-0.2 rounded">
                          {CENTRES[awc].id}
                        </span>
                      </div>
                      <span className="font-noto text-a-body-md text-on-surface-variant truncate">
                        {x("Sector 4, Gadchiroli District")}
                      </span>
                    </div>
                  </div>
                  <span className="material-symbols-outlined text-on-surface-variant text-[20px] shrink-0 ml-2" aria-hidden="true">{awcOpen ? "expand_less" : "chevron_right"}</span>
                </div>
                {awcOpen && (
                  <div className="flex flex-col overflow-hidden rounded-xl border border-[#E5E7EB] bg-surface-container-lowest" role="radiogroup" aria-label={x("Select Anganwadi Centre (AWC)")}>
                    {CENTRES.map((centre, index) => (
                      <button key={centre.id} type="button" role="radio" aria-checked={awc === index} className={`flex min-h-[52px] items-center justify-between gap-2 border-b border-[#E5E7EB] px-3.5 text-left last:border-b-0 ${awc === index ? "bg-[#D5F0F1] font-semibold" : ""}`} onClick={() => {
                        setAwc(index);
                        setAwcOpen(false);
                      }}>
                        <span className="font-noto text-a-label-lg text-on-surface">{x(centre.name)}</span>
                        <span className="font-noto text-a-label-sm text-on-surface-variant">{centre.id}</span>
                      </button>
                    ))}
                  </div>
                )}
              </section>
            )}
            <div className="pt-2">
              <button type="button" className="w-full min-h-[54px] bg-[#00666f] text-on-primary rounded-xl font-noto text-a-label-lg flex items-center justify-center gap-2 active:bg-[#004f56] shadow-md transition-all" onClick={() => {
                const missing = !name.trim()
                  ? x("Enter the beneficiary name.")
                  : category === 0 && !(Number(week) >= 4 && Number(week) <= 42)
                    ? t("reg.week_wrong")
                    : category === 0 && !edd
                      ? t("reg.edd_missing")
                      : category === 1 && !delivered
                        ? t("reg.delivery_missing")
                        : category === 1 && !babySex
                          ? t("reg.baby_sex_missing")
                          : isChild(category) && !sex
                            ? t("family.choose_sex")
                            : (isChild(category) || category === 5) && !dob
                              ? t("reg.dob_missing")
                              : null;
                toast(missing ?? t("family.request_sent"));
              }}>
                <span className="material-symbols-outlined text-[20px]" aria-hidden="true">how_to_reg</span>
                <span>
                  {x("Submit Registration Request")}
                </span>
              </button>
            </div>
          </div>
        </div>
      </main>
      <FamilyNav active={null} />
    </div>
  );
}

export function FamilyVerifyPage() {
  const { t } = useTranslation("common");
  const x = useWords();
  const { toast } = useStitch();
  const isLive = apiClient.getMode() === "live";
  const { me } = useLiveBeneficiaryMe(isLive);
  const [kyc, setKyc] = useFamilyKyc();
  const [editId, setEditId] = useState(false);
  const [newId, setNewId] = useState("");
  const [otpOpen, setOtpOpen] = useState(false);
  const [otp, setOtp] = useState("");
  const dateText = useDateText();

  const livePrimary = me?.members[0] ?? null;
  const primaryCategory = livePrimary ? resolveMemberCategory(livePrimary.category, livePrimary.dob) : "pregnant";
  const primaryName = isLive
    ? livePrimary?.full_name ?? livePrimary?.pseudonym_id ?? t("roles.beneficiary")
    : x("Sunita Ramesh Madavi");
  const primaryAwc = isLive ? (livePrimary?.awc_id ?? me?.primary_awc_id ?? null) : FAMILY_AWC;
  const primaryAwcName = isLive ? (livePrimary?.awc_name ?? me?.primary_awc_name ?? null) : "Aheri Pada";
  const awcSubtitle = primaryAwc
    ? primaryAwcName && primaryAwcName !== primaryAwc
      ? `AWC: ${primaryAwc} • ${primaryAwcName}`
      : `AWC: ${primaryAwc}`
    : "—";
  const verifyArt = isLive ? MEMBER_ART[primaryCategory] : pregnantArt;

  const saveId = () => {
    const digits = newId.replace(/\D/g, "");
    if (digits.length !== 12 && digits.length !== 14) return toast(t("family.id_wrong"));
    setKyc({ idLast4: digits.slice(-4), verified: false });
    setEditId(false);
    setNewId("");
    toast(t("family.id_saved"));
  };
  const checkOtp = () => {
    if (!/^\d{6}$/.test(otp)) return toast(t("otp", { ns: "errors" }));
    setKyc({ verified: true });
    setOtpOpen(false);
    setOtp("");
    toast(t("family.kyc_done"));
  };
  return (
    <div className="mx-auto w-full max-w-[480px] bg-[#F7F5F2] font-noto text-on-surface flex flex-col min-h-screen selection:bg-secondary-container">
      <FamilyHeader awcId={primaryAwc} />
      <main className="flex-1 flex flex-col relative w-full flex-1 pt-0 pb-8 bg-[#F7F5F2]">
        <div className="flex flex-col w-full pb-8">
          <div className="px-4 mt-2">
            <div className="bg-surface-container-lowest rounded-xl p-3.5 shadow-sm flex items-center justify-between gap-3 border border-[#E5E7EB]">
              <div className="flex items-center gap-3 min-w-0">
                <div className="w-11 h-11 rounded-full bg-[#FCE7E3] flex items-center justify-center shrink-0 overflow-hidden">
                  <img className="w-full h-full object-cover object-top" alt="" src={verifyArt} />
                </div>
                <div className="min-w-0">
                  <div className="flex items-center gap-1.5">
                    <h2 className="font-outfit text-a-headline-sm text-on-surface truncate">
                      {primaryName}
                    </h2>
                  </div>
                  <p className="font-noto text-a-label-sm text-on-surface-variant truncate">
                    {awcSubtitle}
                  </p>
                </div>
              </div>
              <div className={`shrink-0 flex items-center gap-1.5 px-2.5 py-1 rounded-full ${kyc.verified ? "bg-[#DCFCE7] text-[#15803D]" : "bg-[#FEF3C7] text-[#B45309]"}`}>
                <span className={`w-1.5 h-1.5 rounded-full ${kyc.verified ? "bg-[#15803D]" : "bg-[#B45309]"}`} />
                <span className="font-noto text-a-label-sm font-semibold tracking-wide">
                  {kyc.verified ? t("family.kyc_done_tag") : x("e-KYC Pending")}
                </span>
              </div>
            </div>
          </div>
          <div className="px-4 mt-5">
            <div className="flex items-center justify-between mb-2">
              <span className="font-outfit text-a-section-indicator text-on-surface-variant uppercase tracking-wider">
                {x("1. IDENTITY & e-KYC")}
              </span>
            </div>
            <div className="bg-surface-container-lowest rounded-lg p-3.5 shadow-sm space-y-3 border border-[#E5E7EB]">
              <div className="flex items-center justify-between gap-3 pb-3 border-b-0">
                <div className="flex items-center gap-3 min-w-0">
                  <div className="w-10 h-10 rounded-lg bg-[#D5F0F1] text-[#0E9AA7] flex items-center justify-center shrink-0">
                    <span className="material-symbols-outlined text-[22px]" aria-hidden="true">badge</span>
                  </div>
                  <div className="min-w-0">
                    <p className="font-noto text-a-label-md text-on-surface-variant">
                      {x("Aadhaar / ABHA Number")}
                    </p>
                    <p className="font-outfit text-a-headline-sm text-on-surface tracking-wider font-mono">
                      •••• •••• {kyc.idLast4}
                    </p>
                  </div>
                </div>
                <button type="button" className="h-10 px-3 rounded-lg bg-surface-container-low text-primary font-noto text-a-label-md font-semibold active:bg-surface-container transition-colors" onClick={() => setEditId(!editId)}>
                  {x("Edit")}
                </button>
              </div>
              {editId && (
                <div className="flex gap-2">
                  <input className="h-12 min-w-0 flex-1 rounded-lg bg-surface-container-low px-3 font-noto text-a-body-md tracking-wider focus:outline-none focus:ring-2 focus:ring-primary" inputMode="numeric" maxLength={14} aria-label={x("Aadhaar / ABHA Number")} placeholder={t("family.id_hint")} value={newId} onChange={(event) => setNewId(event.target.value.replace(/\D/g, ""))} />
                  <button type="button" className="h-12 px-4 rounded-lg bg-primary text-on-primary font-noto text-a-label-md font-semibold" onClick={saveId}>
                    {t("family.save")}
                  </button>
                </div>
              )}
              <button type="button" className="w-full h-13 min-h-[52px] bg-primary active:bg-[#085C64] text-on-primary rounded-lg font-noto text-a-label-lg flex items-center justify-center gap-2 shadow-sm transition-transform active:scale-[0.99] disabled:opacity-60" disabled={kyc.verified} onClick={() => setOtpOpen(true)}>
                <span className="material-symbols-outlined text-[20px]" aria-hidden="true">{kyc.verified ? "verified" : "sms"}</span>
                <span>
                  {kyc.verified ? t("family.kyc_done_tag") : x("Verify via Mobile OTP")}
                </span>
              </button>
              {otpOpen && !kyc.verified && (
                <div className="space-y-2">
                  <div className="flex gap-2">
                    <input className="h-12 min-w-0 flex-1 rounded-lg bg-surface-container-low px-3 font-mono tracking-[0.4em] focus:outline-none focus:ring-2 focus:ring-primary" inputMode="numeric" autoComplete="one-time-code" maxLength={6} aria-label={t("fconsent.otp")} value={otp} onChange={(event) => setOtp(event.target.value.replace(/\D/g, ""))} />
                    <button type="button" className="h-12 px-4 rounded-lg bg-primary text-on-primary font-noto text-a-label-md font-semibold" onClick={checkOtp}>
                      {t("family.verify")}
                    </button>
                  </div>
                </div>
              )}
            </div>
          </div>
          <div className="px-4 mt-5">
            <div className="flex items-center justify-between mb-2">
              <span className="font-outfit text-a-section-indicator text-on-surface-variant uppercase tracking-wider">
                {x("2. FACIAL RECOGNITION (FRS) FOR THR")}
              </span>
            </div>
            <div className="bg-surface-container-lowest rounded-lg p-3.5 shadow-sm space-y-3.5 border border-[#E5E7EB]">
              <div className="flex items-start gap-3">
                <div className="w-10 h-10 rounded-lg bg-[#DCEFFB] text-[#0284C7] flex items-center justify-center shrink-0 mt-0.5">
                  <span className="material-symbols-outlined text-[22px]" aria-hidden="true">face</span>
                </div>
                <div className="min-w-0">
                  <h3 className="font-outfit text-a-headline-sm text-on-surface">
                    {x("Facial Recognition (FRS) for Rations")}
                  </h3>
                  <p className="font-noto text-a-body-md text-on-surface-variant mt-0.5">
                    {x("For contactless Take-Home Ration collection at AWC")}
                  </p>
                </div>
              </div>
              <div className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full bg-surface-container text-on-surface-variant font-noto text-a-label-sm">
                <span className="w-2 h-2 rounded-full bg-outline" />
                <span>
                  {x("Last capture:")}{" "}
                  <strong className="text-on-surface font-semibold">
                    {kyc.faceAt ? dateText(kyc.faceAt) : x("Not yet registered on this device")}
                  </strong>
                </span>
              </div>
              <label className="w-full h-13 min-h-[52px] bg-primary active:bg-[#085C64] text-on-primary rounded-lg font-noto text-a-label-lg flex items-center justify-center gap-2 shadow-sm transition-transform active:scale-[0.99] cursor-pointer">
                <input className="sr-only" type="file" accept="image/*" capture="user" onChange={(event) => {
                  if (!event.target.files?.length) return;
                  setKyc({ faceAt: new Date().toISOString() });
                  toast(t("family.face_saved"));
                  event.target.value = "";
                }} />
                <span className="material-symbols-outlined text-[20px]" aria-hidden="true">photo_camera</span>
                <span>
                  {x("Start Face Verification (FRS)")}
                </span>
              </label>
            </div>
          </div>
          <div className="px-4 mt-6 text-center">
            <p className="font-noto text-a-label-sm text-on-surface-variant">
              {x("Facing issues with OTP or camera?")}{" "}
              <button
                type="button"
                className="text-primary font-bold underline"
                onClick={() => {
                  if (isLive) {
                    toast(
                      primaryAwc
                        ? `Contact your Anganwadi Worker at ${primaryAwc}`
                        : x("Contact your assigned Anganwadi Centre"),
                    );
                  } else {
                    callPhone(ASHA_PHONE);
                  }
                }}
              >
                {x("Contact ASHA Worker")}
              </button>
            </p>
          </div>
        </div>
      </main>
      <FamilyNav active="verify" />
    </div>
  );
}

const LIVE_GRIEVANCE_CATEGORY_MAP: Record<string, string> = {
  "Delayed THR / Ration": "THR_SHORTAGE",
  "Incorrect Growth / Weight Measurement": "GROWTH_MONITORING",
  "Aadhaar / e-KYC Verification Blocked": "OTHER",
  "SNP Hot Cooked Meal Quality": "QUALITY_ISSUE",
  "Anganwadi Center Closed / Worker Support": "CENTRE_CLOSED",
  Other: "OTHER",
};

export function FamilyHelpPage() {
  const { t } = useTranslation("common");
  const x = useWords();
  const { toast } = useStitch();
  const isLive = apiClient.getMode() === "live";
  const { me } = useLiveBeneficiaryMe(isLive);
  const [text, setText] = useState("");
  const [category, setCategory] = useState("");
  const [sms, setSms] = useState(true);
  const [tickets, setTickets] = useState<Ticket[]>(() => (isLive ? [] : readTickets()));
  const [liveTickets, setLiveTickets] = useState<GrievanceTicketResponse[]>([]);
  const dateText = useDateText();

  useEffect(() => {
    if (!isLive || !familySignedIn()) return;
    let active = true;
    void phase3Client
      .listBeneficiaryGrievances()
      .then((rows) => {
        if (active) setLiveTickets(rows);
      })
      .catch(() => null);
    return () => {
      active = false;
    };
  }, [isLive]);

  const submitTicket = () => {
    if (!category) return;
    if (text.trim().length < 5) return toast(x("Please describe your issue (min 5 chars)."));
    if (isLive && familySignedIn()) {
      const apiCat = LIVE_GRIEVANCE_CATEGORY_MAP[category] ?? "OTHER";
      void phase3Client
        .submitGrievance({
          category: apiCat,
          description: `[${category}] ${text.trim()}`,
          pseudonym_id: me?.members[0]?.pseudonym_id,
          awc_id: me?.primary_awc_id ?? me?.members[0]?.awc_id ?? undefined,
          sms_updates: sms,
        })
        .then((created) => {
          setLiveTickets((prev) => [created, ...prev]);
          setText("");
          setCategory("");
          toast(t("family.ticket_saved", { id: created.ticket_id }));
        })
        .catch(() => toast(t("storage", { ns: "errors" })));
      return;
    }
    const ticket: Ticket = { id: `GRV-${1043 + tickets.length}`, category, text: text.trim(), at: new Date().toISOString(), sms };
    if (!addTicket(ticket)) return toast(t("storage", { ns: "errors" }));
    setTickets([ticket, ...tickets]);
    setText("");
    setCategory("");
    toast(t("family.ticket_saved", { id: ticket.id }));
  };
  const listen = () => {
    const Speech = (window as unknown as { SpeechRecognition?: new () => SpeechLike; webkitSpeechRecognition?: new () => SpeechLike }).SpeechRecognition
      ?? (window as unknown as { webkitSpeechRecognition?: new () => SpeechLike }).webkitSpeechRecognition;
    if (!Speech) return toast(t("family.mic_none"));
    const speech = new Speech();
    speech.lang = "en-IN";
    speech.onresult = (event) => setText((old) => `${old} ${event.results[0][0].transcript}`.trim());
    speech.start();
    toast(t("family.mic_on"));
  };
  const [timeline, setTimeline] = useState(false);
  return (
    <div className="mx-auto w-full max-w-[480px] bg-[#F7F5F2] font-noto text-on-surface flex flex-col min-h-screen selection:bg-secondary-container">
      <FamilyHeader />
      <main className="flex-1 flex flex-col relative w-full flex-1 pt-0 pb-8 bg-[#F7F5F2]">
        <div className="flex flex-col w-full">
          <div className="px-4 pt-4 pb-8 space-y-5">
            <section className="space-y-2">
              <div className="flex items-center justify-between px-0.5">
                <span className="font-outfit text-a-section-indicator text-on-surface-variant uppercase tracking-wider">
                  {t("ticket.raise")}
                </span>
              </div>
              <form className="bg-surface-container-lowest rounded-lg p-3.5 shadow-sm space-y-3.5 border border-[#E5E7EB]" onSubmit={(event) => { event.preventDefault(); submitTicket(); }}>
                <div className="space-y-1">
                  <label htmlFor="grievanceCategory" className="block font-noto text-a-label-md text-on-surface">
                    {x("Issue Category")}{" "}
                    <span className="text-tertiary">
                      *
                    </span>
                  </label>
                  <div className="relative">
                    <select id="grievanceCategory" className="w-full h-12 pl-3.5 pr-10 rounded-lg bg-surface-container-low text-on-surface font-noto text-a-body-md appearance-none focus:outline-none focus:ring-2 focus:ring-primary focus:bg-surface-container-lowest transition-all" aria-label={x("Issue Category")} value={category} onChange={(event) => setCategory(event.target.value)}>
                      <option value="" disabled>
                        {x("Choose the problem")}
                      </option>
                      <option value="Delayed THR / Ration">
                        {x("Delayed THR / Ration")}
                      </option>
                      <option value="Incorrect Growth / Weight Measurement">
                        {x("Incorrect Growth / Weight Measurement")}
                      </option>
                      <option value="Aadhaar / e-KYC Verification Blocked">
                        {x("Aadhaar / e-KYC Verification Blocked")}
                      </option>
                      <option value="SNP Hot Cooked Meal Quality">
                        {x("SNP Hot Cooked Meal Quality")}
                      </option>
                      <option value="Anganwadi Center Closed / Worker Support">
                        {x("Anganwadi Center Closed / Worker Support")}
                      </option>
                      <option value="Other">
                        {x("Other")}
                      </option>
                    </select>
                    <div className="pointer-events-none absolute inset-y-0 right-0 flex items-center px-3 text-on-surface-variant">
                      <span className="material-symbols-outlined text-[20px]" aria-hidden="true">expand_more</span>
                    </div>
                  </div>
                </div>
                {category && (
                <div className="space-y-1">
                  <div className="flex justify-between items-center">
                    <label htmlFor="grievanceDescription" className="font-noto text-a-label-md text-on-surface">
                      {x("Describe Issue or Required Correction")}{" "}
                      <span className="text-tertiary">
                        *
                      </span>
                    </label>
                  </div>
                  <div className="relative">
                    <textarea id="grievanceDescription" className="w-full p-3 rounded-lg bg-surface-container-low text-on-surface font-noto text-a-body-md placeholder:text-outline focus:outline-none focus:ring-2 focus:ring-primary focus:bg-surface-container-lowest transition-all resize-none" placeholder={x("Describe your issue or record correction needed (e.g. ration packet damaged, weight recorded incorrectly)...")} rows={3} aria-label={x("Describe Issue or Required Correction")} value={text} onChange={(event) => setText(event.target.value)} />
                    <button type="button" className="absolute bottom-2.5 right-2.5 w-8 h-8 rounded-full bg-surface-variant text-on-surface-variant flex items-center justify-center hover:bg-secondary-container hover:text-on-secondary-container transition-colors" aria-label={x("Speech to text input")} onClick={listen}>
                      <span className="material-symbols-outlined text-[18px]" aria-hidden="true">mic</span>
                    </button>
                  </div>
                </div>
                )}
                {category && text.trim() && (
                <>
                <div className="flex items-center justify-between p-2.5 bg-surface-container-low rounded-lg">
                  <div className="flex items-center gap-2 min-w-0">
                    <span className="material-symbols-outlined text-primary text-[20px]" aria-hidden="true">add_a_photo</span>
                    <span className="font-noto text-a-label-md text-on-surface truncate">
                      {t("ticket.photo")}
                    </span>
                  </div>
                  <PhotoButton className="h-8 px-3 rounded bg-surface-container-lowest text-primary font-noto text-a-label-sm font-semibold shadow-xs shrink-0 active:scale-95 transition-transform flex items-center">{x("Upload")}</PhotoButton>
                </div>
                <div className="h-12 flex items-center justify-between px-1">
                  <div className="flex items-center gap-2.5 min-w-0">
                    <span className="material-symbols-outlined text-on-surface-variant text-[20px]" aria-hidden="true">sms</span>
                    <span className="font-noto text-a-body-md-medium text-on-surface truncate">
                      {x("Receive SMS status updates")}
                    </span>
                  </div>
                  <label className="relative inline-flex items-center cursor-pointer shrink-0">
                    <input className="sr-only peer" type="checkbox" aria-label={x("Receive SMS status updates")} checked={sms} onChange={(event) => setSms(event.target.checked)} />
                    <div className="w-11 h-6 bg-surface-variant peer-focus:outline-none rounded-full peer peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:left-[2px] after:bg-white after:rounded-full after:h-5 after:w-5 after:transition-all peer-checked:bg-primary" />
                  </label>
                </div>
                <button type="submit" className="w-full h-12 bg-primary text-on-primary rounded-lg font-noto text-a-label-lg flex items-center justify-center gap-2 active:bg-on-primary-fixed-variant transition-colors shadow-sm"  >
                  <span className="material-symbols-outlined text-[20px]" aria-hidden="true">send</span>
                  <span>
                    {x("Submit Grievance")}
                  </span>
                </button>
                </>
                )}
              </form>
            </section>
            <section className="space-y-2">
              <div className="flex items-center justify-between px-0.5">
                <span className="font-outfit text-a-section-indicator text-on-surface-variant uppercase tracking-wider">
                  {x("My Grievance Tickets")}
                </span>
                <span className="font-noto text-a-label-sm font-bold text-on-surface-variant bg-surface-container-high px-2 py-0.5 rounded-full">
                  {t("family.tickets_count", { count: isLive ? liveTickets.length : tickets.length + 1 })}
                </span>
              </div>
              {isLive ? (
                liveTickets.length === 0 ? (
                  <Empty>{t("consent.nothing")}</Empty>
                ) : (
                  liveTickets.map((ticket) => (
                    <div key={ticket.ticket_id} className="bg-surface-container-lowest rounded-lg p-3 shadow-sm space-y-1.5 border border-[#E5E7EB]">
                      <div className="flex items-center justify-between gap-2">
                        <span className="font-outfit text-a-headline-sm text-primary">#{ticket.ticket_id}</span>
                        <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full bg-[#FEF3C7] text-[#92400E] font-noto text-a-label-sm font-bold">{ticket.status}</span>
                      </div>
                      <h3 className="font-noto text-a-body-lg-medium text-on-surface">{ticket.category.replace(/_/g, " ")}</h3>
                      <p className="font-noto text-a-label-md text-on-surface-variant">
                        {dateText(ticket.created_at)} · {ticket.awc_id}
                      </p>
                      <p className="font-noto text-a-body-md text-on-surface">{ticket.description}</p>
                    </div>
                  ))
                )
              ) : (
                <>
                  {tickets.map((ticket) => (
                    <div key={ticket.id} className="bg-surface-container-lowest rounded-lg p-3 shadow-sm space-y-1.5 border border-[#E5E7EB]">
                      <div className="flex items-center justify-between gap-2">
                        <span className="font-outfit text-a-headline-sm text-primary">#{ticket.id}</span>
                        <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full bg-[#FEF3C7] text-[#92400E] font-noto text-a-label-sm font-bold">{t("family.ticket_new")}</span>
                      </div>
                      <h3 className="font-noto text-a-body-lg-medium text-on-surface">{x(ticket.category)}</h3>
                      <p className="font-noto text-a-label-md text-on-surface-variant">{dateText(ticket.at)}</p>
                      <p className="font-noto text-a-body-md text-on-surface">{ticket.text}</p>
                    </div>
                  ))}
                  <div className="bg-surface-container-lowest rounded-lg p-3 shadow-sm space-y-2.5 border border-[#E5E7EB]">
                    <div className="flex items-center justify-between">
                      <div className="flex items-center gap-1.5">
                        <span className="font-outfit text-a-headline-sm text-primary">
                          {x("#GRV-1042")}
                        </span>
                        <button type="button" className="w-7 h-7 rounded flex items-center justify-center text-outline hover:text-on-surface hover:bg-surface-container transition-colors" aria-label={x("Copy Ticket Number")} onClick={() => void navigator.clipboard?.writeText("#GRV-1042").then(() => toast(x("Ticket number copied.")))}>
                          <span className="material-symbols-outlined text-[16px]" aria-hidden="true">content_copy</span>
                        </button>
                      </div>
                      <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full bg-secondary-fixed text-on-secondary-fixed-variant font-noto text-a-label-sm font-bold">
                        <span className="w-1.5 h-1.5 rounded-full bg-primary animate-pulse" />
                        {" "}{x("In Review")}
                      </span>
                    </div>
                    <div className="space-y-0.5">
                      <h3 className="font-noto text-a-body-lg-medium text-on-surface">
                        {x("THR Ration Quantity Check")}
                      </h3>
                      <p className="font-noto text-a-label-md text-on-surface-variant flex items-center gap-1 flex-wrap">
                        <span>
                          {x("24 Nov 2024")}
                        </span>
                        <span>
                          •
                        </span>
                        <span className="text-on-surface">
                          {x("Assigned: Smt. Priyanka Patil (Supervisor)")}
                        </span>
                      </p>
                    </div>
                    <button type="button" className="w-full text-left h-11 flex items-center justify-between px-2 pt-1 text-primary hover:bg-surface-container-low rounded transition-colors group" aria-expanded={timeline} onClick={() => setTimeline(!timeline)}>
                      <div className="flex items-center gap-2">
                        <span className="material-symbols-outlined text-[20px] text-primary" aria-hidden="true">manage_history</span>
                        <span className="font-noto text-a-label-md font-semibold">
                          {x("View Ticket Progress & History")}
                        </span>
                      </div>
                      <span className="material-symbols-outlined text-[18px] text-primary group-hover:translate-x-0.5 transition-transform" aria-hidden="true">chevron_right</span>
                    </button>
                    {timeline && (
                    <div className="pt-2 space-y-2.5">
                      <div className="p-2.5 bg-surface-container rounded-lg space-y-2">
                        <div className="flex items-start gap-2.5">
                          <span className="w-2 h-2 rounded-full bg-primary mt-1.5 shrink-0" />
                          <div>
                            <p className="font-noto text-a-label-md font-semibold text-on-surface">
                              {x("Field Verification Scheduled")}
                            </p>
                            <p className="font-noto text-a-label-sm text-on-surface-variant">
                              {x("Today, 10:30 AM · ASHA Tai Sunita Gawande assigned for spot-visit.")}
                            </p>
                          </div>
                        </div>
                        <div className="flex items-start gap-2.5">
                          <span className="w-2 h-2 rounded-full bg-outline mt-1.5 shrink-0" />
                          <div>
                            <p className="font-noto text-a-label-md font-semibold text-on-surface">
                              {x("Complaint Registered Online")}
                            </p>
                            <p className="font-noto text-a-label-sm text-on-surface-variant">
                              {x("24 Nov, 04:15 PM · Sector 4, Gadchiroli Anganwadi #14")}
                            </p>
                          </div>
                        </div>
                      </div>
                    </div>
                    )}
                  </div>
                </>
              )}
            </section>
            {!isLive && (
            <section className="space-y-2">
              <span className="font-outfit text-a-section-indicator text-on-surface-variant uppercase tracking-wider px-0.5 block">
                {x("Support Channels")}
              </span>
              <div className="space-y-2">
                <div className="h-16 px-3 bg-surface-container-lowest rounded-lg shadow-sm flex items-center justify-between gap-3 border border-[#E5E7EB]">
                  <div className="flex items-center gap-3 min-w-0">
                    <div className="w-10 h-10 rounded-lg bg-tertiary-fixed flex items-center justify-center shrink-0">
                      <span className="material-symbols-outlined text-tertiary text-[22px]" aria-hidden="true">verified_user</span>
                    </div>
                    <div className="min-w-0">
                      <h4 className="font-noto text-a-body-md-medium text-on-surface truncate">
                        {x("Contact Sector Supervisor")}
                      </h4>
                      <p className="font-noto text-a-label-sm text-on-surface-variant truncate">
                        {x("Smt. Priyanka Patil · 9 AM - 5 PM")}
                      </p>
                    </div>
                  </div>
                  <button type="button" className="h-10 px-3.5 rounded-lg bg-surface-container-high text-primary font-noto text-a-label-md flex items-center gap-1.5 shrink-0 active:scale-95 transition-transform" onClick={() => callPhone(SUPERVISOR_PHONE)}>
                    <span className="material-symbols-outlined text-[16px]" aria-hidden="true">phone_in_talk</span>
                    <span>
                      {x("Direct")}
                    </span>
                  </button>
                </div>
              </div>
            </section>
            )}
          </div>
        </div>
      </main>
      <FamilyNav active="help" />
    </div>
  );
}
