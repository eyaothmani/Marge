# src/pdf_summarizer/infrastructure/pdf/pymupdf_extractor.py

from pathlib import Path
from uuid import UUID, uuid4

import fitz

from pdf_summarizer.application.ports.pdf_extractor import PdfExtractor
from pdf_summarizer.domain.entities.chunk import Chunk


class PyMuPDFExtractor(PdfExtractor):
    """Extract PDF text page by page using PyMuPDF."""

    def extract(
        self,
        file_path: str,
        document_id: UUID,
    ) -> list[Chunk]:
        path = Path(file_path)

        if not path.is_file():
            raise FileNotFoundError(f"PDF file not found: {path}")

        if path.suffix.lower() != ".pdf":
            raise ValueError("File must have a .pdf extension.")

        chunks: list[Chunk] = []

        with fitz.open(path) as document:
            for page_number, page in enumerate(document, start=1):
                text = page.get_text("text").strip()

                if not text:
                    continue

                chunks.append(
                    Chunk(
                        id=uuid4(),
                        document_id=document_id,
                        content=text,
                        page_number=page_number,
                        chunk_index=len(chunks),
                    )
                )

        return chunks
