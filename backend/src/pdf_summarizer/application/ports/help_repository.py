# src/pdf_summarizer/application/ports/help_repository.py

from abc import ABC, abstractmethod
from uuid import UUID

from pdf_summarizer.domain.entities.help import Help
from pdf_summarizer.domain.value_objects.document_language import DocumentLanguage


class HelpRepository(ABC):
    """Port for keeping the explanations given again to the student."""

    @abstractmethod
    def add(self, document_id: UUID, language: DocumentLanguage, item: Help) -> None:
        raise NotImplementedError

    @abstractmethod
    def list_all(self, document_id: UUID, language: DocumentLanguage) -> list[Help]:
        """Oldest first."""
        raise NotImplementedError

    @abstractmethod
    def replace(self, document_id: UUID, language: DocumentLanguage, item: Help) -> None:
        """Replace the saved explanation that has the same number."""
        raise NotImplementedError
