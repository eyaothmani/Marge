# src/pdf_summarizer/infrastructure/video/notebook_video_renderer.py

import json
import re
import subprocess
import tempfile
import wave
from collections.abc import Callable, Iterator
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path

import imageio_ffmpeg
import numpy as np

from pdf_summarizer.application.ports.speech_synthesizer import SpeechSynthesizer
from pdf_summarizer.application.ports.video_renderer import (
    ProgressCallback,
    VideoRenderer,
)
from pdf_summarizer.domain.entities.course import Course, CourseSection
from pdf_summarizer.domain.entities.visual import Visual
from pdf_summarizer.domain.value_objects.document_language import DocumentLanguage
from pdf_summarizer.infrastructure.video.notebook import (
    HEIGHT,
    SCALE,
    WIDTH,
    Notebook,
    Page,
)
from pdf_summarizer.shared.errors import VideoRenderError

SAMPLE_RATE = 44_100
FPS = 25
PAUSE_SECONDS = 0.45
THINKING_SECONDS = 3.0  # silence after the quiz question
FADE_SECONDS = 0.3
WRITING_SECONDS = 0.55
BLINK_EVERY = 92  # frames
SUBTITLE_MAX_CHARACTERS = 90

WORDS = {
    DocumentLanguage.FRENCH: {
        "plan": "Le plan du cours",
        "recap": "À retenir",
        "recap_voice": "Récapitulons.",
        "quiz": "À toi de jouer",
        "quiz_voice": "À toi de jouer.",
        "answer": "La bonne réponse :",
    },
    DocumentLanguage.ENGLISH: {
        "plan": "What we will cover",
        "recap": "Remember",
        "recap_voice": "Let's recap.",
        "quiz": "Your turn",
        "quiz_voice": "Your turn.",
        "answer": "The right answer:",
    },
    DocumentLanguage.TUNISIAN: {
        "plan": "Chnowa bech na9raw",
        "recap": "Lezem tetfakkar",
        "recap_voice": "Hayya nraj3ou l mohem.",
        "quiz": "Dawrek tawa",
        "quiz_voice": "Dawrek tawa.",
        "answer": "L ijeba s7i7a :",
    },
}


@dataclass(slots=True)
class Scene:
    narration: str
    draw: Callable[[Notebook], Page]
    chapter: str | None = None
    pause: float = PAUSE_SECONDS


