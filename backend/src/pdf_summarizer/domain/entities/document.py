# src/pdf_summarizer/domain/entities/document.py

from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

PDF_CONTENT_TYPE = "application/pdf"
PPTX_CONTENT_TYPE = "application/vnd.openxmlformats-officedocument.presentationml.presentation"
SUPPORTED_CONTENT_TYPES = (PDF_CONTENT_TYPE, PPTX_CONTENT_TYPE)


@dataclass(slots=True)
class Document:
    id: UUID
    filename: str
    content_type: str
    page_count: int
    created_at: datetime

    def __post_init__(self) -> None:
        self._validate_filename()
        self._validate_content_type()
        self._validate_page_count()

    def _validate_filename(self) -> None:
        if not self.filename or not self.filename.strip():
            raise ValueError("Document filename cannot be empty.")

    def _validate_content_type(self) -> None:
        if self.content_type not in SUPPORTED_CONTENT_TYPES:
            raise ValueError("Document must be a PDF or a PPTX.")

    def _validate_page_count(self) -> None:
        if self.page_count < 1:
            raise ValueError("Document must contain at least one page.")
