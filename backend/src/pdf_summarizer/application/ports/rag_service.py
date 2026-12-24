# src/pdf_summarizer/application/ports/rag_service.py

from abc import ABC, abstractmethod
from uuid import UUID

from pdf_summarizer.domain.entities.rag_response import RAGResponse


class RAGService(ABC):
    """Port for retrieval-augmented generation."""

    @abstractmethod
    def answer(
        self,
        document_id: UUID,
        question: str,
        top_k: int = 5,
    ) -> RAGResponse:
        """Answer a question using retrieved document context."""
        raise NotImplementedError
