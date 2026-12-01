import type { ReactNode } from "react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";
import { usePrincipal } from "../../core/auth/AuthContext";
import { useSettings } from "../../core/settings/SettingsContext";
import { Icon, type IconName } from "../../core/ui/Icon";
import { Header, LanguageSelect, Main, Screen } from "../../core/ui/layout";
import { intlLocale } from "../../i18n/languages";

export function OfficerScreen({
  title,
  backTo,
  children,
}: {
  title: string;
  backTo?: string;
  children: ReactNode;
}) {
  const { t } = useTranslation("common");
  const { role } = usePrincipal();
  return (
    <Screen nav>
      <Header
        title={title}
        subtitle={backTo ? undefined : t(`roles.${role}`)}
        backTo={backTo}
        action={<LanguageSelect />}
      />
      <Main>{children}</Main>
    </Screen>
  );
}

const TONE = { plain: "", ok: "text-ok", warn: "text-warn", danger: "text-danger" };

/** Values can be text: small counts arrive from the server as "<5" and must stay that way. */
export function Tile({
  value,
  label,
  tone = "plain",
}: {
  value: number | string;
  label: string;
  tone?: keyof typeof TONE;
}) {
  const { language } = useSettings();
  return (
    <div className="card flex flex-col items-center p-3 text-center">
      <span className={`text-2xl font-bold ${TONE[tone]}`}>
        {typeof value === "number" ? new Intl.NumberFormat(intlLocale(language)).format(value) : value}
      </span>
      <span className="text-sm leading-tight">{label}</span>
    </div>
  );
}

export function MenuRow({
  to,
  icon,
  label,
  badge,
}: {
  to: string;
  icon: IconName;
  label: string;
  badge?: number;
}) {
  return (
    <Link to={to} className="card flex min-h-[72px] items-center gap-3 p-3">
      <span className="rounded-xl bg-brand-soft p-3">
        <Icon name={icon} />
      </span>
      <span className="min-w-0 flex-1 font-bold">{label}</span>
      {Boolean(badge) && (
        <span className="rounded-lg bg-coral px-2 py-1 text-sm font-bold text-white">{badge}</span>
      )}
      <Icon name="right" size={20} />
    </Link>
  );
}

/** Reads the case ID from a referral slip code: PS:R:<case>:<child>:<signature>. */
export function caseIdFromSlip(text: string): string | null {
  const parts = text.trim().split(":");
  return parts.length === 5 && parts[0] === "PS" && parts[1] === "R" && parts[2] ? parts[2] : null;
}

/** Same order as the server's rule: admission weight, then discharge weight, then target weight. */
export function dischargeProblem(
  admission: number | null,
  discharge: number | null,
  target: number | null,
): "admission" | "discharge" | "target" | null {
  if (admission === null || Number.isNaN(admission)) return "admission";
  if (discharge === null || Number.isNaN(discharge) || discharge < admission) return "discharge";
  if (target !== null && (Number.isNaN(target) || target < discharge)) return "target";
  return null;
}

/** Packets can only be signed for this month or later. Returns YYMM, or null. */
export function expiryCode(month: string, now: Date): string | null {
  const match = /^20(\d{2})-(0[1-9]|1[0-2])$/.exec(month);
  if (!match) return null;
  const current = `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, "0")}`;
  return month >= current ? match[1] + match[2] : null;
}
