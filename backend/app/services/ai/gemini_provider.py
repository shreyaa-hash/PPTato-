"""Google Gemini provider implementation using the official Gemini REST API."""

import asyncio
from typing import Any

import httpx

from app.core.config import Settings
from app.services.ai.base import (
    AIAuthenticationError,
    AIInvalidResponseError,
    AIModelError,
    AIPermissionError,
    AIProvider,
    AIProviderError,
    AIRateLimitError,
    AIResponse,
    AITimeoutError,
    AIUnavailableError,
    ChatMessage,
)


class GeminiProvider(AIProvider):
    """Connects to Google's Gemini generateContent API."""

    _max_http_retries = 2

    def __init__(
        self,
        settings: Settings,
        client: httpx.AsyncClient | None = None,
    ) -> None:
        self._base_url = settings.gemini_api_base_url.rstrip("/")
        self._api_key = (
            settings.gemini_api_key.get_secret_value().strip()
            if settings.gemini_api_key is not None
            else ""
        )
        self._model = settings.gemini_model.strip()
        self._timeout = settings.ai_timeout_seconds
        self._injected_client = client

    @property
    def provider_name(self) -> str:
        return "gemini"

    @property
    def default_model(self) -> str:
        return self._model

    def is_configured(self) -> bool:
        return bool(self._base_url and self._model and self._api_key)

    def _headers(self) -> dict[str, str]:
        return {
            "x-goog-api-key": self._api_key,
            "Content-Type": "application/json",
        }

    @staticmethod
    def _extract_error_detail(response: httpx.Response) -> str | None:
        try:
            body = response.json()
        except ValueError:
            return None
        if not isinstance(body, dict):
            return None
        error = body.get("error")
        if isinstance(error, dict):
            message = error.get("message")
            if isinstance(message, str) and message.strip():
                return message.strip()
        message = body.get("message")
        return message.strip() if isinstance(message, str) and message.strip() else None

    def _map_http_error(self, response: httpx.Response) -> AIProviderError:
        status = response.status_code
        detail = self._extract_error_detail(response)

        if status == 400:
            return AIModelError(
                detail or "Gemini rejected the model or request parameters."
            )
        if status == 401:
            return AIAuthenticationError(
                detail or "Gemini API rejected the configured API key."
            )
        if status == 403:
            return AIPermissionError(
                detail or "Gemini denied access to the configured model or API."
            )
        if status == 404:
            return AIModelError(
                detail or f"The Gemini model '{self._model}' is unavailable."
            )
        if status == 429:
            return AIRateLimitError(
                detail or "Gemini API rate limit exceeded. Please try again shortly."
            )
        if status >= 500:
            return AIUnavailableError(
                detail or f"Gemini API returned server error ({status}).",
                retryable=True,
            )
        return AIProviderError(
            detail or f"Gemini API request failed with status {status}.",
            status_code=502,
            retryable=False,
        )

    async def _request(
        self,
        method: str,
        path: str,
        *,
        json_body: dict[str, Any] | None = None,
        timeout_seconds: float | None = None,
    ) -> httpx.Response:
        if not self.is_configured():
            raise AIUnavailableError(
                "GEMINI_API_KEY is not configured in backend/.env.",
                retryable=False,
            )

        effective_timeout = timeout_seconds if timeout_seconds is not None else self._timeout
        http_timeout = httpx.Timeout(
            effective_timeout,
            connect=min(15.0, effective_timeout),
        )
        url = f"{self._base_url}{path}"

        for attempt in range(self._max_http_retries + 1):
            try:
                if self._injected_client is not None:
                    response = await self._injected_client.request(
                        method,
                        url,
                        headers=self._headers(),
                        json=json_body,
                        timeout=http_timeout,
                    )
                else:
                    async with httpx.AsyncClient(timeout=http_timeout) as client:
                        response = await client.request(
                            method,
                            url,
                            headers=self._headers(),
                            json=json_body,
                        )
            except httpx.TimeoutException as exc:
                raise AITimeoutError(
                    f"Gemini API request timed out after {int(effective_timeout)}s."
                ) from exc
            except httpx.RequestError as exc:
                raise AIUnavailableError(
                    f"Unable to reach Gemini API ({type(exc).__name__}).",
                    retryable=True,
                ) from exc

            if response.status_code not in (429,) and response.status_code < 500:
                return response
            if attempt >= self._max_http_retries:
                return response

            retry_after = response.headers.get("Retry-After")
            try:
                delay = float(retry_after) if retry_after is not None else 0.5 * (2 ** attempt)
            except ValueError:
                delay = 0.5 * (2 ** attempt)
            await asyncio.sleep(min(delay, 8.0))

        return response

    async def check_connectivity(self) -> tuple[bool, str]:
        if not self.is_configured():
            return False, "GEMINI_API_KEY is not configured in backend/.env."

        try:
            response = await self._request("GET", f"/models/{self._model}")
        except AIProviderError as exc:
            return False, str(exc)

        if response.status_code >= 400:
            return False, str(self._map_http_error(response))

        return True, "Gemini API is reachable and authenticated."

    async def chat_completion(
        self,
        messages: list[ChatMessage],
        *,
        model: str | None = None,
        temperature: float = 0.3,
        max_tokens: int = 1600,
        timeout_seconds: float | None = None,
    ) -> AIResponse:
        target_model = (model or self._model).strip()
        system_parts: list[str] = []
        contents: list[dict[str, Any]] = []

        for message in messages:
            role = message["role"]
            content = message["content"].strip()
            if not content:
                continue
            if role == "system":
                system_parts.append(content)
            else:
                contents.append(
                    {
                        "role": "model" if role == "assistant" else "user",
                        "parts": [{"text": content}],
                    }
                )

        if not contents:
            raise AIInvalidResponseError("Gemini chat completion requires at least one user or assistant message.")

        payload: dict[str, Any] = {
            "contents": contents,
            "generationConfig": {
                "temperature": temperature,
                "maxOutputTokens": max_tokens,
                "responseMimeType": "application/json",
            },
        }
        if system_parts:
            payload["systemInstruction"] = {
                "parts": [{"text": "\n\n".join(system_parts)}]
            }

        response = await self._request(
            "POST",
            f"/models/{target_model}:generateContent",
            json_body=payload,
            timeout_seconds=timeout_seconds,
        )
        if response.status_code >= 400:
            raise self._map_http_error(response)

        try:
            data = response.json()
        except ValueError as exc:
            raise AIInvalidResponseError("Gemini API returned non-JSON response.") from exc

        candidates = data.get("candidates") if isinstance(data, dict) else None
        if not isinstance(candidates, list) or not candidates:
            raise AIInvalidResponseError("Gemini API response is missing candidates.")

        candidate = candidates[0]
        content = candidate.get("content") if isinstance(candidate, dict) else None
        parts = content.get("parts") if isinstance(content, dict) else None
        if not isinstance(parts, list):
            raise AIInvalidResponseError("Gemini API response is missing completion content.")

        text_parts = [
            part["text"].strip()
            for part in parts
            if isinstance(part, dict)
            and isinstance(part.get("text"), str)
            and part["text"].strip()
        ]
        if not text_parts:
            raise AIInvalidResponseError("Gemini API returned empty completion content.")

        usage_metadata = data.get("usageMetadata")
        usage: dict[str, Any] | None = None
        if isinstance(usage_metadata, dict):
            usage = {
                "prompt_tokens": usage_metadata.get("promptTokenCount"),
                "candidates_tokens": usage_metadata.get("candidatesTokenCount"),
                "total_tokens": usage_metadata.get("totalTokenCount"),
            }
            usage = {key: value for key, value in usage.items() if value is not None}
            if not usage:
                usage = None

        return AIResponse(
            content="\n".join(text_parts).strip(),
            model=target_model,
            provider=self.provider_name,
            usage=usage,
        )
