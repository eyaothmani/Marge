# backend/src/pdf_summarizer/presentation/api/v1/schemas/course.py

from enum import StrEnum

from pydantic import BaseModel, Field

from pdf_summarizer.domain.entities.feedback import UnderstandingLevel
from pdf_summarizer.domain.entities.help import HelpKind
from pdf_summarizer.domain.entities.visual import VisualType
from pdf_summarizer.domain.value_objects.action import Action
from pdf_summarizer.domain.value_objects.document_language import DocumentLanguage


class CourseLanguage(StrEnum):
    """Languages offered to students for now."""

    FRENCH = "fr"
    ENGLISH = "en"
    TUNISIAN = "tn"

    def to_domain(self) -> DocumentLanguage:
        return DocumentLanguage(self.value)


class KeyTermResponse(BaseModel):
    term: str
    definition: str


class KeyPointResponse(BaseModel):
    icon: str
    text: str


class VisualItemResponse(BaseModel):
    label: str
    icon: str
    detail: str
    points: list[str]
    value: float


class VisualResponse(BaseModel):
    type: VisualType
    items: list[VisualItemResponse]
    caption: str


class SectionResponse(BaseModel):
    title: str
    icon: str
    pages: list[int]
    explanation: str
    example: str
    key_terms: list[KeyTermResponse]
    visual: VisualResponse


class QuizQuestionResponse(BaseModel):
    question: str
    options: list[str]
    answer_index: int
    explanation: str
    section_index: int


class CourseResponse(BaseModel):
    title: str
    summary: str
    key_points: list[KeyPointResponse]
    sections: list[SectionResponse]


class HelpRequest(BaseModel):
    section_index: int = Field(ge=0)
    kind: HelpKind
    difficulty: str = Field(default="", max_length=1000)
    language: CourseLanguage = CourseLanguage.FRENCH


class HelpResponse(BaseModel):
    number: int
    section_index: int
    kind: HelpKind
    difficulty: str
    content: SectionResponse


class MistakeResponse(BaseModel):
    said: str
    correction: str


class FeedbackResponse(BaseModel):
    transcript: str
    level: UnderstandingLevel
    message: str
    correct: list[str]
    missing: list[str]
    mistakes: list[MistakeResponse]
    question: str


class SelectionRequest(BaseModel):
    selected_text: str = Field(min_length=1, max_length=8000)
    action: Action
    language: CourseLanguage = CourseLanguage.FRENCH


class SelectionResponse(BaseModel):
    content: str


class ChapterResponse(BaseModel):
    title: str
    start: float


class VideoResponse(BaseModel):
    status: str
    progress: float
    error: str | None
    chapters: list[ChapterResponse]
