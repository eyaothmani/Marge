import { useCallback, useEffect, useState } from "react";
import type { Language } from "../../shared/language";

/** The parts a student says they understood, remembered by this browser. */
export function useProgress(
  documentId: string,
  language: Language,
): { understood: number[]; mark: (section: number, value: boolean) => void } {
  const key = `marge.understood.${documentId}.${language}`;
  const [understood, setUnderstood] = useState<number[]>(() => read(key));

  useEffect(() => setUnderstood(read(key)), [key]);

  const mark = useCallback(
    (section: number, value: boolean) => {
      setUnderstood((previous) => {
        const others = previous.filter((item) => item !== section);
        const next = value ? [...others, section] : others;
        try {
          window.localStorage.setItem(key, JSON.stringify(next));
        } catch {
          // Private browsing: progress simply lasts until the page is closed.
        }
        return next;
      });
    },
    [key],
  );

  return { understood, mark };
}

function read(key: string): number[] {
  try {
    const value: unknown = JSON.parse(window.localStorage.getItem(key) ?? "[]");
    return Array.isArray(value)
      ? value.filter((item): item is number => typeof item === "number")
      : [];
  } catch {
    return [];
  }
}
