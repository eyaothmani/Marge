# backend/src/pdf_summarizer/application/ports/document_storage.py

from abc import ABC, abstractmethod
from pathlib import Path
from uuid import UUID


class DocumentStorage(ABC):
    """Port for storing uploaded course files."""

    @abstractmethod
    def save(self, document_id: UUID, filename: str, content: bytes) -> Path:
        """Persist a file and return its filesystem path."""
        raise NotImplementedError

    @abstractmethod
    def path_for(self, document_id: UUID, filename: str) -> Path:
        """Return where the file of a document is stored."""
        raise NotImplementedError
