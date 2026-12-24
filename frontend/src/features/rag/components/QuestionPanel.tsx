import { useEffect, useRef, useState, type FormEvent } from "react";
import { Prose } from "../../../shared/ui/Prose";
import { Teacher } from "../../../shared/ui/Teacher";
import type { UseRagResult } from "../hooks/useRag";

interface QuestionPanelProps {
  rag: UseRagResult;
  onOpenPage: (page: number) => void;
}

const SUGGESTIONS = [
  "Quelles sont les idées principales de ce cours ?",
  "Quelles définitions faut-il connaître ?",
];

export function QuestionPanel({ rag, onOpenPage }: QuestionPanelProps) {
  const [question, setQuestion] = useState("");
  const endRef = useRef<HTMLDivElement>(null);
  const { exchanges, pending, loading, error, ask } = rag;

  useEffect(() => {
    if (pending || exchanges.length > 0) {
      endRef.current?.scrollIntoView({ block: "nearest" });
    }
  }, [pending, exchanges.length]);

  function handleSubmit(event: FormEvent<HTMLFormElement>): void {
    event.preventDefault();
    if (loading) return;
    void ask(question);
    setQuestion("");
  }

  return (
    <div className="questions">
      <div className="thread" aria-live="polite">
        {exchanges.length === 0 && !pending && (
          <div className="thread-empty">
            <Teacher size={130} />
            <h2>Pose une question sur ton cours</h2>
            <p>
              La réponse vient du document, avec les pages où la vérifier. Tu
              peux aussi sélectionner un passage du document pour le faire
              expliquer.
            </p>
            {SUGGESTIONS.map((suggestion) => (
              <button
                key={suggestion}
                type="button"
                className="button-quiet"
                onClick={() => void ask(suggestion)}
              >
                {suggestion}
              </button>
            ))}
          </div>
        )}

        {exchanges.map((exchange, index) => (
          <article key={index} className="exchange">
            <h3>{exchange.question}</h3>
            <Prose text={exchange.response.answer} />
            {exchange.response.sources.length > 0 && (
              <div className="page-links">
                <span>Pages lues :</span>
                {pagesOf(exchange.response.sources).map((page) => (
                  <button
                    key={page}
                    type="button"
                    aria-label={`Voir la page ${page} du document`}
                    onClick={() => onOpenPage(page)}
                  >
                    p. {page}
                  </button>
                ))}
              </div>
            )}
          </article>
        ))}

        {pending && (
          <article className="exchange">
            <h3>{pending}</h3>
            <p className="muted">Je relis ton cours…</p>
          </article>
        )}

        {error && (
          <p className="notice" role="alert">
            {error}
          </p>
        )}
        <div ref={endRef} />
      </div>

      <form className="ask-form" onSubmit={handleSubmit}>
        <label htmlFor="document-question">Ta question</label>
        <div>
          <input
            id="document-question"
            value={question}
            maxLength={2000}
            autoComplete="off"
            onChange={(event) => setQuestion(event.target.value)}
          />
          <button
            type="submit"
            className="button"
            disabled={loading || !question.trim()}
          >
            Demander
          </button>
        </div>
      </form>
    </div>
  );
}

function pagesOf(sources: { page: number }[]): number[] {
  return [...new Set(sources.map((source) => source.page))].sort(
    (a, b) => a - b,
  );
}
