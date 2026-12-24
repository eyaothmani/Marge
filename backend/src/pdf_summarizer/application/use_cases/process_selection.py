from dataclasses import dataclass

from ...domain.value_objects.action import Action
from ...domain.value_objects.document_language import DocumentLanguage
from ..ports.interaction_engine import InteractionEngine


@dataclass
class ProcessSelection:
    interaction_engine: InteractionEngine

    def execute(
        self,
        action: Action,
        selected_text: str,
        language: DocumentLanguage = DocumentLanguage.FRENCH,
    ) -> str:
        if not selected_text.strip():
            raise ValueError("Selected text cannot be empty.")

        return self.interaction_engine.execute(action, selected_text.strip(), language)
