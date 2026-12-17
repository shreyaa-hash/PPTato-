"""Pydantic schemas for Phase 9 Deliverable Studio (Speaker Notes, Handouts, Reports, Quizzes)."""

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator

DeliverableType = Literal["speaker_notes", "handout", "report", "quiz"]
SpeakerTone = Literal["professional", "conversational", "academic", "persuasive"]
HandoutFormat = Literal["concise", "detailed"]
ReportLength = Literal["short", "standard", "comprehensive"]
QuizDifficulty = Literal["easy", "medium", "hard"]
QuizQuestionType = Literal["multiple_choice", "true_false", "short_answer", "long_answer"]


# --- Structured Content Models ---


class SpeakerNoteSlide(BaseModel):
    slide_number: int = Field(..., ge=1)
    slide_title: str = Field(..., min_length=1)
    speaking_script: str = Field(..., min_length=1)
    bullet_explanations: list[str] = Field(default_factory=list)
    talking_points: list[str] = Field(default_factory=list)
    transition_to_next: str = Field(default="")
    estimated_minutes: float = Field(default=1.5, ge=0.25, le=30.0)


class SpeakerNotesContent(BaseModel):
    opening_statement: str = Field(..., min_length=1)
    closing_statement: str = Field(..., min_length=1)
    total_estimated_minutes: float = Field(default=5.0, ge=0.5, le=180.0)
    slides: list[SpeakerNoteSlide] = Field(..., min_length=1)


class HandoutSlideSection(BaseModel):
    slide_number: int = Field(..., ge=1)
    heading: str = Field(..., min_length=1)
    explanation: str = Field(..., min_length=1)
    important_points: list[str] = Field(default_factory=list)


class DefinitionItem(BaseModel):
    term: str = Field(..., min_length=1)
    definition: str = Field(..., min_length=1)


class HandoutContent(BaseModel):
    format: HandoutFormat = "detailed"
    summary: str = Field(..., min_length=1)
    slide_explanations: list[HandoutSlideSection] = Field(default_factory=list)
    key_definitions: list[DefinitionItem] = Field(default_factory=list)
    examples: list[str] = Field(default_factory=list)
    learning_takeaways: list[str] = Field(default_factory=list)
    discussion_questions: list[str] = Field(default_factory=list)


class ReportSection(BaseModel):
    heading: str = Field(..., min_length=1)
    content: str = Field(..., min_length=1)
    key_findings: list[str] = Field(default_factory=list)


class ReportContent(BaseModel):
    report_title: str = Field(..., min_length=1)
    executive_summary: str = Field(..., min_length=1)
    introduction: str = Field(..., min_length=1)
    sections: list[ReportSection] = Field(..., min_length=1)
    conclusions: str = Field(..., min_length=1)
    recommendations: list[str] = Field(default_factory=list)
    references: list[str] = Field(default_factory=list)


class QuizQuestion(BaseModel):
    question_number: int = Field(..., ge=1)
    question_type: QuizQuestionType
    question: str = Field(..., min_length=1)
    options: list[str] = Field(default_factory=list)
    correct_answer: str = Field(..., min_length=1)
    explanation: str = Field(..., min_length=1)


class QuizContent(BaseModel):
    difficulty: QuizDifficulty = "medium"
    instructions: str = Field(default="Answer all questions based on the presentation material.")
    questions: list[QuizQuestion] = Field(..., min_length=1)


# --- API Request / Response Schemas ---


class DeliverableGenerateRequest(BaseModel):
    deliverable_type: DeliverableType
    title: str | None = Field(default=None, max_length=180)
    # Speaker notes & report tone
    tone: SpeakerTone = "professional"
    # Handout options
    handout_format: HandoutFormat = "detailed"
    include_discussion_questions: bool = True
    # Report options
    report_length: ReportLength = "standard"
    # Quiz options
    difficulty: QuizDifficulty = "medium"
    question_count: int = Field(default=8, ge=3, le=20)
    question_types: list[QuizQuestionType] = Field(
        default_factory=lambda: ["multiple_choice", "true_false", "short_answer"]
    )

    @field_validator("title")
    @classmethod
    def clean_title(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned if cleaned else None


class DeliverableUpdateRequest(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=180)
    content: dict[str, Any]

    @field_validator("title")
    @classmethod
    def clean_title(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Deliverable title cannot be empty.")
        return cleaned


class DeliverableExportRequest(BaseModel):
    include_answers: bool = True


class DeliverableResponse(BaseModel):
    id: str
    project_id: str
    presentation_id: str
    owner_id: str
    deliverable_type: DeliverableType
    title: str
    settings: dict[str, Any] = Field(default_factory=dict)
    content: dict[str, Any]
    source_document_ids: list[str] = Field(default_factory=list)
    source_versions: dict[str, int] = Field(default_factory=dict)
    generation_metadata: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime
    updated_at: datetime


class DeliverableListResponse(BaseModel):
    items: list[DeliverableResponse]
    total: int


class DeliverableDeleteResponse(BaseModel):
    message: str
    id: str


def validate_deliverable_content(
    deliverable_type: DeliverableType,
    raw_content: dict[str, Any],
) -> dict[str, Any]:
    """Validate deliverable content against its category-specific Pydantic schema."""
    if deliverable_type == "speaker_notes":
        return SpeakerNotesContent.model_validate(raw_content).model_dump()
    if deliverable_type == "handout":
        return HandoutContent.model_validate(raw_content).model_dump()
    if deliverable_type == "report":
        return ReportContent.model_validate(raw_content).model_dump()
    if deliverable_type == "quiz":
        return QuizContent.model_validate(raw_content).model_dump()
    raise ValueError(f"Unsupported deliverable type: {deliverable_type}")
