import { useState } from "react";
import { htmlLang, type Language } from "../../../shared/language";
import type { QuizQuestion } from "../../course/types/course";

interface QuizPanelProps {
  questions: QuizQuestion[];
  language: Language;
  /** Explain again the part a question is about. */
  onExplain: (question: QuizQuestion) => void;
}

export function QuizPanel({ questions, language, onExplain }: QuizPanelProps) {
  const [answers, setAnswers] = useState<Record<number, number>>({});

  if (questions.length === 0) {
    return (
      <p className="panel-message">Ce cours n'a pas de quiz utilisable.</p>
    );
  }

  const answered = Object.keys(answers).length;
  const correct = questions.filter(
    (question, index) => answers[index] === question.answer_index,
  ).length;
  const finished = answered === questions.length;

  return (
    <div className="quiz">
      <h2>Vérifie que tu as compris</h2>

      <ol>
        {questions.map((question, index) => {
          const answer = answers[index];
          const done = answer !== undefined;

          return (
            <li key={index}>
              <fieldset disabled={done}>
                <legend lang={htmlLang(language)}>{question.question}</legend>
                {question.options.map((option, optionIndex) => {
                  const right = optionIndex === question.answer_index;
                  const chosen = answer === optionIndex;
                  const result = !done
                    ? undefined
                    : right
                      ? "right"
                      : chosen
                        ? "wrong"
                        : "other";

                  return (
                    <button
                      key={optionIndex}
                      type="button"
                      data-result={result}
                      onClick={() =>
                        setAnswers((previous) => ({
                          ...previous,
                          [index]: optionIndex,
                        }))
                      }
                    >
                      <span lang={htmlLang(language)}>{option}</span>
                      {result === "right" && <strong>Bonne réponse</strong>}
                      {result === "wrong" && <strong>Ta réponse</strong>}
                    </button>
                  );
                })}
              </fieldset>
              {done && question.explanation && (
                <p
                  className="help-note"
                  role="status"
                  lang={htmlLang(language)}
                >
                  {question.explanation}
                </p>
              )}
              {done && answer !== question.answer_index && (
                <button
                  type="button"
                  className="button-quiet"
                  onClick={() => onExplain(question)}
                >
                  Je n'ai pas compris, réexplique-moi
                </button>
              )}
            </li>
          );
        })}
      </ol>

      {finished && (
        <div className="quiz-score" role="status">
          <p>
            {correct} bonnes réponses sur {questions.length}
          </p>
          <button
            type="button"
            className="button"
            onClick={() => setAnswers({})}
          >
            Recommencer
          </button>
        </div>
      )}
    </div>
  );
}
