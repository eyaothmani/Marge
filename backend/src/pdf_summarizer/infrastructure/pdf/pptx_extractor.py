# src/pdf_summarizer/infrastructure/pdf/pptx_extractor.py

from collections.abc import Iterable, Iterator
from pathlib import Path
from typing import Any
from uuid import UUID, uuid4

from pptx import Presentation

from pdf_summarizer.application.ports.pdf_extractor import PdfExtractor
from pdf_summarizer.domain.entities.chunk import Chunk


class PptxExtractor(PdfExtractor):
    """Extract the text of a presentation: one chunk per slide, speaker notes included."""

    def extract(self, file_path: str, document_id: UUID) -> list[Chunk]:
        presentation = Presentation(str(Path(file_path)))
        chunks: list[Chunk] = []

        for number, slide in enumerate(presentation.slides, start=1):
            texts = list(_shape_texts(slide.shapes))

            if slide.has_notes_slide and slide.notes_slide.notes_text_frame is not None:
                texts.append(slide.notes_slide.notes_text_frame.text)

            content = "\n".join(text.strip() for text in texts if text.strip())

            if content:
                chunks.append(
                    Chunk(
                        id=uuid4(),
                        document_id=document_id,
                        content=content,
                        page_number=number,
                        chunk_index=len(chunks),
                    )
                )

        return chunks


def _shape_texts(shapes: Iterable[Any]) -> Iterator[str]:
    for shape in shapes:
        if hasattr(shape, "shapes"):
            yield from _shape_texts(shape.shapes)
        elif shape.has_text_frame:
            yield shape.text_frame.text
        elif getattr(shape, "has_table", False):
            for row in shape.table.rows:
                yield " | ".join(cell.text for cell in row.cells)
