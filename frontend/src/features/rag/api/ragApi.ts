import { apiRequest } from "../../../shared/api/client";
import type { AskDocumentRequest, RAGResponse } from "../types/rag";

export function askDocument(
  documentId: string,
  request: AskDocumentRequest,
): Promise<RAGResponse> {
  return apiRequest<RAGResponse>(`/documents/${documentId}/ask`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(request),
  });
}
