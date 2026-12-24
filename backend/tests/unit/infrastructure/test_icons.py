from pathlib import Path

import fitz
import pytest

from pdf_summarizer.infrastructure.video import icons

FRONTEND_ICONS = Path(__file__).parents[4] / "frontend/src/shared/ui/icons.json"


@pytest.mark.skipif(not FRONTEND_ICONS.is_file(), reason="Frontend not present")
def test_page_and_video_share_the_same_icons() -> None:
    backend = Path(icons.__file__).parent / "assets" / "icons.json"

    assert backend.read_text(encoding="utf-8") == FRONTEND_ICONS.read_text(encoding="utf-8")


def test_every_icon_leaves_a_mark() -> None:
    for name in icons.ICONS:
        with fitz.open(stream=icons.icon_svg(name, "#000000", 2).encode(), filetype="svg") as svg:
            assert min(svg[0].get_pixmap(alpha=False).samples) < 128, name
