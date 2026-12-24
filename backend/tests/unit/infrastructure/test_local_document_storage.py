# backend/tests/unit/infrastructure/test_local_document_storage.py

from uuid import uuid4

import pytest

from pdf_summarizer.infrastructure.persistence.local_document_storage import (
    LocalDocumentStorage,
)


def test_save_pdf(tmp_path) -> None:
    storage = LocalDocumentStorage(str(tmp_path))
    document_id = uuid4()

    path = storage.save(
        document_id=document_id,
        filename="document.pdf",
        content=b"%PDF-test-content",
    )

    assert path.exists()
    assert path.name == "document.pdf"
    assert path.read_bytes() == b"%PDF-test-content"


def test_save_rejects_empty_filename(tmp_path) -> None:
    storage = LocalDocumentStorage(str(tmp_path))

    with pytest.raises(ValueError, match="Filename cannot be empty"):
        storage.save(
            document_id=uuid4(),
            filename="",
            content=b"content",
        )


def test_save_rejects_empty_content(tmp_path) -> None:
    storage = LocalDocumentStorage(str(tmp_path))

    with pytest.raises(ValueError, match="File content cannot be empty"):
        storage.save(
            document_id=uuid4(),
            filename="document.pdf",
            content=b"",
        )


def test_save_rejects_non_pdf(tmp_path) -> None:
    storage = LocalDocumentStorage(str(tmp_path))

    with pytest.raises(ValueError, match="File must be a PDF"):
        storage.save(
            document_id=uuid4(),
            filename="document.txt",
            content=b"content",
        )
