# src/pdf_summarizer/application/ports/course_repository.py

from abc import ABC, abstractmethod
from collections.abc import Callable
from uuid import UUID

from pdf_summarizer.domain.entities.course import Course
from pdf_summarizer.domain.value_objects.document_language import DocumentLanguage


class CourseRepository(ABC):
    """Port for keeping generated courses, so that each one is only generated once."""

    @abstractmethod
    def save(self, document_id: UUID, language: DocumentLanguage, course: Course) -> None:
        raise NotImplementedError

    @abstractmethod
    def get(self, document_id: UUID, language: DocumentLanguage) -> Course | None:
        raise NotImplementedError

    @abstractmethod
    def update(
        self,
        document_id: UUID,
        language: DocumentLanguage,
        change: Callable[[Course], Course],
    ) -> Course:
        """Change a saved course without losing another change made at the same time."""
        raise NotImplementedError
