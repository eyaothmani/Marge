import { apiRequest } from "../../../shared/api/client";
import type { Language } from "../../../shared/language";
import type { SelectionAction } from "../types/selection";

export async function processSelection(
  documentId: string,
  action: SelectionAction,
  selectedText: string,
  language: Language,
): Promise<string> {
  const response = await apiRequest<{ content: string }>(
    `/documents/${documentId}/selection`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ action, selected_text: selectedText, language }),
    },
  );
  return response.content;
}
