# src/pdf_summarizer/application/ports/document_repository.py

from abc import ABC, abstractmethod
from uuid import UUID

from pdf_summarizer.domain.entities.document import Document


class DocumentRepository(ABC):
    """Port used by application use cases to persist documents."""

    @abstractmethod
    def save(self, document: Document) -> None:
        """Persist a document."""
        raise NotImplementedError

    @abstractmethod
    def get_by_id(self, document_id: UUID) -> Document | None:
        """Retrieve a document by its identifier."""
        raise NotImplementedError

    @abstractmethod
    def list_all(self) -> list[Document]:
        """Return every document, most recent first."""
        raise NotImplementedError

    @abstractmethod
    def delete(self, document_id: UUID) -> None:
        """Delete a document by its identifier."""
        raise NotImplementedError
