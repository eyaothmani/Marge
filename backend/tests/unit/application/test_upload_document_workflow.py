# tests/unit/application/test_upload_document.py

from pathlib import Path
from unittest.mock import MagicMock
from uuid import UUID

import pytest

from pdf_summarizer.application.use_cases.upload_document import UploadDocument
from pdf_summarizer.domain.entities.document import Document


def create_use_case():
    document_repository = MagicMock()
    document_storage = MagicMock()
    index_document = MagicMock()
    document_validator = MagicMock()

    document_storage.save.return_value = Path("storage/documents/test-document/test-document.pdf")

    use_case = UploadDocument(
        document_repository=document_repository,
        document_storage=document_storage,
        index_document=index_document,
        document_validator=document_validator,
    )

    return (
        use_case,
        document_repository,
        document_storage,
        index_document,
        document_validator,
    )


def test_upload_document_creates_and_saves_document() -> None:
    (
        use_case,
        document_repository,
        document_storage,
        index_document,
        document_validator,
    ) = create_use_case()

    content = b"%PDF-1.7 test content"

    document = use_case.execute(
        filename="test-document.pdf",
        content_type="application/pdf",
        content=content,
        page_count=3,
    )

    assert isinstance(document, Document)
    assert isinstance(document.id, UUID)
    assert document.filename == "test-document.pdf"
    assert document.content_type == "application/pdf"
    assert document.page_count == 3

    document_validator.validate.assert_called_once_with(document)

    document_storage.save.assert_called_once_with(
        document_id=document.id,
        filename="test-document.pdf",
        content=content,
    )

    document_repository.save.assert_called_once_with(document)

    actual_call = index_document.execute.call_args

    assert actual_call is not None
    actual_file_path = Path(actual_call.kwargs["file_path"])

    expected_file_path = Path("storage/documents/test-document/test-document.pdf")

    assert actual_file_path == expected_file_path
    assert actual_call.kwargs["document_id"] == document.id


def test_upload_document_rejects_invalid_document() -> None:
    (
        use_case,
        document_repository,
        document_storage,
        index_document,
        document_validator,
    ) = create_use_case()

    document_validator.validate.side_effect = ValueError("Invalid document")

    with pytest.raises(ValueError, match="Invalid document"):
        use_case.execute(
            filename="invalid.pdf",
            content_type="application/pdf",
            content=b"%PDF-1.7 invalid",
            page_count=2,
        )

    document_validator.validate.assert_called_once()
    document_storage.save.assert_not_called()
    document_repository.save.assert_not_called()
    index_document.execute.assert_not_called()


def test_upload_document_rejects_too_many_pages() -> None:
    (
        use_case,
        document_repository,
        document_storage,
        index_document,
        document_validator,
    ) = create_use_case()

    document_validator.validate.side_effect = ValueError(
        "Document exceeds maximum allowed page count"
    )

    with pytest.raises(
        ValueError,
        match="Document exceeds maximum allowed page count",
    ):
        use_case.execute(
            filename="large.pdf",
            content_type="application/pdf",
            content=b"%PDF-1.7 large",
            page_count=101,
        )

    document_validator.validate.assert_called_once()
    document_storage.save.assert_not_called()
    document_repository.save.assert_not_called()
    index_document.execute.assert_not_called()
