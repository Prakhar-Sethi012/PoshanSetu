import { useState } from "react";
import { Link } from "react-router-dom";
import pregnantArt from "../../assets/art/cat-pregnant.jpg";
import lactatingArt from "../../assets/art/cat-lactating.jpg";
import infantArt from "../../assets/art/cat-infant.jpg";
import toddlerArt from "../../assets/art/cat-toddler.jpg";
import preschoolArt from "../../assets/art/cat-preschool.jpg";
import adolescentArt from "../../assets/art/cat-adolescent.jpg";
import { DemoBadge } from "../../core/ui/layout";
import { LanguagePill, PhotoButton, useStitch, useWords } from "../../core/ui/stitch";

const DATE_LABELS = [
  "Expected Delivery Date (EDD)",
  "Child Date of Birth",
  "Child Date of Birth",
  "Child Date of Birth",
  "Child Date of Birth",
  "Date of Birth",
];

export function FamilyRegisterPage() {
  const x = useWords();
  const { soon, notSaved, navigate, toast } = useStitch();
  const [category, setCategory] = useState(0);
  const [name, setName] = useState("");
  return (
    <div className="mx-auto w-full max-w-[480px] bg-[#F7F5F2] font-noto text-on-surface flex flex-col min-h-screen selection:bg-secondary-container">
      <header className="bg-brand sticky top-0 w-full z-50 pt-safe shadow-[0_1px_8px_rgba(0,0,0,0.06)]">
        <div className="h-16 px-4 flex items-center justify-between">
          <div className="flex items-center gap-2 min-w-0">
            <button type="button" className="w-11 h-11 -ml-1 flex items-center justify-center text-white active:bg-white/10 rounded-full transition-colors" aria-label={x("Go Back")} onClick={() => navigate("/")}>
              <span className="material-symbols-outlined text-[24px]" aria-hidden="true">arrow_back</span>
            </button>
            <h1 className="font-outfit text-a-headline-sm text-white truncate max-w-[190px]">
              {x("Poshansetu Beneficiary Self Registration")}
            </h1>
          </div>
          <div className="flex items-center gap-2">
            <LanguagePill className="h-7 px-2.5 rounded-full bg-white/15 flex items-center gap-1.5 text-white text-a-label-sm font-noto">
                <span className="w-2 h-2 rounded-full bg-[#DCFCE7]" />
                <span>
                  EN
                </span>

            </LanguagePill>
            <div className="w-8 h-8 rounded-full bg-primary flex items-center justify-center shrink-0">
              <span className="material-symbols-outlined text-on-primary text-[18px]" aria-hidden="true">person</span>
            </div>
          </div>
        </div>
      </header>
      <main className="flex-1 flex flex-col relative w-full flex-1 pt-0 pb-8 bg-[#F7F5F2]">
        <div className="flex w-full justify-end px-4 py-2"><DemoBadge /></div>
        <div className="flex flex-col w-full pb-8">
          <div className="bg-brand text-on-primary px-4 py-2 flex items-center justify-between shadow-sm">
            <div className="flex items-center gap-1.5">
              <span className="w-2 h-2 rounded-full bg-[#4ADE80] animate-pulse" />
              <span className="font-noto text-a-label-sm tracking-wide">
                {x("ONLINE")}
              </span>
            </div>
            <div className="flex items-center gap-1">
              <span className="material-symbols-outlined text-[15px] opacity-80" aria-hidden="true">location_on</span>
              <span className="font-noto text-a-label-sm tracking-wide opacity-90">
                {x("Gadchiroli Sector 4")}
              </span>
            </div>
          </div>
          <div className="px-4 flex flex-col gap-6 mt-3">
            <div className="bg-[#DCFCE7] rounded-xl p-3 flex items-start gap-2.5 shadow-sm">
              <span className="material-symbols-outlined text-[#15803D] text-[20px] shrink-0 mt-0.5" style={{ fontVariationSettings: "'FILL' 1" }} aria-hidden="true">check_circle</span>
              <p className="font-noto text-a-body-md-medium text-[#15803D] leading-snug">
                {x("Works without ID — link anytime at your Anganwadi Centre")}
              </p>
            </div>
            <section className="flex flex-col gap-2.5">
              <div className="flex items-center justify-between">
                <h2 className="font-outfit text-a-section-indicator uppercase tracking-wider text-on-surface-variant">
                  {x("Select Category")}
                </h2>
                <span className="font-noto text-a-label-sm text-primary font-semibold">
                  {x("1 of 6 Selected")}
                </span>
              </div>
              <div className="grid grid-cols-2 gap-3">
                <button type="button" className={category === 0 ? "relative bg-[#F7F5F2] rounded-xl p-3 shadow-sm flex flex-col items-center text-center transition-all ring-2 ring-[#00666f]" : "relative bg-surface-container-lowest rounded-xl p-3 shadow-sm flex flex-col items-center text-center transition-all"} aria-pressed={category === 0} onClick={() => setCategory(0)}>
                  <div className="w-14 h-14 rounded-full bg-[#FCE7E3] flex items-center justify-center overflow-hidden mb-2 relative">
                    <img className="w-full h-full object-cover" alt="" src={pregnantArt} />
                  </div>
                  <span className="font-noto text-a-label-lg text-on-surface font-semibold leading-tight">
                    {x("Pregnant Woman")}
                  </span>
                  <span className="font-noto text-a-label-sm text-on-surface-variant mt-0.5">
                    {x("ANC & Nutrition")}
                  </span>
                  {category === 0 && (
                  <div className="badge-check absolute top-2 right-2 w-5 h-5 rounded-full bg-primary text-on-primary flex items-center justify-center">
                    <span className="material-symbols-outlined text-[14px]" aria-hidden="true">check</span>
                  </div>
                  )}
                </button>
                <button type="button" className={category === 1 ? "relative bg-[#F7F5F2] rounded-xl p-3 shadow-sm flex flex-col items-center text-center transition-all ring-2 ring-[#00666f]" : "relative bg-surface-container-lowest rounded-xl p-3 shadow-sm flex flex-col items-center text-center transition-all"} aria-pressed={category === 1} onClick={() => setCategory(1)}>
                  <div className="w-14 h-14 rounded-full bg-[#FCE7E3] flex items-center justify-center overflow-hidden mb-2 relative">
                    <img className="w-full h-full object-cover" alt="" src={lactatingArt} />
                  </div>
                  <span className="font-noto text-a-label-lg text-on-surface font-semibold leading-tight">
                    {x("Lactating Mother")}
                  </span>
                  <span className="font-noto text-a-label-sm text-on-surface-variant mt-0.5">
                    {x("0–6m post delivery")}
                  </span>
                  {category === 1 && (
                  <div className="badge-check absolute top-2 right-2 w-5 h-5 rounded-full bg-primary text-on-primary flex items-center justify-center">
                    <span className="material-symbols-outlined text-[14px]" aria-hidden="true">check</span>
                  </div>
                  )}
                </button>
                <button type="button" className={category === 2 ? "relative bg-[#F7F5F2] rounded-xl p-3 shadow-sm flex flex-col items-center text-center transition-all ring-2 ring-[#00666f]" : "relative bg-surface-container-lowest rounded-xl p-3 shadow-sm flex flex-col items-center text-center transition-all"} aria-pressed={category === 2} onClick={() => setCategory(2)}>
                  <div className="w-14 h-14 rounded-full bg-[#FCE7E3] flex items-center justify-center overflow-hidden mb-2 relative">
                    <img className="w-full h-full object-cover" alt="" src={infantArt} />
                  </div>
                  <span className="font-noto text-a-label-lg text-on-surface font-semibold leading-tight">
                    {x("Children (0–6 M)")}
                  </span>
                  <span className="font-noto text-a-label-sm text-on-surface-variant mt-0.5">
                    {x("Infant tracking")}
                  </span>
                  {category === 2 && (
                  <div className="badge-check absolute top-2 right-2 w-5 h-5 rounded-full bg-primary text-on-primary flex items-center justify-center">
                    <span className="material-symbols-outlined text-[14px]" aria-hidden="true">check</span>
                  </div>
                  )}
                </button>
                <button type="button" className={category === 3 ? "relative bg-[#F7F5F2] rounded-xl p-3 shadow-sm flex flex-col items-center text-center transition-all ring-2 ring-[#00666f]" : "relative bg-surface-container-lowest rounded-xl p-3 shadow-sm flex flex-col items-center text-center transition-all"} aria-pressed={category === 3} onClick={() => setCategory(3)}>
                  <div className="w-14 h-14 rounded-full bg-[#FCE7E3] flex items-center justify-center overflow-hidden mb-2 relative">
                    <img className="w-full h-full object-cover" alt="" src={toddlerArt} />
                  </div>
                  <span className="font-noto text-a-label-lg text-on-surface font-semibold leading-tight">
                    {x("Children (6M–3Y)")}
                  </span>
                  <span className="font-noto text-a-label-sm text-on-surface-variant mt-0.5">
                    {x("Growth & THR")}
                  </span>
                  {category === 3 && (
                  <div className="badge-check absolute top-2 right-2 w-5 h-5 rounded-full bg-primary text-on-primary flex items-center justify-center">
                    <span className="material-symbols-outlined text-[14px]" aria-hidden="true">check</span>
                  </div>
                  )}
                </button>
                <button type="button" className={category === 4 ? "relative bg-[#F7F5F2] rounded-xl p-3 shadow-sm flex flex-col items-center text-center transition-all ring-2 ring-[#00666f]" : "relative bg-surface-container-lowest rounded-xl p-3 shadow-sm flex flex-col items-center text-center transition-all"} aria-pressed={category === 4} onClick={() => setCategory(4)}>
                  <div className="w-14 h-14 rounded-full bg-[#FCE7E3] flex items-center justify-center overflow-hidden mb-2 relative">
                    <img className="w-full h-full object-cover" alt="" src={preschoolArt} />
                  </div>
                  <span className="font-noto text-a-label-lg text-on-surface font-semibold leading-tight">
                    {x("Children (3–6 Y)")}
                  </span>
                  <span className="font-noto text-a-label-sm text-on-surface-variant mt-0.5">
                    {x("Pre-school & HCM")}
                  </span>
                  {category === 4 && (
                  <div className="badge-check absolute top-2 right-2 w-5 h-5 rounded-full bg-primary text-on-primary flex items-center justify-center">
                    <span className="material-symbols-outlined text-[14px]" aria-hidden="true">check</span>
                  </div>
                  )}
                </button>
                <button type="button" className={category === 5 ? "relative bg-[#F7F5F2] rounded-xl p-3 shadow-sm flex flex-col items-center text-center transition-all ring-2 ring-[#00666f]" : "relative bg-surface-container-lowest rounded-xl p-3 shadow-sm flex flex-col items-center text-center transition-all"} aria-pressed={category === 5} onClick={() => setCategory(5)}>
                  <div className="w-14 h-14 rounded-full bg-[#FCE7E3] flex items-center justify-center overflow-hidden mb-2 relative">
                    <img className="w-full h-full object-cover" alt="" src={adolescentArt} />
                  </div>
                  <span className="font-noto text-a-label-lg text-on-surface font-semibold leading-tight">
                    {x("Adolescent Girls")}
                  </span>
                  <span className="font-noto text-a-label-sm text-on-surface-variant mt-0.5">
                    {x("WIFS & Health")}
                  </span>
                  {category === 5 && (
                  <div className="badge-check absolute top-2 right-2 w-5 h-5 rounded-full bg-primary text-on-primary flex items-center justify-center">
                    <span className="material-symbols-outlined text-[14px]" aria-hidden="true">check</span>
                  </div>
                  )}
                </button>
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
                    <span className="font-noto text-a-label-sm text-on-surface-variant font-normal">
                      {x("As per Aadhaar (optional)")}
                    </span>
                  </label>
                  <div className="h-13 min-h-[52px] px-3.5 bg-surface-container-lowest rounded-lg shadow-sm flex items-center gap-2.5 focus-within:bg-white focus-within:ring-2 focus-within:ring-primary transition-all border border-[#E5E7EB]">
                    <span className="material-symbols-outlined text-on-surface-variant text-[20px]" aria-hidden="true">person</span>
                    <input className="w-full bg-transparent font-noto text-a-body-md text-on-surface outline-none placeholder:text-outline" placeholder={x("e.g. Savita Ramesh Madavi")} type="text" value={name} onChange={(event) => setName(event.target.value)} />
                  </div>
                </div>
                <div className="flex flex-col gap-1.5">
                  <span className="font-noto text-a-label-md text-on-surface">{x(DATE_LABELS[category])} <span className="font-bold text-error">*</span></span>
                  <div className="h-13 min-h-[52px] px-3.5 bg-surface-container-lowest rounded-lg shadow-sm flex items-center justify-between focus-within:bg-white focus-within:ring-2 focus-within:ring-primary transition-all border border-[#E5E7EB]">
                    <div className="flex items-center gap-2.5 flex-1">
                      <span className="material-symbols-outlined text-on-surface-variant text-[20px]" aria-hidden="true">calendar_today</span>
                      <input className="w-full bg-transparent font-noto text-a-body-md text-on-surface outline-none" type="date" aria-label={x(DATE_LABELS[category])} defaultValue="2025-05-18" />
                    </div>
                    {category === 0 && (
                    <span className="font-noto text-a-label-sm text-on-surface-variant bg-surface-container-high px-2 py-0.5 rounded">
                      {x("LMP + 280d")}
                    </span>
                    )}
                  </div>
                </div>
                <div className="flex flex-col gap-1.5">
                  <label className="font-noto text-a-label-md text-on-surface">
                    {x("Mother's / Father's / Husband's Name")}{" "}
                    <span className="text-error font-bold">
                      *
                    </span>
                  </label>
                  <div className="h-13 min-h-[52px] px-3.5 bg-surface-container-lowest rounded-lg shadow-sm flex items-center gap-2.5 focus-within:bg-white focus-within:ring-2 focus-within:ring-primary transition-all border border-[#E5E7EB]">
                    <span className="material-symbols-outlined text-on-surface-variant text-[20px]" aria-hidden="true">group</span>
                    <input className="w-full bg-transparent font-noto text-a-body-md text-on-surface outline-none placeholder:text-outline" placeholder={x("e.g. Ramesh Madavi")} type="text" />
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
                    <span className="font-noto text-a-label-sm text-[#15803D] flex items-center gap-0.5">
                      <span className="material-symbols-outlined text-[13px]" aria-hidden="true">verified</span>
                      {" "}{x("OTP Ready")}
                    </span>
                  </label>
                  <div className="h-13 min-h-[52px] px-3.5 bg-surface-container-lowest rounded-lg shadow-sm flex items-center gap-2.5 focus-within:bg-white focus-within:ring-2 focus-within:ring-primary transition-all border border-[#E5E7EB]">
                    <span className="font-noto text-a-body-md-medium text-on-surface-variant shrink-0">
                      +91
                    </span>
                    <span className="w-[1px] h-5 bg-surface-container-highest shrink-0" />
                    <input className="w-full bg-transparent font-noto text-a-body-md text-on-surface outline-none placeholder:text-outline tracking-wider" maxLength={10} placeholder={x("10-digit mobile number")} type="tel" />
                    <button type="button" className="font-noto text-a-label-sm text-primary font-bold px-2 py-1 rounded hover:bg-surface-container-high transition-colors" aria-label={x("Verify OTP")} onClick={soon}>
                      {x("VERIFY")}
                    </button>
                  </div>
                </div>
              </div>
            </section>
            <section className="flex flex-col gap-2.5">
              <div className="flex items-center justify-between">
                <h2 className="font-outfit text-a-section-indicator uppercase tracking-wider text-on-surface-variant">
                  {x("Select Anganwadi Centre (AWC)")}
                </h2>
                <span className="font-noto text-a-label-sm text-on-surface-variant">
                  {x("Auto-detected")}
                </span>
              </div>
              <div className="bg-surface-container-lowest rounded-xl p-3.5 shadow-sm flex items-center justify-between cursor-pointer active:bg-surface-container-low transition-colors border border-[#E5E7EB]" role="button" tabIndex={0} onClick={soon}>
                <div className="flex items-center gap-3 min-w-0">
                  <div className="w-10 h-10 rounded-full bg-[#D5F0F1] flex items-center justify-center shrink-0">
                    <span className="material-symbols-outlined text-primary text-[22px]" aria-hidden="true">storefront</span>
                  </div>
                  <div className="min-w-0 flex flex-col">
                    <div className="flex items-center gap-1.5 flex-wrap">
                      <span className="font-noto text-a-label-lg text-on-surface font-semibold truncate">
                        {x("Aheri Central AWC")}
                      </span>
                      <span className="font-noto text-a-label-sm bg-surface-container text-on-surface-variant px-1.5 py-0.2 rounded">
                        {x("AWC-GDC-001")}
                      </span>
                    </div>
                    <span className="font-noto text-a-body-md text-on-surface-variant truncate">
                      {x("Sector 4, Gadchiroli District")}
                    </span>
                  </div>
                </div>
                <span className="material-symbols-outlined text-on-surface-variant text-[20px] shrink-0 ml-2" aria-hidden="true">chevron_right</span>
              </div>
            </section>
            <div className="bg-surface-container-low rounded-xl p-3 flex items-start gap-2.5">
              <span className="material-symbols-outlined text-primary text-[20px] shrink-0 mt-0.5" aria-hidden="true">verified_user</span>
              <p className="font-noto text-a-body-md text-on-surface-variant leading-tight">
                {x("Your request will be sent to the local AWC worker for rapid validation, door-step home visit, and nutrition kit linkage.")}
              </p>
            </div>
            <div className="pt-2">
              <button type="button" className="w-full min-h-[54px] bg-[#00666f] text-on-primary rounded-xl font-noto text-a-label-lg flex items-center justify-center gap-2 active:bg-[#004f56] shadow-md transition-all" onClick={() => (name.trim() ? notSaved() : toast(x("Enter the beneficiary name.")))}>
                <span className="material-symbols-outlined text-[20px]" aria-hidden="true">how_to_reg</span>
                <span>
                  {x("Submit Registration Request")}
                </span>
              </button>
            </div>
            <div className="flex items-center justify-center gap-1 text-center text-on-surface-variant font-noto text-a-label-sm">
              <span className="material-symbols-outlined text-[16px]" aria-hidden="true">call</span>
              <span>
                {x("Need help? Dial Toll-Free Anganwadi Sahayata 1800-XXX-XXXX")}
              </span>
            </div>
          </div>
        </div>
      </main>
      <nav className="sticky bottom-0 w-full z-50 pb-safe bg-white shadow-[0_-2px_10px_rgba(0,0,0,0.04)]">
        <div className="flex justify-around items-center h-16 px-1">
          <Link to="/family/register" className="flex flex-col items-center justify-center gap-0.5 min-w-[64px] h-12 transition-colors text-[#0E9AA7] font-semibold">
            <span className="material-symbols-outlined text-[22px]" aria-hidden="true">home</span>
            <span className="font-noto text-a-label-sm leading-tight text-center">
              {x("My Home")}
            </span>
          </Link>
          <Link to="/family/services" className="flex flex-col items-center justify-center gap-0.5 min-w-[64px] h-12 text-on-surface-variant hover:text-on-surface transition-colors">
            <span className="material-symbols-outlined text-[22px]" aria-hidden="true">health_and_safety</span>
            <span className="font-noto text-a-label-sm leading-tight text-center">
              {x("Services")}
            </span>
          </Link>
          <Link to="/family/verify" className="flex flex-col items-center justify-center gap-0.5 min-w-[64px] h-12 text-on-surface-variant hover:text-on-surface transition-colors">
            <span className="material-symbols-outlined text-[22px]" aria-hidden="true">badge</span>
            <span className="font-noto text-a-label-sm leading-tight text-center">
              {x("Verify/KYC")}
            </span>
          </Link>
          <Link to="/family/help" className="flex flex-col items-center justify-center gap-0.5 min-w-[64px] h-12 text-on-surface-variant hover:text-on-surface transition-colors">
            <span className="material-symbols-outlined text-[22px]" aria-hidden="true">support_agent</span>
            <span className="font-noto text-a-label-sm leading-tight text-center">
              {x("Support")}
            </span>
          </Link>
        </div>
      </nav>
    </div>
  );
}

