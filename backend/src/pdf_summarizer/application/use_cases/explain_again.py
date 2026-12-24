# src/pdf_summarizer/application/use_cases/explain_again.py

from threading import Lock
from uuid import UUID

from pdf_summarizer.application.ports.course_generator import CourseGenerator
from pdf_summarizer.application.ports.course_repository import CourseRepository
from pdf_summarizer.application.ports.document_repository import DocumentRepository
from pdf_summarizer.application.ports.document_storage import DocumentStorage
from pdf_summarizer.application.ports.help_repository import HelpRepository
from pdf_summarizer.application.ports.pdf_extractor import PdfExtractor
from pdf_summarizer.domain.entities.help import Help, HelpKind
from pdf_summarizer.domain.exceptions import DocumentNotFoundError
from pdf_summarizer.domain.value_objects.document_language import DocumentLanguage


class ExplainAgain:
    """Explain one part of the course another way, as many times as the student needs."""

    def __init__(
        self,
        document_repository: DocumentRepository,
        document_storage: DocumentStorage,
        extractor: PdfExtractor,
        course_repository: CourseRepository,
        help_repository: HelpRepository,
        course_generator: CourseGenerator,
    ) -> None:
        self._document_repository = document_repository
        self._document_storage = document_storage
        self._extractor = extractor
        self._course_repository = course_repository
        self._help_repository = help_repository
        self._course_generator = course_generator
        self._lock = Lock()

    def list_all(self, document_id: UUID, language: DocumentLanguage) -> list[Help]:
        return self._help_repository.list_all(document_id, language)

    def execute(
        self,
        document_id: UUID,
        language: DocumentLanguage,
        section_index: int,
        kind: HelpKind,
        difficulty: str = "",
    ) -> Help:
        document = self._document_repository.get_by_id(document_id)
        course = self._course_repository.get(document_id, language)

        if document is None or course is None:
            raise DocumentNotFoundError("Course not found.")

        if not 0 <= section_index < len(course.sections):
            raise DocumentNotFoundError("Section not found.")

        section = course.sections[section_index]
        pages = self._extractor.extract(
            file_path=str(self._document_storage.path_for(document.id, document.filename)),
            document_id=document.id,
        )

        with self._lock:
            history = self._help_repository.list_all(document_id, language)
            content = self._course_generator.explain_again(
                section=section,
                pages=[page for page in pages if page.page_number in section.pages],
                previous=[item.content for item in history if item.section_index == section_index],
                kind=kind,
                difficulty=difficulty.strip(),
                language=language,
            )
            item = Help(
                number=len(history) + 1,
                section_index=section_index,
                kind=kind,
                difficulty=difficulty.strip(),
                content=content,
            )
            self._help_repository.add(document_id, language, item)

            return item
