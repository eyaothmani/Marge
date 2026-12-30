# src/pdf_summarizer/application/use_cases/read_aloud.py

from pathlib import Path
from threading import Lock
from uuid import UUID

from pdf_summarizer.application.ports.course_generator import CourseGenerator
from pdf_summarizer.application.ports.course_repository import CourseRepository
from pdf_summarizer.application.ports.help_repository import HelpRepository
from pdf_summarizer.application.ports.speech_synthesizer import SpeechSynthesizer
from pdf_summarizer.domain.entities.course import CourseSection
from pdf_summarizer.domain.exceptions import DocumentNotFoundError
from pdf_summarizer.domain.value_objects.document_language import DocumentLanguage


class ReadAloud:
    """Have the teacher say a part of the course: "summary", "section-0" or "help-1"."""

    def __init__(
        self,
        course_repository: CourseRepository,
        help_repository: HelpRepository,
        course_generator: CourseGenerator,
        speech: SpeechSynthesizer,
        base_dir: str = "storage/documents",
    ) -> None:
        self._course_repository = course_repository
        self._help_repository = help_repository
        self._course_generator = course_generator
        self._speech = speech
        self._base_dir = Path(base_dir)
        self._lock = Lock()

    def path(self, document_id: UUID, language: DocumentLanguage, target: str) -> Path:
        return self._base_dir / str(document_id) / "audio" / f"{target}.{language.value}.mp3"

    def prepare(self, document_id: UUID, language: DocumentLanguage, target: str) -> None:
        """Record the audio unless it already exists."""
        path = self.path(document_id, language, target)

        with self._lock:
            if path.is_file():
                return

            text = self._text(document_id, language, target)

            if language is DocumentLanguage.TUNISIAN:
                # Said word for word: each time Derja is written again, mistakes slip in.
                spoken = self._speech.prepare([text], language)[0]
            else:
                spoken = self._course_generator.write_speech(text, language)

            path.parent.mkdir(parents=True, exist_ok=True)
            # Recorded aside, then renamed: half a recording is never played.
            draft = path.with_name(f"draft-{path.name}")
            self._speech.synthesize(spoken, language, draft)
            draft.replace(path)

    def _text(self, document_id: UUID, language: DocumentLanguage, target: str) -> str:
        course = self._course_repository.get(document_id, language)

        if course is None:
            raise DocumentNotFoundError("Course not found.")

        kind, _, number = target.partition("-")

        if kind == "summary":
            points = "\n".join(point.text for point in course.key_points)
            return f"{course.title}\n\n{course.summary}\n\n{points}"

        if kind == "section" and int(number) < len(course.sections):
            return _section_text(course.sections[int(number)])

        if kind == "help":
            for item in self._help_repository.list_all(document_id, language):
                if item.number == int(number):
                    return _section_text(item.content)

        raise DocumentNotFoundError("Section not found.")


def _section_text(section: CourseSection) -> str:
    return f"{section.title}\n\n{section.explanation}\n\n{section.example}".strip()
