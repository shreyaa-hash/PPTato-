"""Unit tests for the Google Gemini provider implementation."""

import json

import httpx
import pytest

from app.core.config import Settings
from app.services.ai.base import (
    AIAuthenticationError,
    AIInvalidResponseError,
    AIRateLimitError,
    AITimeoutError,
)
from app.services.ai.factory import get_ai_provider
from app.services.ai.gemini_provider import GeminiProvider
from app.services.ai.operations import AIService


def _gemini_settings(*, api_key: str | None = "test-gemini-key") -> Settings:
    return Settings(
        mongodb_uri=None,
        jwt_secret_key="test-only-ephemeral-signing-key-not-for-prod",
        ai_provider="gemini",
        gemini_api_key=api_key,
        gemini_model="gemini-3.5-flash-lite",
        gemini_api_base_url="https://generativelanguage.googleapis.com/v1beta",
        ai_timeout_seconds=10.0,
        ai_max_retries=0,
    )


@pytest.mark.anyio
async def test_gemini_request_mapping_and_response_usage() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.method == "POST"
        assert request.url.path.endswith(
            "/v1beta/models/gemini-3.5-flash-lite:generateContent"
        )
        assert request.headers["x-goog-api-key"] == "test-gemini-key"
        body = json.loads(request.content)
        assert body["systemInstruction"]["parts"][0]["text"] == "Return JSON only."
        assert body["contents"][0] == {
            "role": "user",
            "parts": [{"text": "Summarize this"}],
        }
        assert body["generationConfig"]["responseMimeType"] == "application/json"
        return httpx.Response(
            200,
            json={
                "candidates": [
                    {
                        "content": {
                            "parts": [{"text": '{"title":"Summary","key_points":[]}' }]
                        }
                    }
                ],
                "usageMetadata": {
                    "promptTokenCount": 12,
                    "candidatesTokenCount": 8,
                    "totalTokenCount": 20,
                },
            },
        )

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        provider = GeminiProvider(_gemini_settings(), client=client)
        response = await provider.chat_completion(
            [
                {"role": "system", "content": "Return JSON only."},
                {"role": "user", "content": "Summarize this"},
            ]
        )

    assert response.content == '{"title":"Summary","key_points":[]}'
    assert response.model == "gemini-3.5-flash-lite"
    assert response.provider == "gemini"
    assert response.usage == {
        "prompt_tokens": 12,
        "candidates_tokens": 8,
        "total_tokens": 20,
    }


@pytest.mark.anyio
async def test_gemini_structured_json_service_response() -> None:
    payload = {
        "deck_title": "Gemini Deck",
        "slides": [
            {
                "slide_number": 1,
                "title": "Introduction",
                "key_points": ["Gemini provider"],
                "content": "Test slide",
            }
        ],
    }

    def handler(_: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "candidates": [
                    {"content": {"parts": [{"text": json.dumps(payload)}]}}
                ]
            },
        )

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        service = AIService(
            GeminiProvider(_gemini_settings(), client=client),
            max_retries=0,
        )
        result, model = await service.generate_structured_slides(
            "Create a deck",
            deck_title="Gemini Deck",
        )

    assert model == "gemini-3.5-flash-lite"
    assert result.deck_title == "Gemini Deck"
    assert len(result.slides) == 1


@pytest.mark.anyio
async def test_gemini_connectivity_and_error_handling() -> None:
    def handler_ok(_: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"name": "models/gemini-3.5-flash-lite"})

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler_ok)) as client:
        provider = GeminiProvider(_gemini_settings(), client=client)
        ok, message = await provider.check_connectivity()
    assert ok is True
    assert "reachable" in message.lower()

    def handler_401(_: httpx.Request) -> httpx.Response:
        return httpx.Response(
            401,
            json={"error": {"code": 401, "message": "API key not valid"}},
        )

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler_401)) as client:
        provider = GeminiProvider(_gemini_settings(), client=client)
        with pytest.raises(AIAuthenticationError, match="API key"):
            await provider.chat_completion([{"role": "user", "content": "Hello"}])

    attempts = {"count": 0}

    def handler_429(_: httpx.Request) -> httpx.Response:
        attempts["count"] += 1
        return httpx.Response(
            429,
            headers={"Retry-After": "0"},
            json={"error": {"code": 429, "message": "Quota exceeded"}},
        )

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler_429)) as client:
        provider = GeminiProvider(_gemini_settings(), client=client)
        with pytest.raises(AIRateLimitError, match="Quota exceeded"):
            await provider.chat_completion([{"role": "user", "content": "Hello"}])
    assert attempts["count"] == 3

    def handler_timeout(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("Timed out", request=request)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler_timeout)) as client:
        provider = GeminiProvider(_gemini_settings(), client=client)
        with pytest.raises(AITimeoutError):
            await provider.chat_completion([{"role": "user", "content": "Hello"}])

    def handler_malformed(_: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"candidates": []})

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler_malformed)) as client:
        provider = GeminiProvider(_gemini_settings(), client=client)
        with pytest.raises(AIInvalidResponseError, match="missing candidates"):
            await provider.chat_completion([{"role": "user", "content": "Hello"}])


def test_gemini_factory_selection_and_configuration() -> None:
    settings = _gemini_settings(api_key="test-gemini-key")
    provider = get_ai_provider(settings)

    assert isinstance(provider, GeminiProvider)
    assert provider.provider_name == "gemini"
    assert provider.default_model == "gemini-3.5-flash-lite"
    assert provider.is_configured() is True
    assert settings.is_ai_configured is True

    unconfigured = _gemini_settings(api_key=None)
    assert get_ai_provider(unconfigured).is_configured() is False
    assert unconfigured.is_ai_configured is False
