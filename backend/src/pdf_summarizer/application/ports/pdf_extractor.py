# src/pdf_summarizer/application/ports/pdf_extractor.py

from abc import ABC, abstractmethod
from uuid import UUID

from pdf_summarizer.domain.entities.chunk import Chunk


class PdfExtractor(ABC):
    """Port for extracting structured text from PDF documents."""

    @abstractmethod
    def extract(
        self,
        file_path: str,
        document_id: UUID,
    ) -> list[Chunk]:
        """Extract PDF content into document chunks."""
        raise NotImplementedError
