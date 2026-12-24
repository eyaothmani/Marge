# backend/apps/api/settings.py

from functools import lru_cache
from pathlib import Path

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
    embedding_model: str = "intfloat/multilingual-e5-small"
    embedding_dimension: int = 384
    voice_fr: str = "fr-FR-DeniseNeural"
    voice_en: str = "en-US-AriaNeural"
    storage_dir: str = "storage/documents"

    @property
    def gemini_model_list(self) -> list[str]:
        return [name.strip() for name in self.gemini_models.split(",") if name.strip()]


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
