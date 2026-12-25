export type Language = "fr" | "en" | "tn";

export const LANGUAGES: { value: Language; label: string }[] = [
  { value: "fr", label: "Français" },
  { value: "en", label: "English" },
  { value: "tn", label: "Derja" },
];

const NAMES: Record<Language, string> = {
  fr: "français",
  en: "anglais",
  tn: "derja",
};

export function languageName(language: Language): string {
  return NAMES[language];
}

/** Value of the `lang` attribute: "tn" would mean Tswana to a browser. */
export function htmlLang(language: Language): string {
  return language === "tn" ? "aeb-Latn" : language;
}

export function isLanguage(value: string | undefined): value is Language {
  return LANGUAGES.some((language) => language.value === value);
}
