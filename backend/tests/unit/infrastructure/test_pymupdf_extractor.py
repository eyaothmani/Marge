# tests/unit/infrastructure/test_pymupdf_extractor.py

from uuid import uuid4

import fitz
import pytest

from pdf_summarizer.infrastructure.pdf.pymupdf_extractor import (
    PyMuPDFExtractor,
)


def test_extract_rejects_missing_file() -> None:
    extractor = PyMuPDFExtractor()

    with pytest.raises(FileNotFoundError, match="PDF file not found"):
        extractor.extract(
            file_path="does-not-exist.pdf",
            document_id=uuid4(),
        )


def test_extract_rejects_non_pdf_file(tmp_path) -> None:
    file_path = tmp_path / "document.txt"
    file_path.write_text("Some text", encoding="utf-8")

    extractor = PyMuPDFExtractor()

    with pytest.raises(ValueError, match="must have a .pdf extension"):
        extractor.extract(
            file_path=str(file_path),
            document_id=uuid4(),
        )


def test_extracts_text_and_preserves_document_id(tmp_path) -> None:
    file_path = tmp_path / "document.pdf"
    document_id = uuid4()

    with fitz.open() as pdf:
        page = pdf.new_page()
        page.insert_text((72, 72), "This is the first page.")
        pdf.save(file_path)

    extractor = PyMuPDFExtractor()

    chunks = extractor.extract(
        file_path=str(file_path),
        document_id=document_id,
    )

    assert len(chunks) == 1
    assert chunks[0].document_id == document_id
    assert chunks[0].page_number == 1
    assert chunks[0].chunk_index == 0
    assert "This is the first page." in chunks[0].content
