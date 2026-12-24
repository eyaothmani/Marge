# backend/src/pdf_summarizer/application/use_cases/ask_document.py

from uuid import UUID

from pdf_summarizer.application.ports.rag_service import RAGService
from pdf_summarizer.application.use_cases.ensure_document_indexed import (
    EnsureDocumentIndexed,
)
from pdf_summarizer.domain.entities.rag_response import RAGResponse


class AskDocument:
    """Answer a question using the indexed document."""

    def __init__(
        self,
        rag_service: RAGService,
        ensure_indexed: EnsureDocumentIndexed | None = None,
    ) -> None:
        self._rag_service = rag_service
        self._ensure_indexed = ensure_indexed

    def execute(
        self,
        document_id: UUID,
        question: str,
        top_k: int = 5,
    ) -> RAGResponse:
        if self._ensure_indexed is not None:
            self._ensure_indexed.execute(document_id)

        return self._rag_service.answer(
            document_id=document_id,
            question=question,
            top_k=top_k,
        )
