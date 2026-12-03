import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";
import { usePrincipal } from "../../../core/auth/AuthContext";
import { Icon } from "../../../core/ui/Icon";
import { Header, LanguageSelect, Main, Screen } from "../../../core/ui/layout";
import { CATEGORIES, categoryTotal } from "./categories";
import { CategoryCard } from "./CategoryCard";
import { readWomen } from "./women";

/** Categories only; each person's options are on their own row inside the list. */
export default function BeneficiariesPage() {
  const { t } = useTranslation("common");
  const principal = usePrincipal();
  const women = readWomen(principal);

  return (
    <Screen nav>
      <Header title={t("ben.title")} backTo="/home" action={<LanguageSelect />} />
      <Main>
        <div className="flex items-center justify-between gap-2">
          <span className="rounded-full border border-line bg-card px-3 py-1 font-semibold">
            {t("dash.total", { count: categoryTotal(women) })}
          </span>
          <span className="text-sm text-muted">{t("ben.tap_category")}</span>
        </div>
        <div className="grid grid-cols-2 gap-3">
          {CATEGORIES.map((item) => (
            <Link
              key={item.id}
              to={`/beneficiaries/list/${item.id}`}
              className="block rounded-2xl"
              aria-label={t(`cat.${item.id}`)}
            >
              <CategoryCard category={item} women={women} />
            </Link>
          ))}
        </div>
        <Link
          to="/beneficiaries/add"
          className="sticky bottom-[76px] z-10 flex min-h-[56px] items-center gap-2 self-end rounded-full bg-coral px-5 text-lg font-bold text-white shadow-lg"
        >
          <Icon name="plus" />
          {t("ben.add")}
        </Link>
      </Main>
    </Screen>
  );
}
