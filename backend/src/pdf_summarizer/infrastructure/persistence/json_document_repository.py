# src/pdf_summarizer/infrastructure/persistence/json_document_repository.py

import json
from datetime import datetime
from pathlib import Path
from uuid import UUID

from pdf_summarizer.application.ports.document_repository import DocumentRepository
from pdf_summarizer.domain.entities.document import Document


class JsonDocumentRepository(DocumentRepository):
    """Keep document metadata next to the uploaded file, so it survives a restart."""

    def __init__(self, base_dir: str = "storage/documents") -> None:
        self._base_dir = Path(base_dir)

    def save(self, document: Document) -> None:
        path = self._path(document.id)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            json.dumps(
                {
                    "id": str(document.id),
                    "filename": document.filename,
                    "content_type": document.content_type,
                    "page_count": document.page_count,
                    "created_at": document.created_at.isoformat(),
                },
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )

    def get_by_id(self, document_id: UUID) -> Document | None:
        path = self._path(document_id)
        return self._read(path) if path.is_file() else None

    def list_all(self) -> list[Document]:
        return sorted(
            (self._read(path) for path in self._base_dir.glob("*/document.json")),
            key=lambda document: document.created_at,
            reverse=True,
        )

    def delete(self, document_id: UUID) -> None:
        self._path(document_id).unlink(missing_ok=True)

    def _path(self, document_id: UUID) -> Path:
        return self._base_dir / str(document_id) / "document.json"

    def _read(self, path: Path) -> Document:
        data = json.loads(path.read_text(encoding="utf-8"))
        return Document(
            id=UUID(data["id"]),
            filename=data["filename"],
            content_type=data["content_type"],
            page_count=data["page_count"],
            created_at=datetime.fromisoformat(data["created_at"]),
        )
