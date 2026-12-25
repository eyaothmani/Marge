import { useEffect, useRef, useState } from "react";
import { htmlLang, type Language } from "../../../shared/language";
import { Prose } from "../../../shared/ui/Prose";
import { Teacher } from "../../../shared/ui/Teacher";
import { ListenButton } from "../../speech/components/ListenButton";
import type { UseSpeechResult } from "../../speech/hooks/useSpeech";
import { VisualView } from "../../course/components/VisualView";
import type { UseHelpResult } from "../hooks/useHelp";
import type { HelpKind } from "../types/help";

const KINDS: { value: HelpKind; label: string }[] = [
  { value: "simpler", label: "Explique plus simplement" },
  { value: "example", label: "Donne un autre exemple" },
  { value: "calculation", label: "Montre un calcul pas à pas" },
];

interface HelpPanelProps {
  section: number;
  language: Language;
  help: UseHelpResult;
  speech: UseSpeechResult;
  /** The student asked for another explanation. */
  open: boolean;
  onClose: () => void;
  onOpenVideo: (target: string) => void;
}

/** "I did not understand": the same part, explained another way, as often as needed. */
export function HelpPanel({
  section,
  language,
  help,
  speech,
  open,
  onClose,
  onOpenVideo,
}: HelpPanelProps) {
  const [difficulty, setDifficulty] = useState("");
  const statusRef = useRef<HTMLDivElement>(null);
  const items = help.items.filter((item) => item.section_index === section);
  const pending = help.pending === section;
  const error = help.error?.section === section ? help.error.message : null;

  useEffect(() => {
    if (pending) statusRef.current?.scrollIntoView({ block: "center" });
  }, [pending]);

  function ask(kind: HelpKind): void {
    void help.ask({ section_index: section, kind, difficulty });
    setDifficulty("");
    onClose();
  }

  return (
    <div className="help">
      {items.map((item) => (
        <article key={item.number} className="help-item">
          <Teacher size={64} />
          <div>
            <h3 lang={htmlLang(language)}>{item.content.title}</h3>
            {item.difficulty && (
              <p className="help-difficulty">Tu as dit : {item.difficulty}</p>
            )}
            <Prose text={item.content.explanation} lang={htmlLang(language)} />
            <VisualView visual={item.content.visual} language={language} />
            {item.content.example && (
              <Prose text={item.content.example} lang={htmlLang(language)} />
            )}
            <ListenButton
              speech={speech}
              target={`help-${item.number}`}
              label="Écouter"
            />
            <button
              type="button"
              className="button-quiet"
              onClick={() => onOpenVideo(`help-${item.number}`)}
            >
              Voir cette explication en vidéo
            </button>
          </div>
        </article>
      ))}

      <div ref={statusRef} aria-live="polite">
        {pending && (
          <p className="help-pending">
            <Teacher size={64} />
            Je cherche une autre façon de te l'expliquer…
          </p>
        )}
        {error && <p className="notice">{error}</p>}
      </div>

      {open && !pending && (
        <div className="help-form">
          <label htmlFor={`difficulty-${section}`}>
            Qu'est-ce qui te bloque ? <span>(facultatif)</span>
          </label>
          <textarea
            id={`difficulty-${section}`}
            rows={2}
            maxLength={1000}
            value={difficulty}
            onChange={(event) => setDifficulty(event.target.value)}
          />
          <div className="section-actions">
            {KINDS.map((kind) => (
              <button
                key={kind.value}
                type="button"
                disabled={help.pending !== null}
                onClick={() => ask(kind.value)}
              >
                {kind.label}
              </button>
            ))}
            <button type="button" className="button-quiet" onClick={onClose}>
              Annuler
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
