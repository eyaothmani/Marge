# src/pdf_summarizer/infrastructure/video/notebook.py

"""Draw the pages of the video: a school notebook that fills up as the teacher speaks."""

import html
import math
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

import fitz
import numpy as np

from pdf_summarizer.domain.entities.course import Course, CourseSection, QuizQuestion
from pdf_summarizer.domain.entities.visual import Visual, VisualType
from pdf_summarizer.infrastructure.video.icons import icon_svg
from pdf_summarizer.infrastructure.video.teacher import teacher_svg

ASSETS = Path(__file__).parent / "assets"

WIDTH, HEIGHT = 1280, 720
SCALE = 1.5  # 1920 x 1080
MARGIN = 148  # the red line
LEFT, RIGHT = 190, WIDTH - 60
TOP, BOTTOM = 216, 588  # the drawing; subtitles are shown below

PAPER = "#ffffff"
RULE, RULE_FINE = "#dfe2f3", "#f0f2fa"
RED = "#e2506a"
INK, INK_STRONG = "#1d2c6e", "#14204f"
GREEN = "#16704a"
TEXT = "#20253d"
MUTED = "#596080"
HIGHLIGHT = "#ffe88a"

CAPITALS = 0.7  # height of capital letters, relative to the font size

CSS = """
@font-face { font-family: Body; src: url(AtkinsonHyperlegible-Regular.ttf); }
@font-face { font-family: BodyBold; src: url(AtkinsonHyperlegible-Bold.ttf); }
@font-face { font-family: Title; src: url(BricolageGrotesque-Bold.ttf); }
* { margin: 0; padding: 0; }
p { line-height: 1.2; }
"""

Frame = np.ndarray
Box = tuple[float, float, float, float]

# The teacher stands on the bottom edge: in the margin, or large on the first page.
TEACHER_IN_MARGIN: Box = (6, HEIGHT - 156, 142, HEIGHT)
TEACHER_LARGE: Box = (RIGHT - 340, HEIGHT - 391, RIGHT, HEIGHT)


@dataclass(frozen=True, slots=True)
class Reveal:
    """A zone of the page that gets written. Zones of one group appear together."""

    box: Box
    group: int


@dataclass(slots=True)
class Page:
    """The page before and after the scene, and the order in which it fills up."""

    start: Frame
    end: Frame
    reveals: list[Reveal]
    teacher: Box = TEACHER_IN_MARGIN


@dataclass(slots=True)
class _Drawing:
    page: fitz.Page
    reveals: list[Reveal] = field(default_factory=list)
    group: int = 0

    def next(self) -> None:
        self.group += 1

    def reveal(self, box: Box) -> None:
        self.reveals.append(Reveal(box, self.group))


Draw = Callable[[_Drawing], None]


