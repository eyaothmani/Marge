# backend/src/pdf_summarizer/presentation/api/v1/schemas/document.py

from pydantic import BaseModel


class UploadDocumentResponse(BaseModel):
    id: str
    filename: str
    content_type: str
    page_count: int


class PageResponse(BaseModel):
    page: int
    content: str
