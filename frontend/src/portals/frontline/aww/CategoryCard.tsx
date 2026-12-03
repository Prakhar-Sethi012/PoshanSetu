import type { ReactNode } from "react";
import { useTranslation } from "react-i18next";
import { useSettings } from "../../../core/settings/SettingsContext";
import { intlLocale } from "../../../i18n/languages";
import { categoryCount, type CATEGORIES } from "./categories";

interface Props {
  category: (typeof CATEGORIES)[number];
  corner?: ReactNode;
  women: Array<{ category: string }>;
}

export function CategoryCard({ category, corner, women }: Props) {
  const { t } = useTranslation("common");
  const { language } = useSettings();
  return (
    <div className="card relative flex min-h-[172px] flex-col p-3">
      <p className={`font-bold leading-tight ${corner ? "pr-10" : ""}`}>{t(`cat.${category.id}`)}</p>
      <span className="mt-2 self-start rounded-full bg-coral px-3 py-0.5 text-sm font-bold text-white">
        {new Intl.NumberFormat(intlLocale(language)).format(categoryCount(category.id, women))}
      </span>
      <img
        src={category.art}
        alt=""
        className="mt-auto h-24 w-24 self-end rounded-full bg-white object-cover"
      />
      {corner}
    </div>
  );
}
