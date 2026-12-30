from dataclasses import replace
from types import SimpleNamespace
from unittest.mock import MagicMock
from uuid import uuid4

import httpx
import pytest
from google.genai import errors

from pdf_summarizer.domain.entities.chunk import Chunk
from pdf_summarizer.domain.entities.course import Course
from pdf_summarizer.domain.entities.help import HelpKind
from pdf_summarizer.domain.entities.visual import VisualType
from pdf_summarizer.domain.exceptions import InvalidDocumentError, UnsupportedActionError
from pdf_summarizer.domain.value_objects.action import Action
from pdf_summarizer.domain.value_objects.document_language import DocumentLanguage
from pdf_summarizer.infrastructure.llm.derja import WRITING_GUIDE
from pdf_summarizer.infrastructure.llm.gemini_client import GeminiClient
from pdf_summarizer.infrastructure.llm.gemini_course_generator import GeminiCourseGenerator
from pdf_summarizer.infrastructure.llm.gemini_interaction_engine import (
    GeminiInteractionEngine,
)
from pdf_summarizer.shared.errors import (
    AINotConfiguredError,
    AIQuotaError,
    AIServiceError,
)


def api_error(code: int, message: str = "error") -> errors.APIError:
    return errors.APIError(code, {"error": {"code": code, "message": message}})


def create_client(*outcomes: object) -> tuple[GeminiClient, MagicMock]:
    sdk = MagicMock()
    sdk.models.generate_content.side_effect = [
        SimpleNamespace(text=item) if isinstance(item, str) else item for item in outcomes
    ]
    return GeminiClient("key", ["first", "second"], client=sdk, retry_delay=0), sdk


def used_models(sdk: MagicMock) -> list[str]:
    return [call.kwargs["model"] for call in sdk.models.generate_content.call_args_list]


def test_generate_returns_text() -> None:
    client, sdk = create_client(" Bonjour ")

    assert client.generate("Salue") == "Bonjour"
    assert used_models(sdk) == ["first"]


def test_missing_key_is_explained() -> None:
    with pytest.raises(AINotConfiguredError, match="GEMINI_API_KEY"):
        GeminiClient("", ["first"]).generate("Salue")


def test_quota_switches_to_the_next_model() -> None:
    client, sdk = create_client(api_error(429), "Bonjour")

    assert client.generate("Salue") == "Bonjour"
    assert used_models(sdk) == ["first", "second"]


def test_quota_reached_everywhere() -> None:
    client, _ = create_client(api_error(429), api_error(429))

    with pytest.raises(AIQuotaError):
        client.generate("Salue")


def test_server_error_is_retried_on_the_same_model() -> None:
    client, sdk = create_client(api_error(503), "Bonjour")

    assert client.generate("Salue") == "Bonjour"
    assert used_models(sdk) == ["first", "first"]


def test_slow_model_is_not_tried_twice() -> None:
    client, sdk = create_client(httpx.ReadTimeout("slow"), "Bonjour")

    assert client.generate("Salue") == "Bonjour"
    assert used_models(sdk) == ["first", "second"]


def test_rejected_key_is_not_retried() -> None:
    client, sdk = create_client(api_error(400, "API key not valid"))

    with pytest.raises(AINotConfiguredError):
        client.generate("Salue")

    assert len(used_models(sdk)) == 1


def test_truncated_json_is_reported() -> None:
    client, _ = create_client('{"title": "La pho')

    with pytest.raises(AIServiceError, match="incomplète"):
        client.generate_json("Explique", {})


def test_course_generator_builds_course(course_data: dict) -> None:
    client = MagicMock()
    client.generate_json.return_value = course_data
    page = Chunk(uuid4(), uuid4(), "La {lumière} du soleil", 2, 0)

    course = GeminiCourseGenerator(client).generate([page], 2, DocumentLanguage.ENGLISH)

    prompt = client.generate_json.call_args.args[0]
    assert "[Page 2]\nLa {lumière} du soleil" in prompt
    assert "Write everything in English" in prompt
    assert course.sections[0].pages == (1, 2)
    assert len(course.quiz) == 1


