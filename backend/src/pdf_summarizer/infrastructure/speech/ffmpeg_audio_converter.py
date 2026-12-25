# src/pdf_summarizer/infrastructure/speech/ffmpeg_audio_converter.py

import subprocess
import tempfile
from pathlib import Path

import imageio_ffmpeg

from pdf_summarizer.application.ports.audio_converter import AudioConverter

MAX_SECONDS = 180


class FfmpegAudioConverter(AudioConverter):
    """Browsers record WebM, Ogg or MP4 audio; the language model expects a common format."""

    def to_mp3(self, recording: bytes) -> bytes:
        with tempfile.TemporaryDirectory(prefix="recording-") as folder:
            source, target = Path(folder) / "recording", Path(folder) / "recording.mp3"
            source.write_bytes(recording)
            result = subprocess.run(
                [
                    imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-loglevel", "error",
                    "-i", str(source), "-t", str(MAX_SECONDS), "-vn", "-ac", "1",
                    "-ar", "16000", "-b:a", "48k", str(target),
                ],
                capture_output=True,
            )  # fmt: skip

            if result.returncode != 0 or not target.is_file() or not target.stat().st_size:
                raise ValueError("Unusable recording.")

            return target.read_bytes()
