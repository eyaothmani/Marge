import { useCallback, useEffect, useRef, useState } from "react";
import { errorMessage } from "../../../shared/api/errors";
import type { Language } from "../../../shared/language";
import { prepareSpeech } from "../api/speechApi";

export interface UseSpeechResult {
  /** The part being prepared, played or paused. */
  target: string | null;
  status: "idle" | "loading" | "playing" | "paused";
  error: { target: string; message: string } | null;
  /** The last part listened to until the end. */
  finished: string | null;
  play: (target: string) => Promise<void>;
  pause: () => void;
  stop: () => void;
}

/** One voice for the whole page: starting a part stops the previous one. */
export function useSpeech(
  documentId: string,
  language: Language,
): UseSpeechResult {
  const [target, setTarget] = useState<string | null>(null);
  const [status, setStatus] = useState<UseSpeechResult["status"]>("idle");
  const [error, setError] = useState<UseSpeechResult["error"]>(null);
  const [finished, setFinished] = useState<string | null>(null);
  const player = useRef<{ audio: HTMLAudioElement; target: string } | null>(
    null,
  );
  // Answers to an abandoned request are ignored.
  const request = useRef({ id: 0 }).current;

  const stop = useCallback(() => {
    request.id++;
    player.current?.audio.pause();
    player.current = null;
    setTarget(null);
    setStatus("idle");
  }, [request]);

  useEffect(() => {
    setFinished(null);
    setError(null);
    return stop;
  }, [documentId, language, stop]);

  const play = useCallback(
    async (wanted: string) => {
      if (player.current?.target === wanted) {
        await player.current.audio.play();
        setStatus("playing");
        return;
      }

      stop();
      const current = request.id;
      setTarget(wanted);
      setStatus("loading");
      setError(null);
      setFinished(null);

      try {
        const audio = new Audio(
          await prepareSpeech(documentId, language, wanted),
        );
        if (current !== request.id) return;
        audio.addEventListener("ended", () => {
          if (current !== request.id) return;
          stop();
          setFinished(wanted);
        });
        player.current = { audio, target: wanted };
        await audio.play();
        if (current === request.id) setStatus("playing");
      } catch (reason: unknown) {
        if (current !== request.id) return;
        stop();
        setError({ target: wanted, message: errorMessage(reason) });
      }
    },
    [documentId, language, request, stop],
  );

  const pause = useCallback(() => {
    player.current?.audio.pause();
    setStatus("paused");
  }, []);

  return { target, status, error, finished, play, pause, stop };
}
