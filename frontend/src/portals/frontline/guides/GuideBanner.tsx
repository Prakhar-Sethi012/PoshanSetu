import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";
import { Icon } from "../../../core/ui/Icon";
import type { GuideId } from "./guides";

/** A large, bright button to the guide, so the worker sees at once what to do for the problem found. */
export function GuideBanner({ guide, to }: { guide: GuideId; to: string }) {
  const { t } = useTranslation("common");
  return (
    <Link
      to={to}
      className="flex min-h-[76px] items-center gap-3 rounded-2xl border-2 border-[#B45309] bg-[#F59E0B] p-4 text-[#1F1300] shadow-md transition-transform active:scale-95"
    >
      <span className="flex h-12 w-12 shrink-0 animate-pulse items-center justify-center rounded-full bg-white text-[#B45309]">
        <Icon name="help" size={30} />
      </span>
      <span className="min-w-0 flex-1">
        <span className="block text-xl font-extrabold leading-tight">{t("guide.open")}</span>
        <span className="block font-semibold">{t(`guide.${guide}.name`)}</span>
      </span>
      <span className="flex items-center gap-1 rounded-full bg-white px-3 py-2 text-sm font-bold text-[#B45309]">
        <Icon name="play" size={16} />
        {t("guide.play")}
      </span>
    </Link>
  );
}
