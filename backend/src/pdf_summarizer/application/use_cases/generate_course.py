# src/pdf_summarizer/application/use_cases/generate_course.py

from dataclasses import replace
from threading import Lock
from uuid import UUID

from pdf_summarizer.application.ports.course_generator import CourseGenerator
from pdf_summarizer.application.ports.course_repository import CourseRepository
from pdf_summarizer.application.ports.document_repository import DocumentRepository
from pdf_summarizer.application.ports.document_storage import DocumentStorage
from pdf_summarizer.application.ports.pdf_extractor import PdfExtractor
from pdf_summarizer.domain.entities.course import Course, QuizQuestion
from pdf_summarizer.domain.exceptions import DocumentNotFoundError
from pdf_summarizer.domain.value_objects.document_language import DocumentLanguage


class GenerateCourse:
    """Return the explained course of a document, generating it on first demand."""

    def __init__(
        self,
        document_repository: DocumentRepository,
        document_storage: DocumentStorage,
        extractor: PdfExtractor,
        course_repository: CourseRepository,
        course_generator: CourseGenerator,
        quiz_writer: CourseGenerator,
    ) -> None:
        self._document_repository = document_repository
        self._document_storage = document_storage
        self._extractor = extractor
        self._course_repository = course_repository
        self._course_generator = course_generator
        self._quiz_writer = quiz_writer
        self._lock = Lock()
        self._quiz_lock = Lock()

    def find(self, document_id: UUID, language: DocumentLanguage) -> Course | None:
        return self._course_repository.get(document_id, language)

    def execute(self, document_id: UUID, language: DocumentLanguage) -> Course:
        document = self._document_repository.get_by_id(document_id)

        if document is None:
            raise DocumentNotFoundError("Document not found.")

        # One generation at a time: a second identical request waits, then reads the
        # saved course instead of spending the free quota twice.
        with self._lock:
            existing = self._course_repository.get(document_id, language)

            if existing is not None:
                return existing

            pages = self._extractor.extract(
                file_path=str(self._document_storage.path_for(document.id, document.filename)),
                document_id=document.id,
            )
            course = self._course_generator.generate(pages, document.page_count, language)
            self._course_repository.save(document_id, language, course)

            return course

    def quiz(self, document_id: UUID, language: DocumentLanguage) -> tuple[QuizQuestion, ...]:
        """Return the quiz of a course, writing it the first time it is needed."""
        with self._quiz_lock:
            course = self._course_repository.get(document_id, language)

            if course is None:
                raise DocumentNotFoundError("Course not found.")

            if course.quiz:
                return course.quiz

            quiz = self._quiz_writer.write_quiz(course, language)
            self._course_repository.update(
                document_id, language, lambda current: replace(current, quiz=quiz)
            )

            return quiz
