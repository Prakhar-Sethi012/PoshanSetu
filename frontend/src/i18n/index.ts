import i18n from "i18next";
import { initReactI18next } from "react-i18next";

import enCommon from "./locales/en/common.json";
import enClinical from "./locales/en/clinical.json";
import enConsent from "./locales/en/consent.json";
import enErrors from "./locales/en/errors.json";

import mrCommon from "./locales/mr/common.json";
import mrClinical from "./locales/mr/clinical.json";
import mrConsent from "./locales/mr/consent.json";
import mrErrors from "./locales/mr/errors.json";

import hiCommon from "./locales/hi/common.json";
import hiClinical from "./locales/hi/clinical.json";
import hiConsent from "./locales/hi/consent.json";
import hiErrors from "./locales/hi/errors.json";

export const resources = {
  en: {
    common: enCommon,
    clinical: enClinical,
    consent: enConsent,
    errors: enErrors,
  },
  mr: {
    common: mrCommon,
    clinical: mrClinical,
    consent: mrConsent,
    errors: mrErrors,
  },
  hi: {
    common: hiCommon,
    clinical: hiClinical,
    consent: hiConsent,
    errors: hiErrors,
  },
} as const;

function readInitialLanguage(): string {
  try {
    const raw = typeof window !== "undefined" ? window.localStorage.getItem("ps:settings") : null;
    if (!raw) return "mr";
    const parsed = JSON.parse(raw) as { language?: unknown };
    if (typeof parsed.language === "string" && parsed.language in resources) {
      return parsed.language;
    }
  } catch {
    // Ignore storage read errors in restricted contexts or SSR/tests.
  }
  return "mr";
}

void i18n.use(initReactI18next).init({
  resources,
  lng: readInitialLanguage(),
  fallbackLng: "en",
  ns: ["common", "clinical", "consent", "errors"],
  defaultNS: "common",
  interpolation: {
    escapeValue: false,
  },
});

export default i18n;