class NotebookVideoRenderer(VideoRenderer):
    """Build the video from an animated notebook, a synthetic voice and ffmpeg."""

    def __init__(self, speech: SpeechSynthesizer, notebook: Notebook | None = None) -> None:
        self._speech = speech
        self._notebook = notebook or Notebook()

    def render(
        self,
        course: Course,
        section_index: int | None,
        language: DocumentLanguage,
        target_dir: Path,
        on_progress: ProgressCallback,
    ) -> None:
        scenes = build_scenes(course, section_index, language)
        self._notebook.decimal_mark = "." if language is DocumentLanguage.ENGLISH else ","

        with tempfile.TemporaryDirectory(prefix="course-video-") as folder:
            work = Path(folder)
            durations = self._record(scenes, language, work, on_progress)
            self._film(scenes, durations, work / "voice.wav", target_dir / "video.mp4", on_progress)

        (target_dir / "subtitles.vtt").write_text(
            build_subtitles(scenes, durations), encoding="utf-8"
        )
        (target_dir / "chapters.json").write_text(
            json.dumps(build_chapters(scenes, durations), ensure_ascii=False), encoding="utf-8"
        )

    def _record(
        self,
        scenes: list[Scene],
        language: DocumentLanguage,
        work: Path,
        on_progress: ProgressCallback,
    ) -> list[float]:
        spoken = self._speech.prepare([scene.narration for scene in scenes], language)

        def speak(index: int) -> Path:
            raw = work / f"voice-{index}.mp3"
            sound = work / f"voice-{index}.wav"
            self._speech.synthesize(spoken[index], language, raw)
            _ffmpeg("-i", str(raw), "-ar", str(SAMPLE_RATE), "-ac", "1", "-sample_fmt", "s16",
                    str(sound))  # fmt: skip
            return sound

        durations: list[float] = []

        with (
            ThreadPoolExecutor(max_workers=3) as pool,
            wave.open(str(work / "voice.wav"), "wb") as track,
        ):
            track.setnchannels(1)
            track.setsampwidth(2)
            track.setframerate(SAMPLE_RATE)

            for index, sound in enumerate(pool.map(speak, range(len(scenes)))):
                with wave.open(str(sound), "rb") as part:
                    frames = part.getnframes()
                    track.writeframes(part.readframes(frames))

                silence = int(SAMPLE_RATE * scenes[index].pause)
                track.writeframes(b"\x00\x00" * silence)
                durations.append((frames + silence) / SAMPLE_RATE)
                on_progress(0.4 * (index + 1) / len(scenes))

        return durations

    def _film(
        self,
        scenes: list[Scene],
        durations: list[float],
        voice: Path,
        target: Path,
        on_progress: ProgressCallback,
    ) -> None:
        width, height = int(WIDTH * SCALE), int(HEIGHT * SCALE)
        command = [
            imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-loglevel", "error",
            "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{width}x{height}", "-r", str(FPS),
            "-i", "-", "-i", str(voice),
            "-vf", "format=yuv420p",
            "-c:v", "libx264", "-preset", "veryfast", "-tune", "animation", "-crf", "21",
            "-g", str(FPS * 5),
            "-c:a", "aac", "-b:a", "128k",
            "-movflags", "+faststart", str(target),
        ]  # fmt: skip

        # ffmpeg writes its messages to a file: a full stderr pipe would block it.
        with (
            tempfile.TemporaryFile() as messages,
            subprocess.Popen(command, stdin=subprocess.PIPE, stderr=messages) as process,
        ):
            assert process.stdin is not None
            previous: np.ndarray | None = None
            mouths = mouth_shapes(voice)
            shown = 0
            clock = 0.0

            try:
                for index, (scene, duration) in enumerate(zip(scenes, durations, strict=True)):
                    page = scene.draw(self._notebook)
                    # Count from the global clock, so that rounding never adds up.
                    count = round((clock + duration) * FPS) - round(clock * FPS)
                    for frame in animate(page, previous, count, duration - scene.pause):
                        mouth = mouths[shown] if shown < len(mouths) else 0
                        blink = shown % BLINK_EVERY < 4
                        sprite, x, y = self._notebook.teacher(page.teacher, mouth, blink)
                        frame = frame.copy()
                        frame[y : y + sprite.shape[0], x : x + sprite.shape[1]] = sprite
                        process.stdin.write(frame.data)
                        shown += 1
                    previous = page.end
                    clock += duration
                    on_progress(0.4 + 0.6 * (index + 1) / len(scenes))
                process.stdin.close()
            except OSError:
                pass  # ffmpeg stopped early: its message is reported below.

            if process.wait() != 0:
                messages.seek(0)
                detail = messages.read().decode("utf-8", "replace").strip()[-300:]
                raise VideoRenderError(f"ffmpeg : {detail}")


