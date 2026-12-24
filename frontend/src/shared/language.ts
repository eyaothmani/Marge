export type Language = "fr" | "en";

export const LANGUAGES: { value: Language; label: string }[] = [
  { value: "fr", label: "Français" },
  { value: "en", label: "English" },
];

export function isLanguage(value: string | undefined): value is Language {
  return value === "fr" || value === "en";
}
