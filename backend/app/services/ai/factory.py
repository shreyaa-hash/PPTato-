"""Factory resolving the configured AI provider implementation."""

from app.core.config import Settings
from app.services.ai.base import AIProvider, AIUnavailableError
from app.services.ai.gemini_provider import GeminiProvider
from app.services.ai.proxion_provider import ProxionProvider


def get_ai_provider(settings: Settings) -> AIProvider:
    """Instantiate the configured AI provider without coupling callers to a vendor."""
    if settings.ai_provider == "gemini":
        return GeminiProvider(settings)
    if settings.ai_provider == "proxion":
        return ProxionProvider(settings)
    raise AIUnavailableError(
        f"AI provider '{settings.ai_provider}' is not enabled in this phase.",
        retryable=False,
    )