export function FamilyVerifyPage() {
  const x = useWords();
  const { soon, notSaved, navigate } = useStitch();
  const [relation, setRelation] = useState(0);
  const [nominee, setNominee] = useState(true);
  return (
    <div className="mx-auto w-full max-w-[480px] bg-[#F7F5F2] font-noto text-on-surface flex flex-col min-h-screen selection:bg-secondary-container">
      <header className="bg-brand sticky top-0 w-full z-50 pt-safe shadow-[0_1px_8px_rgba(0,0,0,0.06)]">
        <div className="h-16 px-4 flex items-center justify-between">
          <div className="flex items-center gap-2 min-w-0">
            <button type="button" className="w-11 h-11 -ml-1 flex items-center justify-center text-white active:bg-white/10 rounded-full transition-colors" aria-label={x("Go Back")} onClick={() => navigate("/family/register")}>
              <span className="material-symbols-outlined text-[24px]" aria-hidden="true">arrow_back</span>
            </button>
            <h1 className="font-outfit text-a-headline-sm text-white truncate max-w-[190px]">
              {x("Poshansetu Citizen Verify & E Kyc")}
            </h1>
          </div>
          <div className="flex items-center gap-2">
            <LanguagePill className="h-7 px-2.5 rounded-full bg-white/15 flex items-center gap-1.5 text-white text-a-label-sm font-noto">
                <span className="w-2 h-2 rounded-full bg-[#DCFCE7]" />
                <span>
                  EN
                </span>

            </LanguagePill>
            <div className="w-8 h-8 rounded-full bg-primary flex items-center justify-center shrink-0">
              <span className="material-symbols-outlined text-on-primary text-[18px]" aria-hidden="true">person</span>
            </div>
          </div>
        </div>
      </header>
      <main className="flex-1 flex flex-col relative w-full flex-1 pt-0 pb-8 bg-[#F7F5F2]">
        <div className="flex w-full justify-end px-4 py-2"><DemoBadge /></div>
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
              <div className="shrink-0 flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-[#FEF3C7] text-[#B45309]">
                <span className="w-1.5 h-1.5 rounded-full bg-[#B45309]" />
                <span className="font-noto text-a-label-sm font-semibold tracking-wide">
                  {x("e-KYC Pending")}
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
                      •••• •••• 4821
                    </p>
                  </div>
                </div>
                <button type="button" className="h-10 px-3 rounded-lg bg-surface-container-low text-primary font-noto text-a-label-md font-semibold active:bg-surface-container transition-colors" onClick={soon}>
                  {x("Edit")}
                </button>
              </div>
              <div className="p-3 bg-surface-container-low rounded-lg flex items-start gap-2.5">
                <span className="material-symbols-outlined text-[18px] text-primary shrink-0 mt-0.5" aria-hidden="true">info</span>
                <p className="font-noto text-a-body-md text-on-surface-variant leading-relaxed">
                  {x("Link Aadhaar or ABHA to prevent duplicate records and unlock direct nutritional benefits without disruption.")}
                </p>
              </div>
              <button type="button" className="w-full h-13 min-h-[52px] bg-primary active:bg-[#085C64] text-on-primary rounded-lg font-noto text-a-label-lg flex items-center justify-center gap-2 shadow-sm transition-transform active:scale-[0.99]" onClick={soon}>
                <span className="material-symbols-outlined text-[20px]" aria-hidden="true">sms</span>
                <span>
                  {x("Verify via Mobile OTP")}
                </span>
              </button>
            </div>
          </div>
          <div className="px-4 mt-5">
            <div className="flex items-center justify-between mb-2">
              <span className="font-outfit text-a-section-indicator text-on-surface-variant uppercase tracking-wider">
                {x("2. FACIAL RECOGNITION (FRS) FOR THR")}
              </span>
              <span className="font-noto text-a-label-sm text-[#0284C7] font-semibold bg-[#DCEFFB] px-2 py-0.5 rounded">
                {x("FAST PASS")}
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
                    {x("Not yet registered on this device")}
                  </strong>
                </span>
              </div>
              <div className="flex items-center gap-2.5 p-2.5 bg-[#FFFBEB] rounded-lg text-[#92400E]">
                <span className="material-symbols-outlined text-[20px] shrink-0 text-[#D97706]" aria-hidden="true">wb_sunny</span>
                <p className="font-noto text-a-label-md leading-tight">
                  {x("Good lighting recommended. Remove sunglasses, scarf or face mask before capture.")}
                </p>
              </div>
              <button type="button" className="w-full h-13 min-h-[52px] bg-primary active:bg-[#085C64] text-on-primary rounded-lg font-noto text-a-label-lg flex items-center justify-center gap-2 shadow-sm transition-transform active:scale-[0.99]" onClick={soon}>
                <span className="material-symbols-outlined text-[20px]" aria-hidden="true">photo_camera</span>
                <span>
                  {x("Start Face Verification (FRS)")}
                </span>
              </button>
            </div>
          </div>
          <div className="px-4 mt-5">
            <div className="flex items-center justify-between mb-2">
              <span className="font-outfit text-a-section-indicator text-on-surface-variant uppercase tracking-wider">
                {x("3. AUTHORIZED NOMINEE MODULE")}
              </span>
              <span className="font-noto text-a-label-sm text-on-surface-variant">
                {x("OPTIONAL")}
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
                  <input className="w-full h-12 pl-11 pr-3 rounded-lg bg-surface-container-low text-on-surface font-noto text-a-body-md focus:outline-none focus:bg-surface-container-lowest focus:ring-2 focus:ring-primary" type="text" aria-label={x("Nominee Full Name (as per Aadhaar)")} defaultValue="Ramesh Madavi" />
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
                  <input className="w-full h-12 pl-11 pr-3 rounded-lg bg-surface-container-low text-on-surface font-noto text-a-body-md focus:outline-none focus:bg-surface-container-lowest focus:ring-2 focus:ring-primary" type="tel" aria-label={x("Nominee Mobile Number")} defaultValue="+91 98765 43211" />
                </div>
              </div>
              <div className="p-3 bg-[#FEF3C7] rounded-lg flex items-start gap-2.5">
                <span className="material-symbols-outlined text-[18px] text-[#B45309] shrink-0 mt-0.5" aria-hidden="true">history_toggle_off</span>
                <p className="font-noto text-a-label-md text-[#92400E] leading-relaxed">
                  {x("Nominee Aadhaar pending biometric check at Anganwadi Centre before ration dispensation.")}
                </p>
              </div>
              <button type="button" className="w-full h-12 min-h-[48px] bg-primary active:bg-[#085C64] text-on-primary rounded-lg font-noto text-a-label-lg flex items-center justify-center gap-2 shadow-sm transition-transform active:scale-[0.99]" onClick={notSaved}>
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
              <button type="button" className="text-primary font-bold underline" onClick={soon}>
                {x("Contact ASHA Worker")}
              </button>
            </p>
          </div>
        </div>
      </main>
      <nav className="sticky bottom-0 w-full z-50 pb-safe bg-white shadow-[0_-2px_10px_rgba(0,0,0,0.04)]">
        <div className="flex justify-around items-center h-16 px-1">
          <Link to="/family/register" className="flex flex-col items-center justify-center gap-0.5 min-w-[64px] h-12 text-on-surface-variant hover:text-on-surface transition-colors">
            <span className="material-symbols-outlined text-[22px]" aria-hidden="true">home</span>
            <span className="font-noto text-a-label-sm leading-tight text-center">
              {x("My Home")}
            </span>
          </Link>
          <Link to="/family/services" className="flex flex-col items-center justify-center gap-0.5 min-w-[64px] h-12 text-on-surface-variant hover:text-on-surface transition-colors">
            <span className="material-symbols-outlined text-[22px]" aria-hidden="true">health_and_safety</span>
            <span className="font-noto text-a-label-sm leading-tight text-center">
              {x("Services")}
            </span>
          </Link>
          <Link to="/family/verify" className="flex flex-col items-center justify-center gap-0.5 min-w-[64px] h-12 transition-colors text-[#0E9AA7] font-semibold">
            <span className="material-symbols-outlined text-[22px]" aria-hidden="true">badge</span>
            <span className="font-noto text-a-label-sm leading-tight text-center">
              {x("Verify/KYC")}
            </span>
          </Link>
          <Link to="/family/help" className="flex flex-col items-center justify-center gap-0.5 min-w-[64px] h-12 text-on-surface-variant hover:text-on-surface transition-colors">
            <span className="material-symbols-outlined text-[22px]" aria-hidden="true">support_agent</span>
            <span className="font-noto text-a-label-sm leading-tight text-center">
              {x("Support")}
            </span>
          </Link>
        </div>
      </nav>
    </div>
  );
}

