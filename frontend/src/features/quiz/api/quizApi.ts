import { apiRequest } from "../../../shared/api/client";
import type { Language } from "../../../shared/language";
import type { QuizQuestion } from "../../course/types/course";

/** The quiz is written the first time it is opened. */
export function openQuiz(
  documentId: string,
  language: Language,
): Promise<QuizQuestion[]> {
  return apiRequest<QuizQuestion[]>(
    `/documents/${documentId}/quiz?language=${language}`,
    { method: "POST" },
  );
}
