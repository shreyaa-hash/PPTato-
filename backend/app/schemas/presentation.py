"""Pydantic schemas for structured AI-generated and manually edited presentations."""

from datetime import datetime
from typing import Annotated, Any, Literal

from pydantic import BaseModel, Field, field_validator, model_validator

SlideType = Literal[
    "title",
    "introduction",
    "content",
    "comparison",
    "process",
    "summary",
    "conclusion",
]

SlideLayout = Literal[
    "title-hero",
    "title-bullets",
    "two-column",
    "process-steps",
    "summary-grid",
    "conclusion-cta",
]

TextAlign = Literal["left", "center", "right"]
ShapeKind = Literal["rectangle", "rounded", "circle", "pill"]
ChartType = Literal["bar", "line", "pie"]
ImageFit = Literal["contain", "cover"]


class PresentationTheme(BaseModel):
    """Consistent presentation-wide visual theme."""

    theme_id: str = Field(default="pptato-lavender", max_length=64)
    name: str = Field(default="PPTato Lavender", max_length=80)
    background_color: str = Field(default="#FFFFFF", max_length=32)
    accent_color: str = Field(default="#7C3AED", max_length=32)
    text_color: str = Field(default="#0F172A", max_length=32)
    muted_color: str = Field(default="#475569", max_length=32)
    font_family: str = Field(default="Inter, system-ui, sans-serif", max_length=120)


class ChartDataPoint(BaseModel):
    """Single label/value datum for slide charts."""

    label: str = Field(..., min_length=1, max_length=60)
    value: float = Field(...)


class BaseSlideElement(BaseModel):
    """Shared positioning and sizing fields (percentage of 16:9 canvas)."""

    id: str = Field(..., min_length=1, max_length=40)
    x: float = Field(default=10.0, ge=0.0, le=95.0)
    y: float = Field(default=20.0, ge=0.0, le=95.0)
    width: float = Field(default=35.0, ge=5.0, le=100.0)
    height: float = Field(default=25.0, ge=5.0, le=100.0)


class TextElement(BaseSlideElement):
    """Free-form editable text box on a slide."""

    type: Literal["text"] = "text"
    text: str = Field(default="New text", max_length=4000)
    font_family: str = Field(default="Inter, system-ui, sans-serif", max_length=120)
    font_size: int = Field(default=18, ge=10, le=96)
    color: str = Field(default="#0F172A", max_length=32)
    bold: bool = False
    italic: bool = False
    underline: bool = False
    align: TextAlign = "left"


class ImageElement(BaseSlideElement):
    """Inserted image element with URL or bounded data URL."""

    type: Literal["image"] = "image"
    src: str = Field(..., min_length=1, max_length=3_000_000)
    alt: str = Field(default="Slide image", max_length=200)
    object_fit: ImageFit = "cover"
    border_radius: int = Field(default=12, ge=0, le=48)

    @field_validator("src")
    @classmethod
    def validate_image_src(cls, value: str) -> str:
        trimmed = value.strip()
        if not (
            trimmed.startswith("https://")
            or trimmed.startswith("http://")
            or trimmed.startswith("data:image/")
        ):
            raise ValueError("Image source must be an http(s) URL or data:image URI.")
        return trimmed


class ShapeElement(BaseSlideElement):
    """Editable vector shape on a slide."""

    type: Literal["shape"] = "shape"
    shape_kind: ShapeKind = "rounded"
    fill_color: str = Field(default="#EDE9FE", max_length=32)
    border_color: str = Field(default="#7C3AED", max_length=32)
    border_width: int = Field(default=2, ge=0, le=12)
    opacity: float = Field(default=1.0, ge=0.1, le=1.0)
    label: str = Field(default="", max_length=200)


class ChartElement(BaseSlideElement):
    """Editable chart element supporting bar, line, and pie types."""

    type: Literal["chart"] = "chart"
    chart_type: ChartType = "bar"
    title: str = Field(default="Quarterly Metrics", max_length=120)
    color: str = Field(default="#7C3AED", max_length=32)
    data: list[ChartDataPoint] = Field(default_factory=list, max_length=24)


SlideElement = Annotated[
    TextElement | ImageElement | ShapeElement | ChartElement,
    Field(discriminator="type"),
]


