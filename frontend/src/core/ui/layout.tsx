import { useEffect, useState, type ReactNode } from "react";
import { useTranslation } from "react-i18next";
import { Link, NavLink, useLocation, useNavigate } from "react-router-dom";
import type { Role } from "../../api/types";
import { useAuth } from "../auth/AuthContext";
import { helpTopic, previousPath } from "../help";
import { LANGUAGES, isTranslated, shortName } from "../../i18n/languages";
import { useSettings } from "../settings/SettingsContext";
import emptyArt from "../../assets/art/role-beneficiary.jpg";
import { Icon, type IconName } from "./Icon";
import { useToast } from "./Toast";

/** One phone-width column; on wide screens it sits centred. */
export function Screen({
  children,
  nav = false,
  entry = false,
  art = false,
}: {
  children: ReactNode;
  nav?: boolean;
  entry?: boolean;
  /** A faint doodle pattern behind a home page. */
  art?: boolean;
}) {
  return (
    <div className={`mx-auto flex min-h-screen w-full max-w-[480px] flex-col ${entry ? "bg-entry" : "bg-canvas"} ${art ? "bg-art" : ""}`}>
      {children}
      {nav && <BottomNav />}
    </div>
  );
}

export function Main({ children }: { children: ReactNode }) {
  return <main className="page-enter flex flex-1 flex-col gap-4 p-4">{children}</main>;
}

interface HeaderProps {
  title: string;
  subtitle?: string;
  backTo?: string;
  action?: ReactNode;
  /** Shown right beside the title, such as the online dot. */
  beside?: ReactNode;
  children?: ReactNode;
}

export function Header({ title, subtitle, backTo, action, beside, children }: HeaderProps) {
  const { t } = useTranslation("common");
  const navigate = useNavigate();
  const { pathname, search } = useLocation();
  const { principal } = useAuth();
  const here = pathname + search;
  // Back always returns to the page the user came from; only the first page of a visit uses the default.
  const goBack = (to: string) => {
    const previous = previousPath();
    if (previous && previous !== pathname) navigate(-1);
    else navigate(to, { replace: true });
  };
  return (
    <header className="sticky top-0 z-20 bg-brand px-4 pb-3 pt-[calc(0.75rem+env(safe-area-inset-top,0px))] text-white">
      <div className="flex items-center gap-2">
        {backTo && (
          <button
            type="button"
            className="tap -ml-2 rounded-full"
            aria-label={t("ui.back")}
            onClick={() => goBack(backTo)}
          >
            <Icon name="back" />
          </button>
        )}
        <div className="min-w-0 flex-1">
          <div className="flex items-center gap-1.5">
            <h1 className="break-words text-xl font-bold leading-tight">{title}</h1>
            {beside}
          </div>
          {subtitle && <p className="text-sm leading-tight">{subtitle}</p>}
        </div>
        {action}
        {pathname !== "/help" && (
          <Link
            to={`/help?topic=${helpTopic(pathname, principal?.role)}&from=${encodeURIComponent(here)}`}
            className="flex h-10 w-10 shrink-0 items-center justify-center rounded-full bg-white text-brand-dark shadow-sm"
            aria-label={t("help.this_page")}
          >
            <span className="flex items-center justify-center">
              <svg viewBox="0 0 24 24" width="22" height="22" aria-hidden="true" fill="none" stroke="currentColor" strokeWidth="2.6" strokeLinecap="round" strokeLinejoin="round">
                <path d="M9 9.2a3 3 0 1 1 4.2 2.75c-.75.33-1.2.95-1.2 1.75v.5" />
                <circle cx="12" cy="18" r="0.6" fill="currentColor" />
              </svg>
            </span>
          </Link>
        )}
      </div>
      {children}
    </header>
  );
}

/** The pill shows the language's short name in its own script (EN, हिं, मरा…); the list opened from it shows full names. */
export function LanguageSelect({ onHeader = true }: { onHeader?: boolean }) {
  const { t } = useTranslation("common");
  const { language, update } = useSettings();
  const toast = useToast();
  const pill = onHeader ? "border-white text-white" : "border-line text-ink";
  return (
    <span className={`relative flex h-10 min-w-[64px] items-center justify-center gap-1 rounded-full border px-3 font-bold ${pill}`}>
      <Icon name="translate" size={18} />
      <span aria-hidden="true">{shortName(language)}</span>
      <select
        aria-label={t("language")}
        className="absolute inset-0 h-full w-full cursor-pointer appearance-none rounded-full opacity-0"
        value={language}
        onChange={(event) => {
          const code = event.target.value;
          update({ language: code });
          const chosen = LANGUAGES.find((item) => item.code === code);
          if (chosen && !isTranslated(code)) {
            toast(t("ui.lang_fallback", { language: chosen.native, lng: "en" }));
          }
        }}
      >
        {LANGUAGES.map((item) => (
          <option key={item.code} value={item.code} className="bg-white text-black">
            {item.native}
          </option>
        ))}
      </select>
    </span>
  );
}

type Tab = { to: string; key: string; icon: IconName };

