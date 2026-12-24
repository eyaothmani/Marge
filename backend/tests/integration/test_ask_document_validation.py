# backend/tests/integration/test_ask_document_validation.py

from unittest.mock import MagicMock
from uuid import uuid4

from fastapi.testclient import TestClient

from apps.api.bootstrap import get_ask_document_use_case
from apps.api.main import create_app


def create_client() -> TestClient:
    app = create_app()

    use_case = MagicMock()

    app.dependency_overrides[get_ask_document_use_case] = lambda: use_case

    return TestClient(app)


def test_ask_rejects_empty_question() -> None:
    client = create_client()

    response = client.post(
        f"/documents/{uuid4()}/ask",
        json={
            "question": "",
            "top_k": 5,
        },
    )

    assert response.status_code == 422


def test_ask_rejects_invalid_top_k() -> None:
    client = create_client()

    response = client.post(
        f"/documents/{uuid4()}/ask",
        json={
            "question": "What is the objective?",
            "top_k": 0,
        },
    )

    assert response.status_code == 422


def test_ask_rejects_too_large_top_k() -> None:
    client = create_client()

    response = client.post(
        f"/documents/{uuid4()}/ask",
        json={
            "question": "What is the objective?",
            "top_k": 21,
        },
    )

    assert response.status_code == 422
