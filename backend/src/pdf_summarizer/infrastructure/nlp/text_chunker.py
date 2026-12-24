# src/pdf_summarizer/infrastructure/nlp/text_chunker.py

from pdf_summarizer.application.ports.text_chunker import TextChunker


class WordTextChunker(TextChunker):
    """Split text into overlapping word-based chunks."""

    def __init__(
        self,
        chunk_size: int = 200,
        overlap: int = 40,
    ) -> None:
        if chunk_size <= 0:
            raise ValueError("Chunk size must be greater than 0.")

        if overlap < 0:
            raise ValueError("Overlap cannot be negative.")

        if overlap >= chunk_size:
            raise ValueError("Overlap must be smaller than chunk size.")

        self._chunk_size = chunk_size
        self._overlap = overlap

    def chunk(self, text: str) -> list[str]:
        if not isinstance(text, str):
            raise TypeError("Text must be a string.")

        words = text.split()

        if not words:
            return []

        step = self._chunk_size - self._overlap

        return [
            " ".join(words[start : start + self._chunk_size])
            for start in range(0, len(words), step)
        ]
