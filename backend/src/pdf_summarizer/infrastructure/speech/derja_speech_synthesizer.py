# src/pdf_summarizer/infrastructure/speech/derja_speech_synthesizer.py

import re
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path

import imageio_ffmpeg
import numpy as np

from pdf_summarizer.application.ports.course_generator import CourseGenerator
from pdf_summarizer.application.ports.speech_synthesizer import SpeechSynthesizer
from pdf_summarizer.domain.value_objects.document_language import DocumentLanguage
from pdf_summarizer.shared.errors import VideoRenderError

DERJA = DocumentLanguage.TUNISIAN
SAMPLE_RATE = 24_000
LOUDNESS = 0.09
SILENCE = 0.012
SHORT_PAUSE, COMMA_PAUSE, SENTENCE_PAUSE = 0.04, 0.2, 0.42

TAG = re.compile(r"\[(fr|en)\s*:\s*([^\]]+)\]")
# A term the model forgot to tag is still recognised by its letters.
LATIN = re.compile(r"[A-Za-zÀ-ÖØ-öø-ÿ][A-Za-zÀ-ÖØ-öø-ÿ0-9'’\-]*(?:\s+[A-Za-zÀ-ÖØ-öø-ÿ][\w'’\-]*)*")
LEADING_MARKS = re.compile(r"^[\s.,;:!?،؛؟…]+")
VOWEL_MARKS = re.compile("[\u0640\u064b-\u0652]")


@dataclass(frozen=True, slots=True)
class Piece:
    text: str
    language: DocumentLanguage


class DerjaSpeechSynthesizer(SpeechSynthesizer):
    """Speak Derja with a Tunisian voice, and technical terms in their own language.

    Derja is shown in Latin letters, but Tunisian voices only read Arabic letters. Written
    in Arabic, French and English terms become unrecognisable: the voices of these
    languages say them instead.
    """

    def __init__(
        self, speech: SpeechSynthesizer, generator: CourseGenerator, terms_apart: bool = True
    ) -> None:
        self._speech = speech
        self._generator = generator
        self._terms_apart = terms_apart
        self._pool = ThreadPoolExecutor(max_workers=6, thread_name_prefix="derja-voice")

    def prepare(self, texts: list[str], language: DocumentLanguage) -> list[str]:
        if language is not DERJA:
            return texts

        return self._generator.prepare_derja_voice(texts)

    def synthesize(self, text: str, language: DocumentLanguage, target: Path) -> None:
        if language is not DERJA:
            self._speech.synthesize(text, language, target)
            return

        pieces = split_by_language(text)

        if not self._terms_apart or all(piece.language is DERJA for piece in pieces):
            self._speech.synthesize(TAG.sub(r"\2", text), DERJA, target)
            return

        with tempfile.TemporaryDirectory(prefix="derja-") as folder:
            # The same term often comes back: it is only recorded once.
            unique = list(dict.fromkeys(pieces))
            sounds = dict(
                zip(
                    unique,
                    self._pool.map(
                        lambda item: self._record(item[1], Path(folder) / f"{item[0]}.mp3"),
                        enumerate(unique),
                    ),
                    strict=True,
                )
            )

        track: list[np.ndarray] = []

        for piece in pieces:
            track += [sounds[piece], np.zeros(int(SAMPLE_RATE * _pause(piece.text)), np.float32)]

        _write_mp3(np.concatenate(track), target)

    def _record(self, piece: Piece, path: Path) -> np.ndarray:
        self._speech.synthesize(piece.text, piece.language, path)
        return _even(_read(path))


def split_by_language(text: str) -> list[Piece]:
    """Cut a tagged text into pieces that each belong to one voice."""
    pieces: list[Piece] = []
    position = 0

    for match in TAG.finditer(text):
        _add_derja(pieces, text[position : match.start()])
        _add(pieces, match[2], DocumentLanguage(match[1]))
        position = match.end()

    _add_derja(pieces, text[position:])
    return pieces


def _add_derja(pieces: list[Piece], text: str) -> None:
    position = 0

    for match in LATIN.finditer(text):
        _add(pieces, text[position : match.start()], DERJA)
        _add(pieces, match[0], DocumentLanguage.FRENCH)
        position = match.end()

    _add(pieces, text[position:], DERJA)


def _add(pieces: list[Piece], text: str, language: DocumentLanguage) -> None:
    marks = LEADING_MARKS.match(text)

    # Punctuation belongs to the words before it: it gives them the right intonation.
    if marks and marks[0].strip() and pieces:
        last = pieces[-1]
        pieces[-1] = Piece(last.text + marks[0].strip(), last.language)

    text = LEADING_MARKS.sub("", text).strip()
    bare = VOWEL_MARKS.sub("", text)

    # An article alone would be spelled out: "alif, lam".
    if any(character.isalnum() for character in bare) and bare not in ("ال", "ل"):
        pieces.append(Piece(text, language))


def _pause(text: str) -> float:
    if text[-1] in ".!?؟…:":
        return SENTENCE_PAUSE

    return COMMA_PAUSE if text[-1] in ",;،؛" else SHORT_PAUSE


def _read(path: Path) -> np.ndarray:
    result = subprocess.run(
        [
            imageio_ffmpeg.get_ffmpeg_exe(), "-loglevel", "error", "-i", str(path),
            "-f", "s16le", "-ac", "1", "-ar", str(SAMPLE_RATE), "-",
        ],
        capture_output=True,
    )  # fmt: skip

    if result.returncode != 0:
        raise VideoRenderError("La voix reçue est illisible. Réessaie.")

    return np.frombuffer(result.stdout, np.int16).astype(np.float32) / 32768


def _even(sound: np.ndarray) -> np.ndarray:
    """Cut the silence around the words, and give every voice the same loudness."""
    loud = np.flatnonzero(np.abs(sound) > SILENCE)

    if not loud.size:
        return sound[:0]

    margin = int(SAMPLE_RATE * 0.02)
    sound = sound[max(0, loud[0] - margin) : loud[-1] + margin]
    level = float(np.sqrt(np.mean(sound**2)))
    peak = float(np.abs(sound).max())
    sound = sound * min(LOUDNESS / level, 0.97 / peak)

    # Without a short fade, each cut would click.
    fade = min(margin, len(sound) // 2)
    ramp = np.linspace(0, 1, fade, dtype=np.float32)
    sound[:fade] *= ramp
    sound[len(sound) - fade :] *= ramp[::-1]
    return sound


def _write_mp3(sound: np.ndarray, target: Path) -> None:
    result = subprocess.run(
        [
            imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-loglevel", "error",
            "-f", "s16le", "-ac", "1", "-ar", str(SAMPLE_RATE), "-i", "-",
            "-b:a", "64k", "-f", "mp3", str(target),
        ],
        input=(sound * 32767).astype(np.int16).tobytes(),
        capture_output=True,
    )  # fmt: skip

    if result.returncode != 0:
        raise VideoRenderError("La voix n'a pas pu être enregistrée. Réessaie.")
