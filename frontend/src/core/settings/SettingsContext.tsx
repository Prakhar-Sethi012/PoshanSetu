import { createContext, useContext, useEffect, useMemo, useState, type ReactNode } from "react";
import { apiClient } from "../../api/client";
import i18n from "../../i18n";
import { isTranslated } from "../../i18n/languages";
import { readJson, writeJson } from "../storage";

export interface Settings {
  dark: boolean;
  largeText: boolean;
  language: string;
}

const KEY = "ps:settings";
const DEFAULTS: Settings = { dark: false, largeText: false, language: "mr" };

interface SettingsValue extends Settings {
  update: (patch: Partial<Settings>) => void;
}

const SettingsContext = createContext<SettingsValue | null>(null);

export function SettingsProvider({ children }: { children: ReactNode }) {
  const [settings, setSettings] = useState<Settings>(() => {
    // Older phones may still have the removed sunlight mode saved; it is dropped here.
    const { dark, largeText, language } = { ...DEFAULTS, ...readJson<Partial<Settings>>(KEY, {}) };
    // Only Marathi, Hindi and English are offered; any other saved choice goes back to the default.
    return { dark, largeText, language: isTranslated(language) ? language : DEFAULTS.language };
  });

  useEffect(() => {
    const root = document.documentElement;
    const shown = isTranslated(settings.language) ? settings.language : "en";
    root.dataset.contrast = "normal";
    root.dataset.theme = settings.dark ? "dark" : "light";
    root.dataset.fontSize = settings.largeText ? "large" : "normal";
    // Screen readers must use the language actually shown, not an untranslated choice.
    root.lang = shown;
    void i18n.changeLanguage(shown);
    apiClient.setLocale(shown);
    writeJson(KEY, settings);
  }, [settings]);

  const value = useMemo<SettingsValue>(
    () => ({
      ...settings,
      update: (patch) => {
        setSettings((prev) => {
          const rawNext = { ...prev, ...patch };
          const nextLang = isTranslated(rawNext.language) ? rawNext.language : "en";
          const next: Settings = { ...rawNext, language: nextLang };
          writeJson(KEY, next);
          apiClient.setLocale(nextLang);
          if (i18n.language !== nextLang) {
            void i18n.changeLanguage(nextLang);
          }
          return next;
        });
      },
    }),
    [settings],
  );
  return <SettingsContext.Provider value={value}>{children}</SettingsContext.Provider>;
}

export function useSettings(): SettingsValue {
  const value = useContext(SettingsContext);
  if (!value) throw new Error("useSettings must be used inside SettingsProvider");
  return value;
}
