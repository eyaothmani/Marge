from datetime import UTC, datetime
from io import BytesIO
from pathlib import Path
from uuid import uuid4

import fitz
import pytest
from pptx import Presentation

from pdf_summarizer.domain.entities.course import Course
from pdf_summarizer.domain.entities.document import (
    PDF_CONTENT_TYPE,
    PPTX_CONTENT_TYPE,
    Document,
)
from pdf_summarizer.domain.entities.help import Help, HelpKind
from pdf_summarizer.domain.value_objects.document_language import DocumentLanguage
from pdf_summarizer.infrastructure.pdf.document_inspector import inspect_document
from pdf_summarizer.infrastructure.pdf.pptx_extractor import PptxExtractor
from pdf_summarizer.infrastructure.persistence.json_course_repository import (
    JsonCourseRepository,
)
from pdf_summarizer.infrastructure.persistence.json_document_repository import (
    JsonDocumentRepository,
)
from pdf_summarizer.infrastructure.persistence.json_help_repository import (
    JsonHelpRepository,
)


def create_pptx() -> bytes:
    presentation = Presentation()
    slide = presentation.slides.add_slide(presentation.slide_layouts[1])
    slide.shapes.title.text = "Les réseaux"
    slide.placeholders[1].text = "Le modèle OSI"
    slide.notes_slide.notes_text_frame.text = "Sept couches"
    presentation.slides.add_slide(presentation.slide_layouts[6])
    buffer = BytesIO()
    presentation.save(buffer)
    return buffer.getvalue()


def test_pptx_text_and_notes_are_extracted(tmp_path: Path) -> None:
    path = tmp_path / "cours.pptx"
    path.write_bytes(create_pptx())

    chunks = PptxExtractor().extract(str(path), uuid4())

    assert len(chunks) == 1
    assert chunks[0].content == "Les réseaux\nLe modèle OSI\nSept couches"


def test_inspect_document() -> None:
    info = inspect_document("Cours.PPTX", create_pptx())
    assert (info.content_type, info.page_count) == (PPTX_CONTENT_TYPE, 2)

    with fitz.open() as pdf:
        pdf.new_page()
        scan = pdf.tobytes()

    info = inspect_document("scan.pdf", scan)
    assert (info.content_type, info.has_text) == (PDF_CONTENT_TYPE, False)

    with pytest.raises(ValueError):
        inspect_document("cours.pdf", b"not a pdf")


def test_documents_survive_a_restart(tmp_path: Path) -> None:
    document = Document(uuid4(), "cours.pdf", PDF_CONTENT_TYPE, 3, datetime.now(UTC))
    JsonDocumentRepository(str(tmp_path)).save(document)

    repository = JsonDocumentRepository(str(tmp_path))

    assert repository.get_by_id(document.id) == document
    assert repository.list_all() == [document]
    assert repository.get_by_id(uuid4()) is None


def test_courses_are_stored_per_language(tmp_path: Path, course: Course) -> None:
    repository = JsonCourseRepository(str(tmp_path))
    document_id = uuid4()

    repository.save(document_id, DocumentLanguage.FRENCH, course)

    assert repository.get(document_id, DocumentLanguage.FRENCH) == course
    assert repository.get(document_id, DocumentLanguage.ENGLISH) is None


def test_help_is_kept_in_order(tmp_path: Path, course: Course) -> None:
    repository = JsonHelpRepository(str(tmp_path))
    document_id = uuid4()
    (tmp_path / str(document_id)).mkdir()
    items = [Help(n, 0, HelpKind.EXAMPLE, "Pourquoi ?", course.sections[0]) for n in (1, 2)]

    for item in items:
        repository.add(document_id, DocumentLanguage.FRENCH, item)

    assert repository.list_all(document_id, DocumentLanguage.FRENCH) == items
    assert repository.list_all(document_id, DocumentLanguage.ENGLISH) == []
