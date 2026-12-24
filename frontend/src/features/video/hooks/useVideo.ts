import { useCallback, useEffect, useState } from "react";
import { errorMessage } from "../../../shared/api/errors";
import type { Language } from "../../../shared/language";
import { getVideo, makeVideo } from "../api/videoApi";
import type { Video, VideoTarget } from "../types/video";

const POLL_MS = 1500;

export interface UseVideoResult {
  video: Video | null;
  error: string | null;
  start: () => Promise<void>;
}

/** Follow one video. Mount with a `key` per target so that state never mixes. */
export function useVideo(
  documentId: string,
  language: Language,
  target: VideoTarget,
): UseVideoResult {
  const [video, setVideo] = useState<Video | null>(null);
  const [error, setError] = useState<string | null>(null);
  const running = video?.status === "running";

  useEffect(() => {
    let active = true;
    let timer = 0;

    async function refresh(): Promise<void> {
      try {
        const result = await getVideo(documentId, language, target);
        if (!active) return;
        setVideo(result);
        setError(null);
      } catch (reason: unknown) {
        if (active) setError(errorMessage(reason));
      }
      if (active && running) {
        timer = window.setTimeout(() => void refresh(), POLL_MS);
      }
    }

    timer = window.setTimeout(() => void refresh(), running ? POLL_MS : 0);

    return () => {
      active = false;
      window.clearTimeout(timer);
    };
  }, [documentId, language, target, running]);

  const start = useCallback(async () => {
    setError(null);
    try {
      setVideo(await makeVideo(documentId, language, target));
    } catch (reason: unknown) {
      setError(errorMessage(reason));
    }
  }, [documentId, language, target]);

  return { video, error, start };
}
