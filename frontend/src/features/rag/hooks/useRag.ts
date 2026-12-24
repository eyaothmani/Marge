import { useState } from "react";
import { askDocument } from "../api/ragApi";
import { errorMessage } from "../../../shared/api/errors";
import type { Exchange, RAGResponse } from "../types/rag";

interface UseRagState {
  response: RAGResponse | null;
  loading: boolean;
  error: string | null;
  /** The question being answered. */
  pending: string | null;
}

export interface UseRagResult extends UseRagState {
  /** Everything asked so far, oldest first. */
  exchanges: Exchange[];
  ask: (question: string, topK?: number) => Promise<void>;
  /** Add another request to the thread, for example an action on a passage. */
  run: (label: string, request: () => Promise<RAGResponse>) => Promise<void>;
  clear: () => void;
}

export function useRag(documentId: string): UseRagResult {
  const [response, setResponse] = useState<RAGResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [pending, setPending] = useState<string | null>(null);
  const [exchanges, setExchanges] = useState<Exchange[]>([]);

  async function run(
    label: string,
    request: () => Promise<RAGResponse>,
  ): Promise<void> {
    setLoading(true);
    setError(null);
    setPending(label);

    try {
      const result = await request();
      setResponse(result);
      setExchanges((previous) => [
        ...previous,
        { question: label, response: result },
      ]);
    } catch (err: unknown) {
      setError(errorMessage(err));
    } finally {
      setLoading(false);
      setPending(null);
    }
  }

  async function ask(question: string, topK = 5): Promise<void> {
    const normalizedQuestion = question.trim();

    if (!normalizedQuestion) {
      setError("Question cannot be empty.");
      return;
    }

    await run(normalizedQuestion, () =>
      askDocument(documentId, { question: normalizedQuestion, top_k: topK }),
    );
  }

  function clear(): void {
    setResponse(null);
    setError(null);
    setExchanges([]);
  }

  return { response, loading, error, pending, exchanges, ask, run, clear };
}
