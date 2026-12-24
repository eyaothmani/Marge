# tests/unit/infrastructure/test_simple_rag_service.py

from unittest.mock import MagicMock
from uuid import uuid4

import pytest

from pdf_summarizer.domain.entities.chunk import Chunk
from pdf_summarizer.infrastructure.rag.simple_rag_service import (
    SimpleRAGService,
)


@pytest.fixture
def document_id():
    return uuid4()


@pytest.fixture
def chunk(document_id) -> Chunk:
    return Chunk(
        id=uuid4(),
        document_id=document_id,
        content="Machine learning is a method for analyzing data.",
        page_number=3,
        chunk_index=0,
    )


@pytest.fixture
def dependencies() -> tuple[MagicMock, MagicMock, MagicMock]:
    embedding_service = MagicMock()
    vector_store = MagicMock()
    text_generator = MagicMock()

    return embedding_service, vector_store, text_generator


def test_answer_returns_sources(
    document_id,
    chunk: Chunk,
    dependencies: tuple[MagicMock, MagicMock, MagicMock],
) -> None:
    embedding_service, vector_store, text_generator = dependencies

    embedding_service.encode.return_value = [[0.1, 0.2, 0.3]]

    vector_store.search.return_value = [chunk]

    text_generator.generate.return_value = "Machine learning analyzes data."

    rag = SimpleRAGService(
        embedding_service=embedding_service,
        vector_store=vector_store,
        text_generator=text_generator,
    )

    result = rag.answer(
        document_id=document_id,
        question="What is machine learning?",
        top_k=3,
    )

    assert result.answer == "Machine learning analyzes data."
    assert len(result.sources) == 1
    assert result.sources[0].page_number == 3
    assert result.sources[0].document_id == document_id

    embedding_service.encode.assert_called_once_with(["What is machine learning?"])

    vector_store.search.assert_called_once_with(
        document_id=document_id,
        query_embedding=[0.1, 0.2, 0.3],
        top_k=3,
    )


def test_answer_returns_no_information_when_no_chunks_are_found(
    document_id,
    dependencies: tuple[MagicMock, MagicMock, MagicMock],
) -> None:
    embedding_service, vector_store, text_generator = dependencies

    embedding_service.encode.return_value = [[0.1, 0.2, 0.3]]

    vector_store.search.return_value = []

    rag = SimpleRAGService(
        embedding_service=embedding_service,
        vector_store=vector_store,
        text_generator=text_generator,
    )

    result = rag.answer(
        document_id=document_id,
        question="What is machine learning?",
    )

    assert result.answer == "No relevant information was found."
    assert result.sources == ()

    text_generator.generate.assert_not_called()


def test_answer_rejects_empty_question(
    document_id,
    dependencies: tuple[MagicMock, MagicMock, MagicMock],
) -> None:
    embedding_service, vector_store, text_generator = dependencies

    rag = SimpleRAGService(
        embedding_service=embedding_service,
        vector_store=vector_store,
        text_generator=text_generator,
    )

    with pytest.raises(
        ValueError,
        match="Question cannot be empty",
    ):
        rag.answer(
            document_id=document_id,
            question="   ",
        )


def test_answer_rejects_non_string_question(
    document_id,
    dependencies: tuple[MagicMock, MagicMock, MagicMock],
) -> None:
    embedding_service, vector_store, text_generator = dependencies

    rag = SimpleRAGService(
        embedding_service=embedding_service,
        vector_store=vector_store,
        text_generator=text_generator,
    )

    with pytest.raises(
        TypeError,
        match="Question must be a string",
    ):
        rag.answer(
            document_id=document_id,
            question=None,
        )


def test_answer_rejects_invalid_top_k(
    document_id,
    dependencies: tuple[MagicMock, MagicMock, MagicMock],
) -> None:
    embedding_service, vector_store, text_generator = dependencies

    rag = SimpleRAGService(
        embedding_service=embedding_service,
        vector_store=vector_store,
        text_generator=text_generator,
    )

    with pytest.raises(
        ValueError,
        match="top_k must be greater than 0",
    ):
        rag.answer(
            document_id=document_id,
            question="What is machine learning?",
            top_k=0,
        )


def test_answer_rejects_empty_generated_answer(
    document_id,
    chunk: Chunk,
    dependencies: tuple[MagicMock, MagicMock, MagicMock],
) -> None:
    embedding_service, vector_store, text_generator = dependencies

    embedding_service.encode.return_value = [[0.1, 0.2, 0.3]]

    vector_store.search.return_value = [chunk]
    text_generator.generate.return_value = "   "

    rag = SimpleRAGService(
        embedding_service=embedding_service,
        vector_store=vector_store,
        text_generator=text_generator,
    )

    with pytest.raises(
        RuntimeError,
        match="Text generator returned an empty answer",
    ):
        rag.answer(
            document_id=document_id,
            question="What is machine learning?",
        )


def test_answer_includes_sources_in_generated_prompt(
    document_id,
    chunk: Chunk,
    dependencies: tuple[MagicMock, MagicMock, MagicMock],
) -> None:
    embedding_service, vector_store, text_generator = dependencies

    embedding_service.encode.return_value = [[0.1, 0.2, 0.3]]

    vector_store.search.return_value = [chunk]
    text_generator.generate.return_value = "Generated answer."

    rag = SimpleRAGService(
        embedding_service=embedding_service,
        vector_store=vector_store,
        text_generator=text_generator,
    )

    rag.answer(
        document_id=document_id,
        question="What is machine learning?",
    )

    prompt = text_generator.generate.call_args.args[0]

    assert "[Page 3]" in prompt
    assert chunk.content in prompt
    assert "What is machine learning?" in prompt
