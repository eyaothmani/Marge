# src/pdf_summarizer/domain/services/document_validator.py

from pdf_summarizer.domain.entities.document import Document


class DocumentValidator:
    """Validate business rules related to documents."""

    def validate(self, document: Document) -> None:
        if document.page_count > 10_000:
            raise ValueError("Document exceeds the maximum allowed page count.")
