from typing import Protocol

from ...domain.value_objects.action import Action
from ...domain.value_objects.document_language import DocumentLanguage


class InteractionEngine(Protocol):
    def execute(
        self,
        action: Action,
        selected_text: str,
        language: DocumentLanguage,
    ) -> str: ...
