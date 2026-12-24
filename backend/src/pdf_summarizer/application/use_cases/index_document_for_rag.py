# src/pdf_summarizer/application/use_cases/index_document_for_rag.py

from uuid import UUID

from pdf_summarizer.application.ports.embedding_service import (
    EmbeddingService,
)
from pdf_summarizer.application.ports.pdf_extractor import PdfExtractor
from pdf_summarizer.application.ports.text_chunker import TextChunker
from pdf_summarizer.application.ports.text_processor import TextProcessor
from pdf_summarizer.application.ports.vector_store import VectorStore
from pdf_summarizer.domain.entities.chunk import Chunk


class IndexDocumentForRAG:
    """Prepare a PDF document and index it for RAG."""

    def __init__(
        self,
        pdf_extractor: PdfExtractor,
        text_processor: TextProcessor,
        text_chunker: TextChunker,
        embedding_service: EmbeddingService,
        vector_store: VectorStore,
    ) -> None:
        self._pdf_extractor = pdf_extractor
        self._text_processor = text_processor
        self._text_chunker = text_chunker
        self._embedding_service = embedding_service
        self._vector_store = vector_store

    def execute(
        self,
        file_path: str,
        document_id: UUID,
    ) -> list[Chunk]:
        pages = self._pdf_extractor.extract(
            file_path=file_path,
            document_id=document_id,
        )

        chunks: list[Chunk] = []

        for page in pages:
            cleaned_text = self._text_processor.process(page.content)

            texts = self._text_chunker.chunk(cleaned_text)

            for index, content in enumerate(texts):
                chunks.append(
                    Chunk(
                        id=page.id,
                        document_id=document_id,
                        content=content,
                        page_number=page.page_number,
                        chunk_index=index,
                    )
                )

        if not chunks:
            return []

        embeddings = self._embedding_service.encode([chunk.content for chunk in chunks])

        self._vector_store.add(
            chunks=chunks,
            embeddings=embeddings,
        )

        return chunks
