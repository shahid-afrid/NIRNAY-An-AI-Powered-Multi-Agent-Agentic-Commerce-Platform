"""Gemini client used by the agents. Backend only: the API key never reaches the browser.

- `generate_structured` asks Gemini for JSON matching a Pydantic model and validates it.
  Invalid output is retried once, then raises LLMInvalidOutputError.
- Network failures, timeouts and API errors become LLMError subclasses with a safe message.
"""

import logging
import time
from functools import lru_cache
from typing import TypeVar

import httpx
from google import genai
from google.genai import errors as genai_errors
from google.genai import types
from pydantic import BaseModel, ValidationError

from app.core.config import get_settings
from app.llm.errors import LLMError, LLMInvalidOutputError, LLMNotConfiguredError, LLMTimeoutError

logger = logging.getLogger(__name__)

SchemaT = TypeVar("SchemaT", bound=BaseModel)


class GeminiClient:
    def __init__(self, sdk_client=None, model: str | None = None, timeout_seconds: float | None = None):
        settings = get_settings()
        self.model = model or settings.gemini_model
        self.timeout_seconds = timeout_seconds or settings.gemini_timeout_seconds
        if sdk_client is None:
            if not settings.gemini_api_key:
                raise LLMNotConfiguredError("GEMINI_API_KEY is not set")
            sdk_client = genai.Client(
                api_key=settings.gemini_api_key,
                http_options=types.HttpOptions(timeout=int(self.timeout_seconds * 1000)),
            )
        self._sdk = sdk_client

    def _call(self, prompt: str, config: types.GenerateContentConfig):
        started = time.monotonic()
        try:
            response = self._sdk.models.generate_content(model=self.model, contents=prompt, config=config)
        except httpx.TimeoutException as exc:
            raise LLMTimeoutError(str(exc)) from exc
        except (genai_errors.APIError, httpx.HTTPError) as exc:
            logger.warning("Gemini call failed: %s", exc)
            raise LLMError(str(exc)) from exc
        logger.info("Gemini %s answered in %.2fs", self.model, time.monotonic() - started)
        return response

    def generate_text(self, prompt: str, *, system: str | None = None, temperature: float = 0.3) -> str:
        config = types.GenerateContentConfig(system_instruction=system, temperature=temperature)
        text = (self._call(prompt, config).text or "").strip()
        if not text:
            raise LLMInvalidOutputError("Empty response")
        return text

    def generate_structured(
        self, prompt: str, schema: type[SchemaT], *, system: str | None = None, temperature: float = 0.1
    ) -> SchemaT:
        config = types.GenerateContentConfig(
            system_instruction=system,
            temperature=temperature,
            response_mime_type="application/json",
            response_json_schema=schema.model_json_schema(),
        )
        last_error: Exception | None = None
        for attempt in (1, 2):
            text = self._call(prompt, config).text or ""
            try:
                return schema.model_validate_json(text)
            except ValidationError as exc:
                last_error = exc
                logger.warning("Gemini output failed validation (attempt %d): %s", attempt, exc.errors()[:3])
        raise LLMInvalidOutputError(str(last_error)) from last_error


@lru_cache
def get_llm_client() -> GeminiClient:
    """FastAPI dependency. Raises LLMNotConfiguredError when no API key is set."""
    return GeminiClient()


def get_optional_llm_client() -> GeminiClient | None:
    """For features that work without AI (they just skip the generated text)."""
    try:
        return get_llm_client()
    except LLMNotConfiguredError:
        return None
