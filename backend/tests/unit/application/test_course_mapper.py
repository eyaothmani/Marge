import pytest

from pdf_summarizer.application.course_mapper import course_from_dict, course_to_dict
from pdf_summarizer.domain.entities.course import Course
from pdf_summarizer.domain.entities.visual import VisualType


def test_round_trip(course: Course) -> None:
    assert course_from_dict(course_to_dict(course)) == course


@pytest.mark.parametrize(
    "broken",
    [
        {"type": "chart", "items": [{"label": "a", "value": 0}, {"label": "b", "value": 0}]},
        {"type": "compare", "items": [{"label": "seul", "icon": "sun"}]},
        {"type": "tree", "items": [{"label": "a"}, {"label": "b"}], "caption": ""},
        {"type": "hologram", "items": []},
    ],
)
def test_impossible_drawing_becomes_an_icon(course_data: dict, broken: dict) -> None:
    course_data["sections"][0]["beats"][0]["visual"] = broken

    visual = course_from_dict(course_data).sections[0].beats[0].visual

    assert visual.type is VisualType.FOCUS
    assert visual.items[0].label == "La lumière donne l'énergie"


def test_extra_items_are_left_out(course_data: dict) -> None:
    visual = course_data["sections"][0]["visual"]
    visual["items"] = visual["items"] * 4

    assert len(course_from_dict(course_data).sections[0].visual.items) == 5
