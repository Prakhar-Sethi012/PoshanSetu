import { useState, type ReactNode } from "react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";
import infantArt from "../../assets/art/cat-infant.jpg";
import pregnantArt from "../../assets/art/cat-pregnant.jpg";
import lactatingArt from "../../assets/art/cat-lactating.jpg";
import adolescentArt from "../../assets/art/cat-adolescent.jpg";
import toddlerArt from "../../assets/art/cat-toddler.jpg";
import preschoolArt from "../../assets/art/cat-preschool.jpg";
import { familyChildren, familyPhone, familySignOut } from "./FamilyLogin";
import { addTicket, ASHA_PHONE, callPhone, readTickets, SAMPLE_OTP, SUPERVISOR_PHONE, useFamilyKyc, type Ticket } from "./familyStore";
import { useDateText } from "../frontline/ChildPages";
import { Header, LanguageSelect, Main, OnlinePill, SectionTitle } from "../../core/ui/layout";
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

/** The same heading bar as the worker's home: app name, online dot, centre, language and help. */
function FamilyHeader() {
  const { t } = useTranslation("common");
  return (
    <Header
      title={t("app_name")}
      subtitle={t("dash.centre", { id: FAMILY_AWC })}
      beside={<OnlinePill />}
      action={<LanguageSelect />}
    />
  );
}

const FAMILY_AWC = "AWC-GDC-001";

const FAMILY_TABS = [
  { key: "services", to: "/family/services", icon: "health_and_safety", label: "Services" },
  { key: "verify", to: "/family/verify", icon: "badge", label: "Verify/KYC" },
  { key: "help", to: "/family/help", icon: "support_agent", label: "Support" },
  { key: "profile", to: "/family/profile", icon: "person", label: "" },
] as const;

/** The family bottom bar: Services, Verify/KYC, Support and Profile, like the other roles' bars. */
function FamilyNav({ active }: { active: (typeof FAMILY_TABS)[number]["key"] | null }) {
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
              {tab.label ? x(tab.label) : t("nav.profile")}
            </span>
          </Link>
        ))}
      </div>
    </nav>
  );
}

