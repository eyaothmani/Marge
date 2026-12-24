# tests/integration/test_pdf_to_rag.py

from pathlib import Path
from uuid import uuid4
from zlib import crc32

import fitz

from pdf_summarizer.application.ports.embedding_service import EmbeddingService
from pdf_summarizer.application.ports.text_generator import TextGenerator
from pdf_summarizer.application.use_cases.index_document_for_rag import (
    IndexDocumentForRAG,
)
from pdf_summarizer.infrastructure.nlp.text_chunker import (
    WordTextChunker,
)
from pdf_summarizer.infrastructure.nlp.text_processor import (
    BasicTextProcessor,
)
from pdf_summarizer.infrastructure.pdf.pymupdf_extractor import (
    PyMuPDFExtractor,
)
from pdf_summarizer.infrastructure.rag.simple_rag_service import (
    SimpleRAGService,
)
from pdf_summarizer.infrastructure.vector_store.faiss_vector_store import (
    FAISSVectorStore,
)


class WordEmbedding(EmbeddingService):
    """Count words: enough to retrieve a page, without downloading a model."""

    def encode(self, texts: list[str]) -> list[list[float]]:
        vectors = []
        for text in texts:
            vector = [0.0] * 384
            for word in text.lower().split():
                vector[crc32(word.encode()) % 384] += 1
            vectors.append(vector)
        return vectors


class EchoGenerator(TextGenerator):
    def generate(self, prompt: str) -> str:
        return prompt


def create_test_pdf(path: Path) -> None:
    with fitz.open() as pdf:
        page = pdf.new_page()
        page.insert_text(
            (72, 72),
            "Artificial intelligence allows computers "
            "to perform tasks that normally require "
            "human intelligence. Machine learning is "
            "an important part of artificial intelligence.",
        )
        pdf.save(path)


def test_pdf_to_rag_with_sources(tmp_path: Path) -> None:
    pdf_path = tmp_path / "document.pdf"
    create_test_pdf(pdf_path)

    document_id = uuid4()

    embedding_service = WordEmbedding()

    vector_store = FAISSVectorStore(
        dimension=384,
    )

    indexer = IndexDocumentForRAG(
        pdf_extractor=PyMuPDFExtractor(),
        text_processor=BasicTextProcessor(),
        text_chunker=WordTextChunker(
            chunk_size=50,
            overlap=10,
        ),
        embedding_service=embedding_service,
        vector_store=vector_store,
    )

    chunks = indexer.execute(
        file_path=str(pdf_path),
        document_id=document_id,
    )

    assert chunks
    assert all(chunk.document_id == document_id for chunk in chunks)

    rag_service = SimpleRAGService(
        embedding_service=embedding_service,
        vector_store=vector_store,
        text_generator=EchoGenerator(),
    )

    response = rag_service.answer(
        document_id=document_id,
        question="What is machine learning?",
        top_k=3,
    )

    assert "human intelligence" in response.answer
    assert response.sources
    assert all(source.document_id == document_id for source in response.sources)
    assert all(source.page_number >= 1 for source in response.sources)
