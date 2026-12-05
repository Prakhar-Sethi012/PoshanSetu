import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";
import workerArt from "../../assets/art/role-worker.jpg";
import supervisorArt from "../../assets/art/role-supervisor.jpg";
import beneficiaryArt from "../../assets/art/role-beneficiary.jpg";
import { Icon } from "../../core/ui/Icon";
import { isDemo } from "./DemoPage";
import { Header, LanguageSelect, Main, Screen } from "../../core/ui/layout";

/** Teal (brand), warm peach (its opposite on the colour wheel) and lavender: three soft, distinct tints. */
const CARDS = [
  { to: "/login/worker", art: workerArt, key: "roles.worker", tint: "role-teal" },
  { to: "/login/supervisor", art: supervisorArt, key: "roles.supervisor", tint: "role-peach" },
  { to: "/family/login", art: beneficiaryArt, key: "roles.beneficiary", tint: "role-lavender" },
];

export default function LandingPage() {
  const { t } = useTranslation("common");
  return (
    <Screen entry>
      <Header title={t("app_name")} action={<LanguageSelect />} />
      <Main>
        {CARDS.map((card) => (
          <Link
            key={card.to}
            to={card.to}
            className={`card role-card ${card.tint} flex min-h-[150px] items-center gap-4 p-4`}
          >
            <img src={card.art} alt="" className="h-28 w-28 rounded-2xl bg-white object-contain" />
            <span className="flex-1 text-2xl font-bold leading-tight">{t(card.key)}</span>
            <Icon name="right" size={32} />
          </Link>
        ))}
        {isDemo() && (
          <Link to="/demo" className="btn-outline">
            <Icon name="play" />
            {t("demo.title")}
          </Link>
        )}
      </Main>
    </Screen>
  );
}