export function FamilyServicesPage() {
  const x = useWords();
  const { soon, notSaved, navigate } = useStitch();
  const [growth, setGrowth] = useState(false);
  return (
    <div className="mx-auto w-full max-w-[480px] bg-[#F7F5F2] font-noto text-on-surface flex flex-col min-h-screen selection:bg-secondary-container">
      <header className="bg-brand sticky top-0 w-full z-50 pt-safe shadow-[0_1px_8px_rgba(0,0,0,0.06)]">
        <div className="h-16 px-4 flex items-center justify-between">
          <div className="flex items-center gap-2 min-w-0">
            <button type="button" className="w-11 h-11 -ml-1 flex items-center justify-center text-white active:bg-white/10 rounded-full transition-colors" aria-label={x("Go Back")} onClick={() => navigate("/family/register")}>
              <span className="material-symbols-outlined text-[24px]" aria-hidden="true">arrow_back</span>
            </button>
            <h1 className="font-outfit text-a-headline-sm text-white truncate max-w-[190px]">
              {x("Poshansetu Citizen My Services & Growth")}
            </h1>
          </div>
          <div className="flex items-center gap-2">
            <LanguagePill className="h-7 px-2.5 rounded-full bg-white/15 flex items-center gap-1.5 text-white text-a-label-sm font-noto">
                <span className="w-2 h-2 rounded-full bg-[#DCFCE7]" />
                <span>
                  EN
                </span>

            </LanguagePill>
            <div className="w-8 h-8 rounded-full bg-primary flex items-center justify-center shrink-0">
              <span className="material-symbols-outlined text-on-primary text-[18px]" aria-hidden="true">person</span>
            </div>
          </div>
        </div>
      </header>
      <main className="flex-1 flex flex-col relative w-full flex-1 pt-0 pb-8 bg-[#F7F5F2]">
        <div className="flex w-full justify-end px-4 py-2"><DemoBadge /></div>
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
                <div className="flex items-center gap-1.5 mt-1 text-[11px] font-noto text-primary">
                  <span className="material-symbols-outlined text-[14px]" aria-hidden="true">swap_horizontal_circle</span>
                  <span className="truncate">
                    {x("Migrated from 0–6M • AWC-GDC-001")}
                  </span>
                </div>
              </div>
            </div>
          </section>
          <section className="space-y-2">
            <div className="flex items-center justify-between px-1">
              <h3 className="font-outfit text-a-section-indicator uppercase text-on-surface-variant tracking-wider font-bold">
                {x("Supplementary Nutrition & Health")}
              </h3>
              <span className="font-noto text-[11px] text-primary font-medium flex items-center gap-0.5">
                <span className="material-symbols-outlined text-[14px]" aria-hidden="true">sync</span>
                {" "}{x("Synced Poshan")}
              </span>
            </div>
            <div className="bg-surface-container-lowest rounded-lg divide-y divide-[#E5E7EB] shadow-sm overflow-hidden">
              <div className="p-3.5 flex items-start gap-3 transition-colors hover:bg-surface-container-low/40">
                <div className="w-10 h-10 rounded-lg bg-[#D5F0F1] text-primary flex items-center justify-center shrink-0 mt-0.5">
                  <span className="material-symbols-outlined text-[22px]" aria-hidden="true">inventory_2</span>
                </div>
                <div className="flex-1 min-w-0">
                  <div className="flex items-center justify-between gap-2">
                    <h4 className="font-noto text-a-label-lg text-on-surface font-semibold truncate">
                      {x("Take-Home Ration (THR)")}
                    </h4>
                    <span className="px-2 py-0.5 rounded-full bg-[#FEF3C7] text-[#92400E] font-noto text-[10px] font-bold shrink-0">
                      {x("Ready")}
                    </span>
                  </div>
                  <p className="font-noto text-a-body-md text-on-surface-variant mt-0.5">
                    {x("2 Packets Poshan Energy Mix · Anganwadi pickup")}
                  </p>
                  <div className="mt-2.5">
                    <button type="button" className="h-10 px-3.5 bg-primary text-on-primary rounded-lg font-noto text-a-label-md flex items-center gap-1.5 active:bg-[#085C64] transition-all" onClick={notSaved}>
                      <span className="material-symbols-outlined text-[17px]" aria-hidden="true">task_alt</span>
                      <span>
                        {x("Confirm Receipt")}
                      </span>
                    </button>
                  </div>
                </div>
              </div>
              <button type="button" className="w-full text-left p-3.5 flex items-center justify-between gap-3 transition-colors hover:bg-surface-container-low/40 min-h-[56px] text-inherit no-underline" onClick={soon}>
                <div className="flex items-center gap-3 min-w-0">
                  <div className="w-10 h-10 rounded-lg bg-[#EDE9FE] text-[#7C3AED] flex items-center justify-center shrink-0">
                    <span className="material-symbols-outlined text-[22px]" aria-hidden="true">soup_kitchen</span>
                  </div>
                  <div className="min-w-0">
                    <h4 className="font-noto text-a-label-lg text-on-surface font-semibold truncate">
                      {x("Pre-School Meal & Snack")}
                    </h4>
                    <p className="font-noto text-a-body-md text-on-surface-variant truncate">
                      {x("22 days attended this month · 91.6% Present")}
                    </p>
                  </div>
                </div>
                <span className="material-symbols-outlined text-outline shrink-0 text-[20px]" aria-hidden="true">chevron_right</span>
              </button>
              <button type="button" className="w-full text-left p-3.5 flex items-center justify-between gap-3 transition-colors hover:bg-surface-container-low/40 min-h-[56px] text-inherit no-underline" onClick={soon}>
                <div className="flex items-center gap-3 min-w-0">
                  <div className="w-10 h-10 rounded-lg bg-[#FEE2E2] text-[#DC2626] flex items-center justify-center shrink-0">
                    <span className="material-symbols-outlined text-[22px]" aria-hidden="true">vaccines</span>
                  </div>
                  <div className="min-w-0">
                    <div className="flex items-center gap-1.5">
                      <h4 className="font-noto text-a-label-lg text-on-surface font-semibold truncate">
                        {x("Next Due Vaccine")}
                      </h4>
                      <span className="px-1.5 py-0.2 rounded bg-surface-container-high text-on-surface-variant font-noto text-[9px] uppercase font-bold">
                        {x("U-WIN")}
                      </span>
                    </div>
                    <p className="font-noto text-a-body-md text-on-surface-variant truncate">
                      {x("MR-1 + Vitamin A • Due: 02 Dec 2024")}
                    </p>
                  </div>
                </div>
                <span className="material-symbols-outlined text-outline shrink-0 text-[20px]" aria-hidden="true">chevron_right</span>
              </button>
              <div className="p-3.5 flex items-center justify-between gap-3 min-h-[56px]">
                <div className="flex items-center gap-3 min-w-0">
                  <div className="w-10 h-10 rounded-lg bg-[#FEF3C7] text-[#D97706] flex items-center justify-center shrink-0">
                    <span className="material-symbols-outlined text-[22px]" aria-hidden="true">clinical_notes</span>
                  </div>
                  <div className="min-w-0">
                    <h4 className="font-noto text-a-label-lg text-on-surface font-semibold truncate">
                      {x("PNC & Routine Growth Check")}
                    </h4>
                    <p className="font-noto text-a-body-md text-on-surface-variant truncate">
                      {x("14 Oct 2024 • Verified by Shanti (ASHA)")}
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
              <span className="font-noto text-[11px] text-on-surface-variant font-medium">
                {x("WHO Standards")}
              </span>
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
                  <p className="font-noto text-[11px] text-[#166534] opacity-90 mt-0.5">
                    {x("WHO Child Growth Standards (Green Zone)")}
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
            <button type="button" className="h-9 px-3 rounded-lg bg-surface-container-lowest text-primary font-noto text-a-label-sm font-bold flex items-center gap-1 shadow-sm shrink-0" onClick={soon}>
              <span className="material-symbols-outlined text-[16px]" aria-hidden="true">call</span>
              <span>
                {x("Call ASHA")}
              </span>
            </button>
          </div>
        </div>
      </main>
      <nav className="sticky bottom-0 w-full z-50 pb-safe bg-white shadow-[0_-2px_10px_rgba(0,0,0,0.04)]">
        <div className="flex justify-around items-center h-16 px-1">
          <Link to="/family/register" className="flex flex-col items-center justify-center gap-0.5 min-w-[64px] h-12 text-on-surface-variant hover:text-on-surface transition-colors">
            <span className="material-symbols-outlined text-[22px]" aria-hidden="true">home</span>
            <span className="font-noto text-a-label-sm leading-tight text-center">
              {x("My Home")}
            </span>
          </Link>
          <Link to="/family/services" className="flex flex-col items-center justify-center gap-0.5 min-w-[64px] h-12 transition-colors text-[#0E9AA7] font-semibold">
            <span className="material-symbols-outlined text-[22px]" aria-hidden="true">health_and_safety</span>
            <span className="font-noto text-a-label-sm leading-tight text-center">
              {x("Services")}
            </span>
          </Link>
          <Link to="/family/verify" className="flex flex-col items-center justify-center gap-0.5 min-w-[64px] h-12 text-on-surface-variant hover:text-on-surface transition-colors">
            <span className="material-symbols-outlined text-[22px]" aria-hidden="true">badge</span>
            <span className="font-noto text-a-label-sm leading-tight text-center">
              {x("Verify/KYC")}
            </span>
          </Link>
          <Link to="/family/help" className="flex flex-col items-center justify-center gap-0.5 min-w-[64px] h-12 text-on-surface-variant hover:text-on-surface transition-colors">
            <span className="material-symbols-outlined text-[22px]" aria-hidden="true">support_agent</span>
            <span className="font-noto text-a-label-sm leading-tight text-center">
              {x("Support")}
            </span>
          </Link>
        </div>
      </nav>
    </div>
  );
}

