# src/pdf_summarizer/domain/entities/help.py

from dataclasses import dataclass
from enum import StrEnum

from pdf_summarizer.domain.entities.course import CourseSection


class HelpKind(StrEnum):
    SIMPLER = "simpler"
    EXAMPLE = "example"
    CALCULATION = "calculation"


@dataclass(frozen=True, slots=True)
class Help:
    """A part explained again. It has the shape of a section, so it can become a video."""

    number: int
    section_index: int
    kind: HelpKind
    difficulty: str
    content: CourseSection

    def __post_init__(self) -> None:
        if self.number < 1:
            raise ValueError("Help numbers start at 1.")

        if self.section_index < 0:
            raise ValueError("Section index cannot be negative.")
