# src/pdf_summarizer/infrastructure/rag/simple_rag_service.py

from uuid import UUID

from pdf_summarizer.application.ports.embedding_service import (
    EmbeddingService,
)
from pdf_summarizer.application.ports.rag_service import RAGService
from pdf_summarizer.application.ports.text_generator import TextGenerator
from pdf_summarizer.application.ports.vector_store import VectorStore
from pdf_summarizer.domain.entities.rag_response import RAGResponse


class SimpleRAGService(RAGService):
    """Retrieve document context and generate an answer."""

    def __init__(
        self,
        embedding_service: EmbeddingService,
        vector_store: VectorStore,
        text_generator: TextGenerator,
    ) -> None:
        self._embedding_service = embedding_service
        self._vector_store = vector_store
        self._text_generator = text_generator

    def answer(
        self,
        document_id: UUID,
        question: str,
        top_k: int = 5,
    ) -> RAGResponse:
        if not isinstance(question, str):
            raise TypeError("Question must be a string.")

        question = question.strip()

        if not question:
            raise ValueError("Question cannot be empty.")

        if top_k <= 0:
            raise ValueError("top_k must be greater than 0.")

        query_embedding = self._embedding_service.encode([question])[0]

        chunks = self._vector_store.search(
            document_id=document_id,
            query_embedding=query_embedding,
            top_k=top_k,
        )

        if not chunks:
            return RAGResponse(
                answer="No relevant information was found.",
                sources=(),
            )

        context = "\n\n".join(f"[Page {chunk.page_number}]\n{chunk.content}" for chunk in chunks)

        prompt = self._build_prompt(
            question=question,
            context=context,
        )

        answer = self._text_generator.generate(prompt)

        if not answer.strip():
            raise RuntimeError("Text generator returned an empty answer.")

        return RAGResponse(
            answer=answer.strip(),
            sources=tuple(chunks),
        )

    def _build_prompt(
        self,
        question: str,
        context: str,
    ) -> str:
        return (
            "You help a student understand their course.\n"
            "Answer the question using only the provided context.\n"
            "Answer in the language of the question, in clear and simple words.\n"
            "Mention the pages you rely on, for example (p. 3).\n"
            "Write plain text: no Markdown and no LaTeX.\n"
            "Do not invent information.\n"
            "If the answer is not contained in the context, "
            "say that the information is not available "
            "in the document.\n\n"
            f"Context:\n{context}\n\n"
            f"Question:\n{question}\n\n"
            "Answer:"
        )
