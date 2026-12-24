# src/pdf_summarizer/infrastructure/pdf/document_extractor.py

from pathlib import Path
from uuid import UUID

from pdf_summarizer.application.ports.pdf_extractor import PdfExtractor
from pdf_summarizer.domain.entities.chunk import Chunk


class DocumentExtractor(PdfExtractor):
    """Choose the extractor that matches the file extension."""

    def __init__(self, extractors: dict[str, PdfExtractor]) -> None:
        self._extractors = extractors

    def extract(self, file_path: str, document_id: UUID) -> list[Chunk]:
        suffix = Path(file_path).suffix.lower()

        if suffix not in self._extractors:
            raise ValueError(f"Unsupported file type: {suffix}")

        return self._extractors[suffix].extract(file_path=file_path, document_id=document_id)
