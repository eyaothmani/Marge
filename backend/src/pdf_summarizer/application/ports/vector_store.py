# src/pdf_summarizer/application/ports/vector_store.py

from abc import ABC, abstractmethod
from uuid import UUID

from pdf_summarizer.domain.entities.chunk import Chunk


class VectorStore(ABC):
    """Port for storing and retrieving document chunks by similarity."""

    @abstractmethod
    def add(
        self,
        chunks: list[Chunk],
        embeddings: list[list[float]],
    ) -> None:
        """Store chunks with their embeddings."""
        raise NotImplementedError

    @abstractmethod
    def search(
        self,
        document_id: UUID,
        query_embedding: list[float],
        top_k: int = 5,
    ) -> list[Chunk]:
        """Return similar chunks belonging to one document."""
        raise NotImplementedError
