import pytest

from pdf_summarizer.domain.services.calculation_checker import find_wrong_equality


@pytest.mark.parametrize(
    "text",
    [
        "W = 64 × 1024 × 8 = 524 288 bits",
        "D = 524 288 / 0,1 = 5 242 880 bit/s ≈ 5,2 Mbit/s",
        "x = (3 + 4)^2 = 49",
        "12 / 48 = 25 %",
        "64 Ko = 65 536 octets",
        "D = W / RTT",
        "1,000 × 2 = 2,000",
        "7 / 3 ≈ 2,33",
        "10 / 0 = 4",
        "Texte sans calcul",
    ],
)
def test_right_or_unreadable_lines_are_accepted(text: str) -> None:
    assert find_wrong_equality(text) is None


@pytest.mark.parametrize(
    ("text", "wrong"),
    [
        ("W = 64 × 1024 × 8 = 542 288 bits", "64 × 1024 × 8 = 542 288 bits"),
        ("12 + 30 = 43", "12 + 30 = 43"),
        ("D = 100 / 4 = 25 = 26", "25 = 26"),
        ("5 − 8 = 3 m", "5 − 8 = 3 m"),
    ],
)
def test_wrong_lines_are_found(text: str, wrong: str) -> None:
    assert find_wrong_equality(text) == wrong
