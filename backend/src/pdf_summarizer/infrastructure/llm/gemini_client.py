# src/pdf_summarizer/infrastructure/llm/gemini_client.py

import json
import logging
import time
from typing import Any

import httpx
from google import genai
from google.genai import errors, types

from pdf_summarizer.application.ports.text_generator import TextGenerator
from pdf_summarizer.shared.errors import (
    AINotConfiguredError,
    AIQuotaError,
    AIServiceError,
)

logger = logging.getLogger(__name__)

TIMEOUT_MS = 180_000
RETRY_DELAY_SECONDS = 2.0


class GeminiClient(TextGenerator):
    """Call Gemini through the official SDK.

    Models are tried in order: when the free quota of one is exhausted, or it is
    unavailable, the next one takes over.
    """

    def __init__(
        self,
        api_key: str,
        models: list[str],
        client: Any | None = None,
        retry_delay: float = RETRY_DELAY_SECONDS,
    ) -> None:
        if not models:
            raise ValueError("At least one model is required.")

        self._api_key = api_key
        self._models = models
        self._client = client
        self._retry_delay = retry_delay

    def generate(self, prompt: str) -> str:
        return self._call(prompt, types.GenerateContentConfig(temperature=0.3))

    def generate_json(self, prompt: str, schema: dict[str, Any]) -> dict[str, Any]:
        text = self._call(
            prompt,
            types.GenerateContentConfig(
                temperature=0.3,
                response_mime_type="application/json",
                response_json_schema=schema,
            ),
        )

        try:
            data = json.loads(text)
        except json.JSONDecodeError as exc:
            raise AIServiceError(
                "La réponse de l'IA était incomplète. Relance la génération."
            ) from exc

        if not isinstance(data, dict):
            raise AIServiceError("La réponse de l'IA était inattendue. Relance la génération.")

        return data

    def _call(self, prompt: str, config: types.GenerateContentConfig) -> str:
        if not prompt.strip():
            raise ValueError("Prompt cannot be empty.")

        client = self._get_client()
        failure: Exception | None = None
        quota_reached = False

        for model in self._models:
            for attempt in range(2):
                try:
                    response = client.models.generate_content(
                        model=model, contents=prompt, config=config
                    )
                except errors.APIError as exc:
                    failure = exc
                    logger.warning("Gemini %s failed: HTTP %s", model, exc.code)

                    if exc.code in (401, 403) or "API key" in str(exc):
                        raise AINotConfiguredError(
                            "Google a refusé la clé Gemini. Vérifie GEMINI_API_KEY dans .env."
                        ) from exc

                    if exc.code == 429:
                        quota_reached = True
                        break

                    if exc.code < 500:
                        break
                except httpx.HTTPError as exc:
                    failure = exc
                    logger.warning("Gemini %s unreachable: %r", model, exc)
                else:
                    text = (response.text or "").strip()

                    if text:
                        return text

                    failure = AIServiceError("empty answer")

                if attempt == 0:
                    time.sleep(self._retry_delay)

        if quota_reached:
            raise AIQuotaError(
                "Le quota gratuit de Gemini est atteint. Attends une minute puis réessaie ; "
                "si cela continue, il se renouvelle le lendemain."
            ) from failure

        raise AIServiceError(
            "Gemini n'a pas répondu. Vérifie ta connexion internet puis réessaie."
        ) from failure

    def _get_client(self) -> Any:
        if self._client is None:
            if not self._api_key:
                raise AINotConfiguredError(
                    "Aucune clé Gemini. Ajoute GEMINI_API_KEY dans le fichier .env, "
                    "puis relance le serveur."
                )

            self._client = genai.Client(
                api_key=self._api_key,
                http_options=types.HttpOptions(timeout=TIMEOUT_MS),
            )

        return self._client
