# src/pdf_summarizer/infrastructure/persistence/json_help_repository.py

import json
from dataclasses import asdict
from pathlib import Path
from threading import Lock
from uuid import UUID

from pdf_summarizer.application.course_mapper import section_from_dict
from pdf_summarizer.application.ports.help_repository import HelpRepository
from pdf_summarizer.domain.entities.help import Help, HelpKind
from pdf_summarizer.domain.value_objects.document_language import DocumentLanguage


class JsonHelpRepository(HelpRepository):
    def __init__(self, base_dir: str = "storage/documents") -> None:
        self._base_dir = Path(base_dir)
        self._lock = Lock()

    def add(self, document_id: UUID, language: DocumentLanguage, item: Help) -> None:
        with self._lock:
            self._write(document_id, language, [*self.list_all(document_id, language), item])

    def replace(self, document_id: UUID, language: DocumentLanguage, item: Help) -> None:
        with self._lock:
            items = [
                item if entry.number == item.number else entry
                for entry in self.list_all(document_id, language)
            ]
            self._write(document_id, language, items)

    def list_all(self, document_id: UUID, language: DocumentLanguage) -> list[Help]:
        path = self._path(document_id, language)

        if not path.is_file():
            return []

        return [
            Help(
                number=data["number"],
                section_index=data["section_index"],
                kind=HelpKind(data["kind"]),
                difficulty=data["difficulty"],
                content=section_from_dict(data["content"]),
            )
            for data in json.loads(path.read_text(encoding="utf-8"))
        ]

    def _write(self, document_id: UUID, language: DocumentLanguage, items: list[Help]) -> None:
        self._path(document_id, language).write_text(
            json.dumps([asdict(entry) for entry in items], ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    def _path(self, document_id: UUID, language: DocumentLanguage) -> Path:
        return self._base_dir / str(document_id) / f"help.{language.value}.json"
