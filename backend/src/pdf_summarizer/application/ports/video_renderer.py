# src/pdf_summarizer/application/ports/video_renderer.py

from abc import ABC, abstractmethod
from collections.abc import Callable
from pathlib import Path

from pdf_summarizer.domain.entities.course import Course
from pdf_summarizer.domain.value_objects.document_language import DocumentLanguage

ProgressCallback = Callable[[float], None]


class VideoRenderer(ABC):
    """Port for producing the narrated video of a course."""

    @abstractmethod
    def render(
        self,
        course: Course,
        section_index: int | None,
        language: DocumentLanguage,
        target_dir: Path,
        on_progress: ProgressCallback,
    ) -> None:
        """Write video.mp4, subtitles.vtt and chapters.json in `target_dir`.

        `section_index` limits the video to one section; None covers the whole course.
        """
        raise NotImplementedError
