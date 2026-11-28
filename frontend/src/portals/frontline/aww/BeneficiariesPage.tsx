import { useState } from "react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";
import { Icon } from "../../../core/ui/Icon";
import { DemoBadge, Header, LanguageSelect, Main, Screen } from "../../../core/ui/layout";
import { useToast } from "../../../core/ui/Toast";
import { CATEGORIES, DEMO_TOTAL, type CategoryId } from "./categories";
import { CategoryCard } from "./CategoryCard";

export default function BeneficiariesPage() {
  const { t } = useTranslation("common");
  const toast = useToast();
  const [menu, setMenu] = useState<CategoryId | null>(null);

  const soon = () => {
    setMenu(null);
    toast(t("ui.coming_soon"));
  };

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
                    <div className="absolute inset-x-2 top-12 z-10 rounded-xl border border-line bg-card shadow-lg">
                      <button
                        type="button"
                        className="min-h-[48px] w-full px-3 text-left"
                        onClick={soon}
                      >
                        {t("ben.view_list")}
                      </button>
                      {item.id === "pregnant" && (
                        <button
                          type="button"
                          className="min-h-[48px] w-full border-t border-line px-3 text-left"
                          onClick={soon}
                        >
                          {t("ben.move_lactating")}
                        </button>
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
