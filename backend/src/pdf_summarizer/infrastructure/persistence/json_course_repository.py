# src/pdf_summarizer/infrastructure/persistence/json_course_repository.py

import json
from collections.abc import Callable
from pathlib import Path
from threading import Lock
from uuid import UUID

from pdf_summarizer.application.course_mapper import course_from_dict, course_to_dict
from pdf_summarizer.application.ports.course_repository import CourseRepository
from pdf_summarizer.domain.entities.course import Course
from pdf_summarizer.domain.exceptions import DocumentNotFoundError
from pdf_summarizer.domain.value_objects.document_language import DocumentLanguage


class JsonCourseRepository(CourseRepository):
    """Store each generated course as a JSON file in the folder of its document."""

    def __init__(self, base_dir: str = "storage/documents") -> None:
        self._base_dir = Path(base_dir)
        self._lock = Lock()

    def save(self, document_id: UUID, language: DocumentLanguage, course: Course) -> None:
        path = self._path(document_id, language)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            json.dumps(course_to_dict(course), ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    def get(self, document_id: UUID, language: DocumentLanguage) -> Course | None:
        path = self._path(document_id, language)

        if not path.is_file():
            return None

        return course_from_dict(json.loads(path.read_text(encoding="utf-8")))

    def update(
        self,
        document_id: UUID,
        language: DocumentLanguage,
        change: Callable[[Course], Course],
    ) -> Course:
        with self._lock:
            course = self.get(document_id, language)

            if course is None:
                raise DocumentNotFoundError("Course not found.")

            course = change(course)
            self.save(document_id, language, course)

            return course

    def _path(self, document_id: UUID, language: DocumentLanguage) -> Path:
        return self._base_dir / str(document_id) / f"course.{language.value}.json"
