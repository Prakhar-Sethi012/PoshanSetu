import { useState } from "react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";
import avatar from "../../../assets/art/avatar-worker.jpg";
import { useAuth, usePrincipal } from "../../../core/auth/AuthContext";
import { Icon, type IconName } from "../../../core/ui/Icon";
import {
  DemoBadge,
  Header,
  LanguageSelect,
  Main,
  MockBadge,
  Screen,
  SectionTitle,
} from "../../../core/ui/layout";
import { useToast } from "../../../core/ui/Toast";
import { isDemo } from "../../entry/DemoPage";

export default function ProfilePage() {
  const { t } = useTranslation("common");
  const principal = usePrincipal();
  const { logout } = useAuth();
  const toast = useToast();
  const [asking, setAsking] = useState(false);

  // Demo values: the backend has no endpoint for a worker's Aadhaar, ABHA, phone or address.
  const details: Array<{ key: string; icon: IconName; value: string }> = [
    { key: "aadhaar", icon: "id", value: "XXXX XXXX 4821" },
    { key: "abha", icon: "shield", value: "91-4821-XXXX-XXXX" },
    { key: "mobile", icon: "phone", value: "+91 98765 43210" },
    { key: "address", icon: "home", value: t("profile.demo_address") },
  ];

  return (
    <Screen nav>
      <Header
        title={t("profile.title")}
        backTo="/home"
        action={
          <>
            <LanguageSelect />
            <Link to="/settings" className="tap" aria-label={t("profile.settings")}>
              <Icon name="settings" />
            </Link>
          </>
        }
      />
      <Main>
        <section className="card flex items-center gap-4 p-4">
          <img src={avatar} alt="" className="h-20 w-20 rounded-full bg-white object-cover" />
          <div className="min-w-0 flex-1">
            {/* The server sends no name for the signed-in worker, so the user ID is shown. */}
            <p className="break-words text-lg font-bold">{principal.user_id}</p>
            <p className="font-semibold">{t(`roles.${principal.role}`)}</p>
            <p className="text-sm text-muted">
              {[principal.awc_id ?? principal.phc_id ?? principal.sector_id ?? principal.block_id, principal.district_id].filter(Boolean).join(" · ")}
            </p>
            <MockBadge />
          </div>
        </section>

        <SectionTitle right={<DemoBadge />}>{t("profile.details")}</SectionTitle>
        <div className="card divide-y divide-line">
          {details.map((item) => (
            <div key={item.key} className="flex min-h-[72px] items-center gap-3 px-4 py-2">
              <span className="rounded-xl bg-brand-soft p-2.5">
                <Icon name={item.icon} size={22} />
              </span>
              <span className="min-w-0 flex-1">
                <span className="block text-sm text-muted">{t(`profile.${item.key}`)}</span>
                <span className="block font-bold">{item.value}</span>
              </span>
              <button
                type="button"
                className="tap font-semibold underline"
                aria-label={`${t("profile.update")}: ${t(`profile.${item.key}`)}`}
                onClick={() => toast(t("ui.coming_soon"))}
              >
                {t("profile.update")}
              </button>
            </div>
          ))}
        </div>

        <SectionTitle>{t("profile.account")}</SectionTitle>
        <div className="card divide-y divide-line">
          <Link to="/settings" className="flex min-h-[64px] items-center gap-3 px-4 font-semibold">
            <Icon name="settings" />
            <span className="flex-1">{t("profile.settings")}</span>
            <Icon name="right" size={20} />
          </Link>
          <Link to="/help" className="flex min-h-[64px] items-center gap-3 px-4 font-semibold">
            <Icon name="help" />
            <span className="flex-1">{t("help.title")}</span>
            <Icon name="right" size={20} />
          </Link>
          {(principal.role === "AWW" || principal.role === "ASHA") && (
            <Link to="/outbox" className="flex min-h-[64px] items-center gap-3 px-4 font-semibold">
              <Icon name="cloud" />
              <span className="flex-1">{t("outbox.title")}</span>
              <Icon name="right" size={20} />
            </Link>
          )}
          {isDemo() && (
            <Link to="/demo" className="flex min-h-[64px] items-center gap-3 px-4 font-semibold">
              <Icon name="play" />
              <span className="flex-1">{t("demo.title")}</span>
              <Icon name="right" size={20} />
            </Link>
          )}
          <p className="flex min-h-[64px] items-center gap-3 px-4 font-semibold">
            <Icon name="phone" />
            {t("ui.helpline")} 1800-XXX-XXXX
          </p>
          <button
            type="button"
            className="flex min-h-[64px] w-full items-center gap-3 px-4 text-left font-bold text-danger"
            onClick={() => setAsking(true)}
          >
            <Icon name="logout" />
            {t("profile.logout")}
          </button>
        </div>
        {asking && (
          <div role="alertdialog" aria-labelledby="logout-ask" className="card flex flex-col gap-3 p-4">
            <p id="logout-ask" className="text-lg font-bold">
              {t("profile.logout_ask")}
            </p>
            <div className="grid grid-cols-2 gap-3">
              <button type="button" className="btn-outline" onClick={() => setAsking(false)}>
                {t("ui.cancel")}
              </button>
              <button
                type="button"
                autoFocus
                className="min-h-[48px] rounded-xl bg-red-700 px-4 font-bold text-white"
                onClick={() => void logout()}
              >
                {t("profile.logout")}
              </button>
            </div>
          </div>
        )}
      </Main>
    </Screen>
  );
}
