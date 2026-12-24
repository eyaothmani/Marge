# tests/unit/infrastructure/test_faiss_vector_store.py

from uuid import uuid4

from pdf_summarizer.domain.entities.chunk import Chunk
from pdf_summarizer.infrastructure.vector_store.faiss_vector_store import (
    FAISSVectorStore,
)


def create_chunk(document_id, page_number, index) -> Chunk:
    return Chunk(
        id=uuid4(),
        document_id=document_id,
        content=f"Chunk {index}",
        page_number=page_number,
        chunk_index=index,
    )


def test_search_is_limited_to_document() -> None:
    document_a = uuid4()
    document_b = uuid4()

    chunk_a = create_chunk(document_a, 1, 0)
    chunk_b = create_chunk(document_b, 1, 0)

    store = FAISSVectorStore(dimension=3)

    store.add(
        [chunk_a],
        [[1.0, 0.0, 0.0]],
    )

    store.add(
        [chunk_b],
        [[1.0, 0.0, 0.0]],
    )

    result = store.search(
        document_id=document_a,
        query_embedding=[1.0, 0.0, 0.0],
        top_k=5,
    )

    assert len(result) == 1
    assert result[0].document_id == document_a
