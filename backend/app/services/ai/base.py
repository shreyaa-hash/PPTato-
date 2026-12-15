"""AI provider abstraction and typed exception hierarchy."""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any, Literal, TypedDict


class ChatMessage(TypedDict):
    """Standard chat completion message."""

    role: Literal["system", "user", "assistant"]
    content: str


@dataclass(frozen=True)
class AIResponse:
    """Normalized completion payload returned by any AI provider."""

    content: str
    model: str
    provider: str
    usage: dict[str, Any] | None = None


class AIProviderError(Exception):
    """Base error raised by AI providers."""

    def __init__(
        self,
        message: str,
        *,
        status_code: int = 502,
        retryable: bool = False,
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.retryable = retryable


class AIUnavailableError(AIProviderError):
    """Raised when the AI provider is unconfigured or unreachable."""

    def __init__(self, message: str = "AI provider is unavailable.", *, retryable: bool = True) -> None:
        super().__init__(message, status_code=503, retryable=retryable)


class AIAuthenticationError(AIProviderError):
    """Raised when the AI provider rejects the backend API key (401)."""

    def __init__(
        self,
        message: str = "AI provider authentication failed. Verify the backend API key.",
    ) -> None:
        super().__init__(message, status_code=503, retryable=False)


class AIPermissionError(AIProviderError):
    """Raised when the AI provider denies access to a resource or model (403)."""

    def __init__(
        self,
        message: str = "AI provider denied permission for the requested model or action.",
    ) -> None:
        super().__init__(message, status_code=403, retryable=False)


class AIModelError(AIProviderError):
    """Raised when the AI provider rejects a model or request payload (400)."""

    def __init__(
        self,
        message: str = "AI provider rejected the model or request parameters.",
    ) -> None:
        super().__init__(message, status_code=400, retryable=False)


class AIRateLimitError(AIProviderError):
    """Raised when the AI provider throttles requests."""

    def __init__(
        self,
        message: str = "AI provider rate limit exceeded. Please try again shortly.",
    ) -> None:
        super().__init__(message, status_code=429, retryable=True)


class AITimeoutError(AIProviderError):
    """Raised when the AI provider request times out."""

    def __init__(self, message: str = "AI provider request timed out.") -> None:
        super().__init__(message, status_code=504, retryable=True)


class AIInvalidResponseError(AIProviderError):
    """Raised when the AI provider returns malformed or unexpected output."""

    def __init__(self, message: str = "AI provider returned an invalid response.") -> None:
        super().__init__(message, status_code=502, retryable=True)


class AIProvider(ABC):
    """Provider-independent interface for chat completions and connectivity checks."""

    @property
    @abstractmethod
    def provider_name(self) -> str:
        """Identifier for the provider implementation (e.g. 'proxion', 'ollama')."""

    @property
    @abstractmethod
    def default_model(self) -> str:
        """Configured default model name."""

    @abstractmethod
    def is_configured(self) -> bool:
        """Return True if required provider configuration is present."""

    @abstractmethod
    async def check_connectivity(self) -> tuple[bool, str]:
        """Verify provider reachability without leaking credentials."""

    @abstractmethod
    async def chat_completion(
        self,
        messages: list[ChatMessage],
        *,
        model: str | None = None,
        temperature: float = 0.3,
        max_tokens: int = 1600,
        timeout_seconds: float | None = None,
    ) -> AIResponse:
        """Execute a chat completion and return normalized AIResponse."""
