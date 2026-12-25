# src/pdf_summarizer/infrastructure/speech/derja_speech_synthesizer.py

from pathlib import Path

from pdf_summarizer.application.ports.course_generator import CourseGenerator
from pdf_summarizer.application.ports.speech_synthesizer import SpeechSynthesizer
from pdf_summarizer.domain.value_objects.document_language import DocumentLanguage


class DerjaSpeechSynthesizer(SpeechSynthesizer):
    """Derja is shown in Latin letters, but the Tunisian voices only read Arabic letters."""

    def __init__(self, speech: SpeechSynthesizer, generator: CourseGenerator) -> None:
        self._speech = speech
        self._generator = generator

    def prepare(self, texts: list[str], language: DocumentLanguage) -> list[str]:
        if language is not DocumentLanguage.TUNISIAN:
            return texts

        return self._generator.to_arabic_letters(texts)

    def synthesize(self, text: str, language: DocumentLanguage, target: Path) -> None:
        self._speech.synthesize(text, language, target)
