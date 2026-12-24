# src/pdf_summarizer/domain/entities/chunk.py

from dataclasses import dataclass
from uuid import UUID


@dataclass(frozen=True, slots=True)
class Chunk:
    id: UUID
    document_id: UUID
    content: str
    page_number: int
    chunk_index: int

    def __post_init__(self) -> None:
        if not self.content.strip():
            raise ValueError("Chunk content cannot be empty.")

        if self.page_number < 1:
            raise ValueError("Page number must be greater than 0.")

        if self.chunk_index < 0:
            raise ValueError("Chunk index cannot be negative.")
