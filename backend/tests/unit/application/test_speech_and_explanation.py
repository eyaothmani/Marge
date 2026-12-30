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
    split_by_language,
)
from pdf_summarizer.infrastructure.speech.ffmpeg_audio_converter import FfmpegAudioConverter
from pdf_summarizer.shared.errors import AIServiceError

DERJA, FRENCH = DocumentLanguage.TUNISIAN, DocumentLanguage.FRENCH


def test_part_is_recorded_once(course: Course, tmp_path: Path) -> None:
    courses, generator, speech = MagicMock(), MagicMock(), MagicMock()
    courses.get.return_value = course
    speech.prepare.return_value = ["النص"]
    speech.synthesize.side_effect = lambda text, language, target: target.write_bytes(b"mp3")
    use_case = ReadAloud(courses, MagicMock(), generator, speech, str(tmp_path))
    document_id = uuid4()

    use_case.prepare(document_id, DERJA, "section-1")
    use_case.prepare(document_id, DERJA, "section-1")

    assert use_case.path(document_id, DERJA, "section-1").read_bytes() == b"mp3"
    assert "La plante absorbe du CO₂." in speech.prepare.call_args.args[0][0]
    generator.write_speech.assert_not_called()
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
    generator.prepare_derja_voice.return_value = ["مرحبا"]
    speech = DerjaSpeechSynthesizer(MagicMock(), generator)

    assert speech.prepare(["Bonjour"], FRENCH) == ["Bonjour"]
    assert speech.prepare(["Mar7ba"], DERJA) == ["مرحبا"]


def test_technical_terms_leave_the_tunisian_voice() -> None:
    pieces = split_by_language(
        "نَحْسْبُو الـ [en:waiting time]. الـ [fr:le courant] يْزِيدْ، و process آخر"
    )

    assert [(piece.language.value, piece.text) for piece in pieces] == [
        ("tn", "نَحْسْبُو الـ"),
        ("en", "waiting time."),
        ("fr", "le courant"),
        ("tn", "يْزِيدْ، و"),
        ("fr", "process"),
        ("tn", "آخر"),
    ]


def test_each_language_is_said_by_its_own_voice(tmp_path: Path) -> None:
    voice = MagicMock()

    def speak(text: str, language: DocumentLanguage, target: Path) -> None:
        subprocess.run(
            [
                imageio_ffmpeg.get_ffmpeg_exe(), "-loglevel", "error",
                "-f", "lavfi", "-i", "sine=duration=0.5", str(target),
            ],
            check=True,
        )  # fmt: skip

    voice.synthesize.side_effect = speak
    target = tmp_path / "draft.mp3"
    text = "نَحْسْبُو [en:waiting time]. نَحْسْبُو [en:waiting time]."

    DerjaSpeechSynthesizer(voice, MagicMock()).synthesize(text, DERJA, target)

    spoken = {(call.args[0], call.args[1].value) for call in voice.synthesize.call_args_list}
    assert spoken == {("نَحْسْبُو", "tn"), ("waiting time.", "en")}
    assert voice.synthesize.call_count == 2
    assert target.stat().st_size > 5000

    voice.reset_mock()
    DerjaSpeechSynthesizer(voice, MagicMock(), terms_apart=False).synthesize(text, DERJA, target)
    assert voice.synthesize.call_args.args[0] == "نَحْسْبُو waiting time. نَحْسْبُو waiting time."


def test_missing_text_is_refused() -> None:
    client = MagicMock()
    client.generate_json.return_value = {"texts": ["واحد"]}

    with pytest.raises(AIServiceError):
        GeminiCourseGenerator(client).prepare_derja_voice(["wa7ed", "thnin"])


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
