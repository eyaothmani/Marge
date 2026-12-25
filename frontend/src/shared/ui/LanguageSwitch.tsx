import { htmlLang, LANGUAGES, type Language } from "../language";

interface LanguageSwitchProps {
  legend: string;
  value: Language;
  onChange: (language: Language) => void;
}

export function LanguageSwitch({
  legend,
  value,
  onChange,
}: LanguageSwitchProps) {
  return (
    <fieldset className="language-switch">
      <legend>{legend}</legend>
      {LANGUAGES.map((language) => (
        <label key={language.value}>
          <input
            type="radio"
            name="language"
            value={language.value}
            checked={value === language.value}
            onChange={() => onChange(language.value)}
          />
          <span lang={htmlLang(language.value)}>{language.label}</span>
        </label>
      ))}
    </fieldset>
  );
}
