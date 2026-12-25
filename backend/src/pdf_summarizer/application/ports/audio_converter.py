# src/pdf_summarizer/application/ports/audio_converter.py

from abc import ABC, abstractmethod


class AudioConverter(ABC):
    @abstractmethod
    def to_mp3(self, recording: bytes) -> bytes:
        """Convert a browser recording. Raises ValueError when it is not usable audio."""
        raise NotImplementedError
