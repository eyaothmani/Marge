import { apiRequest, apiUrl } from "../../../shared/api/client";
import type { Language } from "../../../shared/language";

/** Record a part ("summary", "section-0" or "help-1") and return its address. */
export async function prepareSpeech(
  documentId: string,
  language: Language,
  target: string,
): Promise<string> {
  const query = new URLSearchParams({ language, target });
  const path = `/documents/${documentId}/speech?${query}`;
  await apiRequest<void>(path, { method: "POST" });
  return apiUrl(path);
}
