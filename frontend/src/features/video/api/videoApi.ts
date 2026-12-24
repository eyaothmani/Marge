import { apiRequest, apiUrl } from "../../../shared/api/client";
import type { Language } from "../../../shared/language";
import type { Video, VideoTarget } from "../types/video";

function path(
  documentId: string,
  language: Language,
  target: VideoTarget,
  suffix = "",
): string {
  const query = new URLSearchParams({ language, target });
  return `/documents/${documentId}/video${suffix}?${query}`;
}

export function getVideo(
  documentId: string,
  language: Language,
  target: VideoTarget,
): Promise<Video> {
  return apiRequest<Video>(path(documentId, language, target));
}

export function makeVideo(
  documentId: string,
  language: Language,
  target: VideoTarget,
): Promise<Video> {
  return apiRequest<Video>(path(documentId, language, target), {
    method: "POST",
  });
}

export function videoUrls(
  documentId: string,
  language: Language,
  target: VideoTarget,
): { file: string; subtitles: string } {
  return {
    file: apiUrl(path(documentId, language, target, "/file")),
    subtitles: apiUrl(path(documentId, language, target, "/subtitles")),
  };
}
