import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";
import { apiClient } from "../../api/client";
import workerArt from "../../assets/art/role-worker.jpg";
import supervisorArt from "../../assets/art/role-supervisor.jpg";
import beneficiaryArt from "../../assets/art/role-beneficiary.jpg";
import { Icon } from "../../core/ui/Icon";
import { isDemo } from "./DemoPage";
import { DemoBadge, Header, Helpline, LanguageSelect, Main, Screen } from "../../core/ui/layout";

const CARDS = [
  { to: "/login/worker", art: workerArt, key: "roles.worker" },
  { to: "/login/supervisor", art: supervisorArt, key: "roles.supervisor" },
  { to: "/family/register", art: beneficiaryArt, key: "roles.beneficiary" },
];

export default function LandingPage() {
  const { t } = useTranslation("common");
  return (
    <Screen>
      <Header title={t("app_name")} action={<LanguageSelect />} />
      {/* Counts need a signed-in user, so live mode shows no alert here. */}
      {apiClient.getMode() === "mock" && (
        <p className="flex items-center gap-2 bg-warn-soft px-4 py-3 font-semibold text-warn">
          <Icon name="warning" size={20} />
          <span className="flex-1">{t("landing.urgent")}</span>
          <DemoBadge />
        </p>
      )}
      <Main>
        {CARDS.map((card) => (
          <Link
            key={card.to}
            to={card.to}
            className="card flex min-h-[150px] items-center gap-4 p-4 active:bg-brand-soft"
          >
            <img src={card.art} alt="" className="h-28 w-28 rounded-2xl bg-white object-contain" />
            <span className="flex-1 text-2xl font-bold leading-tight">{t(card.key)}</span>
            <Icon name="right" size={32} />
          </Link>
        ))}
        <Link to="/help" className="btn-outline">
          <Icon name="help" />
          {t("help.title")}
        </Link>
        {isDemo() && (
          <Link to="/demo" className="btn-outline">
            <Icon name="play" />
            {t("demo.title")}
          </Link>
        )}
        <Helpline />
      </Main>
    </Screen>
  );
}
