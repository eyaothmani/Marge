import { apiRequest, apiUrl } from "../../../shared/api/client";
import type { DocumentPage, DocumentSummary } from "../types/document";

export function listDocuments(): Promise<DocumentSummary[]> {
  return apiRequest<DocumentSummary[]>("/documents");
}

export function getDocument(documentId: string): Promise<DocumentSummary> {
  return apiRequest<DocumentSummary>(`/documents/${documentId}`);
}

export function getPages(documentId: string): Promise<DocumentPage[]> {
  return apiRequest<DocumentPage[]>(`/documents/${documentId}/pages`);
}

export function uploadDocument(file: File): Promise<DocumentSummary> {
  const body = new FormData();
  body.append("file", file);
  return apiRequest<DocumentSummary>("/documents/upload", {
    method: "POST",
    body,
  });
}

export function documentFileUrl(documentId: string): string {
  return apiUrl(`/documents/${documentId}/file`);
}
