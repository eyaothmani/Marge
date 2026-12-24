# src/pdf_summarizer/application/ports/embedding_service.py

from abc import ABC, abstractmethod


class EmbeddingService(ABC):
    """Port for converting text into vector representations."""

    @abstractmethod
    def encode(self, texts: list[str]) -> list[list[float]]:
        """Encode texts into embedding vectors."""
        raise NotImplementedError
