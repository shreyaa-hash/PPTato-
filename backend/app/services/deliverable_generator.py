"""AI Deliverable Generator service for Speaker Notes, Handouts, Reports, and Quizzes."""

import json
from datetime import datetime, timezone
from typing import Any

from pydantic import ValidationError

from app.schemas.deliverable import (
    DeliverableGenerateRequest,
    DeliverableType,
    HandoutContent,
    QuizContent,
    ReportContent,
    SpeakerNotesContent,
)
from app.services.ai.assistant import _format_presentation_context, build_sanitized_slides
from app.services.ai.base import (
    AIInvalidResponseError,
    AIProvider,
    AIProviderError,
    AITimeoutError,
    ChatMessage,
)
from app.services.ai.operations import _strip_json_fences


class DeliverableGeneratorService:
    """Generates validated deliverables from a saved presentation using AIProvider."""

    def __init__(
        self,
        provider: AIProvider,
        *,
        max_retries: int = 1,
        generation_timeout_seconds: float | None = 180.0,
    ) -> None:
        self._provider = provider
        self._max_retries = max(0, max_retries)
        self._timeout = generation_timeout_seconds

    def _build_messages(
        self,
        presentation: dict[str, Any],
        request: DeliverableGenerateRequest,
    ) -> list[ChatMessage]:
        sanitized_slides = build_sanitized_slides(presentation.get("slides", []))
        context = _format_presentation_context(
            title=presentation.get("title", "Untitled Presentation"),
            purpose=presentation.get("purpose", "Inform and align"),
            audience=presentation.get("audience", "General audience"),
            tone=presentation.get("tone", "Professional"),
            theme_name=presentation.get("theme", {}).get("name", "PPTato Lavender"),
            slides=sanitized_slides,
            selected_slide_id=None,
        )

        source_refs = [
            ref.get("original_filename", "")
            for ref in (presentation.get("source_documents") or [])
            if isinstance(ref, dict) and ref.get("original_filename")
        ]
        sources_note = (
            f"Verified presentation source documents: {', '.join(source_refs)}."
            if source_refs
            else "No external reference documents were attached; leave references as []."
        )

        dtype: DeliverableType = request.deliverable_type
        if dtype == "speaker_notes":
            schema_desc = (
                '{"opening_statement": string, "closing_statement": string, '
                '"total_estimated_minutes": number, '
                '"slides": [{"slide_number": int, "slide_title": string, "speaking_script": string, '
                '"bullet_explanations": string[], "talking_points": string[], '
                '"transition_to_next": string, "estimated_minutes": number}]}'
            )
            task = (
                f"Generate slide-by-slide speaker notes in a {request.tone} tone. "
                "Include an opening statement, a closing statement, speaking script for every slide, "
                "bullet point explanations, key talking points, smooth transitions between slides, "
                "and realistic speaking duration estimates."
            )
        elif dtype == "handout":
            disc_rule = (
                "Include 3-5 thoughtful discussion_questions."
                if request.include_discussion_questions
                else "Set discussion_questions to []."
            )
            schema_desc = (
                '{"format": "concise" | "detailed", "summary": string, '
                '"slide_explanations": [{"slide_number": int, "heading": string, "explanation": string, '
                '"important_points": string[]}], '
                '"key_definitions": [{"term": string, "definition": string}], '
                '"examples": string[], "learning_takeaways": string[], "discussion_questions": string[]}'
            )
            task = (
                f"Generate a {request.handout_format} printable handout from the presentation. "
                f"Include summary, slide explanations, important points, key definitions, examples, "
                f"learning takeaways, and {disc_rule}"
            )
        elif dtype == "report":
            schema_desc = (
                '{"report_title": string, "executive_summary": string, "introduction": string, '
                '"sections": [{"heading": string, "content": string, "key_findings": string[]}], '
                '"conclusions": string, "recommendations": string[], "references": string[]}'
            )
            task = (
                f"Transform the presentation into a {request.report_length}-length structured report "
                f"in a {request.tone} tone. {sources_note} Do NOT fabricate citations, URLs, or references."
            )
        else:  # quiz
            q_types = ", ".join(request.question_types) or "multiple_choice, true_false, short_answer"
            schema_desc = (
                '{"difficulty": "easy" | "medium" | "hard", "instructions": string, '
                '"questions": [{"question_number": int, '
                '"question_type": "multiple_choice" | "true_false" | "short_answer" | "long_answer", '
                '"question": string, "options": string[], "correct_answer": string, "explanation": string}]}'
            )
            task = (
                f"Generate exactly {request.question_count} educational quiz questions at "
                f"{request.difficulty} difficulty using these question types: {q_types}. "
                "For multiple_choice provide 4 options; for true_false provide ['True', 'False']; "
                "for short_answer/long_answer set options to []. Ground every question strictly in "
                "the presentation content."
            )

        system_prompt = (
            "You are PPTato's Deliverable Studio engine. Respond ONLY with a valid raw JSON object "
            f"matching this exact schema:\n{schema_desc}\n"
            "Rules:\n"
            "- Stay strictly grounded in the presentation content; do not invent facts or citations.\n"
            "- Output raw JSON only, without markdown fences or prose."
        )
        user_prompt = f"{task}\n\nPRESENTATION:\n{context}"
        return [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]

    def _validate_output(
        self,
        deliverable_type: DeliverableType,
        parsed: Any,
        request: DeliverableGenerateRequest,
    ) -> dict[str, Any]:
        if deliverable_type == "speaker_notes":
            return SpeakerNotesContent.model_validate(parsed).model_dump()
        if deliverable_type == "handout":
            model = HandoutContent.model_validate(parsed)
            data = model.model_dump()
            data["format"] = request.handout_format
            return data
        if deliverable_type == "report":
            return ReportContent.model_validate(parsed).model_dump()
        model_q = QuizContent.model_validate(parsed)
        data_q = model_q.model_dump()
        data_q["difficulty"] = request.difficulty
        return data_q

    async def generate(
        self,
        *,
        presentation: dict[str, Any],
        request: DeliverableGenerateRequest,
    ) -> tuple[str, dict[str, Any], dict[str, Any]]:
        """Generate and validate a deliverable. Returns (title, content, metadata)."""
        messages = self._build_messages(presentation, request)
        attempts = self._max_retries + 1
        last_error: AIProviderError | None = None

        for _ in range(attempts):
            try:
                raw = await self._provider.chat_completion(
                    messages,
                    temperature=0.3,
                    max_tokens=3200,
                    timeout_seconds=self._timeout,
                )
                cleaned = _strip_json_fences(raw.content)
                parsed = json.loads(cleaned)
                validated_content = self._validate_output(
                    request.deliverable_type,
                    parsed,
                    request,
                )

                default_titles = {
                    "speaker_notes": f"{presentation.get('title', 'Presentation')} — Speaker Notes",
                    "handout": f"{presentation.get('title', 'Presentation')} — Handout",
                    "report": validated_content.get("report_title")
                    or f"{presentation.get('title', 'Presentation')} — Report",
                    "quiz": f"{presentation.get('title', 'Presentation')} — Quiz ({request.difficulty.title()})",
                }
                final_title = request.title or default_titles[request.deliverable_type]
                metadata = {
                    "provider": self._provider.provider_name,
                    "model": raw.model,
                    "generated_at": datetime.now(timezone.utc).isoformat(),
                }
                return final_title, validated_content, metadata
            except (json.JSONDecodeError, ValidationError) as exc:
                last_error = AIInvalidResponseError(
                    f"AI deliverable output failed validation ({type(exc).__name__})."
                )
            except AITimeoutError as exc:
                raise AITimeoutError(
                    f"{exc} Please try again in a moment."
                ) from exc
            except AIProviderError as exc:
                last_error = exc
                if not exc.retryable:
                    raise

        assert last_error is not None
        raise last_error
