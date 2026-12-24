# src/pdf_summarizer/infrastructure/embeddings/sentence_transformer_service.py

from __future__ import annotations

from sentence_transformers import SentenceTransformer

from pdf_summarizer.application.ports.embedding_service import EmbeddingService


class SentenceTransformerEmbeddingService(EmbeddingService):
    """Generate embeddings using a local Sentence Transformer model."""

    def __init__(
        self,
        model_name: str = "sentence-transformers/all-MiniLM-L6-v2",
        prefix: str = "",
    ) -> None:
        self._model = SentenceTransformer(model_name)
        self._prefix = prefix

    def with_prefix(self, prefix: str) -> SentenceTransformerEmbeddingService:
        """Share the loaded model with another prefix (E5 separates queries from passages)."""
        service = object.__new__(SentenceTransformerEmbeddingService)
        service._model = self._model
        service._prefix = prefix
        return service

    def encode(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []

        if any(not isinstance(text, str) for text in texts):
            raise TypeError("All texts must be strings.")

        if any(not text.strip() for text in texts):
            raise ValueError("Texts cannot be empty.")

        embeddings = self._model.encode(
            [f"{self._prefix}{text}" for text in texts],
            convert_to_numpy=True,
            normalize_embeddings=True,
        )

        return embeddings.tolist()
