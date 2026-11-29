export interface Language {
  code: string;
  native: string;
  english: string;
}

export const TRANSLATED = ["mr", "hi", "en"] as const;
export type TranslatedCode = (typeof TRANSLATED)[number];

export const LANGUAGES: Language[] = [
  { code: "mr", native: "मराठी", english: "Marathi" },
  { code: "hi", native: "हिन्दी", english: "Hindi" },
  { code: "en", native: "English", english: "English" },
  { code: "bn", native: "বাংলা", english: "Bengali" },
  { code: "te", native: "తెలుగు", english: "Telugu" },
  { code: "ta", native: "தமிழ்", english: "Tamil" },
  { code: "gu", native: "ગુજરાતી", english: "Gujarati" },
  { code: "kn", native: "ಕನ್ನಡ", english: "Kannada" },
  { code: "ml", native: "മലയാളം", english: "Malayalam" },
  { code: "or", native: "ଓଡ଼ିଆ", english: "Odia" },
  { code: "pa", native: "ਪੰਜਾਬੀ", english: "Punjabi" },
  { code: "as", native: "অসমীয়া", english: "Assamese" },
  { code: "ur", native: "اردو", english: "Urdu" },
  { code: "sa", native: "संस्कृतम्", english: "Sanskrit" },
  { code: "kok", native: "कोंकणी", english: "Konkani" },
  { code: "ne", native: "नेपाली", english: "Nepali" },
  { code: "mai", native: "मैथिली", english: "Maithili" },
  { code: "doi", native: "डोगरी", english: "Dogri" },
  { code: "ks", native: "کٲشُر", english: "Kashmiri" },
  { code: "sd", native: "सिन्धी", english: "Sindhi" },
  { code: "sat", native: "ᱥᱟᱱᱛᱟᱲᱤ", english: "Santali" },
  { code: "mni", native: "মৈতৈলোন্", english: "Manipuri" },
  { code: "brx", native: "बड़ो", english: "Bodo" },
  { code: "gon", native: "गोंडी", english: "Gondi" },
];

export function isTranslated(code: string): code is TranslatedCode {
  return (TRANSLATED as readonly string[]).includes(code);
}

/** Locale for Intl formatting. Untranslated languages use English; digits stay 0-9 like the text. */
export function intlLocale(code: string): string {
  return `${isTranslated(code) ? code : "en"}-IN-u-nu-latn`;
}
