# src/pdf_summarizer/application/ports/text_generator.py

from abc import ABC, abstractmethod


class TextGenerator(ABC):
    """Port for generating text from a prompt and context."""

    @abstractmethod
    def generate(
        self,
        prompt: str,
    ) -> str:
        """Generate text from a prompt."""
        raise NotImplementedError