export function FamilyHelpPage() {
  const x = useWords();
  const { soon, notSaved, navigate, toast } = useStitch();
  const [text, setText] = useState("");
  const [timeline, setTimeline] = useState(false);
  return (
    <div className="mx-auto w-full max-w-[480px] bg-[#F7F5F2] font-noto text-on-surface flex flex-col min-h-screen selection:bg-secondary-container">
      <header className="bg-brand sticky top-0 w-full z-50 pt-safe shadow-[0_1px_8px_rgba(0,0,0,0.06)]">
        <div className="h-16 px-4 flex items-center justify-between">
          <div className="flex items-center gap-2 min-w-0">
            <button type="button" className="w-11 h-11 -ml-1 flex items-center justify-center text-white active:bg-white/10 rounded-full transition-colors" aria-label={x("Go Back")} onClick={() => navigate("/family/register")}>
              <span className="material-symbols-outlined text-[24px]" aria-hidden="true">arrow_back</span>
            </button>
            <h1 className="font-outfit text-a-headline-sm text-white truncate max-w-[190px]">
              {x("Poshansetu Citizen Help & Grievance")}
            </h1>
          </div>
          <div className="flex items-center gap-2">
            <LanguagePill className="h-7 px-2.5 rounded-full bg-white/15 flex items-center gap-1.5 text-white text-a-label-sm font-noto">
                <span className="w-2 h-2 rounded-full bg-[#DCFCE7]" />
                <span>
                  EN
                </span>

            </LanguagePill>
            <div className="w-8 h-8 rounded-full bg-primary flex items-center justify-center shrink-0">
              <span className="material-symbols-outlined text-on-primary text-[18px]" aria-hidden="true">person</span>
            </div>
          </div>
        </div>
      </header>
      <main className="flex-1 flex flex-col relative w-full flex-1 pt-0 pb-8 bg-[#F7F5F2]">
        <div className="flex w-full justify-end px-4 py-2"><DemoBadge /></div>
        <div className="flex flex-col w-full">
          <div className="px-4 pt-4 pb-8 space-y-5">
            <div className="bg-surface-container-lowest rounded-xl p-3.5 shadow-sm flex items-start gap-3.5 border border-[#E5E7EB]">
              <div className="w-12 h-12 rounded-xl bg-secondary-container flex items-center justify-center shrink-0">
                <span className="material-symbols-outlined text-primary text-[28px]" style={{ fontVariationSettings: "'FILL' 1" }} aria-hidden="true">volunteer_activism</span>
              </div>
              <div className="flex-1 min-w-0">
                <div className="flex items-center gap-1.5 flex-wrap">
                  <h2 className="font-outfit text-a-headline-sm text-on-surface leading-tight">
                    {x("Citizen Care Desk")}
                  </h2>
                </div>
                <p className="font-noto text-a-body-md text-on-surface-variant mt-1 leading-snug">
                  {x("Quick resolution for ration distribution, child growth records, and e-KYC updates.")}
                </p>
              </div>
            </div>
            <section className="space-y-2">
              <div className="flex items-center justify-between px-0.5">
                <span className="font-outfit text-a-section-indicator text-on-surface-variant uppercase tracking-wider">
                  {x("Raise a Grievance")}
                </span>
                <span className="font-noto text-a-label-sm text-primary flex items-center gap-0.5">
                  <span className="material-symbols-outlined text-[14px]" aria-hidden="true">bolt</span>
                  {" "}{x("Quick Resolve")}
                </span>
              </div>
              <form className="bg-surface-container-lowest rounded-lg p-3.5 shadow-sm space-y-3.5 border border-[#E5E7EB]" onSubmit={(event) => { event.preventDefault(); if (text.trim()) notSaved(); else toast(x("Please describe your issue.")); }}>
                <div className="space-y-1">
                  <label htmlFor="grievanceCategory" className="block font-noto text-a-label-md text-on-surface">
                    {x("Issue Category")}{" "}
                    <span className="text-tertiary">
                      *
                    </span>
                  </label>
                  <div className="relative">
                    <select id="grievanceCategory" className="w-full h-12 pl-3.5 pr-10 rounded-lg bg-surface-container-low text-on-surface font-noto text-a-body-md appearance-none focus:outline-none focus:ring-2 focus:ring-primary focus:bg-surface-container-lowest transition-all" aria-label={x("Issue Category")}>
                      <option>
                        {x("Delayed THR / Ration")}
                      </option>
                      <option>
                        {x("Incorrect Growth / Weight Measurement")}
                      </option>
                      <option>
                        {x("Aadhaar / e-KYC Verification Blocked")}
                      </option>
                      <option>
                        {x("SNP Hot Cooked Meal Quality")}
                      </option>
                      <option>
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
                    <span className="font-noto text-a-label-sm text-on-surface-variant">
                      {x("Min. 15 words")}
                    </span>
                  </div>
                  <div className="relative">
                    <textarea id="grievanceDescription" className="w-full p-3 rounded-lg bg-surface-container-low text-on-surface font-noto text-a-body-md placeholder:text-outline focus:outline-none focus:ring-2 focus:ring-primary focus:bg-surface-container-lowest transition-all resize-none" placeholder={x("Describe your issue or record correction needed (e.g. ration packet damaged, weight recorded incorrectly)...")} rows={3} aria-label={x("Describe Issue or Required Correction")} value={text} onChange={(event) => setText(event.target.value)} />
                    <button type="button" className="absolute bottom-2.5 right-2.5 w-8 h-8 rounded-full bg-surface-variant text-on-surface-variant flex items-center justify-center hover:bg-secondary-container hover:text-on-secondary-container transition-colors" aria-label={x("Speech to text input")} onClick={soon}>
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
                    <input className="sr-only peer" type="checkbox" aria-label={x("Receive SMS status updates")} defaultChecked />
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
                  {x("1 Active")}
                </span>
              </div>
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
                <div className="flex items-center gap-2 px-2.5 py-2 rounded-lg bg-surface-container-low text-on-surface">
                  <span className="material-symbols-outlined text-[18px] text-primary" aria-hidden="true">mark_chat_read</span>
                  <span className="font-noto text-a-label-sm truncate">
                    {x("SMS updates enabled for")}{" "}
                    <strong>
                      +91 98765 43210
                    </strong>
                  </span>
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
                <div className="h-16 px-3 bg-surface-container-lowest rounded-lg shadow-sm flex items-center justify-between gap-3 border border-[#E5E7EB]">
                  <div className="flex items-center gap-3 min-w-0">
                    <div className="w-10 h-10 rounded-lg bg-secondary-container flex items-center justify-center shrink-0">
                      <span className="material-symbols-outlined text-primary text-[22px]" aria-hidden="true">support_agent</span>
                    </div>
                    <div className="min-w-0">
                      <h4 className="font-noto text-a-body-md-medium text-on-surface truncate">
                        {x("Call Helpline (Toll-Free)")}
                      </h4>
                      <p className="font-noto text-a-label-sm text-on-surface-variant truncate">
                        {x("1800-XXX-XXXX · 24/7 Citizen Support")}
                      </p>
                    </div>
                  </div>
                  <button type="button" className="h-10 px-3.5 rounded-lg bg-primary text-on-primary font-noto text-a-label-md flex items-center gap-1.5 shrink-0 active:scale-95 transition-transform shadow-xs" onClick={soon}>
                    <span className="material-symbols-outlined text-[16px]" aria-hidden="true">call</span>
                    <span>
                      {x("Call")}
                    </span>
                  </button>
                </div>
                <button type="button" className="w-full text-left h-16 px-3 bg-surface-container-lowest rounded-lg shadow-sm flex items-center justify-between gap-3 active:bg-surface-container-low transition-colors" onClick={soon}>
                  <div className="flex items-center gap-3 min-w-0">
                    <div className="w-10 h-10 rounded-lg bg-surface-container-high flex items-center justify-center shrink-0">
                      <span className="material-symbols-outlined text-primary text-[22px]" aria-hidden="true">chat</span>
                    </div>
                    <div className="min-w-0">
                      <h4 className="font-noto text-a-body-md-medium text-on-surface truncate">
                        {x("SMS Notification Preferences")}
                      </h4>
                      <p className="font-noto text-a-label-sm text-on-surface-variant truncate">
                        {x("Instant updates on mobile in Marathi / English")}
                      </p>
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
                  <button type="button" className="h-10 px-3.5 rounded-lg bg-surface-container-high text-primary font-noto text-a-label-md flex items-center gap-1.5 shrink-0 active:scale-95 transition-transform" onClick={soon}>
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
      <nav className="sticky bottom-0 w-full z-50 pb-safe bg-white shadow-[0_-2px_10px_rgba(0,0,0,0.04)]">
        <div className="flex justify-around items-center h-16 px-1">
          <Link to="/family/register" className="flex flex-col items-center justify-center gap-0.5 min-w-[64px] h-12 text-on-surface-variant hover:text-on-surface transition-colors">
            <span className="material-symbols-outlined text-[22px]" aria-hidden="true">home</span>
            <span className="font-noto text-a-label-sm leading-tight text-center">
              {x("My Home")}
            </span>
          </Link>
          <Link to="/family/services" className="flex flex-col items-center justify-center gap-0.5 min-w-[64px] h-12 text-on-surface-variant hover:text-on-surface transition-colors">
            <span className="material-symbols-outlined text-[22px]" aria-hidden="true">health_and_safety</span>
            <span className="font-noto text-a-label-sm leading-tight text-center">
              {x("Services")}
            </span>
          </Link>
          <Link to="/family/verify" className="flex flex-col items-center justify-center gap-0.5 min-w-[64px] h-12 text-on-surface-variant hover:text-on-surface transition-colors">
            <span className="material-symbols-outlined text-[22px]" aria-hidden="true">badge</span>
            <span className="font-noto text-a-label-sm leading-tight text-center">
              {x("Verify/KYC")}
            </span>
          </Link>
          <Link to="/family/help" className="flex flex-col items-center justify-center gap-0.5 min-w-[64px] h-12 transition-colors text-[#0E9AA7] font-semibold">
            <span className="material-symbols-outlined text-[22px]" aria-hidden="true">support_agent</span>
            <span className="font-noto text-a-label-sm leading-tight text-center">
              {x("Support")}
            </span>
          </Link>
        </div>
      </nav>
    </div>
  );
}
