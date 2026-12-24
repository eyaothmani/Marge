# src/pdf_summarizer/infrastructure/nlp/text_processor.py

import re

from pdf_summarizer.application.ports.text_processor import TextProcessor


class BasicTextProcessor(TextProcessor):
    """Clean and normalize extracted PDF text."""

    _MULTIPLE_WHITESPACE = re.compile(r"\s+")

    def process(self, text: str) -> str:
        if not isinstance(text, str):
            raise TypeError("Text must be a string.")

        cleaned_text = text.replace("\x00", "")
        cleaned_text = self._MULTIPLE_WHITESPACE.sub(
            " ",
            cleaned_text,
        )

        return cleaned_text.strip()
