# backend/src/pdf_summarizer/application/use_cases/ensure_document_indexed.py

from collections.abc import Callable
from threading import Lock
from uuid import UUID

from pdf_summarizer.application.ports.document_repository import DocumentRepository
from pdf_summarizer.application.ports.document_storage import DocumentStorage
from pdf_summarizer.application.use_cases.index_document_for_rag import (
    IndexDocumentForRAG,
)
from pdf_summarizer.domain.exceptions import DocumentNotFoundError


class EnsureDocumentIndexed:
    """Index a document once per process, the first time it is needed.

    The vector index lives in memory, so it is rebuilt after a restart. The indexer is
    received as a factory because building it loads the embedding model.
    """

    def __init__(
        self,
        document_repository: DocumentRepository,
        document_storage: DocumentStorage,
        indexer_factory: Callable[[], IndexDocumentForRAG],
    ) -> None:
        self._document_repository = document_repository
        self._document_storage = document_storage
        self._indexer_factory = indexer_factory
        self._indexed: set[UUID] = set()
        self._lock = Lock()

    def execute(self, document_id: UUID) -> None:
        document = self._document_repository.get_by_id(document_id)

        if document is None:
            raise DocumentNotFoundError("Document not found.")

        with self._lock:
            if document_id in self._indexed:
                return

            self._indexer_factory().execute(
                file_path=str(self._document_storage.path_for(document.id, document.filename)),
                document_id=document.id,
            )
            self._indexed.add(document_id)