const HOME: Tab = { to: "/home", key: "nav.home", icon: "home" };
const PROFILE: Tab = { to: "/profile", key: "nav.profile", icon: "user" };
const CASES: Tab = { to: "/inbox", key: "nav.cases", icon: "warning" };
const CENTRES: Tab = { to: "/quality", key: "nav.centres", icon: "scale" };
const STOCK: Tab = { to: "/stock", key: "nav.stock", icon: "box" };

const ASHA_TABS: Tab[] = [
  { to: "/asha/home", key: "nav.home", icon: "home" },
  { to: "/asha/referrals", key: "nav.referrals", icon: "warning" },
  { to: "/asha/ration-cosign", key: "nav.ration_cosign", icon: "box" },
  { to: "/profile", key: "nav.profile", icon: "user" },
];

const TABS: Tab[] = [
  { to: "/home", key: "nav.home", icon: "home" },
  { to: "/beneficiaries", key: "nav.beneficiaries", icon: "people" },
  { to: "/daily-track", key: "nav.daily", icon: "list" },
  { to: "/profile", key: "nav.profile", icon: "user" },
];

const ROLE_TABS: Record<Role, Tab[]> = {
  AWW: TABS,
  ASHA: ASHA_TABS,
  SUPERVISOR: [HOME, CASES, CENTRES, PROFILE],
  PHC_MO: [
    { to: "/doctor/inbox", key: "nav.express_inbox", icon: "warning" },
    { to: "/doctor/scan", key: "nav.scan_slip", icon: "qr" },
    { to: "/doctor/nrc", key: "nav.nrc_care", icon: "heart" },
    PROFILE,
  ],
  CDPO: [HOME, { ...CASES, to: "/watch" }, STOCK, PROFILE],
  DPO: [HOME, CENTRES, STOCK, PROFILE],
};

export function BottomNav() {
  const { t } = useTranslation("common");
  const { principal } = useAuth();
  const tabs = principal ? ROLE_TABS[principal.role] : TABS;
  return (
    <nav className="sticky bottom-0 z-20 grid grid-cols-4 border-t border-line bg-card pb-[env(safe-area-inset-bottom,0px)]">
      {tabs.map((tab) => (
        <NavLink
          key={tab.to}
          to={tab.to}
          className={({ isActive }) =>
            `flex min-h-[60px] flex-col items-center justify-center px-1 text-center text-xs leading-tight ${
              isActive ? "font-bold text-brand-dark" : "text-muted"
            }`
          }
        >
          {({ isActive }) => (
            <>
              <span
                className={`rounded-full px-4 py-0.5 transition-[background-color,transform] duration-200 ease-out ${
                  isActive ? "scale-110 bg-brand-soft text-ink" : ""
                }`}
              >
                <Icon name={tab.icon} size={22} />
              </span>
              <span className={isActive ? "text-ink" : ""}>{t(tab.key)}</span>
            </>
          )}
        </NavLink>
      ))}
    </nav>
  );
}

export function SectionTitle({ children, right, icon }: { children: ReactNode; right?: ReactNode; icon?: IconName }) {
  return (
    <div className="flex items-center justify-between gap-2">
      <h2 className="flex items-center gap-2 font-bold">
        {icon ? (
          <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-brand-soft text-brand-dark">
            <Icon name={icon} size={18} />
          </span>
        ) : (
          <span className="h-5 w-1 rounded-full bg-brand" />
        )}
        {children}
      </h2>
      {right}
    </div>
  );
}

/** An empty list: a soft picture with the message, so the page never looks broken. */
export function Empty({ children }: { children: ReactNode }) {
  return (
    <div className="card flex flex-col items-center gap-3 p-6 text-center">
      <img src={emptyArt} alt="" className="h-20 w-20 rounded-full bg-white object-cover opacity-80" />
      <p className="font-semibold text-muted">{children}</p>
    </div>
  );
}

export function FieldError({ id, children }: { id: string; children: ReactNode }) {
  return children ? (
    <p id={id} role="alert" className="mt-1 font-semibold text-danger">
      {children}
    </p>
  ) : null;
}

export function useOnline(): boolean {
  const [online, setOnline] = useState(navigator.onLine);
  useEffect(() => {
    const sync = () => setOnline(navigator.onLine);
    window.addEventListener("online", sync);
    window.addEventListener("offline", sync);
    return () => {
      window.removeEventListener("online", sync);
      window.removeEventListener("offline", sync);
    };
  }, []);
  return online;
}

/** A small dot: green when online, red when there is no internet. Tapping it opens the records waiting to be sent. */
export function OnlinePill() {
  const { t } = useTranslation("common");
  const online = useOnline();
  return (
    <Link
      to="/outbox"
      className="inline-flex h-7 w-7 shrink-0 items-center justify-center rounded-full"
      aria-label={t(online ? "ui.online" : "ui.offline")}
      title={t(online ? "ui.online" : "ui.offline")}
    >
      <span className={`h-3.5 w-3.5 rounded-full ring-2 ring-white ${online ? "bg-green-500" : "bg-red-600"}`} />
    </Link>
  );
}
