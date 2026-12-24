# src/pdf_summarizer/domain/entities/rag_response.py

from dataclasses import dataclass

from pdf_summarizer.domain.entities.chunk import Chunk


@dataclass(frozen=True, slots=True)
class RAGResponse:
    answer: str
    sources: tuple[Chunk, ...]
