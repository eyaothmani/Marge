import { useCallback, useEffect, useRef, useState } from "react";
import { errorMessage } from "../../../shared/api/errors";
import type { Language } from "../../../shared/language";
import { explainAgain, listHelp } from "../api/helpApi";
import type { Help, HelpRequest } from "../types/help";

interface HelpState {
  items: Help[];
  /** The part being explained again. */
  pending: number | null;
  error: { section: number; message: string } | null;
}

export interface UseHelpResult extends HelpState {
  ask: (request: HelpRequest) => Promise<void>;
}

const EMPTY: HelpState = { items: [], pending: null, error: null };

export function useHelp(documentId: string, language: Language): UseHelpResult {
  const [state, setState] = useState<HelpState>(EMPTY);
  // Answers for a language the student has since left are ignored.
  const session = useRef({ id: 0 }).current;

  useEffect(() => {
    const current = ++session.id;
    setState(EMPTY);

    listHelp(documentId, language).then(
      (items) => {
        if (current === session.id) {
          setState((previous) => ({ ...previous, items }));
        }
      },
      () => {
        // Earlier explanations are a bonus: the course stays usable without them.
      },
    );

    return () => {
      session.id++;
    };
  }, [documentId, language, session]);

  const ask = useCallback(
    async (request: HelpRequest) => {
      const current = session.id;
      const section = request.section_index;
      setState((previous) => ({ ...previous, pending: section, error: null }));

      try {
        const item = await explainAgain(documentId, language, request);
        if (current !== session.id) return;
        setState((previous) => ({
          items: [...previous.items, item],
          pending: null,
          error: null,
        }));
      } catch (error: unknown) {
        if (current !== session.id) return;
        setState((previous) => ({
          ...previous,
          pending: null,
          error: { section, message: errorMessage(error) },
        }));
      }
    },
    [documentId, language, session],
  );

  return { ...state, ask };
}
