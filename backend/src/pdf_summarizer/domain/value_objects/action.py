# src/pdf_summarizer/domain/value_objects/action.py

from enum import StrEnum


class Action(StrEnum):
    SUMMARIZE = "summarize"
    EXPLAIN = "explain"
    EXAMPLE = "example"
    EXPAND = "expand"
    SHORTEN = "shorten"
    REWRITE = "rewrite"
    ADD = "add"
    REMOVE = "remove"
