"""Gemini client tests use a fake SDK object, so they run without network or an API key.
They check our handling of the SDK's responses; they do not prove Gemini itself answers."""

import httpx
import pytest
from google.genai import errors as genai_errors
from pydantic import BaseModel

from app.core.config import get_settings
from app.llm.client import GeminiClient
from app.llm.errors import LLMError, LLMInvalidOutputError, LLMNotConfiguredError, LLMTimeoutError


class Budget(BaseModel):
    amount: int
    currency: str


class FakeResponse:
    def __init__(self, text):
        self.text = text


class FakeModels:
    def __init__(self, outcomes):
        self.outcomes = list(outcomes)
        self.calls = []

    def generate_content(self, *, model, contents, config):
        self.calls.append({"model": model, "contents": contents, "config": config})
        outcome = self.outcomes.pop(0)
        if isinstance(outcome, Exception):
            raise outcome
        return FakeResponse(outcome)


class FakeSDK:
    def __init__(self, *outcomes):
        self.models = FakeModels(outcomes)


def client_with(*outcomes):
    sdk = FakeSDK(*outcomes)
    return GeminiClient(sdk_client=sdk, model="test-model", timeout_seconds=5), sdk


def test_structured_output_is_validated():
    client, sdk = client_with('{"amount": 70000, "currency": "INR"}')
    assert client.generate_structured("budget?", Budget) == Budget(amount=70000, currency="INR")
    config = sdk.models.calls[0]["config"]
    assert config.response_mime_type == "application/json"
    assert config.response_json_schema["title"] == "Budget"


def test_invalid_output_is_retried_once_then_fails():
    client, sdk = client_with("not json", '{"amount": 1, "currency": "INR"}')
    assert client.generate_structured("x", Budget).amount == 1
    client, sdk = client_with("not json", '{"amount": "lots"}')
    with pytest.raises(LLMInvalidOutputError):
        client.generate_structured("x", Budget)
    assert len(sdk.models.calls) == 2


def test_timeouts_and_api_errors_become_llm_errors():
    client, _ = client_with(httpx.ReadTimeout("slow"))
    with pytest.raises(LLMTimeoutError):
        client.generate_text("x")
    client, _ = client_with(genai_errors.APIError(500, {"error": {"message": "boom"}}))
    with pytest.raises(LLMError):
        client.generate_text("x")


def test_empty_text_is_invalid():
    client, _ = client_with("   ")
    with pytest.raises(LLMInvalidOutputError):
        client.generate_text("x")


def test_missing_api_key_is_reported(monkeypatch):
    monkeypatch.setattr(get_settings(), "gemini_api_key", "")
    with pytest.raises(LLMNotConfiguredError):
        GeminiClient()


def test_ai_health_never_reveals_the_key(client, monkeypatch):
    monkeypatch.setattr(get_settings(), "gemini_api_key", "secret-key-value")
    body = client.get("/api/v1/health/ai").json()
    assert body["configured"] is True
    assert "secret-key-value" not in str(body)
