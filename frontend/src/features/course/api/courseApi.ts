import { apiRequest } from "../../../shared/api/client";
import type { Language } from "../../../shared/language";
import type { Course } from "../types/course";

const path = (documentId: string, language: Language) =>
  `/documents/${documentId}/course?language=${language}`;

export function getCourse(
  documentId: string,
  language: Language,
): Promise<Course> {
  return apiRequest<Course>(path(documentId, language));
}

export function generateCourse(
  documentId: string,
  language: Language,
): Promise<Course> {
  return apiRequest<Course>(path(documentId, language), { method: "POST" });
}
