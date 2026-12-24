import time
from datetime import UTC, datetime
from pathlib import Path
from unittest.mock import MagicMock
from uuid import uuid4

import pytest

from pdf_summarizer.application.use_cases.ensure_document_indexed import (
    EnsureDocumentIndexed,
)
from pdf_summarizer.application.use_cases.explain_again import ExplainAgain
from pdf_summarizer.application.use_cases.generate_course import GenerateCourse
from pdf_summarizer.application.use_cases.make_video import (
    MakeVideo,
    VideoJob,
    VideoStatus,
)
from pdf_summarizer.domain.entities.course import Course
from pdf_summarizer.domain.entities.document import Document
from pdf_summarizer.domain.entities.help import Help, HelpKind
from pdf_summarizer.domain.exceptions import DocumentNotFoundError
from pdf_summarizer.domain.value_objects.document_language import DocumentLanguage
from pdf_summarizer.shared.errors import VideoRenderError

FRENCH = DocumentLanguage.FRENCH


@pytest.fixture
def document() -> Document:
    return Document(uuid4(), "cours.pdf", "application/pdf", 2, datetime.now(UTC))


def wait(use_case: MakeVideo, document_id) -> VideoJob:
    for _ in range(100):
        job = use_case.status(document_id, FRENCH, "course")
        if job.status is not VideoStatus.RUNNING:
            return job
        time.sleep(0.02)
    raise AssertionError("The video never finished.")


def test_document_is_indexed_once(document: Document) -> None:
    repository, storage, indexer = MagicMock(), MagicMock(), MagicMock()
    repository.get_by_id.return_value = document
    use_case = EnsureDocumentIndexed(repository, storage, lambda: indexer)

    use_case.execute(document.id)
    use_case.execute(document.id)

    indexer.execute.assert_called_once()


def test_unknown_document_does_not_load_the_model() -> None:
    repository, factory = MagicMock(), MagicMock()
    repository.get_by_id.return_value = None

    with pytest.raises(DocumentNotFoundError):
        EnsureDocumentIndexed(repository, MagicMock(), factory).execute(uuid4())

    factory.assert_not_called()


def test_course_is_generated_then_reused(document: Document, course: Course) -> None:
    documents, courses, generator = MagicMock(), MagicMock(), MagicMock()
    documents.get_by_id.return_value = document
    courses.get.side_effect = [None, course]
    generator.generate.return_value = course
    use_case = GenerateCourse(documents, MagicMock(), MagicMock(), courses, generator)

    assert use_case.execute(document.id, FRENCH) is course
    assert use_case.execute(document.id, FRENCH) is course

    generator.generate.assert_called_once()
    courses.save.assert_called_once_with(document.id, FRENCH, course)


def test_video_is_rendered_in_background(course: Course, tmp_path: Path) -> None:
    courses, renderer = MagicMock(), MagicMock()
    courses.get.return_value = course
    renderer.render.side_effect = lambda *args: (args[3] / "video.mp4").write_bytes(b"mp4")
    use_case = MakeVideo(courses, MagicMock(), renderer, str(tmp_path))
    document_id = uuid4()

    use_case.start(document_id, FRENCH, "course")

    assert wait(use_case, document_id).status is VideoStatus.READY
    assert use_case.start(document_id, FRENCH, "course").status is VideoStatus.READY
    renderer.render.assert_called_once()


def test_failed_video_can_be_retried(course: Course, tmp_path: Path) -> None:
    courses, renderer = MagicMock(), MagicMock()
    courses.get.return_value = course
    renderer.render.side_effect = VideoRenderError("Pas de voix")
    use_case = MakeVideo(courses, MagicMock(), renderer, str(tmp_path))
    document_id = uuid4()

    use_case.start(document_id, FRENCH, "course")
    job = wait(use_case, document_id)

    assert (job.status, job.error) == (VideoStatus.FAILED, "Pas de voix")
    assert use_case.start(document_id, FRENCH, "course").status is not VideoStatus.FAILED


def test_video_requires_a_course_and_a_known_section(course: Course, tmp_path: Path) -> None:
    courses = MagicMock()
    use_case = MakeVideo(courses, MagicMock(), MagicMock(), str(tmp_path))

    courses.get.return_value = None
    with pytest.raises(DocumentNotFoundError):
        use_case.start(uuid4(), FRENCH, "course")

    courses.get.return_value = course
    with pytest.raises(DocumentNotFoundError):
        use_case.start(uuid4(), FRENCH, "section-9")


def test_help_is_numbered_and_knows_previous_attempts(document: Document, course: Course) -> None:
    documents, courses, helps, generator = (MagicMock() for _ in range(4))
    documents.get_by_id.return_value = document
    courses.get.return_value = course
    earlier = Help(1, 1, HelpKind.SIMPLER, "", course.sections[0])
    other_section = Help(2, 0, HelpKind.SIMPLER, "", course.sections[0])
    helps.list_all.return_value = [earlier, other_section]
    generator.explain_again.return_value = course.sections[1]
    use_case = ExplainAgain(documents, MagicMock(), MagicMock(), courses, helps, generator)

    item = use_case.execute(document.id, FRENCH, 1, HelpKind.CALCULATION, " Je bloque ")

    assert (item.number, item.section_index, item.difficulty) == (3, 1, "Je bloque")
    assert generator.explain_again.call_args.kwargs["previous"] == [earlier.content]
    helps.add.assert_called_once_with(document.id, FRENCH, item)

    with pytest.raises(DocumentNotFoundError):
        use_case.execute(document.id, FRENCH, 9, HelpKind.SIMPLER)


def test_help_can_become_a_video(course: Course, tmp_path: Path) -> None:
    courses, helps, renderer = MagicMock(), MagicMock(), MagicMock()
    courses.get.return_value = course
    helps.list_all.return_value = [Help(1, 1, HelpKind.SIMPLER, "", course.sections[0])]
    use_case = MakeVideo(courses, helps, renderer, str(tmp_path))
    document_id = uuid4()

    use_case.start(document_id, FRENCH, "help-1")
    while use_case.status(document_id, FRENCH, "help-1").status is VideoStatus.RUNNING:
        time.sleep(0.02)

    rendered, section_index = renderer.render.call_args.args[:2]
    assert rendered.sections[section_index] == course.sections[0]
    assert section_index == 1

    with pytest.raises(DocumentNotFoundError):
        use_case.start(document_id, FRENCH, "help-2")