def test_course_generator_reports_incomplete_course(course_data: dict) -> None:
    del course_data["sections"][0]["explanation"]
    client = MagicMock()
    client.generate_json.return_value = course_data
    page = Chunk(uuid4(), uuid4(), "Texte", 1, 0)

    with pytest.raises(AIServiceError):
        GeminiCourseGenerator(client).generate([page], 2, DocumentLanguage.FRENCH)


def test_course_generator_rejects_document_without_text() -> None:
    with pytest.raises(InvalidDocumentError):
        GeminiCourseGenerator(MagicMock()).generate([], 1, DocumentLanguage.FRENCH)


def test_interaction_engine() -> None:
    generator = MagicMock()
    generator.generate.return_value = "Plus simple."
    engine = GeminiInteractionEngine(generator)

    assert engine.execute(Action.EXPLAIN, "Passage", DocumentLanguage.FRENCH) == "Plus simple."
    assert "Answer in French" in generator.generate.call_args.args[0]

    with pytest.raises(UnsupportedActionError):
        engine.execute(Action.REMOVE, "Passage", DocumentLanguage.FRENCH)


def with_calculation(section: dict, line: str) -> dict:
    items = [{"label": line, "icon": "calculator", "detail": "On multiplie"}]
    return {**section, "visual": {"type": "calculation", "items": items, "caption": "W = 6"}}


def test_help_recomputes_a_wrong_calculation(course_data: dict, course: Course) -> None:
    client = MagicMock()
    client.generate_json.side_effect = [
        with_calculation(course_data["sections"][0], "6 × 7 = 41"),
        with_calculation(course_data["sections"][0], "6 × 7 = 42"),
    ]
    page = Chunk(uuid4(), uuid4(), "Le texte du cours", 1, 0)

    content = GeminiCourseGenerator(client).explain_again(
        course.sections[1],
        [page],
        [course.sections[0]],
        HelpKind.CALCULATION,
        "Je ne comprends pas {W}",
        DocumentLanguage.FRENCH,
    )

    assert content.visual.items[0].label == "6 × 7 = 42"
    assert content.pages == course.sections[1].pages
    first, second = (call.args[0] for call in client.generate_json.call_args_list)
    assert "Je ne comprends pas {W}" in first
    assert "Une plante placée dans le noir jaunit." in first
    assert "Le texte du cours" in first
    assert "6 × 7 = 41" in second


def test_wrong_calculation_is_left_out_of_the_course(course_data: dict) -> None:
    course_data["sections"][0] = with_calculation(course_data["sections"][0], "6 × 7 = 41")
    client = MagicMock()
    client.generate_json.return_value = course_data
    page = Chunk(uuid4(), uuid4(), "Texte", 1, 0)

    course = GeminiCourseGenerator(client).generate([page], 2, DocumentLanguage.FRENCH)

    assert course.sections[0].visual.type is VisualType.FOCUS


def test_script_and_quiz_are_written_from_the_lesson(course_data: dict, course: Course) -> None:
    client = MagicMock()
    client.generate_json.side_effect = [
        {"parts": course_data["sections"]},
        {"quiz": [{**course_data["quiz"][0], "section_index": 9}]},
        {"parts": course_data["sections"][:1]},
    ]
    generator = GeminiCourseGenerator(client)
    bare = [replace(item, introduction="", beats=()) for item in course.sections]

    assert generator.write_script(bare, DocumentLanguage.FRENCH) == list(course.sections)
    assert generator.write_quiz(course, DocumentLanguage.FRENCH)[0].section_index == 1
    assert "[Part 1] Les échanges de gaz" in client.generate_json.call_args.args[0]

    with pytest.raises(AIServiceError):
        generator.write_script(bare, DocumentLanguage.FRENCH)


def test_only_derja_follows_the_writing_guide(course_data: dict, course: Course) -> None:
    client = MagicMock()
    question = {**course_data["quiz"][0], "explanation": "Hedha yصير fel الخلية."}
    client.generate_json.return_value = {"quiz": [question]}
    generator = GeminiCourseGenerator(client)

    quiz = generator.write_quiz(course, DocumentLanguage.TUNISIAN)

    assert quiz[0].explanation == "Hedha ysir fel al5lia."
    assert WRITING_GUIDE in client.generate_json.call_args.args[0]

    generator.write_quiz(course, DocumentLanguage.FRENCH)
    assert WRITING_GUIDE not in client.generate_json.call_args.args[0]
