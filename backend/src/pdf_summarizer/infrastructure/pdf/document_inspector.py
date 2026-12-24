# src/pdf_summarizer/infrastructure/pdf/document_inspector.py

from dataclasses import dataclass
from io import BytesIO
from pathlib import Path

import fitz
from pptx import Presentation

from pdf_summarizer.domain.entities.document import PDF_CONTENT_TYPE, PPTX_CONTENT_TYPE

CONTENT_TYPES = {".pdf": PDF_CONTENT_TYPE, ".pptx": PPTX_CONTENT_TYPE}


@dataclass(frozen=True, slots=True)
class DocumentInfo:
    content_type: str
    page_count: int
    has_text: bool


def inspect_document(filename: str, content: bytes) -> DocumentInfo:
    """Read type, length and presence of text. Raises ValueError on an unreadable file."""
    content_type = CONTENT_TYPES.get(Path(filename).suffix.lower())

    if content_type is None:
        raise ValueError("Unsupported file type.")

    try:
        if content_type == PDF_CONTENT_TYPE:
            with fitz.open(stream=content, filetype="pdf") as pdf:
                page_count = len(pdf)
                has_text = any(page.get_text("text").strip() for page in pdf)
        else:
            slides = Presentation(BytesIO(content)).slides
            page_count = len(slides)
            has_text = page_count > 0
    except Exception as exc:
        raise ValueError("Unreadable file.") from exc

    if page_count < 1:
        raise ValueError("Empty document.")

    return DocumentInfo(content_type, page_count, has_text)
