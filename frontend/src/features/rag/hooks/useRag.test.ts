import { act, renderHook } from "@testing-library/react";
import {
  beforeEach,
  describe,
  expect,
  it,
  vi,
} from "vitest";

import { askDocument } from "../api/ragApi";
import { useRag } from "./useRag";

vi.mock("../api/ragApi", () => ({
  askDocument: vi.fn(),
}));

beforeEach(() => {
  vi.clearAllMocks();
});

describe("useRag", () => {
  it("returns the RAG response", async () => {
    vi.mocked(askDocument).mockResolvedValue({
      answer: "Machine learning analyzes data.",
      sources: [
        {
          page: 3,
          chunk_id: "chunk-1",
          content: "Machine learning is a method...",
        },
      ],
    });

    const { result } = renderHook(() => useRag("document-1"));

    await act(async () => {
      await result.current.ask("What is machine learning?");
    });

    expect(result.current.response?.answer).toBe(
      "Machine learning analyzes data.",
    );
    expect(result.current.response?.sources[0]?.page).toBe(3);
    expect(result.current.error).toBeNull();
    expect(result.current.loading).toBe(false);
  });

  it("rejects an empty question", async () => {
    const { result } = renderHook(() => useRag("document-1"));

    await act(async () => {
      await result.current.ask("   ");
    });

    expect(result.current.error).toBe("Question cannot be empty.");
    expect(askDocument).not.toHaveBeenCalled();
  });

  it("handles API errors", async () => {
    vi.mocked(askDocument).mockRejectedValue(
      new Error("Document not found."),
    );

    const { result } = renderHook(() => useRag("document-1"));

    await act(async () => {
      await result.current.ask("What is the objective?");
    });

    expect(result.current.response).toBeNull();
    expect(result.current.error).toBe("Document not found.");
    expect(result.current.loading).toBe(false);
  });
});
