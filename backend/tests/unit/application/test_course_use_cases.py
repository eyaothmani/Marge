import time
from dataclasses import replace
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
from pdf_summarizer.infrastructure.persistence.json_course_repository import (
    JsonCourseRepository,
)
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
    use_case = GenerateCourse(documents, MagicMock(), MagicMock(), courses, generator, MagicMock())

    assert use_case.execute(document.id, FRENCH) is course
    assert use_case.execute(document.id, FRENCH) is course

    generator.generate.assert_called_once()
    courses.save.assert_called_once_with(document.id, FRENCH, course)


def test_video_is_rendered_in_background(course: Course, tmp_path: Path) -> None:
    courses, renderer = MagicMock(), MagicMock()
    courses.get.return_value = course
    renderer.render.side_effect = lambda *args: (args[3] / "video.mp4").write_bytes(b"mp4")
    use_case = MakeVideo(courses, MagicMock(), MagicMock(), renderer, str(tmp_path))
    document_id = uuid4()

    use_case.start(document_id, FRENCH, "course")

    assert wait(use_case, document_id).status is VideoStatus.READY
    assert use_case.start(document_id, FRENCH, "course").status is VideoStatus.READY
    renderer.render.assert_called_once()


def test_failed_video_can_be_retried(course: Course, tmp_path: Path) -> None:
    courses, renderer = MagicMock(), MagicMock()
    courses.get.return_value = course
    renderer.render.side_effect = VideoRenderError("Pas de voix")
    use_case = MakeVideo(courses, MagicMock(), MagicMock(), renderer, str(tmp_path))
    document_id = uuid4()

    use_case.start(document_id, FRENCH, "course")
    job = wait(use_case, document_id)

    assert (job.status, job.error) == (VideoStatus.FAILED, "Pas de voix")
    assert use_case.start(document_id, FRENCH, "course").status is not VideoStatus.FAILED


def test_video_requires_a_course_and_a_known_section(course: Course, tmp_path: Path) -> None:
    courses = MagicMock()
    use_case = MakeVideo(courses, MagicMock(), MagicMock(), MagicMock(), str(tmp_path))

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
    use_case = MakeVideo(courses, helps, MagicMock(), renderer, str(tmp_path))
    document_id = uuid4()

    use_case.start(document_id, FRENCH, "help-1")
    while use_case.status(document_id, FRENCH, "help-1").status is VideoStatus.RUNNING:
        time.sleep(0.02)

    rendered, section_index = renderer.render.call_args.args[:2]
    assert rendered.sections[section_index] == course.sections[0]
    assert section_index == 1

    with pytest.raises(DocumentNotFoundError):
        use_case.start(document_id, FRENCH, "help-2")


def without_script(course: Course) -> Course:
    sections = tuple(replace(item, introduction="", beats=()) for item in course.sections)
    return replace(course, sections=sections, quiz=())


def test_script_is_written_for_the_first_video_then_kept(course: Course, tmp_path: Path) -> None:
    bare, document_id = without_script(course), uuid4()
    courses = JsonCourseRepository(str(tmp_path))
    courses.save(document_id, FRENCH, bare)
    generator, renderer = MagicMock(), MagicMock()
    generator.write_script.side_effect = lambda sections, _: [
        next(item for item in course.sections if item.title == section.title)
        for section in sections
    ]
    renderer.render.side_effect = lambda *args: (args[3] / "video.mp4").write_bytes(b"mp4")
    use_case = MakeVideo(courses, MagicMock(), generator, renderer, str(tmp_path))

    for target in ("section-1", "course"):
        use_case.start(document_id, FRENCH, target)
        while use_case.status(document_id, FRENCH, target).status is VideoStatus.RUNNING:
            time.sleep(0.02)

    asked = [call.args[0] for call in generator.write_script.call_args_list]
    assert asked == [[bare.sections[1]], [bare.sections[0]]]
    assert renderer.render.call_args.args[0].sections == course.sections
    saved = courses.get(document_id, FRENCH)
    assert saved is not None
    assert saved.sections == course.sections


def test_quiz_is_written_once(course: Course, tmp_path: Path) -> None:
    document_id = uuid4()
    courses, generator = JsonCourseRepository(str(tmp_path)), MagicMock()
    courses.save(document_id, FRENCH, without_script(course))
    generator.write_quiz.return_value = course.quiz
    use_case = GenerateCourse(
        MagicMock(), MagicMock(), MagicMock(), courses, MagicMock(), generator
    )

    assert use_case.quiz(document_id, FRENCH) == course.quiz
    assert use_case.quiz(document_id, FRENCH) == course.quiz
    generator.write_quiz.assert_called_once()
