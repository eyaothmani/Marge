# src/pdf_summarizer/application/course_mapper.py

from dataclasses import asdict
from typing import Any

from pdf_summarizer.domain.entities.course import (
    Beat,
    Course,
    CourseSection,
    KeyPoint,
    KeyTerm,
    QuizQuestion,
)
from pdf_summarizer.domain.entities.visual import (
    ITEM_LIMITS,
    Visual,
    VisualItem,
    VisualType,
)


def course_to_dict(course: Course) -> dict[str, Any]:
    return asdict(course)


def course_from_dict(data: dict[str, Any], page_count: int | None = None) -> Course:
    """Build a course from JSON. Unusable quiz questions and unknown pages are dropped."""
    try:
        return Course(
            title=data["title"],
            summary=data["summary"],
            hook=data.get("hook") or "",
            key_points=tuple(
                KeyPoint(icon=point["icon"], text=point["text"]) for point in data["key_points"]
            ),
            sections=tuple(section_from_dict(item, page_count) for item in data["sections"]),
            quiz=quiz_from_list(data.get("quiz", [])),
        )
    except (KeyError, TypeError) as exc:
        raise ValueError(f"Invalid course: {exc!r}") from exc


def section_from_dict(item: dict[str, Any], page_count: int | None = None) -> CourseSection:
    """Build one section. Raises ValueError when something essential is missing."""
    try:
        return _section(item, page_count)
    except (KeyError, TypeError) as exc:
        raise ValueError(f"Invalid section: {exc!r}") from exc


def _section(item: dict[str, Any], page_count: int | None) -> CourseSection:
    pages = sorted({int(page) for page in item.get("pages", [])})

    return CourseSection(
        title=item["title"],
        icon=item["icon"],
        pages=tuple(
            page for page in pages if page >= 1 and (page_count is None or page <= page_count)
        ),
        explanation=item["explanation"],
        example=item.get("example") or "",
        key_terms=tuple(
            KeyTerm(term=term["term"], definition=term["definition"])
            for term in item.get("key_terms", [])
        ),
        visual=_visual(item["visual"], item["title"], item["icon"]),
        introduction=item.get("introduction") or "",
        beats=beats_from_dict(item.get("beats") or [], item["icon"]),
    )


def beats_from_dict(items: list[dict[str, Any]], icon: str) -> tuple[Beat, ...]:
    """Build the ideas of a video. Raises ValueError when something essential is missing."""
    try:
        return tuple(
            Beat(
                point=item["point"],
                narration=item["narration"],
                visual=_visual(item["visual"], item["point"], icon),
            )
            for item in items
        )
    except (KeyError, TypeError) as exc:
        raise ValueError(f"Invalid script: {exc!r}") from exc


def quiz_from_list(items: list[dict[str, Any]]) -> tuple[QuizQuestion, ...]:
    """Build a quiz, leaving out the questions that cannot be used."""
    return tuple(question for item in items if (question := _question(item)) is not None)


def _visual(data: dict[str, Any], fallback_label: str, fallback_icon: str) -> Visual:
    """Build a drawing. One that cannot be drawn as asked becomes a single large icon."""
    items = tuple(
        VisualItem(
            label=item["label"],
            icon=item.get("icon") or fallback_icon,
            detail=item.get("detail") or "",
            points=tuple(point for point in item.get("points") or [] if point.strip()),
            value=float(item.get("value") or 0),
        )
        for item in data.get("items", [])
        if item.get("label", "").strip()
    )

    try:
        kind = VisualType(data["type"])
        return Visual(kind, items[: ITEM_LIMITS[kind][1]], data.get("caption") or "")
    except ValueError:
        icon = items[0].icon if items else fallback_icon
        return Visual(VisualType.FOCUS, (VisualItem(label=fallback_label, icon=icon),))


def _question(item: dict[str, Any]) -> QuizQuestion | None:
    try:
        return QuizQuestion(
            question=item["question"],
            options=tuple(item["options"]),
            answer_index=int(item["answer_index"]),
            explanation=item.get("explanation") or "",
            section_index=max(0, int(item.get("section_index") or 0)),
        )
    except ValueError:
        return None
