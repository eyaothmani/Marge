# src/pdf_summarizer/application/ports/text_chunker.py

from abc import ABC, abstractmethod


class TextChunker(ABC):
    """Port for splitting text into semantic units."""

    @abstractmethod
    def chunk(self, text: str) -> list[str]:
        """Split text into chunks."""
        raise NotImplementedError
