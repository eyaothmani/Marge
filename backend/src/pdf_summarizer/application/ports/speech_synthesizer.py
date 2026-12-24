# src/pdf_summarizer/application/ports/speech_synthesizer.py

from abc import ABC, abstractmethod
from pathlib import Path

from pdf_summarizer.domain.value_objects.document_language import DocumentLanguage


class SpeechSynthesizer(ABC):
    """Port for turning a text into an audio file."""

    @abstractmethod
    def synthesize(self, text: str, language: DocumentLanguage, target: Path) -> None:
        """Write the spoken text to `target`, in any format ffmpeg can read."""
        raise NotImplementedError
