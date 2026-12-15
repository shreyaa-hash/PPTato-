"""Proxion OpenAI-compatible AI provider implementation."""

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


class ProxionProvider(AIProvider):
    """Connects to Proxion's OpenAI-compatible /v1 API using backend configuration."""

    def __init__(
        self,
        settings: Settings,
        client: httpx.AsyncClient | None = None,
    ) -> None:
        self._base_url = settings.proxion_api_base_url.rstrip("/")
        self._api_key = (
            settings.proxion_api_key.get_secret_value().strip()
            if settings.proxion_api_key is not None
            else ""
        )
        self._model = settings.proxion_model
        self._timeout = settings.ai_timeout_seconds
        self._injected_client = client

    @property
    def provider_name(self) -> str:
        return "proxion"

    @property
    def default_model(self) -> str:
        return self._model

    def is_configured(self) -> bool:
        return bool(self._base_url and self._api_key)

    def _headers(self) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {self._api_key}",
            "Content-Type": "application/json",
        }

    @staticmethod
    def _extract_error_detail(response: httpx.Response) -> str | None:
        try:
            body = response.json()
        except ValueError:
            return None
        if isinstance(body, dict):
            err = body.get("error")
            if isinstance(err, dict) and isinstance(err.get("message"), str):
                return err["message"].strip()
            if isinstance(body.get("message"), str):
                return body["message"].strip()
        return None

    def _map_http_error(self, response: httpx.Response) -> AIProviderError:
        status = response.status_code
        detail = self._extract_error_detail(response)

        if status == 401:
            return AIAuthenticationError(
                detail or "Proxion API rejected the configured key (expired or invalid)."
            )
        if status == 403:
            return AIPermissionError(
                detail or "Proxion API denied permission for the requested model or action."
            )
        if status == 400:
            return AIModelError(
                detail or "Proxion API rejected the model or request parameters."
            )
        if status == 429:
            return AIRateLimitError(
                detail or "AI provider rate limit exceeded. Please try again shortly."
            )
        if status >= 500:
            return AIUnavailableError(
                f"Proxion API returned server error ({status}).",
                retryable=True,
            )
        return AIProviderError(
            detail or f"Proxion API request failed with status {status}.",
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
                "PROXION_API_KEY is not configured in backend/.env.",
                retryable=False,
            )

        effective_timeout = timeout_seconds if timeout_seconds is not None else self._timeout
        http_timeout = httpx.Timeout(
            effective_timeout,
            connect=min(15.0, effective_timeout),
        )
        url = f"{self._base_url}{path}"
        try:
            if self._injected_client is not None:
                return await self._injected_client.request(
                    method,
                    url,
                    headers=self._headers(),
                    json=json_body,
                    timeout=http_timeout,
                )
            async with httpx.AsyncClient(timeout=http_timeout) as client:
                return await client.request(
                    method,
                    url,
                    headers=self._headers(),
                    json=json_body,
                )
        except httpx.TimeoutException as exc:
            raise AITimeoutError(
                f"Proxion API request timed out after {int(effective_timeout)}s."
            ) from exc
        except httpx.RequestError as exc:
            raise AIUnavailableError(
                f"Unable to reach Proxion API ({type(exc).__name__}).",
                retryable=True,
            ) from exc

    async def check_connectivity(self) -> tuple[bool, str]:
        if not self.is_configured():
            return False, "PROXION_API_KEY is not configured in backend/.env."

        try:
            response = await self._request("GET", "/models")
        except AIProviderError as exc:
            return False, str(exc)

        if response.status_code >= 400:
            return False, str(self._map_http_error(response))

        return True, "Proxion API is reachable and authenticated."

    async def chat_completion(
        self,
        messages: list[ChatMessage],
        *,
        model: str | None = None,
        temperature: float = 0.3,
        max_tokens: int = 1600,
        timeout_seconds: float | None = None,
    ) -> AIResponse:
        target_model = model or self._model
        payload = {
            "model": target_model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }

        response = await self._request(
            "POST",
            "/chat/completions",
            json_body=payload,
            timeout_seconds=timeout_seconds,
        )
        if response.status_code >= 400:
            raise self._map_http_error(response)

        try:
            data = response.json()
        except ValueError as exc:
            raise AIInvalidResponseError("Proxion API returned non-JSON response.") from exc

        choices = data.get("choices")
        if not isinstance(choices, list) or not choices:
            raise AIInvalidResponseError("Proxion API response is missing choices.")

        message_obj = choices[0].get("message") if isinstance(choices[0], dict) else None
        content = message_obj.get("content") if isinstance(message_obj, dict) else None
        if not isinstance(content, str) or not content.strip():
            raise AIInvalidResponseError("Proxion API returned empty completion content.")

        return AIResponse(
            content=content.strip(),
            model=str(data.get("model") or target_model),
            provider=self.provider_name,
            usage=data.get("usage") if isinstance(data.get("usage"), dict) else None,
        )
