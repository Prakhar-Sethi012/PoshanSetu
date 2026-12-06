import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";
import workerArt from "../../assets/art/role-worker.jpg";
import supervisorArt from "../../assets/art/role-supervisor.jpg";
import beneficiaryArt from "../../assets/art/role-beneficiary.jpg";
import ashaArt from "../../assets/art/role-asha.svg";
import doctorArt from "../../assets/art/role-doctor.svg";
import { Icon, type IconName } from "../../core/ui/Icon";
import { isDemo } from "./DemoPage";
import { Header, LanguageSelect, Main, Screen } from "../../core/ui/layout";

/** Each role has its own soft colour: teal, rose, blue, peach and lavender. */
interface RoleCard {
  to: string;
  key: string;
  label?: string;
  art?: string;
  icon?: IconName;
  demoId?: string;
  tint?: string;
}

const CARDS: RoleCard[] = [
  { to: "/login/worker", art: workerArt, key: "roles.worker", tint: "role-teal" },
  { to: "/login/asha", art: ashaArt, key: "roles.ASHA", demoId: "demo-asha-01", tint: "role-rose" },
  { to: "/login/doctor", art: doctorArt, key: "roles.doctor", demoId: "demo-mo-01", tint: "role-blue" },
  { to: "/login/supervisor", art: supervisorArt, key: "roles.SUPERVISOR", label: "Sector Supervisor", tint: "role-peach" },
  { to: "/login/cdpo", art: supervisorArt, key: "roles.CDPO", label: "Block Officer (CDPO)", tint: "role-peach" },
  { to: "/login/dpo", art: supervisorArt, key: "roles.DPO", label: "District Officer (DPO)", tint: "role-peach" },
  { to: "/family/login", art: beneficiaryArt, key: "roles.beneficiary", tint: "role-lavender" },
];

export default function LandingPage() {
  const { t } = useTranslation("common");
  const demo = isDemo();
  return (
    <Screen entry>
      <Header title={t("app_name")} action={<LanguageSelect />} />
      <Main>
        {CARDS.map((card) => (
          <Link
            key={card.to}
            to={card.to}
            className={`card role-card ${card.tint ?? ""} flex min-h-[104px] items-center gap-4 p-4`}
          >
            {card.art ? (
              <img src={card.art} alt="" className="h-20 w-20 shrink-0 rounded-2xl bg-white object-contain" />
            ) : (
              <span className="flex h-20 w-20 shrink-0 items-center justify-center rounded-2xl bg-brand-soft text-brand-dark">
                <Icon name={card.icon ?? "user"} size={36} />
              </span>
            )}
            <span className="min-w-0 flex-1">
              <span className="block text-xl font-bold leading-tight">{card.label ?? t(card.key)}</span>
            </span>
            <Icon name="right" size={28} />
          </Link>
        ))}
        {demo && (
          <Link to="/demo" className="btn-outline">
            <Icon name="play" />
            {t("demo.title")}
          </Link>
        )}
      </Main>
    </Screen>
  );
}
