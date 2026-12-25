import { useEffect, useRef, useState } from "react";
import { errorMessage } from "../../../shared/api/errors";
import { htmlLang, type Language } from "../../../shared/language";
import { Teacher } from "../../../shared/ui/Teacher";
import { checkExplanation } from "../api/explanationApi";
import { useRecorder } from "../hooks/useRecorder";
import type { Feedback } from "../types/feedback";

const LEVELS: Record<Feedback["level"], string> = {
  understood: "Tu as compris",
  almost: "Tu y es presque",
  not_yet: "Pas encore",
};

interface ExplainBackProps {
  documentId: string;
  section: number;
  language: Language;
  /** Called with the level reached, to update the progress. */
  onChecked: (level: Feedback["level"]) => void;
  onClose: () => void;
}

/** The roles are swapped: the student explains, the teacher listens and corrects. */
export function ExplainBack({
  documentId,
  section,
  language,
  onChecked,
  onClose,
}: ExplainBackProps) {
  const [text, setText] = useState("");
  const [checking, setChecking] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [feedback, setFeedback] = useState<Feedback | null>(null);
  const frameRef = useRef<HTMLDivElement>(null);
  const recorder = useRecorder((recording) => void check(recording));

  useEffect(() => {
    frameRef.current?.scrollIntoView({ block: "nearest" });
  }, [feedback, checking]);

  async function check(answer: string | Blob): Promise<void> {
    setChecking(true);
    setError(null);
    setFeedback(null);

    try {
      const result = await checkExplanation(
        documentId,
        language,
        section,
        answer,
      );
      setFeedback(result);
      onChecked(result.level);
    } catch (reason: unknown) {
      setError(errorMessage(reason));
    } finally {
      setChecking(false);
    }
  }

  return (
    <div ref={frameRef} className="explain-back">
      <Teacher size={64} />

      <div>
        <h3>Explique-moi cette partie avec tes mots</h3>

        {!recorder.recording && (
          <>
            <label htmlFor={`explanation-${section}`}>
              Comme si tu l'expliquais à un ami, sans relire
            </label>
            <textarea
              id={`explanation-${section}`}
              rows={4}
              maxLength={4000}
              value={text}
              disabled={checking}
              onChange={(event) => setText(event.target.value)}
            />
          </>
        )}

        <div className="section-actions">
          {recorder.recording ? (
            <>
              <button
                type="button"
                className="button"
                onClick={recorder.finish}
              >
                J'ai fini de parler
              </button>
              <button
                type="button"
                className="button-quiet"
                onClick={recorder.cancel}
              >
                Annuler
              </button>
              <span className="recording" role="timer">
                {formatTime(recorder.seconds)}
              </span>
            </>
          ) : (
            <>
              <button
                type="button"
                className="button"
                disabled={checking || !text.trim()}
                onClick={() => void check(text)}
              >
                Vérifier
              </button>
              {recorder.supported && (
                <button
                  type="button"
                  disabled={checking}
                  onClick={() => void recorder.start()}
                >
                  Parler au micro
                </button>
              )}
              <button type="button" className="button-quiet" onClick={onClose}>
                Fermer
              </button>
            </>
          )}
        </div>

        {(error ?? recorder.error) && (
          <p className="notice" role="alert">
            {error ?? recorder.error}
          </p>
        )}

        <div aria-live="polite">
          {checking && <p className="muted">Je compare avec le cours…</p>}
          {feedback && (
            <FeedbackView
              feedback={feedback}
              language={language}
              spoken={feedback.transcript !== text.trim()}
            />
          )}
        </div>
      </div>
    </div>
  );
}

interface FeedbackViewProps {
  feedback: Feedback;
  language: Language;
  spoken: boolean;
}

function FeedbackView({ feedback, language, spoken }: FeedbackViewProps) {
  return (
    <div className="feedback" data-level={feedback.level}>
      <h4>{LEVELS[feedback.level]}</h4>
      {spoken && feedback.transcript && (
        <p className="help-difficulty">J'ai entendu : {feedback.transcript}</p>
      )}

      <div lang={htmlLang(language)}>
        <p>{feedback.message}</p>
      </div>

      <FeedbackList title="Juste" items={feedback.correct} kind="correct" />
      <FeedbackList
        title="Tu as oublié"
        items={feedback.missing}
        kind="missing"
      />
      <FeedbackList
        title="À corriger"
        items={feedback.mistakes.map(
          (mistake) => `${mistake.said} → ${mistake.correction}`,
        )}
        kind="mistake"
      />

      {feedback.question && (
        <p lang={htmlLang(language)}>
          <strong>{feedback.question}</strong>
        </p>
      )}
    </div>
  );
}

function FeedbackList({
  title,
  items,
  kind,
}: {
  title: string;
  items: string[];
  kind: string;
}) {
  if (items.length === 0) return null;

  return (
    <div className="feedback-list" data-kind={kind}>
      <strong>{title}</strong>
      <ul>
        {items.map((item, index) => (
          <li key={index}>{item}</li>
        ))}
      </ul>
    </div>
  );
}

function formatTime(seconds: number): string {
  return `${Math.floor(seconds / 60)}:${String(seconds % 60).padStart(2, "0")}`;
}
