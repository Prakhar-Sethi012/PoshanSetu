import { useState } from "react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";
import { Icon } from "../../../core/ui/Icon";
import { DemoBadge, Header, LanguageSelect, Main, Screen } from "../../../core/ui/layout";
import { CATEGORIES, DEMO_TOTAL, type CategoryId } from "./categories";
import { CategoryCard } from "./CategoryCard";

const MENU = [
  { to: "/migration", key: "move.title" },
  { to: "/category-changes", key: "change.title" },
  { to: "/service-end", key: "tenure.title" },
];

export default function BeneficiariesPage() {
  const { t } = useTranslation("common");
  const [menu, setMenu] = useState<CategoryId | null>(null);

  return (
    <Screen nav>
      <Header title={t("ben.title")} backTo="/home" action={<LanguageSelect />} />
      <Main>
        <div className="flex items-center justify-between">
          <span className="rounded-full border border-line bg-card px-3 py-1 font-semibold">
            {t("dash.total", { count: DEMO_TOTAL })}
          </span>
          <DemoBadge />
        </div>
        <div className="grid grid-cols-2 gap-3">
          {CATEGORIES.map((item) => (
            <CategoryCard
              key={item.id}
              category={item}
              corner={
                <>
                  <Link
                    to={`/beneficiaries/list/${item.id}`}
                    className="absolute inset-0 rounded-2xl"
                    aria-label={t(`cat.${item.id}`)}
                  />
                  <button
                    type="button"
                    className="tap absolute right-0 top-0 text-muted"
                    aria-label={t("ben.more", { name: t(`cat.${item.id}`) })}
                    aria-expanded={menu === item.id}
                    onClick={() => setMenu(menu === item.id ? null : item.id)}
                  >
                    <Icon name="dots" />
                  </button>
                  {menu === item.id && (
                    <div className="absolute inset-x-2 top-12 z-[15] rounded-xl border border-line bg-card shadow-lg">
                      <Link
                        to={`/beneficiaries/list/${item.id}`}
                        className="flex min-h-[48px] items-center px-3"
                      >
                        {t("ben.view_list")}
                      </Link>
                      {MENU.map((row) => (
                        <Link
                          key={row.to}
                          to={row.to}
                          className="flex min-h-[48px] items-center border-t border-line px-3"
                        >
                          {t(row.key)}
                        </Link>
                      ))}
                      {item.id === "pregnant" && (
                        <Link
                          to="/move-to-lactating"
                          className="flex min-h-[48px] items-center border-t border-line px-3"
                        >
                          {t("ben.move_lactating")}
                        </Link>
                      )}
                    </div>
                  )}
                </>
              }
            />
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
