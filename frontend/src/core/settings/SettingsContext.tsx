import { createContext, useContext, useEffect, useMemo, useState, type ReactNode } from "react";
import { apiClient } from "../../api/client";
import i18n from "../../i18n";
import { isTranslated } from "../../i18n/languages";
import { readJson, writeJson } from "../storage";

export interface Settings {
  sunlight: boolean;
  dark: boolean;
  largeText: boolean;
  language: string;
}

const KEY = "ps:settings";
const DEFAULTS: Settings = { sunlight: false, dark: false, largeText: false, language: "mr" };

interface SettingsValue extends Settings {
  update: (patch: Partial<Settings>) => void;
}

const SettingsContext = createContext<SettingsValue | null>(null);

export function SettingsProvider({ children }: { children: ReactNode }) {
  const [settings, setSettings] = useState<Settings>(() => ({
    ...DEFAULTS,
    ...readJson<Partial<Settings>>(KEY, {}),
  }));

  useEffect(() => {
    const root = document.documentElement;
    const shown = isTranslated(settings.language) ? settings.language : "en";
    root.dataset.contrast = settings.sunlight ? "high" : "normal";
    root.dataset.theme = settings.dark && !settings.sunlight ? "dark" : "light";
    root.dataset.fontSize = settings.largeText ? "large" : "normal";
    // Screen readers must use the language actually shown, not an untranslated choice.
    root.lang = shown;
    void i18n.changeLanguage(shown);
    apiClient.setLocale(shown);
    writeJson(KEY, settings);
  }, [settings]);

  const value = useMemo<SettingsValue>(
    () => ({ ...settings, update: (patch) => setSettings((s) => ({ ...s, ...patch })) }),
    [settings],
  );
  return <SettingsContext.Provider value={value}>{children}</SettingsContext.Provider>;
}

export function useSettings(): SettingsValue {
  const value = useContext(SettingsContext);
  if (!value) throw new Error("useSettings must be used inside SettingsProvider");
  return value;
}
