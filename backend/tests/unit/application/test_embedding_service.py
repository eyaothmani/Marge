# tests/unit/application/test_embedding_service.py

import pytest

from pdf_summarizer.application.ports.embedding_service import EmbeddingService


def test_embedding_service_is_abstract() -> None:
    with pytest.raises(TypeError):
        EmbeddingService()
