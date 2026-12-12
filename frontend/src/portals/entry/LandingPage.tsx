import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { Link, useNavigate } from "react-router-dom";
import districtArt from "../../assets/landing/district.jpg";
import blockArt from "../../assets/landing/block.jpg";
import supervisorArt from "../../assets/landing/supervisor.jpg";
import phcArt from "../../assets/landing/phc.jpg";
import awwArt from "../../assets/landing/aww.jpg";
import ashaArt from "../../assets/landing/asha.jpg";
import familyArt from "../../assets/landing/family.jpg";
import { useSettings } from "../../core/settings/SettingsContext";
import { LANGUAGES } from "../../i18n/languages";

/** The hero picture (mother with baby, children playing): shown when src/assets/landing/hero.* is present. */
const heroFiles = import.meta.glob<string>("../../assets/landing/hero.{png,jpg,jpeg,webp}", {
  eager: true,
  import: "default",
});
const heroArt = Object.values(heroFiles)[0];

interface Role {
  id: string;
  art: string;
  ring: string;
  login: string;
  reset: string;
}

const TOP_ROW: Role[] = [
  { id: "district", art: districtArt, ring: "bg-blue-100", login: "/login/dpo", reset: "/reset-password/dpo" },
  { id: "block", art: blockArt, ring: "bg-orange-100", login: "/login/cdpo", reset: "/reset-password/cdpo" },
  { id: "supervisor", art: supervisorArt, ring: "bg-emerald-100", login: "/login/supervisor", reset: "/reset-password/supervisor" },
  { id: "phc", art: phcArt, ring: "bg-cyan-100", login: "/login/doctor", reset: "/reset-password/doctor" },
];
const BOTTOM_ROW: Role[] = [
  { id: "aww", art: awwArt, ring: "bg-teal-100", login: "/login/worker", reset: "/reset-password/worker" },
  { id: "asha", art: ashaArt, ring: "bg-pink-100", login: "/login/asha", reset: "/reset-password/asha" },
  { id: "family", art: familyArt, ring: "bg-amber-100", login: "/family/login", reset: "/reset-password/family" },
];
const ROLES = [...TOP_ROW, ...BOTTOM_ROW];

/** The 2-second splash plays once per app load, not every time the user comes back to this page. */
let splashShown = false;

function Logo() {
  return (
    <span className="flex h-14 w-14 items-center justify-center rounded-2xl bg-[#0F7275] shadow-md">
      <svg className="h-8 w-8 text-white" fill="none" viewBox="0 0 40 40" aria-hidden="true">
        <path d="M6 27C10 19 15 16 20 16C25 16 30 19 34 27" stroke="currentColor" strokeLinecap="round" strokeWidth="2.6" />
        <path d="M11 27H29" stroke="currentColor" strokeLinecap="round" strokeWidth="2.4" />
        <path d="M20 16V10" stroke="currentColor" strokeLinecap="round" strokeWidth="2.2" />
        <path d="M20 10C20 6.5 23.5 4.5 26.5 6C26 9.5 23 11 20 10Z" fill="currentColor" />
        <path d="M20 12C17 11.5 14.5 9.5 14 6.5C17 5.5 19.5 8 20 12Z" fill="currentColor" fillOpacity="0.8" />
      </svg>
    </span>
  );
}

