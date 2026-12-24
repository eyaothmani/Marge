# tests/unit/application/test_index_document_for_rag.py

from unittest.mock import MagicMock
from uuid import uuid4

from pdf_summarizer.application.use_cases.index_document_for_rag import (
    IndexDocumentForRAG,
)
from pdf_summarizer.domain.entities.chunk import Chunk


def test_index_document_for_rag() -> None:
    document_id = uuid4()

    extracted_chunk = Chunk(
        id=uuid4(),
        document_id=document_id,
        content="This is extracted PDF content.",
        page_number=2,
        chunk_index=0,
    )

    pdf_extractor = MagicMock()
    pdf_extractor.extract.return_value = [extracted_chunk]

    text_processor = MagicMock()
    text_processor.process.return_value = "This is cleaned PDF content."

    text_chunker = MagicMock()
    text_chunker.chunk.return_value = ["This is cleaned PDF content."]

    embedding_service = MagicMock()
    embedding_service.encode.return_value = [[0.1, 0.2, 0.3]]

    vector_store = MagicMock()

    use_case = IndexDocumentForRAG(
        pdf_extractor=pdf_extractor,
        text_processor=text_processor,
        text_chunker=text_chunker,
        embedding_service=embedding_service,
        vector_store=vector_store,
    )

    result = use_case.execute(
        file_path="document.pdf",
        document_id=document_id,
    )

    assert len(result) == 1
    assert result[0].content == "This is cleaned PDF content."
    assert result[0].page_number == 2
    assert result[0].document_id == document_id

    vector_store.add.assert_called_once_with(
        chunks=result,
        embeddings=[[0.1, 0.2, 0.3]],
    )
