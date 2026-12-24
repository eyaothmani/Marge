# src/pdf_summarizer/infrastructure/speech/edge_speech_synthesizer.py

import time
from pathlib import Path

import edge_tts

from pdf_summarizer.application.ports.speech_synthesizer import SpeechSynthesizer
from pdf_summarizer.domain.value_objects.document_language import DocumentLanguage
from pdf_summarizer.shared.errors import VideoRenderError

ATTEMPTS = 3


class EdgeSpeechSynthesizer(SpeechSynthesizer):
    """Free neural voices of Microsoft Edge. Needs internet, but no key."""

    def __init__(self, voices: dict[DocumentLanguage, str]) -> None:
        self._voices = voices

    def synthesize(self, text: str, language: DocumentLanguage, target: Path) -> None:
        if language not in self._voices:
            raise VideoRenderError("Aucune voix n'est configurée pour cette langue.")

        for attempt in range(1, ATTEMPTS + 1):
            try:
                edge_tts.Communicate(text, self._voices[language]).save_sync(str(target))
                return
            except Exception as exc:
                if attempt == ATTEMPTS:
                    raise VideoRenderError(
                        "Le service de voix n'a pas répondu. "
                        "Vérifie ta connexion internet, puis relance la vidéo."
                    ) from exc
                time.sleep(attempt)
