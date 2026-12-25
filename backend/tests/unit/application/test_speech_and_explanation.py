import subprocess
from pathlib import Path
from unittest.mock import MagicMock
from uuid import uuid4

import imageio_ffmpeg
import pytest

from pdf_summarizer.application.use_cases.check_explanation import CheckExplanation
from pdf_summarizer.application.use_cases.read_aloud import ReadAloud
from pdf_summarizer.domain.entities.course import Course
from pdf_summarizer.domain.entities.feedback import UnderstandingLevel
from pdf_summarizer.domain.exceptions import DocumentNotFoundError, InvalidExplanationError
from pdf_summarizer.domain.value_objects.document_language import DocumentLanguage
from pdf_summarizer.infrastructure.llm.gemini_course_generator import GeminiCourseGenerator
from pdf_summarizer.infrastructure.speech.derja_speech_synthesizer import (
    DerjaSpeechSynthesizer,
)
from pdf_summarizer.infrastructure.speech.ffmpeg_audio_converter import FfmpegAudioConverter
from pdf_summarizer.shared.errors import AIServiceError

DERJA, FRENCH = DocumentLanguage.TUNISIAN, DocumentLanguage.FRENCH


def test_part_is_recorded_once(course: Course, tmp_path: Path) -> None:
    courses, generator, speech = MagicMock(), MagicMock(), MagicMock()
    courses.get.return_value = course
    generator.write_speech.return_value = "النص"
    speech.synthesize.side_effect = lambda text, language, target: target.write_bytes(b"mp3")
    use_case = ReadAloud(courses, MagicMock(), generator, speech, str(tmp_path))
    document_id = uuid4()

    use_case.prepare(document_id, DERJA, "section-1")
    use_case.prepare(document_id, DERJA, "section-1")

    assert use_case.path(document_id, DERJA, "section-1").read_bytes() == b"mp3"
    assert "La plante absorbe du CO₂." in generator.write_speech.call_args.args[0]
    speech.synthesize.assert_called_once()

    with pytest.raises(DocumentNotFoundError):
        use_case.prepare(document_id, DERJA, "section-9")


def test_failed_recording_leaves_nothing_to_play(course: Course, tmp_path: Path) -> None:
    courses, speech = MagicMock(), MagicMock()
    courses.get.return_value = course
    speech.synthesize.side_effect = RuntimeError
    use_case = ReadAloud(courses, MagicMock(), MagicMock(), speech, str(tmp_path))
    document_id = uuid4()

    with pytest.raises(RuntimeError):
        use_case.prepare(document_id, FRENCH, "summary")

    assert not use_case.path(document_id, FRENCH, "summary").exists()


def test_only_derja_is_rewritten_for_the_voice() -> None:
    generator = MagicMock()
    generator.to_arabic_letters.return_value = ["مرحبا"]
    speech = DerjaSpeechSynthesizer(MagicMock(), generator)

    assert speech.prepare(["Bonjour"], FRENCH) == ["Bonjour"]
    assert speech.prepare(["Mar7ba"], DERJA) == ["مرحبا"]


def test_missing_text_is_refused() -> None:
    client = MagicMock()
    client.generate_json.return_value = {"texts": ["واحد"]}

    with pytest.raises(AIServiceError):
        GeminiCourseGenerator(client).to_arabic_letters(["wa7ed", "thnin"])


def feedback_data() -> dict:
    return {
        "transcript": "l courant yetba3 thniya wa7da",
        "level": "almost",
        "message": "9rib.",
        "correct": ["Thniya wa7da"],
        "missing": [],
        "mistakes": [{"said": "a", "correction": "b"}],
        "question": "W la tension ?",
    }


def test_written_explanation_is_checked(course: Course) -> None:
    courses, client = MagicMock(), MagicMock()
    courses.get.return_value = course
    client.generate_json.return_value = feedback_data()
    use_case = CheckExplanation(courses, GeminiCourseGenerator(client), MagicMock())

    feedback = use_case.execute(uuid4(), DERJA, 1, " La plante {respire} ")

    assert feedback.level is UnderstandingLevel.ALMOST
    assert feedback.transcript == "La plante {respire}"
    prompt, *_, audio = client.generate_json.call_args.args
    assert "La plante {respire}" in prompt
    assert "La plante absorbe du CO₂." in prompt
    assert audio is None

    with pytest.raises(InvalidExplanationError):
        use_case.execute(uuid4(), DERJA, 1, "  ")


def test_recorded_explanation_is_converted_and_sent(course: Course, tmp_path: Path) -> None:
    recording = tmp_path / "voice.webm"
    subprocess.run(
        [
            imageio_ffmpeg.get_ffmpeg_exe(), "-loglevel", "error",
            "-f", "lavfi", "-i", "sine=duration=1", "-c:a", "libopus", str(recording),
        ],
        check=True,
    )  # fmt: skip
    courses, client = MagicMock(), MagicMock()
    courses.get.return_value = course
    client.generate_json.return_value = feedback_data()
    use_case = CheckExplanation(courses, GeminiCourseGenerator(client), FfmpegAudioConverter())

    feedback = use_case.execute(uuid4(), FRENCH, 0, recording=recording.read_bytes())

    assert feedback.transcript == "l courant yetba3 thniya wa7da"
    audio = client.generate_json.call_args.args[-1]
    assert audio[:3] == b"ID3" or audio[0] == 0xFF

    with pytest.raises(InvalidExplanationError):
        use_case.execute(uuid4(), FRENCH, 0, recording=b"not audio")
