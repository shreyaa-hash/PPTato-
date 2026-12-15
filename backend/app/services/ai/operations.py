"""Reusable provider-agnostic AI operations with Pydantic validation and retry."""

import json
import re
from typing import TypeVar

from pydantic import BaseModel, ValidationError

from app.schemas.ai import (
    ContentUnderstandingOutput,
    DocumentSummaryOutput,
    StructuredSlidesOutput,
)
from app.services.ai.base import AIInvalidResponseError, AIProvider, AIProviderError, ChatMessage

TModel = TypeVar("TModel", bound=BaseModel)

MAX_AI_INPUT_CHARS = 24000


def _strip_json_fences(raw_text: str) -> str:
    text = raw_text.strip()
    fenced = re.match(r"^```(?:json)?\s*(.*?)\s*```$", text, flags=re.DOTALL | re.IGNORECASE)
    if fenced:
        return fenced.group(1).strip()
    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end > start:
        return text[start : end + 1]
    return text


def _clip_input_text(text: str, limit: int = MAX_AI_INPUT_CHARS) -> str:
    cleaned = text.strip()
    if len(cleaned) <= limit:
        return cleaned
    return f"{cleaned[:limit].rstrip()}\n\n[Source text truncated for AI processing]"


class AIService:
    """High-level AI operations backed by any AIProvider implementation."""

    def __init__(self, provider: AIProvider, *, max_retries: int = 1) -> None:
        self._provider = provider
        self._max_retries = max(0, max_retries)

    @property
    def provider(self) -> AIProvider:
        return self._provider

    async def _run_structured_json(
        self,
        messages: list[ChatMessage],
        schema_cls: type[TModel],
        *,
        temperature: float = 0.2,
        max_tokens: int = 1600,
    ) -> tuple[TModel, str]:
        attempts = self._max_retries + 1
        last_error: AIProviderError | None = None

        for _ in range(attempts):
            try:
                response = await self._provider.chat_completion(
                    messages,
                    temperature=temperature,
                    max_tokens=max_tokens,
                )
                json_text = _strip_json_fences(response.content)
                parsed = json.loads(json_text)
                validated = schema_cls.model_validate(parsed)
                return validated, response.model
            except (json.JSONDecodeError, ValidationError) as exc:
                last_error = AIInvalidResponseError(
                    f"AI response did not match expected structured JSON ({type(exc).__name__})."
                )
            except AIProviderError as exc:
                last_error = exc
                if not exc.retryable:
                    raise

        assert last_error is not None
        raise last_error

    async def summarize_document(
        self,
        text: str,
        *,
        filename: str,
    ) -> tuple[DocumentSummaryOutput, str]:
        """Generate a concise structured summary, topics, and key points from document text."""
        excerpt = _clip_input_text(text)
        messages: list[ChatMessage] = [
            {
                "role": "system",
                "content": (
                    "You are PPTato's document analyst. Respond ONLY with a valid JSON object "
                    "matching this exact shape: "
                    '{"title": string, "executive_summary": string, '
                    '"key_topics": string[], "key_points": string[]}. '
                    "Do not wrap output in markdown or add extra commentary."
                ),
            },
            {
                "role": "user",
                "content": (
                    f"Summarize the following document ({filename}) concisely.\n"
                    "Provide 3-6 key_topics and 4-8 concise key_points.\n\n"
                    f"DOCUMENT CONTENT:\n{excerpt}"
                ),
            },
        ]
        return await self._run_structured_json(messages, DocumentSummaryOutput)

    async def understand_content(
        self,
        text: str,
        *,
        filename: str,
    ) -> tuple[ContentUnderstandingOutput, str]:
        """Extract subject, audience, major sections, facts, and concepts."""
        excerpt = _clip_input_text(text)
        messages: list[ChatMessage] = [
            {
                "role": "system",
                "content": (
                    "You are PPTato's content structuring engine. Respond ONLY with a valid JSON object "
                    "matching this exact shape: "
                    '{"subject": string, "audience": string, '
                    '"sections": [{"heading": string, "summary": string}], '
                    '"key_facts": string[], "key_concepts": string[]}. '
                    "Do not include markdown fences or extra text."
                ),
            },
            {
                "role": "user",
                "content": (
                    f"Analyze the structure and meaning of this document ({filename}).\n\n"
                    f"DOCUMENT CONTENT:\n{excerpt}"
                ),
            },
        ]
        return await self._run_structured_json(messages, ContentUnderstandingOutput)

    async def generate_structured_slides(
        self,
        text: str,
        *,
        deck_title: str | None = None,
        max_slides: int = 6,
    ) -> tuple[StructuredSlidesOutput, str]:
        """Convert supplied content into validated structured slide JSON."""
        excerpt = _clip_input_text(text)
        title_hint = f'Preferred deck title: "{deck_title}". ' if deck_title else ""
        messages: list[ChatMessage] = [
            {
                "role": "system",
                "content": (
                    "You are PPTato's presentation architect. Respond ONLY with a valid JSON object "
                    "matching this exact shape: "
                    '{"deck_title": string, "slides": [{"slide_number": int, "title": string, '
                    '"subtitle": string | null, "key_points": string[], "content": string}]}. '
                    "Do not output markdown fences or prose."
                ),
            },
            {
                "role": "user",
                "content": (
                    f"{title_hint}Convert the following material into up to {max_slides} "
                    "structured presentation slides.\n\n"
                    f"SOURCE CONTENT:\n{excerpt}"
                ),
            },
        ]
        return await self._run_structured_json(
            messages,
            StructuredSlidesOutput,
            max_tokens=2200,
        )
