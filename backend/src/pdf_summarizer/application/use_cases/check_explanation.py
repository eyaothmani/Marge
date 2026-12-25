# src/pdf_summarizer/application/use_cases/check_explanation.py

from uuid import UUID

from pdf_summarizer.application.ports.audio_converter import AudioConverter
from pdf_summarizer.application.ports.course_generator import CourseGenerator
from pdf_summarizer.application.ports.course_repository import CourseRepository
from pdf_summarizer.domain.entities.feedback import Feedback
from pdf_summarizer.domain.exceptions import DocumentNotFoundError, InvalidExplanationError
from pdf_summarizer.domain.value_objects.document_language import DocumentLanguage


class CheckExplanation:
    """Listen to a student who explains a part, and say what is right, missing or wrong."""

    def __init__(
        self,
        course_repository: CourseRepository,
        course_generator: CourseGenerator,
        audio_converter: AudioConverter,
    ) -> None:
        self._course_repository = course_repository
        self._course_generator = course_generator
        self._audio_converter = audio_converter

    def execute(
        self,
        document_id: UUID,
        language: DocumentLanguage,
        section_index: int,
        text: str = "",
        recording: bytes | None = None,
    ) -> Feedback:
        course = self._course_repository.get(document_id, language)

        if course is None:
            raise DocumentNotFoundError("Course not found.")

        if not 0 <= section_index < len(course.sections):
            raise DocumentNotFoundError("Section not found.")

        audio = None

        if recording:
            try:
                audio = self._audio_converter.to_mp3(recording)
            except ValueError as exc:
                raise InvalidExplanationError(
                    "Je n'ai rien entendu. Vérifie ton micro, ou écris ton explication."
                ) from exc
        elif not text.strip():
            raise InvalidExplanationError("Écris ou enregistre d'abord ton explication.")

        return self._course_generator.check_explanation(
            course.sections[section_index], text.strip(), audio, language
        )
