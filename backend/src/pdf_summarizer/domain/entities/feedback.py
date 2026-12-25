# src/pdf_summarizer/domain/entities/feedback.py

from dataclasses import dataclass
from enum import StrEnum


class UnderstandingLevel(StrEnum):
    UNDERSTOOD = "understood"
    ALMOST = "almost"
    NOT_YET = "not_yet"


@dataclass(frozen=True, slots=True)
class Mistake:
    said: str
    correction: str


@dataclass(frozen=True, slots=True)
class Feedback:
    """What the teacher answers when the student explains a part in their own words."""

    transcript: str
    level: UnderstandingLevel
    message: str
    correct: tuple[str, ...]
    missing: tuple[str, ...]
    mistakes: tuple[Mistake, ...]
    question: str

    def __post_init__(self) -> None:
        if not self.message.strip():
            raise ValueError("Feedback needs a message.")
