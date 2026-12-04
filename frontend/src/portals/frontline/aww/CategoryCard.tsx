import type { ReactNode } from "react";
import { useTranslation } from "react-i18next";
import { useSettings } from "../../../core/settings/SettingsContext";
import { intlLocale } from "../../../i18n/languages";
import type { CATEGORIES } from "./categories";

interface Props {
  category: (typeof CATEGORIES)[number];
  corner?: ReactNode;
  /** Undefined while the list is still being counted. */
  count?: number;
  /** The add page shows the same card without a number. */
  showCount?: boolean;
}

export function CategoryCard({ category, corner, count, showCount = true }: Props) {
  const { t } = useTranslation("common");
  const { language } = useSettings();
  return (
    <div className="card relative flex min-h-[172px] flex-col p-3">
      <p className={`font-bold leading-tight ${corner ? "pr-10" : ""}`}>{t(`cat.${category.id}`)}</p>
      {showCount && (
      <span className="mt-2 self-start rounded-full bg-coral px-3 py-0.5 text-sm font-bold text-white">
        {count === undefined ? "…" : new Intl.NumberFormat(intlLocale(language)).format(count)}
      </span>
      )}
      <img
        src={category.art}
        alt=""
        className="mt-auto h-24 w-24 self-end rounded-full bg-white object-cover"
      />
      {corner}
    </div>
  );
}
