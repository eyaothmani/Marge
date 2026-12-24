# backend/src/pdf_summarizer/presentation/api/v1/schemas/rag.py

from pydantic import BaseModel, Field


class AskDocumentRequest(BaseModel):
    question: str = Field(
        min_length=1,
        max_length=2000,
    )
    top_k: int = Field(
        default=5,
        ge=1,
        le=20,
    )


class RAGSourceResponse(BaseModel):
    page: int
    chunk_id: str
    content: str


class AskDocumentResponse(BaseModel):
    answer: str
    sources: list[RAGSourceResponse]
