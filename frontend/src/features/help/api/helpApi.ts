import { apiRequest } from "../../../shared/api/client";
import type { Language } from "../../../shared/language";
import type { Help, HelpRequest } from "../types/help";

export function listHelp(
  documentId: string,
  language: Language,
): Promise<Help[]> {
  return apiRequest<Help[]>(
    `/documents/${documentId}/help?language=${language}`,
  );
}

export function explainAgain(
  documentId: string,
  language: Language,
  request: HelpRequest,
): Promise<Help> {
  return apiRequest<Help>(`/documents/${documentId}/help`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ ...request, language }),
  });
}
