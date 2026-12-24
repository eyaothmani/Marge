# src/pdf_summarizer/infrastructure/vector_store/faiss_vector_store.py

from collections import defaultdict
from uuid import UUID

import faiss
import numpy as np

from pdf_summarizer.application.ports.vector_store import VectorStore
from pdf_summarizer.domain.entities.chunk import Chunk


class FAISSVectorStore(VectorStore):
    """In-memory FAISS store isolated by document."""

    def __init__(self, dimension: int) -> None:
        if dimension <= 0:
            raise ValueError("Vector dimension must be greater than 0.")

        self._dimension = dimension
        self._indices: dict[UUID, faiss.IndexFlatIP] = defaultdict(
            lambda: faiss.IndexFlatIP(self._dimension)
        )
        self._chunks: dict[UUID, list[Chunk]] = defaultdict(list)

    def add(
        self,
        chunks: list[Chunk],
        embeddings: list[list[float]],
    ) -> None:
        if len(chunks) != len(embeddings):
            raise ValueError("Number of chunks must match number of embeddings.")

        if not chunks:
            return

        vectors = np.asarray(
            embeddings,
            dtype=np.float32,
        )

        if vectors.ndim != 2 or vectors.shape[1] != self._dimension:
            raise ValueError("Invalid embedding dimensions.")

        faiss.normalize_L2(vectors)

        document_ids = {chunk.document_id for chunk in chunks}

        if len(document_ids) != 1:
            raise ValueError("All chunks must belong to the same document.")

        document_id = chunks[0].document_id

        self._indices[document_id].add(vectors)
        self._chunks[document_id].extend(chunks)

    def search(
        self,
        document_id: UUID,
        query_embedding: list[float],
        top_k: int = 5,
    ) -> list[Chunk]:
        if not query_embedding:
            raise ValueError("Query embedding cannot be empty.")

        if top_k <= 0:
            raise ValueError("top_k must be greater than 0.")

        if len(query_embedding) != self._dimension:
            raise ValueError("Invalid query embedding dimension.")

        if document_id not in self._indices:
            return []

        query = np.asarray(
            [query_embedding],
            dtype=np.float32,
        )

        faiss.normalize_L2(query)

        chunks = self._chunks[document_id]
        limit = min(top_k, len(chunks))

        if limit == 0:
            return []

        _, indices = self._indices[document_id].search(
            query,
            limit,
        )

        return [chunks[index] for index in indices[0] if index != -1]
