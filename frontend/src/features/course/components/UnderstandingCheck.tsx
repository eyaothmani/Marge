import { useEffect, useRef } from "react";
import { htmlLang, type Language } from "../../../shared/language";

const QUESTIONS: Record<Language, { ask: string; yes: string; no: string }> = {
  fr: {
    ask: "Tu as compris cette partie ?",
    yes: "Oui, j'ai compris",
    no: "Non, réexplique-moi",
  },
  en: {
    ask: "Did you understand this part?",
    yes: "Yes, I got it",
    no: "No, explain again",
  },
  tn: {
    ask: "Fhemt l partie hedhi ?",
    yes: "Ey, fhemt",
    no: "Lé, 3awedli",
  },
};

interface UnderstandingCheckProps {
  language: Language;
  understood: boolean;
  /** The student has just listened to this part: ask now. */
  justHeard: boolean;
  onUnderstood: () => void;
  onNotUnderstood: () => void;
  onExplain?: (() => void) | undefined;
  onNext?: (() => void) | undefined;
  onOpenVideo: () => void;
}

export function UnderstandingCheck({
  language,
  understood,
  justHeard,
  onUnderstood,
  onNotUnderstood,
  onExplain,
  onNext,
  onOpenVideo,
}: UnderstandingCheckProps) {
  const frameRef = useRef<HTMLDivElement>(null);
  const words = QUESTIONS[language];

  useEffect(() => {
    if (justHeard) frameRef.current?.scrollIntoView({ block: "center" });
  }, [justHeard]);

  return (
    <div
      ref={frameRef}
      className="understanding"
      data-asking={(justHeard && !understood) || undefined}
    >
      <p>
        {understood ? (
          <strong>Partie comprise</strong>
        ) : (
          <strong lang={htmlLang(language)}>{words.ask}</strong>
        )}
      </p>
      <div className="section-actions">
        {understood ? (
          <>
            {onNext && (
              <button type="button" className="button" onClick={onNext}>
                Écouter la partie suivante
              </button>
            )}
            {onExplain && (
              <button type="button" onClick={onExplain}>
                Je l'explique avec mes mots
              </button>
            )}
          </>
        ) : (
          <button
            type="button"
            className="button"
            lang={htmlLang(language)}
            onClick={onUnderstood}
          >
            {words.yes}
          </button>
        )}
        <button
          type="button"
          lang={htmlLang(language)}
          onClick={onNotUnderstood}
        >
          {words.no}
        </button>
        <button type="button" onClick={onOpenVideo}>
          Voir en vidéo
        </button>
      </div>
    </div>
  );
}
