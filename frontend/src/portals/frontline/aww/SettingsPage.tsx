import { useTranslation } from "react-i18next";
import { useSettings, type Settings } from "../../../core/settings/SettingsContext";
import { Icon, type IconName } from "../../../core/ui/Icon";
import { Header, LanguageSelect, Main, Screen, SectionTitle } from "../../../core/ui/layout";

type ToggleKey = "sunlight" | "dark" | "largeText";

const TOGGLES: Array<{ key: ToggleKey; label: string; icon: IconName }> = [
  { key: "sunlight", label: "settings.sunlight", icon: "sun" },
  { key: "dark", label: "settings.dark", icon: "moon" },
  { key: "largeText", label: "settings.large", icon: "text" },
];

export default function SettingsPage() {
  const { t } = useTranslation("common");
  const settings = useSettings();

  const toggle = (key: ToggleKey) => {
    const patch: Partial<Settings> = { [key]: !settings[key] };
    // The two colour modes cannot be shown together.
    if (key === "sunlight" && !settings.sunlight) patch.dark = false;
    if (key === "dark" && !settings.dark) patch.sunlight = false;
    settings.update(patch);
  };

  return (
    <Screen nav>
      <Header title={t("settings.title")} backTo="/profile" />
      <Main>
        <SectionTitle>{t("settings.display")}</SectionTitle>
        <div className="card divide-y divide-line">
          {TOGGLES.map((item) => (
            <button
              key={item.key}
              type="button"
              role="switch"
              aria-checked={settings[item.key]}
              className="flex min-h-[72px] w-full items-center gap-3 px-4 text-left"
              onClick={() => toggle(item.key)}
            >
              <span className="rounded-xl bg-brand-soft p-2.5">
                <Icon name={item.icon} size={22} />
              </span>
              <span className="flex-1 text-lg font-semibold">{t(item.label)}</span>
              <span
                className={`flex h-8 w-14 items-center rounded-full border-2 px-0.5 ${
                  settings[item.key]
                    ? "justify-end border-brand-dark bg-brand-dark"
                    : "justify-start border-muted bg-card"
                }`}
              >
                <span
                  className={`h-6 w-6 rounded-full ${settings[item.key] ? "bg-white" : "bg-muted"}`}
                />
              </span>
            </button>
          ))}
        </div>
        <SectionTitle>{t("language")}</SectionTitle>
        <div className="card flex min-h-[72px] flex-wrap items-center gap-3 px-4 py-2">
          <span className="flex-1 text-lg font-semibold">{t("settings.language")}</span>
          <LanguageSelect onHeader={false} />
        </div>
      </Main>
    </Screen>
  );
}
