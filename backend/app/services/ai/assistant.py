"""Provider-independent AI Presentation Assistant service."""

import json
from typing import Any

from pydantic import ValidationError

from app.schemas.assistant import (
    AssistantActionType,
    AssistantChatTurn,
    AssistantModelOutput,
    AssistantProposedChange,
    AssistantResponse,
    AssistantSlideInput,
    RewriteTone,
)
from app.services.ai.base import (
    AIInvalidResponseError,
    AIProvider,
    AIProviderError,
    AITimeoutError,
    ChatMessage,
)
from app.services.ai.operations import _strip_json_fences

MAX_ASSISTANT_CONTEXT_CHARS = 14000


class InvalidSlideSelectionError(ValueError):
    """Raised when selected_slide_id does not belong to the presentation."""


def build_sanitized_slides(raw_slides: list[dict[str, Any]]) -> list[AssistantSlideInput]:
    """Convert stored MongoDB slides into sanitized assistant context without Base64."""
    result: list[AssistantSlideInput] = []
    for idx, slide in enumerate(raw_slides, start=1):
        elements = []
        for el in slide.get("elements") or []:
            el_type = el.get("type")
            if el_type == "text":
                elements.append({"type": "text", "label": str(el.get("text", ""))[:80]})
            elif el_type == "image":
                elements.append({"type": "image", "label": str(el.get("alt", "Image"))[:80]})
            elif el_type == "shape":
                elements.append({"type": "shape", "label": str(el.get("label", "Shape"))[:80]})
            elif el_type == "chart":
                elements.append(
                    {
                        "type": "chart",
                        "label": f"{el.get('chart_type', 'bar')}: {el.get('title', 'Chart')}"[:80],
                    }
                )
        result.append(
            AssistantSlideInput(
                id=str(slide.get("id", "")),
                slide_number=int(slide.get("slide_number", idx)),
                slide_type=slide.get("slide_type", "content"),
                layout=slide.get("layout", "title-bullets"),
                title=str(slide.get("title", "Untitled Slide")),
                subtitle=slide.get("subtitle"),
                key_points=list(slide.get("key_points") or []),
                content=str(slide.get("content", "")),
                elements=elements,  # type: ignore[arg-type]
            )
        )
    return result


def _format_presentation_context(
    *,
    title: str,
    purpose: str,
    audience: str,
    tone: str,
    theme_name: str,
    slides: list[AssistantSlideInput],
    selected_slide_id: str | None,
) -> str:
    header = (
        f"Presentation Title: {title}\n"
        f"Purpose: {purpose}\n"
        f"Audience: {audience}\n"
        f"Tone: {tone}\n"
        f"Active Theme: {theme_name}\n"
        f"Total Slides: {len(slides)}\n"
    )
    if selected_slide_id:
        header += f"Selected Slide ID: {selected_slide_id}\n"

    slide_blocks: list[str] = []
    for s in slides:
        marker = " [SELECTED]" if s.id == selected_slide_id else ""
        pts = " | ".join(s.key_points[:6]) if s.key_points else "(none)"
        elems = ", ".join(f"{e.type}({e.label})" for e in s.elements[:6]) if s.elements else "none"
        block = (
            f"Slide {s.slide_number}{marker} (id={s.id}, type={s.slide_type}, layout={s.layout}):\n"
            f"  Title: {s.title}\n"
            f"  Subtitle: {s.subtitle or '(none)'}\n"
            f"  Content: {s.content[:400]}\n"
            f"  Key points: {pts}\n"
            f"  Elements: {elems}"
        )
        slide_blocks.append(block)

    combined = header + "\nSLIDES:\n" + "\n".join(slide_blocks)
    if len(combined) > MAX_ASSISTANT_CONTEXT_CHARS:
        combined = (
            combined[:MAX_ASSISTANT_CONTEXT_CHARS].rstrip()
            + "\n\n[Additional slide context truncated to fit model limits]"
        )
    return combined


