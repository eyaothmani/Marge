import { useEffect, useState } from "react";
import { errorMessage } from "../../../shared/api/errors";
import type { Language } from "../../../shared/language";
import { Waiting } from "../../../shared/ui/Waiting";
import type { QuizQuestion } from "../../course/types/course";
import { openQuiz } from "../api/quizApi";
import { QuizPanel } from "./QuizPanel";

interface QuizTabProps {
  documentId: string;
  language: Language;
  /** The quiz is prepared while the student reads; the tab only shows it. */
  opened: boolean;
  onExplain: (question: QuizQuestion) => void;
}

export function QuizTab({
  documentId,
  language,
  opened,
  onExplain,
}: QuizTabProps) {
  const [questions, setQuestions] = useState<QuizQuestion[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [attempt, setAttempt] = useState(0);
  const [wasOpened, setWasOpened] = useState(opened);

  // Preparing it early may have failed (quota, network): opening the tab tries again.
  if (opened !== wasOpened) {
    setWasOpened(opened);
    if (opened && error) {
      setError(null);
      setAttempt(attempt + 1);
    }
  }

  useEffect(() => {
    let active = true;

    openQuiz(documentId, language).then(
      (result) => active && setQuestions(result),
      (reason: unknown) => active && setError(errorMessage(reason)),
    );

    return () => {
      active = false;
    };
  }, [documentId, language, attempt]);

  if (questions) {
    return (
      <QuizPanel
        questions={questions}
        language={language}
        onExplain={onExplain}
      />
    );
  }

  if (error) {
    return (
      <div className="panel-message">
        <h2>Le quiz n'a pas pu être préparé</h2>
        <p role="alert">{error}</p>
        <button
          type="button"
          className="button"
          onClick={() => {
            setError(null);
            setAttempt((previous) => previous + 1);
          }}
        >
          Réessayer
        </button>
      </div>
    );
  }

  return <Waiting title="Préparation du quiz" />;
}
