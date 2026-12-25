# src/pdf_summarizer/domain/value_objects/document_language.py

from enum import StrEnum


class DocumentLanguage(StrEnum):
    ENGLISH = "en"
    FRENCH = "fr"
    ARABIC = "ar"
    TUNISIAN = "tn"
