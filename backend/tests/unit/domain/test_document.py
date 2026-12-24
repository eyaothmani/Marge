# tests/unit/domain/test_document.py

from datetime import datetime
from uuid import uuid4

import pytest

from pdf_summarizer.domain.entities.document import Document


def test_create_valid_document() -> None:
    document = Document(
        id=uuid4(),
        filename="document.pdf",
        content_type="application/pdf",
        page_count=10,
        created_at=datetime.now(),
    )

    assert document.filename == "document.pdf"
    assert document.content_type == "application/pdf"
    assert document.page_count == 10


def test_document_rejects_empty_filename() -> None:
    with pytest.raises(ValueError, match="filename cannot be empty"):
        Document(
            id=uuid4(),
            filename="",
            content_type="application/pdf",
            page_count=10,
            created_at=datetime.now(),
        )


def test_document_rejects_non_pdf() -> None:
    with pytest.raises(ValueError, match="must be a PDF"):
        Document(
            id=uuid4(),
            filename="document.txt",
            content_type="text/plain",
            page_count=10,
            created_at=datetime.now(),
        )


def test_document_rejects_invalid_page_count() -> None:
    with pytest.raises(ValueError, match="at least one page"):
        Document(
            id=uuid4(),
            filename="document.pdf",
            content_type="application/pdf",
            page_count=0,
            created_at=datetime.now(),
        )
