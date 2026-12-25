from unittest.mock import MagicMock
from uuid import uuid4

import pytest

from pdf_summarizer.application.use_cases.ask_document import (
    SHORT_DOCUMENT_CHARACTERS,
    AskDocument,
    cited_pages,
)
from pdf_summarizer.domain.entities.chunk import Chunk
from pdf_summarizer.domain.exceptions import DocumentNotFoundError


def create(*contents: str) -> tuple[AskDocument, dict[str, MagicMock]]:
    names = ("repository", "storage", "extractor", "generator", "index", "rag_factory")
    mocks = {name: MagicMock() for name in names}
    mocks["extractor"].extract.return_value = [
        Chunk(uuid4(), uuid4(), content, number, 0) for number, content in enumerate(contents, 1)
    ]
    return AskDocument(*mocks.values()), mocks


def test_short_document_is_read_whole_without_search() -> None:
    use_case, mocks = create("La loi {d'Ohm}", "La série", "La dérivation")
    mocks["generator"].generate.return_value = "Le courant se partage (p. 3)."

    response = use_case.execute(uuid4(), " Pourquoi ? ")

    prompt = mocks["generator"].generate.call_args.args[0]
    assert "[Page 1]\nLa loi {d'Ohm}" in prompt
    assert "Question:\nPourquoi ?" in prompt
    assert [source.page_number for source in response.sources] == [3]
    mocks["index"].execute.assert_not_called()
    mocks["rag_factory"].assert_not_called()


def test_long_document_is_searched() -> None:
    use_case, mocks = create("x" * (SHORT_DOCUMENT_CHARACTERS + 1))
    document_id = uuid4()

    response = use_case.execute(document_id, "Pourquoi ?")

    assert response is mocks["rag_factory"].return_value.answer.return_value
    mocks["index"].execute.assert_called_once_with(document_id)


def test_only_long_documents_are_prepared() -> None:
    short, short_mocks = create("court")
    long, long_mocks = create("x" * (SHORT_DOCUMENT_CHARACTERS + 1))

    short.prepare(uuid4())
    long.prepare(uuid4())

    short_mocks["index"].execute.assert_not_called()
    long_mocks["index"].execute.assert_called_once()


def test_unknown_document() -> None:
    use_case, mocks = create("texte")
    mocks["repository"].get_by_id.return_value = None

    with pytest.raises(DocumentNotFoundError):
        use_case.execute(uuid4(), "Pourquoi ?")


@pytest.mark.parametrize(
    ("answer", "pages"),
    [
        ("Voir (p. 3).", {3}),
        ("Voir (p. 3, 4) et (p. 7).", {3, 4, 7}),
        ("See (pp. 2-3) and (p. 5 and p. 6).", {2, 3, 5, 6}),
        ("Le courant vaut 0,12 A.", set()),
    ],
)
def test_cited_pages(answer: str, pages: set[int]) -> None:
    assert cited_pages(answer) == pages
