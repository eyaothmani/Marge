# tests/unit/infrastructure/test_sentence_transformer_service.py

from unittest.mock import MagicMock, patch

import pytest

from pdf_summarizer.infrastructure.embeddings.sentence_transformer_service import (
    SentenceTransformerEmbeddingService,
)


@pytest.fixture
def mock_model() -> MagicMock:
    model = MagicMock()
    model.encode.return_value.tolist.return_value = [
        [0.1, 0.2],
        [0.3, 0.4],
    ]
    return model


@pytest.fixture
def embedding_service(mock_model: MagicMock) -> SentenceTransformerEmbeddingService:
    with patch(
        "pdf_summarizer.infrastructure.embeddings.sentence_transformer_service.SentenceTransformer",
        return_value=mock_model,
    ):
        service = SentenceTransformerEmbeddingService()

    return service


def test_encode_returns_embeddings(
    embedding_service: SentenceTransformerEmbeddingService,
) -> None:
    result = embedding_service.encode(
        [
            "Machine learning is a branch of artificial intelligence.",
            "Natural language processing works with text.",
        ]
    )

    assert result == [
        [0.1, 0.2],
        [0.3, 0.4],
    ]


def test_encode_returns_empty_list(
    embedding_service: SentenceTransformerEmbeddingService,
) -> None:
    assert embedding_service.encode([]) == []


def test_encode_rejects_non_string(
    embedding_service: SentenceTransformerEmbeddingService,
) -> None:
    with pytest.raises(TypeError, match="All texts must be strings"):
        embedding_service.encode(["valid text", None])


def test_encode_rejects_empty_text(
    embedding_service: SentenceTransformerEmbeddingService,
) -> None:
    with pytest.raises(ValueError, match="Texts cannot be empty"):
        embedding_service.encode(["valid text", "   "])
