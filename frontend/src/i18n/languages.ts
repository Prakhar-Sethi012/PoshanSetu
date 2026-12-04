export interface Language {
  code: string;
  native: string;
  english: string;
  /** Short name in the language's own script, shown on the language button. */
  short: string;
}

export const TRANSLATED = ["mr", "hi", "en"] as const;
export type TranslatedCode = (typeof TRANSLATED)[number];

export const LANGUAGES: Language[] = [
  { code: "mr", native: "मराठी", english: "Marathi", short: "मरा" },
  { code: "hi", native: "हिन्दी", english: "Hindi", short: "हिं" },
  { code: "en", native: "English", english: "English", short: "EN" },
];

export function isTranslated(code: string): code is TranslatedCode {
  return (TRANSLATED as readonly string[]).includes(code);
}

/** Locale for Intl formatting. Untranslated languages use English; digits stay 0-9 like the text. */
export function intlLocale(code: string): string {
  return `${isTranslated(code) ? code : "en"}-IN-u-nu-latn`;
}

/** Short name of a language in its own script (हिं, मरा, EN…). */
export function shortName(code: string): string {
  return LANGUAGES.find((item) => item.code === code)?.short ?? code.toUpperCase();
}