def mouth_shapes(voice: Path) -> list[int]:
    """How wide the mouth opens on each frame, from the loudness of the voice."""
    with wave.open(str(voice), "rb") as sound:
        samples = np.frombuffer(sound.readframes(sound.getnframes()), np.int16)

    size = SAMPLE_RATE // FPS
    blocks = samples[: len(samples) // size * size].reshape(-1, size).astype(np.float32)

    if not len(blocks):
        return []

    loudness = np.sqrt((blocks**2).mean(axis=1))
    # Compare with loud speech rather than with the peak, which may be a single click.
    reference = float(np.percentile(loudness, 95)) or 1.0
    return [int(level) for level in np.digitize(loudness / reference, (0.12, 0.45, 0.8))]


def animate(
    page: Page, previous: np.ndarray | None, count: int, speaking: float
) -> Iterator[np.ndarray]:
    """Turn the page, then write each zone from left to right while the voice speaks."""
    groups = max((reveal.group for reveal in page.reveals), default=0) + 1
    step = max(0.0, speaking * 0.8 - WRITING_SECONDS) / groups
    seen: dict[int, int] = {}
    timeline: list[tuple[float, tuple[int, int, int, int]]] = []

    for reveal in page.reveals:
        rank = seen.get(reveal.group, 0)
        seen[reveal.group] = rank + 1
        start = FADE_SECONDS + reveal.group * step + rank * min(0.3, step / 3)
        x0, y0, x1, y1 = (round(value * SCALE) for value in reveal.box)
        timeline.append((start, (max(0, x0), max(0, y0), x1, y1)))

    canvas = page.start.copy()

    for number in range(count):
        time = number / FPS

        if number == count - 1:
            yield page.end
        elif previous is not None and time < FADE_SECONDS:
            weight = int(256 * time / FADE_SECONDS)
            mixed = previous.astype(np.uint16) * (256 - weight) + page.start * np.uint16(weight)
            yield (mixed >> 8).astype(np.uint8)
        else:
            for start, (x0, y0, x1, y1) in timeline:
                progress = (time - start) / WRITING_SECONDS
                if 0 < progress < 1 + 1 / (FPS * WRITING_SECONDS):
                    eased = 1 - (1 - min(1.0, progress)) ** 2
                    edge = x0 + round((x1 - x0) * eased)
                    canvas[y0:y1, x0:edge] = page.end[y0:y1, x0:edge]
            yield canvas


def build_scenes(
    course: Course, section_index: int | None, language: DocumentLanguage
) -> list[Scene]:
    """Hook, plan, one drawing per idea, recap and a question. A single section is shorter."""
    words = WORDS.get(language, WORDS[DocumentLanguage.FRENCH])

    if section_index is not None:
        return _section_scenes(course.sections[section_index], section_index + 1)

    scenes = [
        Scene(course.hook or course.title, lambda n: n.opening(course), course.title),
        Scene(course.summary, lambda n: n.plan(course, words["plan"])),
    ]

    for number, section in enumerate(course.sections, start=1):
        scenes += _section_scenes(section, number)

    if course.key_points:
        spoken = " ".join(f"{point.text.rstrip('.')}." for point in course.key_points[:6])
        scenes.append(
            Scene(
                f"{words['recap_voice']} {spoken}",
                lambda n: n.recap(course, words["recap"]),
                words["recap"],
            )
        )

    if course.quiz:
        question = course.quiz[0]
        answer = question.options[question.answer_index]
        scenes += [
            Scene(
                f"{words['quiz_voice']} {question.question}",
                lambda n: n.quiz(question, words["quiz"], answered=False),
                words["quiz"],
                THINKING_SECONDS,
            ),
            Scene(
                f"{words['answer']} {answer.rstrip('.')}. {question.explanation}".strip(),
                lambda n: n.quiz(question, words["quiz"], answered=True),
                pause=1.5,
            ),
        ]

    return scenes


def _section_scenes(section: CourseSection, number: int) -> list[Scene]:
    def idea(headline: str, visual: Visual, section_card: bool) -> Callable[[Notebook], Page]:
        return lambda n: n.idea(section, number, headline, visual, section_card)

    return [
        Scene(
            section.introduction or section.title,
            idea(section.title, section.visual, True),
            section.title,
        ),
        *(Scene(beat.narration, idea(beat.point, beat.visual, False)) for beat in section.beats),
    ]


def build_chapters(scenes: list[Scene], durations: list[float]) -> list[dict[str, object]]:
    chapters: list[dict[str, object]] = []
    start = 0.0

    for scene, duration in zip(scenes, durations, strict=True):
        if scene.chapter is not None:
            chapters.append({"title": scene.chapter, "start": round(start, 2)})
        start += duration

    return chapters


def build_subtitles(scenes: list[Scene], durations: list[float]) -> str:
    """Share the time of each scene between its lines, in proportion to their length."""
    cues = ["WEBVTT", ""]
    start = 0.0

    for scene, duration in zip(scenes, durations, strict=True):
        lines = _split_lines(scene.narration)
        total = sum(len(line) for line in lines)
        cursor = start

        for line in lines:
            end = cursor + (duration - scene.pause) * len(line) / total
            text = line.replace("&", "&amp;").replace("<", "&lt;")
            cues += [f"{_timestamp(cursor)} --> {_timestamp(end)}", text, ""]
            cursor = end

        start += duration

    return "\n".join(cues)


def _split_lines(text: str) -> list[str]:
    lines: list[str] = []

    for sentence in re.split(r"(?<=[.!?…])\s+", " ".join(text.split())):
        # "4 200 watts" stays on one line.
        sentence = re.sub(r"(?<=\d) (?=\d{3}\b)", "\u00a0", sentence)
        current = ""

        for word in sentence.split(" "):
            if current and len(current) + len(word) + 1 > SUBTITLE_MAX_CHARACTERS:
                lines.append(current)
                current = word
            else:
                current = f"{current} {word}".strip()

        if current:
            lines.append(current)

    return lines


def _timestamp(seconds: float) -> str:
    milliseconds = round(seconds * 1000)
    minutes, rest = divmod(milliseconds, 60_000)
    hours, minutes = divmod(minutes, 60)
    return f"{hours:02}:{minutes:02}:{rest // 1000:02}.{rest % 1000:03}"


def _ffmpeg(*arguments: str) -> None:
    result = subprocess.run(
        [imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-loglevel", "error", *arguments],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )

    if result.returncode != 0:
        raise VideoRenderError(f"ffmpeg : {result.stderr.strip()[-300:]}")
