import { useEffect, useRef, useState } from "react";
import type { Language } from "../../../shared/language";
import { Prose } from "../../../shared/ui/Prose";
import { Teacher } from "../../../shared/ui/Teacher";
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
  onOpenVideo: (target: string) => void;
}

/** "I did not understand": the same part, explained another way, as often as needed. */
export function HelpPanel({
  section,
  language,
  help,
  onOpenVideo,
}: HelpPanelProps) {
  const [open, setOpen] = useState(false);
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
    setOpen(false);
  }

  return (
    <div className="help">
      {items.map((item) => (
        <article key={item.number} className="help-item">
          <Teacher size={64} />
          <div>
            <h3 lang={language}>{item.content.title}</h3>
            {item.difficulty && (
              <p className="help-difficulty">Tu as dit : {item.difficulty}</p>
            )}
            <Prose text={item.content.explanation} lang={language} />
            <VisualView visual={item.content.visual} language={language} />
            {item.content.example && (
              <Prose text={item.content.example} lang={language} />
            )}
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

      {!open && !pending && (
        <div className="section-actions">
          <button
            type="button"
            className="button"
            disabled={help.pending !== null}
            onClick={() => setOpen(true)}
          >
            {items.length > 0
              ? "Toujours pas clair ? On recommence"
              : "Je n'ai pas compris"}
          </button>
          <button
            type="button"
            onClick={() => onOpenVideo(`section-${section}`)}
          >
            Voir en vidéo
          </button>
        </div>
      )}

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
                onClick={() => ask(kind.value)}
              >
                {kind.label}
              </button>
            ))}
            <button
              type="button"
              className="button-quiet"
              onClick={() => setOpen(false)}
            >
              Annuler
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
