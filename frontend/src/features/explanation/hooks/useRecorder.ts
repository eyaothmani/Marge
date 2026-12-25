import { useCallback, useEffect, useRef, useState } from "react";

const MAX_SECONDS = 180;

export interface UseRecorderResult {
  supported: boolean;
  recording: boolean;
  seconds: number;
  error: string | null;
  start: () => Promise<void>;
  /** Stop and hand the recording over to `onRecorded`. */
  finish: () => void;
  cancel: () => void;
}

export function useRecorder(
  onRecorded: (recording: Blob) => void,
): UseRecorderResult {
  const [recording, setRecording] = useState(false);
  const [seconds, setSeconds] = useState(0);
  const [error, setError] = useState<string | null>(null);
  const recorder = useRef<MediaRecorder | null>(null);
  const keep = useRef(false);
  const deliver = useRef(onRecorded);

  useEffect(() => {
    deliver.current = onRecorded;
  }, [onRecorded]);

  const end = useCallback((keepIt: boolean) => {
    keep.current = keepIt;
    if (recorder.current?.state === "recording") recorder.current.stop();
  }, []);

  // Leaving the page must turn the microphone off.
  useEffect(() => () => end(false), [end]);

  useEffect(() => {
    if (!recording) return;
    const timer = window.setInterval(
      () => setSeconds((previous) => previous + 1),
      1000,
    );
    return () => window.clearInterval(timer);
  }, [recording]);

  useEffect(() => {
    if (seconds >= MAX_SECONDS) end(true);
  }, [seconds, end]);

  const start = useCallback(async () => {
    setError(null);
    let stream: MediaStream;

    try {
      stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    } catch {
      setError(
        "Le micro n'est pas disponible. Autorise-le dans le navigateur, ou écris ton explication.",
      );
      return;
    }

    const pieces: Blob[] = [];
    const current = new MediaRecorder(stream);
    current.addEventListener("dataavailable", (event) =>
      pieces.push(event.data),
    );
    current.addEventListener("stop", () => {
      stream.getTracks().forEach((track) => track.stop());
      setRecording(false);
      if (keep.current) {
        deliver.current(new Blob(pieces, { type: current.mimeType }));
      }
    });
    recorder.current = current;
    current.start();
    setSeconds(0);
    setRecording(true);
  }, []);

  return {
    supported:
      typeof MediaRecorder !== "undefined" &&
      navigator.mediaDevices !== undefined,
    recording,
    seconds,
    error,
    start,
    finish: useCallback(() => end(true), [end]),
    cancel: useCallback(() => end(false), [end]),
  };
}