class PresentationSlide(BaseModel):
    """Validated data model for a single presentation slide."""

    id: str = Field(default="", max_length=40)
    slide_number: int = Field(..., ge=1)
    slide_type: SlideType = "content"
    layout: SlideLayout = "title-bullets"
    title: str = Field(..., min_length=1, max_length=180)
    subtitle: str | None = Field(default=None, max_length=260)
    key_points: list[str] = Field(default_factory=list)
    content: str = Field(default="")
    notes: str | None = Field(default=None, max_length=1500)
    background_color: str | None = Field(default=None, max_length=32)
    padding: int = Field(default=32, ge=8, le=80)
    elements: list[SlideElement] = Field(default_factory=list)
    source_document_ids: list[str] = Field(default_factory=list)
    source_versions: dict[str, int] = Field(default_factory=dict)

    @field_validator("title")
    @classmethod
    def clean_title(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Slide title cannot be empty.")
        return cleaned

    @field_validator("key_points")
    @classmethod
    def clean_key_points(cls, points: list[str]) -> list[str]:
        return [p.strip() for p in points if isinstance(p, str) and p.strip()]


class SourceDocumentRef(BaseModel):
    """Reference to an uploaded project document used during generation."""

    id: str
    original_filename: str
    file_type: Literal["pdf", "docx", "pptx"]


class GenerationSettingsSchema(BaseModel):
    """Persisted settings used to generate or regenerate a presentation."""

    title: str = Field(default="", max_length=160)
    topic: str = Field(default="", max_length=2000)
    purpose: str = Field(default="Inform and align", max_length=300)
    audience: str = Field(default="General audience", max_length=120)
    slide_count: int = Field(default=8, ge=5, le=20)
    language: str = Field(default="English", max_length=60)
    tone: str = Field(default="Professional", max_length=80)
    additional_instructions: str | None = Field(default=None, max_length=1000)
    source_document_ids: list[str] = Field(default_factory=list)


class GeneratedPresentationPayload(BaseModel):
    """Validated AI output structure prior to persistence."""

    title: str = Field(..., min_length=1, max_length=180)
    description: str = Field(default="", max_length=600)
    slides: list[PresentationSlide] = Field(..., min_length=1)

    @field_validator("title")
    @classmethod
    def clean_title(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Presentation title cannot be empty.")
        return cleaned


class GeneratePresentationRequest(BaseModel):
    """Request payload for POST /api/projects/{project_id}/generate."""

    title: str | None = Field(default=None, max_length=160)
    topic: str | None = Field(default=None, max_length=2000)
    purpose: str = Field(default="Inform and align", max_length=300)
    audience: str = Field(default="General audience", max_length=120)
    slide_count: int = Field(default=8, ge=5, le=20)
    language: str = Field(default="English", max_length=60)
    tone: str = Field(default="Professional", max_length=80)
    additional_instructions: str | None = Field(default=None, max_length=1000)
    source_document_ids: list[str] = Field(default_factory=list)

    @field_validator("title", "topic", "additional_instructions")
    @classmethod
    def strip_optional(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned if cleaned else None

    @field_validator("purpose", "audience", "language", "tone")
    @classmethod
    def strip_required(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Field cannot be blank.")
        return cleaned

    @model_validator(mode="after")
    def validate_input_source(self) -> "GeneratePresentationRequest":
        if not self.topic and not self.source_document_ids:
            raise ValueError(
                "Provide a presentation topic/prompt or select at least one source document."
            )
        return self


class RegeneratePresentationRequest(BaseModel):
    """Optional overrides when regenerating an existing presentation."""

    title: str | None = Field(default=None, max_length=160)
    topic: str | None = Field(default=None, max_length=2000)
    purpose: str | None = Field(default=None, max_length=300)
    audience: str | None = Field(default=None, max_length=120)
    slide_count: int | None = Field(default=None, ge=5, le=20)
    language: str | None = Field(default=None, max_length=60)
    tone: str | None = Field(default=None, max_length=80)
    additional_instructions: str | None = Field(default=None, max_length=1000)
    source_document_ids: list[str] | None = None


class PresentationUpdateRequest(BaseModel):
    """Validated payload for autosave and full presentation edits."""

    title: str = Field(..., min_length=1, max_length=180)
    description: str = Field(default="", max_length=600)
    theme: PresentationTheme = Field(default_factory=PresentationTheme)
    slides: list[PresentationSlide] = Field(..., min_length=1, max_length=60)
    expected_revision: int | None = Field(default=None, ge=1)

    @field_validator("title")
    @classmethod
    def clean_title(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Presentation title cannot be empty.")
        return cleaned


class SlideCreateRequest(BaseModel):
    """Payload for adding a new slide to a presentation."""

    title: str = Field(default="New Slide", min_length=1, max_length=180)
    subtitle: str | None = Field(default=None, max_length=260)
    slide_type: SlideType = "content"
    layout: SlideLayout = "title-bullets"
    key_points: list[str] = Field(default_factory=lambda: ["Key point 1", "Key point 2"])
    content: str = Field(default="")
    insert_at: int | None = Field(default=None, ge=0)


class SlideReorderRequest(BaseModel):
    """Payload for reordering slides by an ordered list of slide IDs."""

    slide_ids: list[str] = Field(..., min_length=1)


class PresentationResponse(BaseModel):
    """Saved presentation deck returned by generation, retrieval, and editor endpoints."""

    id: str
    project_id: str
    owner_id: str
    title: str
    description: str
    language: str
    audience: str
    tone: str
    purpose: str
    theme: PresentationTheme = Field(default_factory=PresentationTheme)
    revision: int = 1
    source_documents: list[SourceDocumentRef] = Field(default_factory=list)
    synced_source_versions: dict[str, int] = Field(default_factory=dict)
    generation_settings: GenerationSettingsSchema
    generation_metadata: dict[str, Any] = Field(default_factory=dict)
    slides: list[PresentationSlide]
    status: Literal["ready"] = "ready"
    created_at: datetime
    updated_at: datetime
