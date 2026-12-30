# backend/apps/api/settings.py

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    """Read from the environment, then from .env (repository root or backend/)."""

    model_config = SettingsConfigDict(
        env_file=(BACKEND_DIR.parent / ".env", BACKEND_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    gemini_api_key: str = Field(default="", repr=False)
    gemini_models: str = "gemini-3.8-flash,gemini-3.5-flash-lite"
    # Quick answers use the fastest model first, which also keeps the other quota for courses.
    gemini_quick_models: str = "gemini-3.5-flash-lite,gemini-3.8-flash"
    gemini_thinking: Literal["low", "medium", "high"] = "low"
    embedding_model: str = "intfloat/multilingual-e5-small"
    embedding_dimension: int = 384
    voice_fr: str = "fr-FR-DeniseNeural"
    voice_en: str = "en-US-AriaNeural"
    voice_tn: str = "ar-TN-ReemNeural"
    # Say the technical terms of a Derja lesson with the French and English voices.
    voice_tn_terms_apart: bool = True
    storage_dir: str = "storage/documents"

    @property
    def gemini_model_list(self) -> list[str]:
        return _split(self.gemini_models)

    @property
    def gemini_quick_model_list(self) -> list[str]:
        return _split(self.gemini_quick_models)


def _split(names: str) -> list[str]:
    return [name.strip() for name in names.split(",") if name.strip()]


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
