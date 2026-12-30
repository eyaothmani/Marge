# src/pdf_summarizer/application/ports/course_generator.py

from abc import ABC, abstractmethod

from pdf_summarizer.domain.entities.chunk import Chunk
from pdf_summarizer.domain.entities.course import Course, CourseSection, QuizQuestion
from pdf_summarizer.domain.entities.feedback import Feedback
from pdf_summarizer.domain.entities.help import HelpKind
from pdf_summarizer.domain.value_objects.document_language import DocumentLanguage


class CourseGenerator(ABC):
    """Port for turning the pages of a document into a course explained step by step."""

    @abstractmethod
    def generate(
        self,
        pages: list[Chunk],
        page_count: int,
        language: DocumentLanguage,
    ) -> Course:
        raise NotImplementedError

    @abstractmethod
    def explain_again(
        self,
        section: CourseSection,
        pages: list[Chunk],
        previous: list[CourseSection],
        kind: HelpKind,
        difficulty: str,
        language: DocumentLanguage,
    ) -> CourseSection:
        """Explain a section differently from `section` and from every `previous` attempt."""
        raise NotImplementedError

    @abstractmethod
    def write_quiz(self, course: Course, language: DocumentLanguage) -> tuple[QuizQuestion, ...]:
        raise NotImplementedError

    @abstractmethod
    def write_script(
        self, sections: list[CourseSection], language: DocumentLanguage
    ) -> list[CourseSection]:
        """Return the same sections with the introduction and the beats of their video."""
        raise NotImplementedError

    @abstractmethod
    def write_speech(self, text: str, language: DocumentLanguage) -> str:
        """Turn a written lesson into what a teacher would say, ready for the voice."""
        raise NotImplementedError

    @abstractmethod
    def prepare_derja_voice(self, texts: list[str]) -> list[str]:
        """Rewrite Derja in Arabic letters, without changing the words.

        French and English words stay as they are, tagged: [fr:la tension], [en:process].
        """
        raise NotImplementedError

    @abstractmethod
    def check_explanation(
        self,
        section: CourseSection,
        text: str,
        audio: bytes | None,
        language: DocumentLanguage,
    ) -> Feedback:
        """Compare what a student wrote, or said in an MP3, with the lesson."""
        raise NotImplementedError
