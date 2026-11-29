import { useTranslation } from "react-i18next";
import familyArt from "../../assets/art/role-beneficiary.jpg";
import { useAuth, usePrincipal } from "../../core/auth/AuthContext";
import { Icon, type IconName } from "../../core/ui/Icon";
import { Header, Helpline, LanguageSelect, Main, Screen } from "../../core/ui/layout";

const STEPS: Array<{ icon: IconName; key: string }> = [
  { icon: "check", key: "beneficiary_info.line1" },
  { icon: "phone", key: "beneficiary_info.line2" },
  { icon: "people", key: "beneficiary_info.line3" },
];

/** Beneficiaries have no account in the backend; they confirm rations from an SMS link. */
export function ForFamiliesPage() {
  const { t } = useTranslation("common");
  return (
    <Screen>
      <Header title={t("beneficiary_info.title")} backTo="/" action={<LanguageSelect />} />
      <Main>
        <img src={familyArt} alt="" className="mx-auto h-44 w-44 rounded-3xl bg-white object-contain" />
        {STEPS.map((step) => (
          <p key={step.key} className="card flex items-center gap-4 p-4 text-lg">
            <span className="rounded-full bg-brand-soft p-3">
              <Icon name={step.icon} />
            </span>
            {t(step.key)}
          </p>
        ))}
        <Helpline />
      </Main>
    </Screen>
  );
}

/** Shown to signed-in roles whose portal is not part of iteration 1. */
export function OtherRolePage() {
  const { t } = useTranslation("common");
  const { logout } = useAuth();
  const { role } = usePrincipal();
  return (
    <Screen>
      <Header title={t("other_role.title")} action={<LanguageSelect />} />
      <Main>
        <p className="card p-5 text-lg">{t("other_role.body", { role: t(`roles.${role}`) })}</p>
        <button type="button" className="btn-primary" onClick={() => void logout()}>
          <Icon name="logout" />
          {t("profile.logout")}
        </button>
      </Main>
    </Screen>
  );
}