class Notebook:
    def __init__(self) -> None:
        self.decimal_mark = ","
        self._archive = fitz.Archive(str(ASSETS))
        self._teachers: dict[tuple[Box, int, bool], Frame] = {}
        self._icons: dict[tuple[str, str, float], fitz.Document] = {}

    def teacher(self, box: Box, mouth: int, blink: bool) -> tuple[Frame, int, int]:
        """The teacher as opaque pixels, with the position of their top left corner."""
        x0, y0, x1, y1 = (round(value * SCALE) for value in box)
        key = (box, mouth, blink)

        if key not in self._teachers:
            # In the margin she looks at the drawing; on the first page, at the student.
            look = 3 if box == TEACHER_IN_MARGIN else 0
            with fitz.open() as pdf:
                page = self._sheet(pdf)
                svg = teacher_svg(mouth, blink, look).encode()
                with fitz.open(stream=svg, filetype="svg") as drawing:
                    page.show_pdf_page(
                        fitz.Rect(*box), fitz.open(stream=drawing.convert_to_pdf()), 0
                    )
                self._teachers[key] = _pixels(page)[y0:y1, x0:x1].copy()

        return self._teachers[key], x0, y0

    # Scenes

    def opening(self, course: Course) -> Page:
        def draw(d: _Drawing) -> None:
            self._text(d, (LEFT, 90, RIGHT - 60, 330), course.title, 70, "Title", INK_STRONG)
            d.reveal((LEFT, 90, RIGHT, 332))
            d.next()
            for index, section in enumerate(course.sections[:8]):
                x, y = LEFT + (index % 4) * 130, 370 + (index // 4) * 100
                self._icon(d, section.icon, x, y, 68, RED)
                d.reveal((x - 4, y - 4, x + 72, y + 72))
                d.next()

        page = self._page(lambda d: None, draw)
        page.teacher = TEACHER_LARGE
        return page

    def plan(self, course: Course, title: str) -> Page:
        """Show every part of the course at once."""

        def draw(d: _Drawing) -> None:
            self._headline(d, title)
            sections = course.sections
            columns = len(sections) if len(sections) <= 4 else math.ceil(len(sections) / 2)
            rows = math.ceil(len(sections) / columns)
            width = (RIGHT - LEFT) / columns
            height = (BOTTOM - TOP + 20) / rows
            size = 84 if rows == 1 else 58

            for index, section in enumerate(sections):
                d.next()
                x = LEFT + (index % columns) * width
                y = TOP + (index // columns) * height + (50 if rows == 1 else 0)
                self._icon(d, section.icon, x + (width - size) / 2, y, size, RED)
                self._text(
                    d,
                    (x + 8, y + size + 12, x + width - 8, y + size + (110 if rows == 1 else 96)),
                    section.title,
                    25,
                    "BodyBold",
                    INK,
                    "center",
                )
                d.reveal((x, y - 4, x + width, y + size + 114))

        return self._page(lambda d: None, draw)

    def idea(
        self, section: CourseSection, number: int, headline: str, visual: Visual, section_card: bool
    ) -> Page:
        """One idea: a headline and its drawing."""

        def static(d: _Drawing) -> None:
            self._text(d, (24, 40, MARGIN - 22, 110), str(number), 54, "Title", RED, "right")
            self._icon(d, section.icon, MARGIN - 70, 116, 48, RED)
            if not section_card:
                self._text(d, (LEFT, 42, RIGHT, 72), section.title, 22, "Body", MUTED)

        def draw(d: _Drawing) -> None:
            self._headline(d, headline)
            _DRAWERS[visual.type](self, d, visual)

        return self._page(static, draw)

    def recap(self, course: Course, title: str) -> Page:
        def draw(d: _Drawing) -> None:
            self._headline(d, title)
            points = course.key_points[:6]
            height = min(82.0, (BOTTOM - TOP + 10) / max(1, len(points)))

            for index, point in enumerate(points):
                d.next()
                y = TOP - 10 + index * height
                size = height * 0.62
                self._icon(d, point.icon, LEFT, y + (height - size) / 2, size, RED)
                self._text(
                    d, (LEFT + 80, y, RIGHT, y + height), point.text, 29, "Body", TEXT, "left"
                )
                d.reveal((LEFT - 4, y, RIGHT, y + height))

        return self._page(lambda d: None, draw)

    def quiz(self, question: QuizQuestion, title: str, answered: bool) -> Page:
        """The question first, then the same page with the right answer highlighted."""

        def base(d: _Drawing, highlight: bool) -> None:
            self._text(d, (LEFT, 42, RIGHT, 72), title, 22, "Body", MUTED)
            self._text(d, (LEFT, 80, RIGHT, 196), question.question, 40, "Title", INK_STRONG)
            d.reveal((LEFT, 40, RIGHT, 200))
            count = len(question.options)
            height = min(84.0, (BOTTOM - TOP + 10) / count)

            for index, option in enumerate(question.options):
                if not highlight:
                    d.next()
                y = TOP + index * height
                box = (LEFT, y, RIGHT, y + height - 14)
                right = highlight and index == question.answer_index
                self._box(d, box, GREEN if right else INK, HIGHLIGHT if right else PAPER)
                self._text(
                    d,
                    (box[0] + 24, box[1], box[2] - 80, box[3]),
                    option,
                    27,
                    "BodyBold" if right else "Body",
                    TEXT,
                )
                if right:
                    self._icon(d, "check", RIGHT - 62, y + (height - 14 - 40) / 2, 40, GREEN)
                if right or not highlight:
                    d.reveal((LEFT - 3, y - 3, RIGHT + 3, y + height - 11))

        if not answered:
            return self._page(lambda d: None, lambda d: base(d, False))

        start = self._page(lambda d: None, lambda d: base(d, False)).end
        end = self._page(lambda d: None, lambda d: base(d, True))
        # Only the right answer changes.
        return Page(start, end.end, [Reveal(end.reveals[-1].box, 0)])

    # Drawings

    def _focus(self, d: _Drawing, visual: Visual) -> None:
        item = visual.items[0]
        center = (LEFT + RIGHT) / 2
        self._icon(d, item.icon, center - 95, TOP, 190, INK, 1.4)
        d.reveal((center - 100, TOP - 4, center + 100, TOP + 196))
        d.next()
        self._text(d, (LEFT, 420, RIGHT, 484), item.label, 36, "BodyBold", INK, "center")
        self._text(d, (LEFT + 60, 488, RIGHT - 60, BOTTOM), item.detail, 27, "Body", TEXT,
                   "center", "top")  # fmt: skip
        d.reveal((LEFT, 416, RIGHT, BOTTOM))

    def _relation(self, d: _Drawing, visual: Visual) -> None:
        count = len(visual.items)
        width = 270 if count == 2 else 230
        gap = (RIGHT - LEFT - width * count) / (count - 1)
        middle = 350.0

        for index, item in enumerate(visual.items):
            x = LEFT + index * (width + gap)
            self._icon(d, item.icon, x + width / 2 - 65, middle - 65, 130, INK, 1.5)
            self._text(d, (x, 432, x + width, 520), item.label, 30, "BodyBold", INK,
                       "center", "top")  # fmt: skip
            d.reveal((x, middle - 70, x + width, 524))
            d.next()

            if index < count - 1:
                start, end = x + width / 2 + 90, x + width + gap + width / 2 - 90
                self._arrow(d, (start, middle), (end, middle))
                self._text(d, (start, middle - 100, end, middle - 18), item.detail, 25,
                           "BodyBold", RED, "center", "bottom")  # fmt: skip
                d.reveal((start - 4, middle - 104, end + 4, middle + 16))

    def _steps(self, d: _Drawing, visual: Visual, returns: bool = False) -> None:
        items = visual.items
        gap = 48.0
        width = min((RIGHT - LEFT - gap * (len(items) - 1)) / len(items), 270.0)
        x = LEFT + (RIGHT - LEFT - width * len(items) - gap * (len(items) - 1)) / 2
        first = x
        top, bottom = (TOP + 6, 440.0) if returns else (TOP + 40, 490.0)
        middle = (top + bottom) / 2

        for index, item in enumerate(items):
            if index:
                self._arrow(d, (x - gap + 6, middle), (x - 6, middle))
                d.reveal((x - gap + 4, middle - 14, x - 3, middle + 14))
            self._box(d, (x, top, x + width, bottom), INK, PAPER)
            self._icon(d, item.icon, x + width / 2 - 38, top + 24, 76, RED)
            self._text(d, (x + 10, top + 108, x + width - 10, bottom - 10), item.label, 26,
                       "BodyBold", INK, "center")  # fmt: skip
            d.reveal((x - 3, top - 3, x + width + 3, bottom + 3))
            d.next()
            x += width + gap

        if returns:
            start, end = x - gap - width / 2, first + width / 2
            low = bottom + 74
            self._line(d, [(start, bottom + 8), (start, low), (end, low), (end, bottom + 24)])
            self._head(d, (end, bottom + 8), -math.pi / 2)
            d.reveal((end - 14, bottom + 5, start + 6, low + 6))

    def _cycle(self, d: _Drawing, visual: Visual) -> None:
        self._steps(d, visual, returns=True)

    def _compare(self, d: _Drawing, visual: Visual) -> None:
        middle = (LEFT + RIGHT) / 2
        half = middle - LEFT
        rows = max((len(item.points) for item in visual.items), default=0)

        for index, (item, color) in enumerate(zip(visual.items, (INK, RED), strict=True)):
            x = LEFT + index * half + (24 if index else 0)
            right = x + half - 24
            self._icon(d, item.icon, x, TOP - 6, 84, color)
            self._text(d, (x + 104, TOP - 6, right, TOP + 78), item.label, 34, "BodyBold", color)
            d.reveal((x - 4, TOP - 10, right, TOP + 82))

        self._line(d, [(middle, TOP), (middle, BOTTOM - 10)], RULE, 3)
        d.reveal((middle - 3, TOP, middle + 3, BOTTOM))

        for row in range(min(rows, 4)):
            d.next()
            y = TOP + 104 + row * 66
            for index, (item, color) in enumerate(zip(visual.items, (INK, RED), strict=True)):
                if row >= len(item.points):
                    continue
                x = LEFT + index * half + (24 if index else 0)
                d.page.draw_circle((x + 9, y + 29), 6, color=None, fill=_rgb(color))
                self._text(d, (x + 32, y, x + half - 30, y + 58), item.points[row], 27, "Body",
                           TEXT)  # fmt: skip
                d.reveal((x, y, x + half - 26, y + 62))

    def _chart(self, d: _Drawing, visual: Visual) -> None:
        items = visual.items
        height = min(86.0, (BOTTOM - TOP) / len(items))
        largest = max(item.value for item in items)
        zero, full = LEFT + 270, RIGHT - 210
        top = TOP + (BOTTOM - TOP - height * len(items)) / 2

        for index, item in enumerate(items):
            y = top + index * height
            end = zero + max(4.0, (full - zero) * item.value / largest)
            bar = height * 0.52
            self._text(d, (LEFT, y, zero - 20, y + height), item.label, 27, "BodyBold", INK,
                       "right")  # fmt: skip
            d.page.draw_rect(
                fitz.Rect(zero, y + (height - bar) / 2, end, y + (height + bar) / 2),
                color=None,
                fill=_rgb(RED if item.value == largest else INK),
            )
            value = f"{_number(item.value, self.decimal_mark)} {visual.caption}".strip()
            self._text(d, (end + 14, y, RIGHT, y + height), value, 27, "BodyBold", TEXT)
            d.reveal((LEFT, y, RIGHT, y + height))
            d.next()

    def _formula(self, d: _Drawing, visual: Visual) -> None:
        band = (LEFT + 60, TOP + 4, RIGHT - 60, TOP + 150)
        d.page.draw_rect(fitz.Rect(*band), color=None, fill=_rgb(HIGHLIGHT))
        self._text(d, band, visual.caption, 74, "BodyBold", INK_STRONG, "center")
        d.reveal(band)
        width = (RIGHT - LEFT) / len(visual.items)

        for index, item in enumerate(visual.items):
            d.next()
            x = LEFT + index * width
            self._text(d, (x + 8, 392, x + width - 8, 452), item.label, 42, "BodyBold", RED,
                       "center")  # fmt: skip
            self._text(d, (x + 12, 458, x + width - 12, BOTTOM), item.detail, 26, "Body", TEXT,
                       "center", "top")  # fmt: skip
            d.reveal((x, 388, x + width, BOTTOM))

    def _calculation(self, d: _Drawing, visual: Visual) -> None:
        self._text(d, (LEFT, TOP - 14, RIGHT, TOP + 34), visual.caption, 27, "Body", MUTED)
        d.reveal((LEFT, TOP - 14, RIGHT, TOP + 36))
        top = TOP + 44
        height = min(100.0, (BOTTOM + 10 - top) / len(visual.items))

        for index, item in enumerate(visual.items):
            y = top + index * height
            last = index == len(visual.items) - 1
            box = (LEFT, y, RIGHT, y + height - 8)
            if last:
                d.page.draw_rect(fitz.Rect(*box), color=None, fill=_rgb(HIGHLIGHT))
            self._text(d, (LEFT + 18, y, LEFT + 660, y + height - 8), item.label, 32, "BodyBold",
                       INK_STRONG if last else INK)  # fmt: skip
            self._text(d, (LEFT + 690, y, RIGHT - 14, y + height - 8), item.detail, 24, "Body",
                       TEXT)  # fmt: skip
            d.reveal((LEFT - 1, y - 1, RIGHT + 1, y + height - 7))
            d.next()

    def _tree(self, d: _Drawing, visual: Visual) -> None:
        center = (LEFT + RIGHT) / 2
        root = (center - 210, TOP - 6, center + 210, TOP + 62)
        d.page.draw_rect(fitz.Rect(*root), color=None, fill=_rgb(INK), radius=0.12)
        self._text(d, (root[0] + 14, root[1], root[2] - 14, root[3]), visual.caption, 30,
                   "BodyBold", PAPER, "center")  # fmt: skip
        d.reveal((root[0] - 2, root[1] - 2, root[2] + 2, root[3]))

        items = visual.items
        width = (RIGHT - LEFT) / len(items)
        fork, low = TOP + 100, TOP + 136
        self._line(d, [(center, TOP + 62), (center, fork)])
        self._line(d, [(LEFT + width / 2, fork), (RIGHT - width / 2, fork)], INK)
        d.reveal((LEFT, TOP + 61, RIGHT, fork + 3))

        for index, item in enumerate(items):
            d.next()
            x = LEFT + index * width
            middle = x + width / 2
            self._line(d, [(middle, fork), (middle, low)])
            self._icon(d, item.icon, middle - 44, low + 12, 88, RED)
            self._text(d, (x + 6, low + 108, x + width - 6, low + 172), item.label, 27,
                       "BodyBold", INK, "center", "top")  # fmt: skip
            self._text(d, (x + 8, low + 172, x + width - 8, BOTTOM + 14), item.detail, 21, "Body",
                       TEXT, "center", "top")  # fmt: skip
            d.reveal((x, fork + 3, x + width, BOTTOM + 14))

    # Tools

    def _page(self, static: Draw, draw: Draw) -> Page:
        with fitz.open() as pdf:
            before = _Drawing(self._sheet(pdf))
            static(before)
            start = _pixels(before.page)
            after = _Drawing(self._sheet(pdf))
            static(after)
            after.reveals.clear()
            draw(after)
            return Page(start, _pixels(after.page), after.reveals)

    def _sheet(self, pdf: fitz.Document) -> fitz.Page:
        """French "Seyès" ruling, very light so that it stays behind the drawing."""
        page = pdf.new_page(width=WIDTH, height=HEIGHT)
        fine, strong = page.new_shape(), page.new_shape()

        for index in range(1, HEIGHT // 10):
            shape = strong if index % 4 == 0 else fine
            shape.draw_line((0, index * 10), (WIDTH, index * 10))
        for index in range(1, WIDTH // 40 + 1):
            strong.draw_line((MARGIN - 160 + index * 40, 0), (MARGIN - 160 + index * 40, HEIGHT))

        fine.finish(color=_rgb(RULE_FINE), width=0.8)
        strong.finish(color=_rgb(RULE), width=0.8)
        fine.commit()
        strong.commit()
        page.draw_line((MARGIN, 0), (MARGIN, HEIGHT), color=_rgb(RED), width=2.5)
        return page

    def _headline(self, d: _Drawing, text: str) -> None:
        self._text(d, (LEFT, 78, RIGHT, 190), text, 46, "Title", INK_STRONG)
        d.reveal((LEFT, 76, RIGHT, 192))

    def _icon(
        self,
        d: _Drawing,
        name: str,
        x: float,
        y: float,
        size: float,
        color: str,
        stroke: float = 1.8,
    ) -> None:
        key = (name, color, stroke)
        if key not in self._icons:
            with fitz.open(stream=icon_svg(*key).encode(), filetype="svg") as svg:
                self._icons[key] = fitz.open(stream=svg.convert_to_pdf(), filetype="pdf")
        d.page.show_pdf_page(fitz.Rect(x, y, x + size, y + size), self._icons[key], 0)

    def _box(self, d: _Drawing, box: Box, color: str, fill: str) -> None:
        rect = fitz.Rect(*box)
        radius = min(0.5, 10 / min(rect.width, rect.height))
        d.page.draw_rect(rect, color=_rgb(color), fill=_rgb(fill), width=2.5, radius=radius)

    def _line(
        self, d: _Drawing, points: list[tuple[float, float]], color: str = INK, width: float = 3
    ) -> None:
        d.page.draw_polyline(points, color=_rgb(color), width=width, lineJoin=1)

    def _arrow(self, d: _Drawing, start: tuple[float, float], end: tuple[float, float]) -> None:
        self._line(d, [start, (end[0] - 12, end[1])], RED, 4)
        self._head(d, end, 0, RED)

    def _head(self, d: _Drawing, tip: tuple[float, float], angle: float, color: str = INK) -> None:
        corners = [tip]
        for side in (-1, 1):
            corners.append(
                (
                    tip[0] - 17 * math.cos(angle) - side * 10 * math.sin(angle),
                    tip[1] - 17 * math.sin(angle) + side * 10 * math.cos(angle),
                )
            )
        d.page.draw_polyline(corners, color=None, fill=_rgb(color), closePath=True)

    def _text(
        self,
        d: _Drawing,
        box: Box,
        text: str,
        size: int,
        font: str,
        color: str,
        align: str = "left",
        vertical: str = "middle",
    ) -> None:
        if not text.strip():
            return

        rect = fitz.Rect(*box)

        # Shrink until it fits, words kept whole; then align the block in its box.
        longest = max(text.split(), key=len)
        while True:
            markup = (
                f'<p style="font-family:{font};font-size:{size}px;color:{color};'
                f'text-align:{align}">{html.escape(text)}</p>'
            )
            with fitz.open() as scratch:
                page = scratch.new_page(width=WIDTH, height=HEIGHT)
                spare, _ = page.insert_htmlbox(
                    rect, markup, css=CSS, archive=self._archive, scale_low=1
                )
                baselines = [
                    span["origin"][1]
                    for block in page.get_text("dict")["blocks"]
                    for line in block.get("lines", [])
                    for span in line["spans"]
                ]
            fits = spare >= 0 and self._width(longest, size, font) <= rect.width
            if fits or size <= 12:
                break
            size -= 1

        if baselines and spare >= 0 and vertical != "top":
            top, bottom = min(baselines) - CAPITALS * size, max(baselines)
            if vertical == "bottom":
                shift = rect.y1 - 0.3 * size - bottom
            else:
                shift = (rect.y0 + rect.y1 - top - bottom) / 2
            rect += (0, shift, 0, shift)

        d.page.insert_htmlbox(rect, markup, css=CSS, archive=self._archive, scale_low=0)

    def _width(self, word: str, size: int, font: str) -> float:
        return _FONTS[font].text_length(word, fontsize=size)


_FONTS = {
    "Body": fitz.Font(fontfile=str(ASSETS / "AtkinsonHyperlegible-Regular.ttf")),
    "BodyBold": fitz.Font(fontfile=str(ASSETS / "AtkinsonHyperlegible-Bold.ttf")),
    "Title": fitz.Font(fontfile=str(ASSETS / "BricolageGrotesque-Bold.ttf")),
}

_DRAWERS: dict[VisualType, Callable[[Notebook, _Drawing, Visual], None]] = {
    VisualType.FOCUS: Notebook._focus,
    VisualType.RELATION: Notebook._relation,
    VisualType.STEPS: Notebook._steps,
    VisualType.CYCLE: Notebook._cycle,
    VisualType.COMPARE: Notebook._compare,
    VisualType.CHART: Notebook._chart,
    VisualType.CALCULATION: Notebook._calculation,
    VisualType.FORMULA: Notebook._formula,
    VisualType.TREE: Notebook._tree,
}


def _rgb(color: str) -> tuple[float, float, float]:
    red, green, blue = (int(color[index : index + 2], 16) / 255 for index in (1, 3, 5))
    return red, green, blue


def _pixels(page: fitz.Page) -> Frame:
    pixmap = page.get_pixmap(matrix=fitz.Matrix(SCALE, SCALE), alpha=False)
    return np.frombuffer(pixmap.samples, np.uint8).reshape(pixmap.height, pixmap.width, 3).copy()


def _number(value: float, decimal_mark: str) -> str:
    whole, _, decimals = f"{value:,.2f}".partition(".")
    decimals = decimals.rstrip("0")
    # A narrow space between thousands is read the same way in French and in English.
    return whole.replace(",", "\u202f") + (f"{decimal_mark}{decimals}" if decimals else "")
