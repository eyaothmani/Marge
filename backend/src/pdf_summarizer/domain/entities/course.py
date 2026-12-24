# src/pdf_summarizer/domain/entities/course.py

from dataclasses import dataclass

from pdf_summarizer.domain.entities.visual import Visual


@dataclass(frozen=True, slots=True)
class KeyTerm:
    term: str
    definition: str


@dataclass(frozen=True, slots=True)
class KeyPoint:
    icon: str
    text: str


@dataclass(frozen=True, slots=True)
class Beat:
    """One idea of the video: its headline, its drawing and what the voice says."""

    point: str
    narration: str
    visual: Visual

    def __post_init__(self) -> None:
        if not self.point.strip() or not self.narration.strip():
            raise ValueError("A beat needs a point and a narration.")


@dataclass(frozen=True, slots=True)
class CourseSection:
    title: str
    icon: str
    pages: tuple[int, ...]
    explanation: str
    example: str
    key_terms: tuple[KeyTerm, ...]
    visual: Visual
    introduction: str
    beats: tuple[Beat, ...]

    def __post_init__(self) -> None:
        if not self.title.strip():
            raise ValueError("Section title cannot be empty.")

        if not self.explanation.strip():
            raise ValueError("Section explanation cannot be empty.")

        if not self.beats:
            raise ValueError("A section needs at least one beat.")


@dataclass(frozen=True, slots=True)
class QuizQuestion:
    question: str
    options: tuple[str, ...]
    answer_index: int
    explanation: str
    section_index: int = 0

    def __post_init__(self) -> None:
        if len(self.options) < 2:
            raise ValueError("A question needs at least two options.")

        if not 0 <= self.answer_index < len(self.options):
            raise ValueError("The answer must be one of the options.")


@dataclass(frozen=True, slots=True)
class Course:
    title: str
    hook: str
    summary: str
    key_points: tuple[KeyPoint, ...]
    sections: tuple[CourseSection, ...]
    quiz: tuple[QuizQuestion, ...]

    def __post_init__(self) -> None:
        if not self.title.strip():
            raise ValueError("Course title cannot be empty.")

        if not self.sections:
            raise ValueError("A course needs at least one section.")
