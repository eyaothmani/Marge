# tests/unit/application/test_document_repository.py


import pytest

from pdf_summarizer.application.ports.document_repository import DocumentRepository


def test_document_repository_is_abstract() -> None:
    with pytest.raises(TypeError):
        DocumentRepository()
