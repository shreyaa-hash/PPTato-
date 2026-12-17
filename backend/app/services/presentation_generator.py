"""AI presentation generation engine separated from FastAPI route handlers."""

import json
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from pydantic import ValidationError

from app.schemas.presentation import (
    GeneratedPresentationPayload,
    GenerationSettingsSchema,
    PresentationSlide,
)
from app.services.ai.base import (
    AIInvalidResponseError,
    AIProvider,
    AIProviderError,
    AITimeoutError,
    ChatMessage,
)
from app.services.ai.operations import AIService, _strip_json_fences

MAX_SOURCE_CONTEXT_CHARS = 16000
CHUNK_SIZE_CHARS = 6500
MAX_CHUNKS_PER_RUN = 4

VALID_SLIDE_TYPES = {
    "title",
    "introduction",
    "content",
    "comparison",
    "process",
    "summary",
    "conclusion",
}

VALID_LAYOUTS = {
    "title-hero",
    "title-bullets",
    "two-column",
    "process-steps",
    "summary-grid",
    "conclusion-cta",
}

DEFAULT_LAYOUT_BY_TYPE: dict[str, str] = {
    "title": "title-hero",
    "introduction": "title-bullets",
    "content": "title-bullets",
    "comparison": "two-column",
    "process": "process-steps",
    "summary": "summary-grid",
    "conclusion": "conclusion-cta",
}


class GenerationInProgressError(RuntimeError):
    """Raised when a duplicate generation request arrives for the same project."""


@dataclass(frozen=True)
class SourceDocumentInput:
    """Extracted document content passed into the generation engine."""

    id: str
    original_filename: str
    file_type: str
    extracted_text: str
    version_number: int = 1


@dataclass(frozen=True)
class GenerationResult:
    """Validated presentation output and metadata ready for persistence."""

    title: str
    description: str
    slides: list[dict[str, Any]]
    metadata: dict[str, Any]
    synced_source_versions: dict[str, int]


def _normalize_slide_payload(raw_data: Any) -> Any:
    """Normalize minor casing/enum quirks before strict Pydantic validation."""
    if not isinstance(raw_data, dict):
        return raw_data
    slides = raw_data.get("slides")
    if not isinstance(slides, list):
        return raw_data

    normalized_slides = []
    for idx, slide in enumerate(slides, start=1):
        if not isinstance(slide, dict):
            normalized_slides.append(slide)
            continue
        item = dict(slide)
        item["slide_number"] = idx
        slide_type = str(item.get("slide_type", "content")).strip().lower()
        if slide_type not in VALID_SLIDE_TYPES:
            slide_type = "title" if idx == 1 else "content"
        item["slide_type"] = slide_type

        layout = str(item.get("layout", "")).strip().lower()
        if layout not in VALID_LAYOUTS:
            layout = DEFAULT_LAYOUT_BY_TYPE.get(slide_type, "title-bullets")
        item["layout"] = layout

        if not item.get("id"):
            item["id"] = uuid4().hex[:12]
        normalized_slides.append(item)

    return {**raw_data, "slides": normalized_slides}


def _chunk_text(text: str, chunk_size: int = CHUNK_SIZE_CHARS) -> list[str]:
    cleaned = text.strip()
    if len(cleaned) <= chunk_size:
        return [cleaned]
    chunks: list[str] = []
    start = 0
    while start < len(cleaned) and len(chunks) < MAX_CHUNKS_PER_RUN:
        end = min(len(cleaned), start + chunk_size)
        chunks.append(cleaned[start:end].strip())
        start = end
    return chunks