/** The family's profile, laid out like the staff profile page: who they are, details, and account. */
export function FamilyProfilePage() {
  const { t } = useTranslation("common");
  const { navigate, toast } = useStitch();
  const phone = familyPhone()?.replace(/^\+?91/, "") ?? "";
  const children = familyChildren();
  const details: Array<{ key: string; icon: IconName; label: string; value: string; update?: string }> = [
    { key: "mobile", icon: "phone", label: t("profile.mobile"), value: phone ? `+91 ${phone.slice(0, 5)} ${phone.slice(5)}` : "—", update: "/family/mobile" },
    { key: "centre", icon: "home", label: t("profile.centre"), value: FAMILY_AWC },
    { key: "children", icon: "people", label: t("fprofile.children"), value: children.map((child) => child.name).join(", ") || "—" },
  ];
  const row = "flex min-h-[64px] items-center gap-3 px-4 font-semibold";
  return (
    <div className="mx-auto w-full max-w-[480px] bg-canvas flex flex-col min-h-screen">
      <FamilyHeader />
      <Main>
        <section className="card flex flex-col items-center gap-2 p-5 text-center">
          <img src={beneficiaryArt} alt="" className="h-24 w-24 rounded-full border-4 border-brand-soft bg-white object-cover" />
          <p className="break-words text-xl font-bold">{children[0] ? t("fprofile.family_of", { name: children[0].name }) : t("roles.beneficiary")}</p>
          <p className="font-semibold text-muted">{t("roles.beneficiary")}</p>
        </section>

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

        <SectionTitle icon="settings">{t("profile.account")}</SectionTitle>
        <div className="card divide-y divide-line">
          <Link to="/family/consent" className={row}>
            <Icon name="shield" />
            <span className="flex-1">{t("fconsent.title")}</span>
            <Icon name="right" size={20} />
          </Link>
          <Link to={`/help?topic=family&from=${encodeURIComponent("/family/profile")}`} className={row}>
            <Icon name="help" />
            <span className="flex-1">{t("help.title")}</span>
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
  const [awcOpen, setAwcOpen] = useState(false);
  const sendOtp = () => {
    if (mobile.length !== 10) return toast(t("phone", { ns: "errors" }));
    setOtpOpen(true);
  };
  const checkOtp = () => {
    if (otp !== SAMPLE_OTP) return toast(t("otp", { ns: "errors" }));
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
                      <p className="rounded-lg bg-[#FEF3C7] p-2.5 font-noto text-a-label-md font-semibold text-[#92400E]">{t("reset.demo_otp", { otp: SAMPLE_OTP })}</p>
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
  const [kyc, setKyc] = useFamilyKyc();
  const [relation, setRelation] = useState(kyc.nominee?.relation ?? 0);
  const [nominee, setNominee] = useState(true);
  const [nomineeName, setNomineeName] = useState(kyc.nominee?.name ?? "Ramesh Madavi");
  const [nomineePhone, setNomineePhone] = useState(kyc.nominee?.phone ?? "9876543211");
  const [editId, setEditId] = useState(false);
  const [newId, setNewId] = useState("");
  const [otpOpen, setOtpOpen] = useState(false);
  const [otp, setOtp] = useState("");
  const dateText = useDateText();
  const saveId = () => {
    const digits = newId.replace(/\D/g, "");
    if (digits.length !== 12 && digits.length !== 14) return toast(t("family.id_wrong"));
    setKyc({ idLast4: digits.slice(-4), verified: false });
    setEditId(false);
    setNewId("");
    toast(t("family.id_saved"));
  };
  const checkOtp = () => {
    if (otp !== SAMPLE_OTP) return toast(t("otp", { ns: "errors" }));
    setKyc({ verified: true });
    setOtpOpen(false);
    setOtp("");
    toast(t("family.kyc_done"));
  };
  const saveNominee = () => {
    const phone = nomineePhone.replace(/\D/g, "").slice(-10);
    if (!nomineeName.trim() || phone.length !== 10) return toast(t("family.nominee_wrong"));
    setKyc({ nominee: { name: nomineeName.trim(), phone, relation } });
    toast(t("family.nominee_saved"));
  };
  return (
    <div className="mx-auto w-full max-w-[480px] bg-[#F7F5F2] font-noto text-on-surface flex flex-col min-h-screen selection:bg-secondary-container">
      <FamilyHeader />
      <main className="flex-1 flex flex-col relative w-full flex-1 pt-0 pb-8 bg-[#F7F5F2]">
        <div className="flex flex-col w-full pb-8">
          <div className="px-4 mt-2">
            <div className="bg-surface-container-lowest rounded-xl p-3.5 shadow-sm flex items-center justify-between gap-3 border border-[#E5E7EB]">
              <div className="flex items-center gap-3 min-w-0">
                <div className="w-11 h-11 rounded-full bg-[#FCE7E3] flex items-center justify-center shrink-0 overflow-hidden">
                  <img className="w-full h-full object-cover object-top" alt="" src={pregnantArt} />
                </div>
                <div className="min-w-0">
                  <div className="flex items-center gap-1.5">
                    <h2 className="font-outfit text-a-headline-sm text-on-surface truncate">
                      {x("Sunita Ramesh Madavi")}
                    </h2>
                  </div>
                  <p className="font-noto text-a-label-sm text-on-surface-variant truncate">
                    {x("AWC: AWC-GDC-001 • Aheri Pada")}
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
                  <p className="rounded-lg bg-[#FEF3C7] p-2.5 font-noto text-a-label-md font-semibold text-[#92400E]">{t("reset.demo_otp", { otp: SAMPLE_OTP })}</p>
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
          <div className="px-4 mt-5">
            <div className="flex items-center justify-between mb-2">
              <span className="font-outfit text-a-section-indicator text-on-surface-variant uppercase tracking-wider">
                {x("3. AUTHORIZED NOMINEE MODULE")}
              </span>
            </div>
            <div className="bg-surface-container-lowest rounded-lg p-3.5 shadow-sm flex items-center justify-between gap-3 min-h-[56px] border border-[#E5E7EB]">
              <div className="flex items-center gap-3 min-w-0">
                <div className="w-10 h-10 rounded-lg bg-[#FEF3C7] text-[#D97706] flex items-center justify-center shrink-0">
                  <span className="material-symbols-outlined text-[22px]" aria-hidden="true">group_add</span>
                </div>
                <p className="font-noto text-a-body-md-medium text-on-surface leading-tight">
                  {x("Allow nominee to collect THR on my behalf")}
                </p>
              </div>
              <label className="relative inline-flex items-center cursor-pointer shrink-0 min-h-[48px] min-w-[56px] justify-end">
                <input className="sr-only peer" type="checkbox" aria-label={x("Allow nominee to collect THR on my behalf")} checked={nominee} onChange={(event) => setNominee(event.target.checked)} />
                <div className="w-12 h-7 bg-surface-container-highest peer-focus:outline-none rounded-full peer peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[12px] after:right-[22px] after:bg-white after:rounded-full after:h-5 after:w-5 after:transition-all peer-checked:bg-primary" />
              </label>
            </div>
            {nominee && (
            <div className="mt-3 bg-surface-container-lowest rounded-lg p-3.5 shadow-sm space-y-4 transition-all border border-[#E5E7EB]">
              <div className="space-y-1.5">
                <span className="block font-noto text-a-label-md text-on-surface-variant uppercase tracking-wide">
                  {x("Nominee Full Name (as per Aadhaar)")}
                </span>
                <div className="relative flex items-center">
                  <span className="material-symbols-outlined text-outline absolute left-3.5 text-[20px]" aria-hidden="true">person</span>
                  <input className="w-full h-12 pl-11 pr-3 rounded-lg bg-surface-container-low text-on-surface font-noto text-a-body-md focus:outline-none focus:bg-surface-container-lowest focus:ring-2 focus:ring-primary" type="text" aria-label={x("Nominee Full Name (as per Aadhaar)")} value={nomineeName} onChange={(event) => setNomineeName(event.target.value)} />
                </div>
              </div>
              <div className="space-y-1.5">
                <span className="block font-noto text-a-label-md text-on-surface-variant uppercase tracking-wide">
                  {x("Relationship with Beneficiary")}
                </span>
                <div className="grid grid-cols-3 gap-2">
                  <button type="button" className={relation === 0 ? "h-12 px-2 rounded-lg bg-primary text-on-primary font-noto text-a-label-md font-semibold flex items-center justify-center text-center transition-colors shadow-sm" : "h-12 px-2 rounded-lg bg-surface-container-low text-on-surface font-noto text-a-label-md flex items-center justify-center text-center transition-colors"} aria-pressed={relation === 0} onClick={() => setRelation(0)}>
                    {x("Husband")}
                  </button>
                  <button type="button" className={relation === 1 ? "h-12 px-2 rounded-lg bg-primary text-on-primary font-noto text-a-label-md font-semibold flex items-center justify-center text-center transition-colors shadow-sm" : "h-12 px-2 rounded-lg bg-surface-container-low text-on-surface font-noto text-a-label-md flex items-center justify-center text-center transition-colors"} aria-pressed={relation === 1} onClick={() => setRelation(1)}>
                    {x("Mother-in-law")}
                  </button>
                  <button type="button" className={relation === 2 ? "h-12 px-2 rounded-lg bg-primary text-on-primary font-noto text-a-label-md font-semibold flex items-center justify-center text-center transition-colors shadow-sm" : "h-12 px-2 rounded-lg bg-surface-container-low text-on-surface font-noto text-a-label-md flex items-center justify-center text-center transition-colors"} aria-pressed={relation === 2} onClick={() => setRelation(2)}>
                    {x("Other Family")}
                  </button>
                </div>
              </div>
              <div className="space-y-1.5">
                <span className="block font-noto text-a-label-md text-on-surface-variant uppercase tracking-wide">
                  {x("Nominee Mobile Number")}
                </span>
                <div className="relative flex items-center">
                  <span className="material-symbols-outlined text-outline absolute left-3.5 text-[20px]" aria-hidden="true">call</span>
                  <input className="w-full h-12 pl-11 pr-3 rounded-lg bg-surface-container-low text-on-surface font-noto text-a-body-md focus:outline-none focus:bg-surface-container-lowest focus:ring-2 focus:ring-primary" type="tel" aria-label={x("Nominee Mobile Number")} maxLength={14} value={nomineePhone} onChange={(event) => setNomineePhone(event.target.value.replace(/[^\d+ ]/g, ""))} />
                </div>
              </div>
              <button type="button" className="w-full h-12 min-h-[48px] bg-primary active:bg-[#085C64] text-on-primary rounded-lg font-noto text-a-label-lg flex items-center justify-center gap-2 shadow-sm transition-transform active:scale-[0.99]" onClick={saveNominee}>
                <span className="material-symbols-outlined text-[20px]" aria-hidden="true">save</span>
                <span>
                  {x("Save Nominee Details")}
                </span>
              </button>
            </div>
            )}
          </div>
          <div className="px-4 mt-6 text-center">
            <p className="font-noto text-a-label-sm text-on-surface-variant">
              {x("Facing issues with OTP or camera?")}{" "}
              <button type="button" className="text-primary font-bold underline" onClick={() => callPhone(ASHA_PHONE)}>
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

export function FamilyServicesPage() {
  const { t } = useTranslation("common");
  const x = useWords();
  const [open, setOpen] = useState<"meal" | "vaccine" | null>(null);
  const [growth, setGrowth] = useState(false);
  return (
    <div className="mx-auto w-full max-w-[480px] bg-[#F7F5F2] font-noto text-on-surface flex flex-col min-h-screen selection:bg-secondary-container">
      <FamilyHeader />
      <main className="flex-1 flex flex-col relative w-full flex-1 pt-0 pb-8 bg-[#F7F5F2]">
        <div className="flex flex-col w-full px-4 py-4 space-y-4">
          <section className="grid grid-cols-3 gap-1" aria-label={x("Monthly Nutrition & Vaccine Metrics")}>
            <div className="bg-surface-container-lowest rounded-lg p-2.5 flex flex-col justify-between shadow-sm min-h-[96px] border border-[#E5E7EB]">
              <div className="flex items-center justify-between">
                <span className="font-noto text-[10px] font-bold text-on-surface-variant uppercase tracking-wider">
                  {x("THR Ration")}
                </span>
                <span className="material-symbols-outlined text-[15px] text-primary" style={{ fontVariationSettings: "'FILL' 1" }} aria-hidden="true">check_circle</span>
              </div>
              <div className="my-1">
                <span className="font-outfit text-a-headline-sm text-on-surface font-bold tracking-tight">
                  2 / 2
                </span>
                <span className="font-noto text-[10px] block text-on-surface-variant -mt-0.5">
                  {x("pkts this mo.")}
                </span>
              </div>
              <div className="w-full bg-surface-container rounded-full h-1.5 overflow-hidden">
                <div className="bg-primary h-1.5 rounded-full w-full" />
              </div>
            </div>
            <div className="bg-surface-container-lowest rounded-lg p-2.5 flex flex-col justify-between shadow-sm min-h-[96px] border border-[#E5E7EB]">
              <div className="flex items-center justify-between">
                <span className="font-noto text-[10px] font-bold text-on-surface-variant uppercase tracking-wider">
                  {x("HCM / Meals")}
                </span>
                <span className="material-symbols-outlined text-[15px] text-primary" aria-hidden="true">schedule</span>
              </div>
              <div className="my-1">
                <span className="font-outfit text-a-headline-sm text-on-surface font-bold tracking-tight">
                  22 / 25
                </span>
                <span className="font-noto text-[10px] block text-on-surface-variant -mt-0.5">
                  {x("days attended")}
                </span>
              </div>
              <div className="w-full bg-surface-container rounded-full h-1.5 overflow-hidden">
                <div className="bg-primary h-1.5 rounded-full" style={{ width: "88%" }} />
              </div>
            </div>
            <div className="bg-surface-container-lowest rounded-lg p-2.5 flex flex-col justify-between shadow-sm min-h-[96px] border border-[#E5E7EB]">
              <div className="flex items-center justify-between">
                <span className="font-noto text-[10px] font-bold text-on-surface-variant uppercase tracking-wider">
                  {x("Vaccines")}
                </span>
                <span className="material-symbols-outlined text-[15px] text-primary" aria-hidden="true">verified_user</span>
              </div>
              <div className="my-1 flex flex-col justify-center">
                <div className="inline-flex items-center self-start px-1.5 py-0.5 rounded-full bg-[#DCFCE7] text-[#15803D] font-noto text-[10px] font-bold">
                  {x("UP TO DATE")}
                </div>
              </div>
              <p className="font-noto text-[10px] text-on-surface-variant truncate">
                {x("Next: 02 Dec")}
              </p>
            </div>
          </section>
          <section className="bg-surface-container-lowest rounded-xl p-3 shadow-sm border border-[#E5E7EB]" aria-label={x("Beneficiary Information")}>
            <div className="flex items-center gap-3">
              <div className="w-12 h-12 rounded-full bg-[#FCE7E3] flex-shrink-0 overflow-hidden flex items-center justify-center">
                <img className="w-full h-full object-cover" alt="" src={toddlerArt} />
              </div>
              <div className="flex-1 min-w-0">
                <div className="flex items-center justify-between gap-1">
                  <h2 className="font-outfit text-[16px] text-on-surface font-bold truncate">
                    {x("Kiran Ramesh Madavi")}
                  </h2>
                  <span className="px-2 py-0.5 rounded-full bg-[#DCFCE7] text-[#15803D] font-noto text-[10px] font-bold shrink-0">
                    {x("Active")}
                  </span>
                </div>
                <p className="font-noto text-a-label-md text-on-surface-variant truncate mt-0.5">
                  {x("Child (6m–3y)")}
                </p>
              </div>
            </div>
          </section>
          <section className="space-y-2">
            <div className="flex items-center justify-between px-1">
              <h3 className="font-outfit text-a-section-indicator uppercase text-on-surface-variant tracking-wider font-bold">
                {t("family.svc_title")}
              </h3>
            </div>
            <div className="bg-surface-container-lowest rounded-lg divide-y divide-[#E5E7EB] shadow-sm overflow-hidden">
              <div className="p-3.5 flex items-start gap-3 transition-colors hover:bg-surface-container-low/40">
                <div className="w-10 h-10 rounded-lg bg-[#D5F0F1] text-primary flex items-center justify-center shrink-0 mt-0.5">
                  <span className="material-symbols-outlined text-[22px]" aria-hidden="true">inventory_2</span>
                </div>
                <div className="flex-1 min-w-0">
                  <div className="flex items-center justify-between gap-2">
                    <h4 className="font-noto text-a-label-lg text-on-surface font-semibold truncate">
                      {t("family.svc_ration")}
                    </h4>
                    <span className="px-2 py-0.5 rounded-full bg-[#FEF3C7] text-[#92400E] font-noto text-[10px] font-bold shrink-0">
                      {x("Ready")}
                    </span>
                  </div>
                  <p className="font-noto text-a-body-md text-on-surface-variant mt-0.5">
                    {t("family.svc_ration_sub")}
                  </p>
                  <p className="mt-1 font-noto text-a-label-md text-primary">
                    {t("family.svc_ration_confirm")}
                  </p>
                </div>
              </div>
              <button type="button" className="w-full text-left p-3.5 flex items-center justify-between gap-3 transition-colors hover:bg-surface-container-low/40 min-h-[56px] text-inherit no-underline" aria-expanded={open === "meal"} onClick={() => setOpen(open === "meal" ? null : "meal")}>
                <div className="flex items-center gap-3 min-w-0">
                  <div className="w-10 h-10 rounded-lg bg-[#EDE9FE] text-[#7C3AED] flex items-center justify-center shrink-0">
                    <span className="material-symbols-outlined text-[22px]" aria-hidden="true">soup_kitchen</span>
                  </div>
                  <div className="min-w-0">
                    <h4 className="font-noto text-a-label-lg text-on-surface font-semibold truncate">
                      {t("family.svc_meal")}
                    </h4>
                    <p className="font-noto text-a-body-md text-on-surface-variant truncate">
                      {t("family.svc_meal_sub")}
                    </p>
                  </div>
                </div>
                <span className="material-symbols-outlined text-outline shrink-0 text-[20px]" aria-hidden="true">{open === "meal" ? "expand_less" : "chevron_right"}</span>
              </button>
              {open === "meal" && (
                <p className="mx-3.5 mb-3 rounded-lg bg-surface-container-low p-3 font-noto text-a-body-md text-on-surface">{t("family.meal_detail")}</p>
              )}
              <button type="button" className="w-full text-left p-3.5 flex items-center justify-between gap-3 transition-colors hover:bg-surface-container-low/40 min-h-[56px] text-inherit no-underline" aria-expanded={open === "vaccine"} onClick={() => setOpen(open === "vaccine" ? null : "vaccine")}>
                <div className="flex items-center gap-3 min-w-0">
                  <div className="w-10 h-10 rounded-lg bg-[#FEE2E2] text-[#DC2626] flex items-center justify-center shrink-0">
                    <span className="material-symbols-outlined text-[22px]" aria-hidden="true">vaccines</span>
                  </div>
                  <div className="min-w-0">
                    <div className="flex items-center gap-1.5">
                      <h4 className="font-noto text-a-label-lg text-on-surface font-semibold truncate">
                        {t("family.svc_vaccine")}
                      </h4>
                    </div>
                    <p className="font-noto text-a-body-md text-on-surface-variant truncate">
                      {t("family.svc_vaccine_sub")}
                    </p>
                  </div>
                </div>
                <span className="material-symbols-outlined text-outline shrink-0 text-[20px]" aria-hidden="true">{open === "vaccine" ? "expand_less" : "chevron_right"}</span>
              </button>
              {open === "vaccine" && (
                <p className="mx-3.5 mb-3 rounded-lg bg-surface-container-low p-3 font-noto text-a-body-md text-on-surface">{t("family.vaccine_detail")}</p>
              )}
              <div className="p-3.5 flex items-center justify-between gap-3 min-h-[56px]">
                <div className="flex items-center gap-3 min-w-0">
                  <div className="w-10 h-10 rounded-lg bg-[#FEF3C7] text-[#D97706] flex items-center justify-center shrink-0">
                    <span className="material-symbols-outlined text-[22px]" aria-hidden="true">clinical_notes</span>
                  </div>
                  <div className="min-w-0">
                    <h4 className="font-noto text-a-label-lg text-on-surface font-semibold truncate">
                      {t("family.svc_check")}
                    </h4>
                    <p className="font-noto text-a-body-md text-on-surface-variant truncate">
                      {t("family.svc_check_sub")}
                    </p>
                  </div>
                </div>
                <span className="material-symbols-outlined text-[#15803D] shrink-0 text-[20px]" style={{ fontVariationSettings: "'FILL' 1" }} aria-hidden="true">check_circle</span>
              </div>
            </div>
          </section>
          <section className="space-y-2">
            <div className="flex items-center justify-between px-1">
              <h3 className="font-outfit text-a-section-indicator uppercase text-on-surface-variant tracking-wider font-bold">
                {x("Child Growth Monitoring")}
              </h3>
            </div>
            <div className="bg-surface-container-lowest rounded-lg p-3.5 shadow-sm space-y-3 border border-[#E5E7EB]">
              <div className="grid grid-cols-3 gap-2 text-center py-1">
                <div className="flex flex-col items-center p-2 rounded-lg bg-surface-container-low">
                  <span className="font-noto text-[11px] text-on-surface-variant font-medium">
                    {x("Weight")}
                  </span>
                  <span className="font-outfit text-[17px] text-on-surface font-bold mt-0.5">
                    {x("11.4 kg")}
                  </span>
                  <span className="font-noto text-[10px] text-[#15803D] font-bold mt-0.5">
                    {x("▲ +0.3 kg")}
                  </span>
                </div>
                <div className="flex flex-col items-center p-2 rounded-lg bg-surface-container-low">
                  <span className="font-noto text-[11px] text-on-surface-variant font-medium">
                    {x("Height")}
                  </span>
                  <span className="font-outfit text-[17px] text-on-surface font-bold mt-0.5">
                    {x("84.5 cm")}
                  </span>
                  <span className="font-noto text-[10px] text-primary font-bold mt-0.5">
                    {x("Ideal Tier")}
                  </span>
                </div>
                <div className="flex flex-col items-center p-2 rounded-lg bg-surface-container-low">
                  <span className="font-noto text-[11px] text-on-surface-variant font-medium">
                    {x("Recorded")}
                  </span>
                  <span className="font-outfit text-[15px] text-on-surface font-bold mt-0.5 truncate">
                    {x("12 Nov")}
                  </span>
                  <span className="font-noto text-[10px] text-on-surface-variant font-medium mt-0.5">
                    {x("Monthly Visit")}
                  </span>
                </div>
              </div>
              <div className="p-3 rounded-lg bg-[#DCFCE7] text-[#15803D] flex items-center gap-2.5">
                <span className="material-symbols-outlined text-[22px] shrink-0" style={{ fontVariationSettings: "'FILL' 1" }} aria-hidden="true">check_circle</span>
                <div className="min-w-0">
                  <p className="font-noto text-a-label-lg font-bold leading-tight truncate">
                    {x("Normal Growth")}
                  </p>
                </div>
              </div>
              <button type="button" className="w-full pt-2 flex items-center justify-between text-left text-primary hover:text-[#085C64] transition-colors" onClick={() => setGrowth(true)}>
                <div className="flex items-center gap-2 min-w-0">
                  <span className="material-symbols-outlined text-[20px] text-primary" aria-hidden="true">show_chart</span>
                  <span className="font-noto text-a-label-lg font-semibold truncate">
                    {x("View WHO Growth Chart History")}
                  </span>
                </div>
                <span className="material-symbols-outlined text-[20px]" aria-hidden="true">chevron_right</span>
              </button>
            </div>
          </section>
          {growth && (
          <div className="fixed inset-y-0 left-1/2 w-full max-w-[480px] -translate-x-1/2 z-50 bg-black/40 backdrop-blur-xs flex flex-col justify-end">
            <div className="bg-surface-container-lowest rounded-t-2xl p-4 shadow-xl space-y-4 max-h-[751px] overflow-y-auto border border-[#E5E7EB]">
              <div className="flex items-center justify-between pb-2 border-b border-[#E5E7EB]">
                <div>
                  <h3 className="font-outfit text-a-headline-sm text-on-surface font-bold">
                    {x("Growth Trends (6m - 18m)")}
                  </h3>
                  <p className="font-noto text-a-label-md text-on-surface-variant">
                    {x("Weight-for-age Percentiles")}
                  </p>
                </div>
                <button type="button" className="w-9 h-9 flex items-center justify-center rounded-full bg-surface-container text-on-surface" onClick={() => setGrowth(false)} aria-label={x("Close Growth Record")}>
                  <span className="material-symbols-outlined text-[20px]" aria-hidden="true">close</span>
                </button>
              </div>
              <div className="bg-surface-container-low rounded-xl p-3 space-y-2">
                <div className="flex justify-between items-center text-[11px] font-noto text-on-surface-variant">
                  <span>
                    {x("6 Months (7.8 kg)")}
                  </span>
                  <span className="font-bold text-primary">
                    {x("18 Months (11.4 kg)")}
                  </span>
                </div>
                <svg className="w-full h-24 text-primary" fill="none" viewBox="0 0 300 80">
                  <path d="M 10,65 Q 150,45 290,20 L 290,38 Q 150,60 10,75 Z" fill="#DCFCE7" opacity="0.8" />
                  <path d="M 10,68 Q 90,52 160,40 T 290,24" stroke="currentColor" strokeLinecap="round" strokeWidth="3" />
                  <circle className="fill-primary" cx="10" cy="68" r="4" />
                  <circle className="fill-primary" cx="85" cy="54" r="4" />
                  <circle className="fill-primary" cx="160" cy="40" r="4" />
                  <circle className="fill-primary" cx="230" cy="30" r="4" />
                  <circle className="fill-[#15803D] stroke-white" cx="290" cy="24" r="5" strokeWidth="2" />
                </svg>
                <p className="text-[11px] font-noto text-center text-[#15803D] font-medium">
                  {x("Trajectory consistently remains in +1 SD healthy band")}
                </p>
              </div>
              <div className="space-y-2">
                <div className="flex justify-between items-center p-2 rounded-lg bg-surface">
                  <span className="font-noto text-a-label-md text-on-surface font-semibold">
                    {x("12 Nov 2024")}
                  </span>
                  <span className="font-noto text-a-label-md text-primary font-bold">
                    {x("11.4 kg • 84.5 cm")}
                  </span>
                  <span className="font-noto text-[10px] text-[#15803D] bg-[#DCFCE7] px-2 py-0.5 rounded-full font-bold">
                    {x("Normal")}
                  </span>
                </div>
                <div className="flex justify-between items-center p-2 rounded-lg bg-surface">
                  <span className="font-noto text-a-label-md text-on-surface font-semibold">
                    {x("10 Oct 2024")}
                  </span>
                  <span className="font-noto text-a-label-md text-primary font-bold">
                    {x("11.1 kg • 83.2 cm")}
                  </span>
                  <span className="font-noto text-[10px] text-[#15803D] bg-[#DCFCE7] px-2 py-0.5 rounded-full font-bold">
                    {x("Normal")}
                  </span>
                </div>
                <div className="flex justify-between items-center p-2 rounded-lg bg-surface">
                  <span className="font-noto text-a-label-md text-on-surface font-semibold">
                    {x("08 Sep 2024")}
                  </span>
                  <span className="font-noto text-a-label-md text-primary font-bold">
                    {x("10.7 kg • 81.8 cm")}
                  </span>
                  <span className="font-noto text-[10px] text-[#15803D] bg-[#DCFCE7] px-2 py-0.5 rounded-full font-bold">
                    {x("Normal")}
                  </span>
                </div>
              </div>
              <button type="button" className="w-full h-12 bg-primary text-on-primary rounded-lg font-noto font-bold flex items-center justify-center" onClick={() => setGrowth(false)}>
                {x("Close Growth Record")}
              </button>
            </div>
          </div>
          )}
          <div className="bg-surface-container-low rounded-xl p-3 flex items-center justify-between gap-2 shadow-sm">
            <div className="flex items-center gap-2.5 min-w-0">
              <div className="w-9 h-9 rounded-full bg-primary/10 text-primary flex items-center justify-center shrink-0">
                <span className="material-symbols-outlined text-[20px]" aria-hidden="true">support_agent</span>
              </div>
              <div className="min-w-0">
                <p className="font-noto text-a-label-md text-on-surface font-semibold truncate">
                  {x("Shanti Tai (ASHA Worker)")}
                </p>
                <p className="font-noto text-[11px] text-on-surface-variant truncate">
                  {x("Sector Gadchiroli South · Active")}
                </p>
              </div>
            </div>
            <button type="button" className="h-9 px-3 rounded-lg bg-surface-container-lowest text-primary font-noto text-a-label-sm font-bold flex items-center gap-1 shadow-sm shrink-0" onClick={() => callPhone(ASHA_PHONE)}>
              <span className="material-symbols-outlined text-[16px]" aria-hidden="true">call</span>
              <span>
                {x("Call ASHA")}
              </span>
            </button>
          </div>
        </div>
      </main>
      <FamilyNav active="services" />
    </div>
  );
}

export function FamilyHelpPage() {
  const { t } = useTranslation("common");
  const x = useWords();
  const { navigate, toast } = useStitch();
  const [text, setText] = useState("");
  const [category, setCategory] = useState("Delayed THR / Ration");
  const [sms, setSms] = useState(true);
  const [tickets, setTickets] = useState<Ticket[]>(readTickets);
  const dateText = useDateText();
  const submitTicket = () => {
    if (!text.trim()) return toast(x("Please describe your issue."));
    const ticket: Ticket = { id: `GRV-${1043 + tickets.length}`, category, text: text.trim(), at: new Date().toISOString(), sms };
    if (!addTicket(ticket)) return toast(t("storage", { ns: "errors" }));
    setTickets([ticket, ...tickets]);
    setText("");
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
                  {x("Raise a Grievance")}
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
                    </select>
                    <div className="pointer-events-none absolute inset-y-0 right-0 flex items-center px-3 text-on-surface-variant">
                      <span className="material-symbols-outlined text-[20px]" aria-hidden="true">expand_more</span>
                    </div>
                  </div>
                </div>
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
                <div className="flex items-center justify-between p-2.5 bg-surface-container-low rounded-lg">
                  <div className="flex items-center gap-2 min-w-0">
                    <span className="material-symbols-outlined text-primary text-[20px]" aria-hidden="true">add_a_photo</span>
                    <span className="font-noto text-a-label-md text-on-surface truncate">
                      {x("Attach Ration packet or MCP Card photo")}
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
              </form>
            </section>
            <section className="space-y-2">
              <div className="flex items-center justify-between px-0.5">
                <span className="font-outfit text-a-section-indicator text-on-surface-variant uppercase tracking-wider">
                  {x("My Grievance Tickets")}
                </span>
                <span className="font-noto text-a-label-sm font-bold text-on-surface-variant bg-surface-container-high px-2 py-0.5 rounded-full">
                  {t("family.tickets_count", { count: tickets.length + 1 })}
                </span>
              </div>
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
            </section>
            <section className="space-y-2">
              <span className="font-outfit text-a-section-indicator text-on-surface-variant uppercase tracking-wider px-0.5 block">
                {x("Support Channels")}
              </span>
              <div className="space-y-2">
                <button type="button" className="w-full text-left h-16 px-3 bg-surface-container-lowest rounded-lg shadow-sm flex items-center justify-between gap-3 active:bg-surface-container-low transition-colors" onClick={() => navigate("/family/consent")}>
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
                  <span className="material-symbols-outlined text-outline text-[20px]" aria-hidden="true">chevron_right</span>
                </button>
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
          </div>
        </div>
      </main>
      <FamilyNav active="help" />
    </div>
  );
}
