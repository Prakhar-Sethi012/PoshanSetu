import { useEffect, useState, type ReactNode } from "react";
import { useTranslation } from "react-i18next";
import { Link, NavLink, useLocation, useNavigate } from "react-router-dom";
import type { Role } from "../../api/types";
import { useAuth } from "../auth/AuthContext";
import { helpTopic, previousPath } from "../help";
import { readOutbox } from "../outbox";
import { LANGUAGES, isTranslated } from "../../i18n/languages";
import { useSettings } from "../settings/SettingsContext";
import { Icon, type IconName } from "./Icon";
import { useToast } from "./Toast";

/** One phone-width column; on wide screens it sits centred. */
export function Screen({ children, nav = false }: { children: ReactNode; nav?: boolean }) {
  return (
    <div className="mx-auto flex min-h-screen w-full max-w-[480px] flex-col bg-canvas">
      {children}
      {nav && <BottomNav />}
    </div>
  );
}

export function Main({ children }: { children: ReactNode }) {
  return <main className="flex flex-1 flex-col gap-4 p-4">{children}</main>;
}

interface HeaderProps {
  title: string;
  subtitle?: string;
  backTo?: string;
  action?: ReactNode;
  children?: ReactNode;
}

export function Header({ title, subtitle, backTo, action, children }: HeaderProps) {
  const { t } = useTranslation("common");
  const navigate = useNavigate();
  const { pathname, search } = useLocation();
  const { principal } = useAuth();
  const here = pathname + search;
  // Going back to the page we came from keeps the phone's back button in step.
  const goBack = (to: string) => (previousPath() === to ? navigate(-1) : navigate(to, { replace: true }));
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
          <h1 className="break-words text-xl font-bold leading-tight">{title}</h1>
          {subtitle && <p className="text-sm leading-tight">{subtitle}</p>}
        </div>
        {pathname !== "/help" && (
          <Link
            to={`/help?topic=${helpTopic(pathname, principal?.role)}&from=${encodeURIComponent(here)}`}
            className="tap -mr-1 rounded-full"
            aria-label={t("help.this_page")}
          >
            <Icon name="help" />
          </Link>
        )}
        {action}
      </div>
      {children}
    </header>
  );
}

export function LanguageSelect({ onHeader = true }: { onHeader?: boolean }) {
  const { t } = useTranslation("common");
  const { language, update } = useSettings();
  const toast = useToast();
  const pill = onHeader ? "border-white text-white" : "border-line text-ink";
  return (
    <span className={`relative flex min-h-[48px] items-center rounded-full border ${pill}`}>
      <span className="pointer-events-none absolute left-3">
        <Icon name="translate" size={18} />
      </span>
      <select
        aria-label={t("language")}
        className="min-h-[48px] max-w-[8.5rem] cursor-pointer appearance-none truncate rounded-full bg-transparent pl-9 pr-8 font-semibold"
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
      <span className="pointer-events-none absolute right-3">
        <Icon name="down" size={16} />
      </span>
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
  { to: "/home", key: "nav.home", icon: "home" },
  { to: "/pregnant", key: "work.mother_baby", icon: "heart" },
  { to: "/ration-check", key: "nav.ration", icon: "box" },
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
  PHC_MO: [HOME, { to: "/arrival", key: "arrival.title", icon: "qr" }, { to: "/help", key: "help.title", icon: "help" }, PROFILE],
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
              <span className={`rounded-full px-4 py-0.5 ${isActive ? "bg-brand-soft text-ink" : ""}`}>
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

export function SectionTitle({ children, right }: { children: ReactNode; right?: ReactNode }) {
  return (
    <div className="flex items-center justify-between gap-2">
      <h2 className="flex items-center gap-2 font-bold">
        <span className="h-5 w-1 rounded-full bg-brand" />
        {children}
      </h2>
      {right}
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

export function Helpline() {
  const { t } = useTranslation("common");
  return (
    <p className="flex items-center justify-center gap-2 py-2 text-muted">
      <Icon name="phone" size={18} />
      {t("ui.helpline")} 1800-XXX-XXXX
    </p>
  );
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

export function OnlinePill() {
  const { t } = useTranslation("common");
  const online = useOnline();
  const { principal } = useAuth();
  const waiting = principal
    ? readOutbox(principal).filter((item) => item.state === "waiting" || item.state === "problem").length
    : 0;
  return (
    <Link
      to="/outbox"
      className="inline-flex min-h-[40px] items-center gap-2 rounded-full border border-white px-3 py-1 text-sm"
    >
      <span className={`h-2.5 w-2.5 rounded-full ${online ? "bg-green-400" : "bg-amber-400"}`} />
      {t(online ? "ui.online" : "ui.offline")}
      {waiting > 0 && ` · ${t("outbox.waiting")}: ${waiting}`}
    </Link>
  );
}
