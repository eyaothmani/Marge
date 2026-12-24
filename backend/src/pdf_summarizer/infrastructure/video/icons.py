# src/pdf_summarizer/infrastructure/video/icons.py

"""Line icons from Lucide (ISC licence, https://lucide.dev), drawn on a 24 x 24 grid.

The frontend uses the same file: frontend/src/shared/ui/icons.json.
"""

import json
from pathlib import Path

ICONS: dict[str, str] = json.loads(
    (Path(__file__).parent / "assets" / "icons.json").read_text(encoding="utf-8")
)

FALLBACK = "lightbulb"


def icon_svg(name: str, color: str, stroke: float) -> str:
    body = ICONS.get(name, ICONS[FALLBACK])
    # MuPDF does not resolve "currentColor".
    body = body.replace("currentColor", color)
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" '
        f'fill="none" stroke="{color}" stroke-width="{stroke}" '
        f'stroke-linecap="round" stroke-linejoin="round">{body}</svg>'
    )