export default function LandingPage() {
  const { t } = useTranslation("common");
  const navigate = useNavigate();
  const { language, update } = useSettings();
  const [selected, setSelected] = useState("aww");
  const [splash, setSplash] = useState(!splashShown);

  useEffect(() => {
    if (!splash) return;
    splashShown = true;
    const timer = window.setTimeout(() => setSplash(false), 2000);
    return () => window.clearTimeout(timer);
  }, [splash]);

  const role = ROLES.find((item) => item.id === selected) ?? BOTTOM_ROW[0];

  const roleButton = (item: Role) => {
    const active = item.id === selected;
    return (
      <button
        key={item.id}
        type="button"
        aria-pressed={active}
        onClick={() => setSelected(item.id)}
        className="flex flex-col items-center text-center transition-transform active:scale-95"
      >
        <span
          className={`relative h-[60px] w-[60px] rounded-full p-[3px] ring-2 transition-all ${
            active ? "bg-[#0F7275]/15 ring-[#0F7275]" : `${item.ring} ring-transparent`
          }`}
        >
          <img src={item.art} alt="" className="h-full w-full rounded-full object-cover" />
          {active && (
            <span className="absolute -bottom-0.5 -right-0.5 flex h-5 w-5 items-center justify-center rounded-full bg-[#0F7275] text-white ring-2 ring-white">
              <svg viewBox="0 0 24 24" width="13" height="13" fill="none" stroke="currentColor" strokeWidth="3.2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
                <path d="M5 12.5l4.5 4.5L19 7.5" />
              </svg>
            </span>
          )}
        </span>
        <span className={`mt-1.5 text-[12px] leading-tight ${active ? "font-bold text-[#0F7275]" : "font-medium text-[#1E293B]"}`}>
          {t(`landing.${item.id}`)}
        </span>
      </button>
    );
  };

  return (
    <div className="relative mx-auto flex min-h-screen w-full max-w-[480px] flex-col overflow-hidden bg-[#FBF5EA]">
      {/* Hero: illustration, top bar and brand */}
      <section className="relative flex min-h-[46vh] flex-col px-4 pt-4">
        {heroArt && (
          <img
            src={heroArt}
            alt=""
            className={`pointer-events-none absolute inset-0 h-full w-full object-cover object-bottom transition-opacity duration-700 ${
              splash ? "opacity-0" : "opacity-100"
            }`}
          />
        )}
        <header
          className={`relative z-10 flex items-center justify-between transition-opacity duration-500 ${
            splash ? "opacity-0" : "opacity-100"
          }`}
        >
          <span
            data-no-translate="true"
            className="relative flex h-10 items-center gap-1.5 rounded-full border border-[#0F7275]/20 bg-white/70 px-3.5 text-[12px] font-semibold text-[#0F7275] backdrop-blur"
          >
            <span className="font-bold">A/अ</span>
            <span>{t("landing.lang_pill")}</span>
            <select
              aria-label={t("language")}
              className="absolute inset-0 h-full w-full cursor-pointer appearance-none rounded-full opacity-0"
              value={language}
              onChange={(event) => update({ language: event.target.value })}
            >
              {LANGUAGES.map((item) => (
                <option key={item.code} value={item.code} className="bg-white text-black">
                  {item.native}
                </option>
              ))}
            </select>
          </span>
          <Link
            to="/help?topic=start&from=%2F"
            aria-label={t("help.this_page")}
            className="flex h-10 w-10 items-center justify-center rounded-full border border-[#0F7275]/15 bg-[#FCEBD9] text-[#0F7275]"
          >
            <svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
              <circle cx="12" cy="12" r="9.5" />
              <path d="M9.4 9.3a2.7 2.7 0 1 1 3.8 2.5c-.7.3-1.2.9-1.2 1.6v.4" />
              <circle cx="12" cy="17.2" r="0.5" fill="currentColor" />
            </svg>
          </Link>
        </header>
        <div
          className={`relative z-10 flex flex-col items-center text-center transition-transform duration-700 ease-out ${
            splash ? "translate-y-[22vh] scale-110" : "translate-y-0 scale-100"
          }`}
        >
          <span className="mt-3">
            <Logo />
          </span>
          <h1 className="mt-2 text-[30px] font-bold leading-9 tracking-tight text-[#0F6B6E]">{t("app_name")}</h1>
          <p className="mt-0.5 text-[14px] text-[#334155]">{t("landing.tagline")}</p>
        </div>
      </section>

      {/* Role sheet */}
      <section
        className={`relative z-10 -mt-6 flex flex-1 flex-col rounded-t-[28px] bg-[#FFFCF6] px-4 pb-6 pt-6 shadow-[0_-8px_28px_-6px_rgba(17,28,45,0.14)] transition-all duration-700 ease-out ${
          splash ? "translate-y-full opacity-0" : "translate-y-0 opacity-100"
        }`}
      >
        <h2 className="text-center text-[22px] font-bold leading-7 text-[#1E293B]">{t("landing.who")}</h2>
        <div className="my-auto flex flex-col gap-5 py-5">
          <div className="grid grid-cols-4 gap-2">{TOP_ROW.map(roleButton)}</div>
          <div className="grid grid-cols-3 gap-3 px-4">{BOTTOM_ROW.map(roleButton)}</div>
        </div>
        <button
          type="button"
          onClick={() => navigate(role.login)}
          className="flex h-12 w-full items-center justify-center gap-2 rounded-full bg-[#0F7275] text-[16px] font-bold text-white shadow-sm transition-transform active:scale-[0.98]"
        >
          <span>{t("landing.continue")}</span>
          <svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" strokeWidth="2.4" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
            <path d="M5 12h14M13 6l6 6-6 6" />
          </svg>
        </button>
        <Link
          to={role.reset}
          className="mx-auto mt-3 flex min-h-[40px] items-center px-4 text-[14px] font-semibold text-[#0F7275] underline underline-offset-2"
        >
          {t("landing.no_password")}
        </Link>
      </section>
    </div>
  );
}
