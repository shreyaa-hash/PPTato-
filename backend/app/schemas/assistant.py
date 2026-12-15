"""Pydantic schemas for the Phase 8 AI Presentation Assistant."""

from typing import Literal

from pydantic import BaseModel, Field, field_validator

from app.schemas.presentation import SlideLayout, SlideType

AssistantActionType = Literal[
    "chat",
    "improve_slide",
    "rewrite",
    "expand",
    "shorten",
    "to_bullets",
    "generate_content",
    "review_presentation",
]

RewriteTone = Literal[
    "professional",
    "academic",
    "simple_english",
    "persuasive",
    "concise",
]


class AssistantElementSummary(BaseModel):
    """Sanitized visual element summary (never carries Base64 image data)."""

    type: Literal["text", "image", "shape", "chart"]
    label: str = Field(default="", max_length=200)


class AssistantSlideInput(BaseModel):
    """Sanitized slide representation passed to the AI assistant."""

    id: str = Field(..., min_length=1, max_length=40)
    slide_number: int = Field(..., ge=1)
    slide_type: SlideType = "content"
    layout: SlideLayout = "title-bullets"
    title: str = Field(..., min_length=1, max_length=180)
    subtitle: str | None = Field(default=None, max_length=260)
    key_points: list[str] = Field(default_factory=list)
    content: str = Field(default="", max_length=4000)
    elements: list[AssistantElementSummary] = Field(default_factory=list)


class AssistantChatTurn(BaseModel):
    """Single message in the current editing session's conversation history."""

    role: Literal["user", "assistant"]
    content: str = Field(..., min_length=1, max_length=4000)


class AssistantProposedSlide(BaseModel):
    """Validated slide patch or new slide proposed by the AI assistant."""

    title: str = Field(..., min_length=1, max_length=180)
    subtitle: str | None = Field(default=None, max_length=260)
    slide_type: SlideType = "content"
    layout: SlideLayout = "title-bullets"
    key_points: list[str] = Field(default_factory=list)
    content: str = Field(default="", max_length=4000)

    @field_validator("title")
    @classmethod
    def clean_title(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Proposed slide title cannot be empty.")
        return cleaned

    @field_validator("key_points")
    @classmethod
    def clean_points(cls, points: list[str]) -> list[str]:
        return [p.strip() for p in points if isinstance(p, str) and p.strip()]


class AssistantProposedChange(BaseModel):
    """Structured edit proposal requiring explicit user Apply or Discard."""

    change_type: Literal["update_slide", "add_slide", "none"] = "none"
    target_slide_id: str | None = Field(default=None, max_length=40)
    summary: str = Field(default="", max_length=400)
    updated_slide: AssistantProposedSlide | None = None
    new_slide: AssistantProposedSlide | None = None


class AssistantChatRequest(BaseModel):
    """Request payload for POST /presentation/assistant/chat."""

    message: str = Field(..., min_length=1, max_length=2000)
    selected_slide_id: str | None = Field(default=None, max_length=40)
    presentation_title: str | None = Field(default=None, max_length=180)
    theme_name: str | None = Field(default=None, max_length=80)
    slides: list[AssistantSlideInput] | None = None
    history: list[AssistantChatTurn] = Field(default_factory=list, max_length=16)

    @field_validator("message")
    @classmethod
    def validate_message(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Message cannot be empty.")
        return cleaned


class AssistantSuggestRequest(BaseModel):
    """Request payload for POST /presentation/assistant/suggest."""

    action: AssistantActionType
    selected_slide_id: str | None = Field(default=None, max_length=40)
    tone: RewriteTone | None = None
    instructions: str | None = Field(default=None, max_length=1000)
    presentation_title: str | None = Field(default=None, max_length=180)
    theme_name: str | None = Field(default=None, max_length=80)
    slides: list[AssistantSlideInput] | None = None

    @field_validator("instructions")
    @classmethod
    def clean_instructions(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned if cleaned else None


class AssistantModelOutput(BaseModel):
    """Internal schema validated directly from the AI model's JSON response."""

    reply: str = Field(..., min_length=1)
    proposed_change: AssistantProposedChange | None = None


class AssistantResponse(BaseModel):
    """Response returned by assistant chat and suggest endpoints."""

    action: AssistantActionType
    reply: str
    provider: str
    model: str
    proposed_change: AssistantProposedChange | None = None