class PresentationGeneratorService:
    """Orchestrates prompt preparation, chunking, AI calls, and slide validation."""

    _active_generations: set[tuple[str, str]] = set()

    def __init__(
        self,
        provider: AIProvider,
        *,
        max_retries: int = 1,
        generation_timeout_seconds: float | None = None,
    ) -> None:
        self._provider = provider
        self._max_retries = max(0, max_retries)
        self._generation_timeout = generation_timeout_seconds
        self._ai_service = AIService(provider, max_retries=max_retries)

    async def _prepare_source_material(
        self,
        sources: list[SourceDocumentInput],
    ) -> tuple[str, bool, int]:
        """Combine selected documents, safely condensing oversized content via chunk summaries."""
        if not sources:
            return "", False, 0

        total_chars = sum(len(src.extracted_text) for src in sources)
        if total_chars <= MAX_SOURCE_CONTEXT_CHARS:
            sections = [
                f"=== SOURCE: {src.original_filename} ({src.file_type.upper()}) ===\n{src.extracted_text.strip()}"
                for src in sources
            ]
            return "\n\n".join(sections), False, total_chars

        condensed_sections: list[str] = []
        per_doc_budget = max(2500, MAX_SOURCE_CONTEXT_CHARS // len(sources))
        for src in sources:
            text = src.extracted_text.strip()
            if len(text) <= per_doc_budget:
                condensed_sections.append(
                    f"=== SOURCE: {src.original_filename} ({src.file_type.upper()}) ===\n{text}"
                )
                continue

            chunks = _chunk_text(text)
            chunk_summaries: list[str] = []
            for idx, chunk in enumerate(chunks, start=1):
                summary, _ = await self._ai_service.summarize_document(
                    chunk,
                    filename=f"{src.original_filename} (part {idx})",
                )
                points = "\n".join(f"- {pt}" for pt in summary.key_points)
                chunk_summaries.append(
                    f"[Part {idx}: {summary.title}]\n{summary.executive_summary}\n{points}".strip()
                )
            condensed_sections.append(
                f"=== SOURCE (Condensed): {src.original_filename} ({src.file_type.upper()}) ===\n"
                + "\n\n".join(chunk_summaries)
            )

        return "\n\n".join(condensed_sections), True, total_chars

    def _build_messages(
        self,
        settings: GenerationSettingsSchema,
        source_context: str,
    ) -> list[ChatMessage]:
        title_line = f'Requested title: "{settings.title}"\n' if settings.title else ""
        topic_line = f"Topic / Prompt: {settings.topic}\n" if settings.topic else ""
        notes_line = (
            f"Additional instructions: {settings.additional_instructions}\n"
            if settings.additional_instructions
            else ""
        )

        grounding_rule = (
            "Use the provided source documents as the primary factual basis. "
            "Preserve key facts and do NOT invent statistics, references, or unsupported claims."
            if source_context
            else "Do NOT invent fabricated statistics, fake citations, or unverified references."
        )

        source_field_line = (
            ',\n      "source_document_ids": string[]'
            if source_context
            else ""
        )
        source_rule_line = (
            "- Include \"source_document_ids\" on each slide listing only the exact Document IDs from SOURCE MATERIAL used for that slide.\n"
            if source_context
            else ""
        )

        system_prompt = (
            "You are PPTato's presentation architect. Generate a cohesive, non-repetitive "
            "presentation deck and respond ONLY with a valid JSON object matching this schema:\n"
            "{\n"
            '  "title": string,\n'
            '  "description": string,\n'
            '  "slides": [\n'
            "    {\n"
            '      "slide_number": int,\n'
            '      "slide_type": "title" | "introduction" | "content" | "comparison" | "process" | "summary" | "conclusion",\n'
            '      "layout": "title-hero" | "title-bullets" | "two-column" | "process-steps" | "summary-grid" | "conclusion-cta",\n'
            '      "title": string,\n'
            '      "subtitle": string | null,\n'
            '      "key_points": string[],\n'
            '      "content": string,\n'
            '      "notes": string | null'
            f"{source_field_line}\n"
            "    }\n"
            "  ]\n"
            "}\n"
            "Rules:\n"
            f"- Produce exactly {settings.slide_count} slides with logical flow (opening, body, conclusion).\n"
            "- Keep bullet points concise and explanations clear.\n"
            f"- Language: {settings.language}. Tone: {settings.tone}. Audience: {settings.audience}.\n"
            f"- {grounding_rule}\n"
            f"{source_rule_line}"
            "- Output raw JSON only with no markdown fences or commentary."
        )

        user_prompt = (
            f"{title_line}"
            f"{topic_line}"
            f"Purpose: {settings.purpose}\n"
            f"Target audience: {settings.audience}\n"
            f"Target slide count: {settings.slide_count}\n"
            f"Language: {settings.language}\n"
            f"Tone: {settings.tone}\n"
            f"{notes_line}"
        )
        if source_context:
            user_prompt += f"\nSOURCE MATERIAL:\n{source_context}"

        return [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]

    async def generate(
        self,
        *,
        owner_id: str,
        project_id: str,
        settings: GenerationSettingsSchema,
        sources: list[SourceDocumentInput],
    ) -> GenerationResult:
        """Generate and validate a structured presentation while guarding against duplicate runs."""
        lock_key = (owner_id, project_id)
        if lock_key in self._active_generations:
            raise GenerationInProgressError(
                "A presentation generation is already in progress for this project."
            )

        self._active_generations.add(lock_key)
        try:
            source_context, chunked, source_chars = await self._prepare_source_material(sources)
            messages = self._build_messages(settings, source_context)
            max_tokens = min(4096, max(1800, settings.slide_count * 260))

            attempts = self._max_retries + 1
            last_error: AIProviderError | None = None
            validated: GeneratedPresentationPayload | None = None
            model_used = self._provider.default_model

            for _ in range(attempts):
                try:
                    response = await self._provider.chat_completion(
                        messages,
                        temperature=0.3,
                        max_tokens=max_tokens,
                        timeout_seconds=self._generation_timeout,
                    )
                    model_used = response.model
                    raw_json = _strip_json_fences(response.content)
                    parsed = json.loads(raw_json)
                    normalized = _normalize_slide_payload(parsed)
                    validated = GeneratedPresentationPayload.model_validate(normalized)
                    break
                except (json.JSONDecodeError, ValidationError) as exc:
                    last_error = AIInvalidResponseError(
                        f"Generated presentation JSON failed validation ({type(exc).__name__})."
                    )
                except AITimeoutError as exc:
                    # Do not double-wait on long generation timeouts; surface immediately.
                    raise AITimeoutError(
                        f"{exc} Try reducing the slide count or retrying in a moment."
                    ) from exc
                except AIProviderError as exc:
                    last_error = exc
                    if not exc.retryable:
                        raise

            if validated is None:
                assert last_error is not None
                raise last_error

            final_title = settings.title or validated.title
            version_by_id = {src.id: src.version_number for src in sources}
            slides_dicts = []
            for idx, slide in enumerate(validated.slides, start=1):
                # Only keep verified source_document_ids that belong to the selected sources.
                verified_ids = [
                    sid for sid in slide.source_document_ids if sid in version_by_id
                ]
                verified_versions = {sid: version_by_id[sid] for sid in verified_ids}
                slides_dicts.append(
                    PresentationSlide(
                        id=slide.id or uuid4().hex[:12],
                        slide_number=idx,
                        slide_type=slide.slide_type,
                        layout=slide.layout,
                        title=slide.title,
                        subtitle=slide.subtitle,
                        key_points=slide.key_points,
                        content=slide.content,
                        notes=slide.notes,
                        source_document_ids=verified_ids,
                        source_versions=verified_versions,
                    ).model_dump()
                )

            metadata = {
                "provider": self._provider.provider_name,
                "model": model_used,
                "requested_slide_count": settings.slide_count,
                "actual_slide_count": len(slides_dicts),
                "source_document_count": len(sources),
                "source_char_count": source_chars,
                "chunked": chunked,
                "generated_at": datetime.now(timezone.utc).isoformat(),
            }

            return GenerationResult(
                title=final_title,
                description=validated.description,
                slides=slides_dicts,
                metadata=metadata,
                synced_source_versions=version_by_id,
            )
        finally:
            self._active_generations.discard(lock_key)
