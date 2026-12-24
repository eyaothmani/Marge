# src/pdf_summarizer/application/ports/text_processor.py

from abc import ABC, abstractmethod


class TextProcessor(ABC):
    """Port for cleaning and normalizing extracted text."""

    @abstractmethod
    def process(self, text: str) -> str:
        """Clean and normalize extracted text."""
        raise NotImplementedError
