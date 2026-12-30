import json
import re
import subprocess
import wave
from pathlib import Path

import imageio_ffmpeg
import numpy as np
import pytest

from pdf_summarizer.application.ports.speech_synthesizer import SpeechSynthesizer
from pdf_summarizer.domain.entities.course import Course
from pdf_summarizer.domain.entities.visual import (
    ITEM_LIMITS,
    Visual,
    VisualItem,
    VisualType,
)
from pdf_summarizer.domain.value_objects.document_language import DocumentLanguage
from pdf_summarizer.infrastructure.video.notebook_video_renderer import (
    PAUSE_SECONDS,
    SCALE,
    Notebook,
    NotebookVideoRenderer,
    _split_lines,
    animate,
    build_chapters,
    build_scenes,
    build_subtitles,
    mouth_shapes,
)


class SilentSpeech(SpeechSynthesizer):
    """Half a second of silence per text."""

    def synthesize(self, text: str, language: DocumentLanguage, target: Path) -> None:
        with wave.open(str(target), "wb") as sound:
            sound.setnchannels(1)
            sound.setsampwidth(2)
            sound.setframerate(24_000)
            sound.writeframes(b"\x00\x00" * 12_000)


FRENCH = DocumentLanguage.FRENCH


def test_scenes_cover_the_course(course: Course) -> None:
    scenes = build_scenes(course, None, FRENCH)

    # Hook and plan, (introduction + beats) for each section, recap, question and answer.
    assert len(scenes) == 2 + 3 + 2 + 1 + 2
    assert scenes[0].narration == course.hook
    assert scenes[5].narration == "Les échanges de gaz"
    assert [scene.chapter for scene in scenes if scene.chapter] == [
        "La photosynthèse",
        "Le rôle de la lumière",
        "Les échanges de gaz",
        "À retenir",
        "À toi de jouer",
    ]
    assert scenes[-1].narration.startswith("La bonne réponse : Les chloroplastes.")


def test_section_video_has_no_recap(course: Course) -> None:
    assert len(build_scenes(course, 1, FRENCH)) == 2


def test_every_scene_can_be_drawn(course: Course) -> None:
    notebook = Notebook()

    for scene in build_scenes(course, None, FRENCH):
        page = scene.draw(notebook)
        assert page.reveals
        assert (page.start != page.end).any()


@pytest.mark.parametrize("kind", list(VisualType))
@pytest.mark.parametrize("extreme", ["fewest", "most"])
def test_every_drawing_fits_its_limits(course: Course, kind: VisualType, extreme: str) -> None:
    fewest, most = ITEM_LIMITS[kind]
    item = VisualItem("Un libellé assez long", "unknown-icon", "Un détail", ("a", "b", "c"), 12.5)
    visual = Visual(kind, (item,) * (fewest if extreme == "fewest" else most), "Légende")

    page = Notebook().idea(course.sections[0], 1, "Titre", visual, False)

    # Everything drawn belongs to a zone that gets revealed, so nothing pops at the end.
    changed = (page.start != page.end).any(axis=2)
    for reveal in page.reveals:
        x0, y0, x1, y1 = (round(value * SCALE) for value in reveal.box)
        changed[max(0, y0) : y1, max(0, x0) : x1] = False
    assert not changed.any()


def test_animation_writes_progressively(course: Course) -> None:
    page = Notebook().plan(course, "Le plan")

    frames = [frame.copy() for frame in animate(page, None, 50, 1.5)]
    left = [int((frame != page.end).any(axis=2).sum()) for frame in frames]

    assert len(frames) == 50
    assert left == sorted(left, reverse=True)
    assert left[0] > 0
    assert left[-1] == 0


def test_mouth_follows_the_voice(tmp_path: Path) -> None:
    path = tmp_path / "voice.wav"
    silence, speech = np.zeros(22_050, np.int16), np.full(22_050, 8000, np.int16)
    with wave.open(str(path), "wb") as sound:
        sound.setnchannels(1)
        sound.setsampwidth(2)
        sound.setframerate(44_100)
        sound.writeframes(np.concatenate([silence, speech]).tobytes())

    mouths = mouth_shapes(path)

    assert mouths[0] == 0
    assert mouths[-1] == 3


def test_subtitles_and_chapters_follow_durations(course: Course) -> None:
    scenes = build_scenes(course, 0, FRENCH)
    durations = [2.0, 3.0, 65.0]

    subtitles = build_subtitles(scenes, durations)

    assert subtitles.startswith("WEBVTT\n\n00:00:00.000 --> 00:00:01.550\nVoyons")
    assert f"--> 00:01:{10 - PAUSE_SECONDS:06.3f}" in subtitles
    assert build_chapters(scenes, durations) == [{"title": "Le rôle de la lumière", "start": 0.0}]


def test_render_produces_a_synchronised_video(course: Course, tmp_path: Path) -> None:
    progress: list[float] = []

    NotebookVideoRenderer(SilentSpeech()).render(
        course, 0, DocumentLanguage.FRENCH, tmp_path, progress.append
    )

    probe = subprocess.run(
        [imageio_ffmpeg.get_ffmpeg_exe(), "-i", str(tmp_path / "video.mp4")],
        capture_output=True,
        text=True,
    ).stderr

    seconds = float(re.search(r"Duration: 00:00:([\d.]+)", probe)[1])
    assert seconds == pytest.approx(3 * (0.5 + PAUSE_SECONDS), abs=0.1)
    assert "1920x1080" in probe
    assert "Audio: aac" in probe
    assert json.loads((tmp_path / "chapters.json").read_text(encoding="utf-8"))
    assert progress == sorted(progress)


def test_numbers_are_not_cut_between_two_subtitles() -> None:
    for padding in range(60, 90):
        lines = _split_lines("a" * padding + " demande 4 200 watts en tout.")
        assert any("4\u00a0200" in line for line in lines)
