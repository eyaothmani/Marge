# backend/src/pdf_summarizer/application/use_cases/upload_document.py

from datetime import UTC, datetime
from uuid import uuid4

from pdf_summarizer.application.ports.document_repository import (
    DocumentRepository,
)
from pdf_summarizer.application.ports.document_storage import DocumentStorage
from pdf_summarizer.application.use_cases.index_document_for_rag import (
    IndexDocumentForRAG,
)
from pdf_summarizer.domain.entities.document import Document
from pdf_summarizer.domain.services.document_validator import DocumentValidator


class UploadDocument:
    """Upload and validate a document, then index it when an indexer is provided."""

    def __init__(
        self,
        document_repository: DocumentRepository,
        document_storage: DocumentStorage,
        index_document: IndexDocumentForRAG | None,
        document_validator: DocumentValidator,
    ) -> None:
        self._document_repository = document_repository
        self._document_storage = document_storage
        self._index_document = index_document
        self._document_validator = document_validator

    def execute(
        self,
        filename: str,
        content_type: str,
        content: bytes,
        page_count: int,
    ) -> Document:
        document = Document(
            id=uuid4(),
            filename=filename,
            content_type=content_type,
            page_count=page_count,
            created_at=datetime.now(UTC),
        )

        self._document_validator.validate(document)

        file_path = self._document_storage.save(
            document_id=document.id,
            filename=filename,
            content=content,
        )

        self._document_repository.save(document)

        if self._index_document is not None:
            self._index_document.execute(
                file_path=str(file_path),
                document_id=document.id,
            )

        return document
