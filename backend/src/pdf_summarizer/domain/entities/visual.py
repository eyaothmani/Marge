# src/pdf_summarizer/domain/entities/visual.py

from dataclasses import dataclass
from enum import StrEnum


class VisualType(StrEnum):
    FOCUS = "focus"  # one large icon
    RELATION = "relation"  # A acts on B
    STEPS = "steps"  # a process
    CYCLE = "cycle"  # a process that starts again
    COMPARE = "compare"  # two things side by side
    CHART = "chart"  # quantities
    CALCULATION = "calculation"  # a calculation worked line by line
    FORMULA = "formula"  # a formula and its symbols
    TREE = "tree"  # one thing and its parts


# Smallest and largest number of items each drawing can hold.
ITEM_LIMITS = {
    VisualType.FOCUS: (1, 1),
    VisualType.RELATION: (2, 3),
    VisualType.STEPS: (2, 5),
    VisualType.CYCLE: (2, 5),
    VisualType.COMPARE: (2, 2),
    VisualType.CHART: (2, 6),
    VisualType.CALCULATION: (1, 5),
    VisualType.FORMULA: (1, 4),
    VisualType.TREE: (2, 5),
}


@dataclass(frozen=True, slots=True)
class VisualItem:
    label: str
    icon: str = "lightbulb"
    detail: str = ""
    points: tuple[str, ...] = ()
    value: float = 0.0

    def __post_init__(self) -> None:
        if not self.label.strip():
            raise ValueError("A visual item needs a label.")


@dataclass(frozen=True, slots=True)
class Visual:
    """A drawing described by its content, so that the page and the video can both draw it.

    `caption` is the formula of a FORMULA, the root of a TREE, the unit of a CHART and the
    known values of a CALCULATION.
    """

    type: VisualType
    items: tuple[VisualItem, ...]
    caption: str = ""

    def __post_init__(self) -> None:
        smallest, largest = ITEM_LIMITS[self.type]

        if not smallest <= len(self.items) <= largest:
            raise ValueError(f"Wrong number of items for a {self.type.value}.")

        if self.type in (VisualType.FORMULA, VisualType.TREE) and not self.caption.strip():
            raise ValueError(f"A {self.type.value} needs a caption.")

        if self.type is VisualType.CHART and (
            any(item.value < 0 for item in self.items) or not any(item.value for item in self.items)
        ):
            raise ValueError("A chart needs positive values.")
