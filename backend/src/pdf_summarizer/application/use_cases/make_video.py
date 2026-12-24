# src/pdf_summarizer/application/use_cases/make_video.py

import json
import logging
import shutil
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, replace
from enum import StrEnum
from pathlib import Path
from threading import Lock
from typing import Any
from uuid import UUID

from pdf_summarizer.application.ports.course_repository import CourseRepository
from pdf_summarizer.application.ports.help_repository import HelpRepository
from pdf_summarizer.application.ports.video_renderer import VideoRenderer
from pdf_summarizer.domain.entities.course import Course
from pdf_summarizer.domain.exceptions import DocumentNotFoundError
from pdf_summarizer.domain.value_objects.document_language import DocumentLanguage
from pdf_summarizer.shared.errors import ApplicationError

logger = logging.getLogger(__name__)


class VideoStatus(StrEnum):
    NONE = "none"
    RUNNING = "running"
    READY = "ready"
    FAILED = "failed"


@dataclass(slots=True)
class VideoJob:
    status: VideoStatus
    progress: float = 0.0
    error: str | None = None


class MakeVideo:
    """Render videos in the background, one at a time, and report their progress."""

    def __init__(
        self,
        course_repository: CourseRepository,
        help_repository: HelpRepository,
        renderer: VideoRenderer,
        base_dir: str = "storage/documents",
    ) -> None:
        self._course_repository = course_repository
        self._help_repository = help_repository
        self._renderer = renderer
        self._base_dir = Path(base_dir)
        self._jobs: dict[Path, VideoJob] = {}
        self._lock = Lock()
        self._executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="video")

    def directory(
        self,
        document_id: UUID,
        language: DocumentLanguage,
        target: str,
    ) -> Path:
        return self._base_dir / str(document_id) / "videos" / f"{target}.{language.value}"

    def status(
        self,
        document_id: UUID,
        language: DocumentLanguage,
        target: str,
    ) -> VideoJob:
        folder = self.directory(document_id, language, target)

        if (folder / "video.mp4").is_file():
            return VideoJob(VideoStatus.READY, 1.0)

        return self._jobs.get(folder, VideoJob(VideoStatus.NONE))

    def chapters(
        self,
        document_id: UUID,
        language: DocumentLanguage,
        target: str,
    ) -> list[dict[str, Any]]:
        path = self.directory(document_id, language, target) / "chapters.json"
        return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else []

    def start(
        self,
        document_id: UUID,
        language: DocumentLanguage,
        target: str,
    ) -> VideoJob:
        course, section_index = self._resolve(document_id, language, target)
        folder = self.directory(document_id, language, target)

        with self._lock:
            current = self.status(document_id, language, target)

            if current.status in (VideoStatus.READY, VideoStatus.RUNNING):
                return current

            job = VideoJob(VideoStatus.RUNNING)
            self._jobs[folder] = job

        def run() -> None:
            # Rendered aside, then renamed: a half-written video is never served.
            draft = folder.with_name(f"{folder.name}.draft")

            def on_progress(value: float) -> None:
                job.progress = value

            try:
                shutil.rmtree(draft, ignore_errors=True)
                draft.mkdir(parents=True)
                self._renderer.render(course, section_index, language, draft, on_progress)
                shutil.rmtree(folder, ignore_errors=True)
                draft.rename(folder)
                job.status = VideoStatus.READY
            except Exception as exc:
                logger.exception("Video rendering failed")
                shutil.rmtree(draft, ignore_errors=True)
                job.error = (
                    str(exc)
                    if isinstance(exc, ApplicationError)
                    else "La vidéo n'a pas pu être créée. Le détail est dans le journal du serveur."
                )
                job.status = VideoStatus.FAILED

        self._executor.submit(run)

        return job

    def _resolve(
        self, document_id: UUID, language: DocumentLanguage, target: str
    ) -> tuple[Course, int | None]:
        """Find what a target names: "course", "section-0" or "help-1"."""
        course = self._course_repository.get(document_id, language)

        if course is None:
            raise DocumentNotFoundError("Generate the course before its video.")

        kind, _, number = target.partition("-")

        if kind == "course":
            return course, None

        if kind == "section" and int(number) < len(course.sections):
            return course, int(number)

        if kind == "help":
            for item in self._help_repository.list_all(document_id, language):
                if item.number == int(number) and item.section_index < len(course.sections):
                    sections = list(course.sections)
                    sections[item.section_index] = item.content
                    return replace(course, sections=tuple(sections)), item.section_index

        raise DocumentNotFoundError("Section not found.")
