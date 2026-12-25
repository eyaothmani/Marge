import { apiRequest } from "../../../shared/api/client";
import type { Language } from "../../../shared/language";
import type { Feedback } from "../types/feedback";

export function checkExplanation(
  documentId: string,
  language: Language,
  section: number,
  answer: string | Blob,
): Promise<Feedback> {
  const body = new FormData();
  body.append("section_index", String(section));
  body.append("language", language);
  if (typeof answer === "string") body.append("text", answer);
  else body.append("recording", answer, "recording");
  return apiRequest<Feedback>(`/documents/${documentId}/explanation`, {
    method: "POST",
    body,
  });
}
