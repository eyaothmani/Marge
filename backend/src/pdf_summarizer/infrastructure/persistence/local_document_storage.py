# backend/src/pdf_summarizer/infrastructure/persistence/local_document_storage.py

from pathlib import Path
from uuid import UUID

from pdf_summarizer.application.ports.document_storage import DocumentStorage

SUPPORTED_SUFFIXES = {".pdf", ".pptx"}


class LocalDocumentStorage(DocumentStorage):
    """Store uploaded courses on the local filesystem."""

    def __init__(self, base_dir: str = "storage/documents") -> None:
        self._base_dir = Path(base_dir)
        self._base_dir.mkdir(parents=True, exist_ok=True)

    def save(
        self,
        document_id: UUID,
        filename: str,
        content: bytes,
    ) -> Path:
        if not filename.strip():
            raise ValueError("Filename cannot be empty.")

        if not content:
            raise ValueError("File content cannot be empty.")

        safe_filename = Path(filename).name

        if Path(safe_filename).suffix.lower() not in SUPPORTED_SUFFIXES:
            raise ValueError("File must be a PDF or a PPTX.")

        document_dir = self._base_dir / str(document_id)
        document_dir.mkdir(parents=True, exist_ok=True)

        file_path = document_dir / safe_filename
        file_path.write_bytes(content)

        return file_path

    def path_for(self, document_id: UUID, filename: str) -> Path:
        return self._base_dir / str(document_id) / Path(filename).name
