# backend/tests/integration/test_upload_document_endpoint.py

from unittest.mock import MagicMock
from uuid import uuid4

import fitz
from fastapi.testclient import TestClient

from apps.api.bootstrap import get_upload_document_use_case
from apps.api.main import create_app
from pdf_summarizer.domain.entities.document import Document


def create_client() -> tuple[TestClient, MagicMock]:
    app = create_app()

    use_case = MagicMock()

    app.dependency_overrides[get_upload_document_use_case] = lambda: use_case

    client = TestClient(app)

    return client, use_case


def create_test_pdf() -> bytes:
    pdf = fitz.open()

    page = pdf.new_page()
    page.insert_text((72, 72), "Integration test PDF")

    content = pdf.tobytes()

    pdf.close()

    return content


def test_upload_pdf_returns_created_document() -> None:
    client, use_case = create_client()

    document = Document(
        id=uuid4(),
        filename="document.pdf",
        content_type="application/pdf",
        page_count=3,
        created_at=__import__("datetime").datetime.now(__import__("datetime").timezone.utc),
    )

    use_case.execute.return_value = document

    response = client.post(
        "/documents/upload",
        files={
            "file": (
                "document.pdf",
                create_test_pdf(),
                "application/pdf",
            )
        },
    )

    assert response.status_code == 201

    data = response.json()

    assert data["id"] == str(document.id)
    assert data["filename"] == "document.pdf"
    assert data["content_type"] == "application/pdf"
    assert data["page_count"] == 3