def _build_action_instruction(
    action: AssistantActionType,
    *,
    tone: RewriteTone | None,
    instructions: str | None,
    selected_slide_id: str | None,
) -> str:
    extra = f" Additional user note: {instructions}" if instructions else ""
    if action == "improve_slide":
        return (
            f"Improve the selected slide (id={selected_slide_id}): fix grammar, sharpen wording, "
            f"and improve clarity and readability.{extra}"
        )
    if action == "rewrite":
        tone_label = (tone or "professional").replace("_", " ")
        return (
            f"Rewrite the selected slide (id={selected_slide_id}) in a {tone_label} tone "
            f"while preserving its core meaning.{extra}"
        )
    if action == "expand":
        return (
            f"Expand the selected slide (id={selected_slide_id}) with clearer explanations "
            f"and richer, concrete bullet points.{extra}"
        )
    if action == "shorten":
        return (
            f"Shorten the selected slide (id={selected_slide_id}) into concise, high-impact "
            f"copy without losing key facts.{extra}"
        )
    if action == "to_bullets":
        return (
            f"Convert the lengthy content on the selected slide (id={selected_slide_id}) "
            f"into crisp, scannable bullet points.{extra}"
        )
    if action == "generate_content":
        return (
            "Generate helpful new presentation content based on the deck context—such as "
            "a stronger slide title, additional bullets, concrete examples, or a missing slide. "
            f"If proposing a brand-new slide, use change_type='add_slide' and populate new_slide.{extra}"
        )
    if action == "review_presentation":
        return (
            "Review the entire presentation for repetitive content, missing information, "
            "inconsistent tone, and structural improvements. Set proposed_change.change_type='none' "
            f"and provide actionable feedback in reply.{extra}"
        )
    return extra or "Assist the user with their presentation."


class AIAssistantService:
    """Orchestrates context-aware assistant chat and structured slide suggestions."""

    def __init__(self, provider: AIProvider, *, max_retries: int = 1) -> None:
        self._provider = provider
        self._max_retries = max(0, max_retries)

    @property
    def provider(self) -> AIProvider:
        return self._provider

    def _validate_selected_slide(
        self,
        selected_slide_id: str | None,
        slides: list[AssistantSlideInput],
    ) -> None:
        if selected_slide_id is None:
            return
        if not any(s.id == selected_slide_id for s in slides):
            raise InvalidSlideSelectionError(
                f"Selected slide '{selected_slide_id}' does not exist in this presentation."
            )

    def _sanitize_proposed_change(
        self,
        proposed: AssistantProposedChange | None,
        *,
        slides: list[AssistantSlideInput],
        default_slide_id: str | None,
    ) -> AssistantProposedChange | None:
        if proposed is None or proposed.change_type == "none":
            return None

        valid_ids = {s.id for s in slides}
        if proposed.change_type == "update_slide":
            if proposed.updated_slide is None:
                return None
            target = proposed.target_slide_id or default_slide_id
            if not target or target not in valid_ids:
                return None
            return AssistantProposedChange(
                change_type="update_slide",
                target_slide_id=target,
                summary=proposed.summary or "Suggested slide improvements",
                updated_slide=proposed.updated_slide,
                new_slide=None,
            )

        if proposed.change_type == "add_slide":
            if proposed.new_slide is None:
                return None
            return AssistantProposedChange(
                change_type="add_slide",
                target_slide_id=None,
                summary=proposed.summary or "Suggested new slide",
                updated_slide=None,
                new_slide=proposed.new_slide,
            )

        return None

    async def _run_assistant_prompt(
        self,
        messages: list[ChatMessage],
        *,
        slides: list[AssistantSlideInput],
        default_slide_id: str | None,
        action: AssistantActionType,
    ) -> AssistantResponse:
        attempts = self._max_retries + 1
        last_error: AIProviderError | None = None

        for _ in range(attempts):
            try:
                raw = await self._provider.chat_completion(
                    messages,
                    temperature=0.3,
                    max_tokens=1600,
                )
                cleaned_json = _strip_json_fences(raw.content)
                parsed = json.loads(cleaned_json)
                validated = AssistantModelOutput.model_validate(parsed)
                safe_change = self._sanitize_proposed_change(
                    validated.proposed_change,
                    slides=slides,
                    default_slide_id=default_slide_id,
                )
                return AssistantResponse(
                    action=action,
                    reply=validated.reply.strip(),
                    provider=self._provider.provider_name,
                    model=raw.model,
                    proposed_change=safe_change,
                )
            except (json.JSONDecodeError, ValidationError) as exc:
                last_error = AIInvalidResponseError(
                    f"Assistant returned invalid structured output ({type(exc).__name__})."
                )
            except AITimeoutError:
                raise
            except AIProviderError as exc:
                last_error = exc
                if not exc.retryable:
                    raise

        assert last_error is not None
        raise last_error

    def _system_prompt(self, context_text: str) -> str:
        return (
            "You are PPTato's AI Presentation Assistant. Help the user improve, rewrite, expand, "
            "shorten, generate, or review slides.\n"
            "Respond ONLY with a valid JSON object matching this exact schema:\n"
            "{\n"
            '  "reply": string,\n'
            '  "proposed_change": {\n'
            '    "change_type": "update_slide" | "add_slide" | "none",\n'
            '    "target_slide_id": string | null,\n'
            '    "summary": string,\n'
            '    "updated_slide": {\n'
            '      "title": string,\n'
            '      "subtitle": string | null,\n'
            '      "slide_type": "title" | "introduction" | "content" | "comparison" | "process" | "summary" | "conclusion",\n'
            '      "layout": "title-hero" | "title-bullets" | "two-column" | "process-steps" | "summary-grid" | "conclusion-cta",\n'
            '      "key_points": string[],\n'
            '      "content": string\n'
            "    } | null,\n"
            '    "new_slide": { ...same fields as updated_slide... } | null\n'
            "  } | null\n"
            "}\n"
            "Rules:\n"
            "- Only propose changes when editing or adding a slide is appropriate.\n"
            "- Use exact slide IDs from the context for target_slide_id.\n"
            "- Do not invent statistics or fabricated facts.\n"
            "- Output raw JSON only, without markdown fences.\n\n"
            f"CURRENT PRESENTATION CONTEXT:\n{context_text}"
        )

    async def chat(
        self,
        *,
        message: str,
        title: str,
        purpose: str,
        audience: str,
        tone: str,
        theme_name: str,
        slides: list[AssistantSlideInput],
        selected_slide_id: str | None,
        history: list[AssistantChatTurn],
    ) -> AssistantResponse:
        """Handle a natural-language assistant chat turn with optional structured edit proposal."""
        self._validate_selected_slide(selected_slide_id, slides)
        context_text = _format_presentation_context(
            title=title,
            purpose=purpose,
            audience=audience,
            tone=tone,
            theme_name=theme_name,
            slides=slides,
            selected_slide_id=selected_slide_id,
        )

        messages: list[ChatMessage] = [{"role": "system", "content": self._system_prompt(context_text)}]
        for turn in history[-8:]:
            messages.append({"role": turn.role, "content": turn.content})
        messages.append({"role": "user", "content": message})

        return await self._run_assistant_prompt(
            messages,
            slides=slides,
            default_slide_id=selected_slide_id,
            action="chat",
        )

    async def suggest(
        self,
        *,
        action: AssistantActionType,
        tone: RewriteTone | None,
        instructions: str | None,
        title: str,
        purpose: str,
        audience: str,
        deck_tone: str,
        theme_name: str,
        slides: list[AssistantSlideInput],
        selected_slide_id: str | None,
    ) -> AssistantResponse:
        """Execute a targeted assistant capability (improve, rewrite, expand, shorten, review)."""
        self._validate_selected_slide(selected_slide_id, slides)
        if action in {"improve_slide", "rewrite", "expand", "shorten", "to_bullets"} and not selected_slide_id:
            raise InvalidSlideSelectionError("A selected_slide_id is required for this slide action.")

        context_text = _format_presentation_context(
            title=title,
            purpose=purpose,
            audience=audience,
            tone=deck_tone,
            theme_name=theme_name,
            slides=slides,
            selected_slide_id=selected_slide_id,
        )
        task_prompt = _build_action_instruction(
            action,
            tone=tone,
            instructions=instructions,
            selected_slide_id=selected_slide_id,
        )

        messages: list[ChatMessage] = [
            {"role": "system", "content": self._system_prompt(context_text)},
            {"role": "user", "content": task_prompt},
        ]

        return await self._run_assistant_prompt(
            messages,
            slides=slides,
            default_slide_id=selected_slide_id,
            action=action,
        )
