"""Pydantic schemas for collaboration, workflows, FlowSync, and usage."""

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator


ProjectRole = Literal["owner", "editor", "viewer"]
WorkflowStepType = Literal[
    "generate_presentation",
    "ai_review",
    "generate_speaker_notes",
    "generate_handout",
    "generate_report",
    "generate_quiz",
    "export_presentation",
]


class CollaboratorResponse(BaseModel):
    id: str
    user_id: str
    name: str
    email: str
    role: Literal["editor", "viewer"]
    created_at: datetime


class CollaboratorInviteRequest(BaseModel):
    email: str = Field(min_length=3, max_length=254)
    role: Literal["editor", "viewer"] = "viewer"

    @field_validator("email")
    @classmethod
    def clean_email(cls, value: str) -> str:
        return value.strip().lower()


class CollaboratorUpdateRequest(BaseModel):
    role: Literal["editor", "viewer"]


class CollaboratorListResponse(BaseModel):
    items: list[CollaboratorResponse]
    total: int


class CommentCreateRequest(BaseModel):
    content: str = Field(min_length=1, max_length=5000)
    slide_id: str | None = None
    parent_id: str | None = None

    @field_validator("content")
    @classmethod
    def clean_content(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Comment cannot be empty.")
        return cleaned


class CommentResponse(BaseModel):
    id: str
    project_id: str
    slide_id: str | None = None
    parent_id: str | None = None
    author_id: str
    author_name: str
    content: str
    resolved: bool
    created_at: datetime
    updated_at: datetime


class CommentListResponse(BaseModel):
    items: list[CommentResponse]
    total: int


class CommentResolveRequest(BaseModel):
    resolved: bool = True


class ActivityResponse(BaseModel):
    id: str
    project_id: str
    actor_id: str
    actor_name: str
    action: str
    details: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime


class ActivityListResponse(BaseModel):
    items: list[ActivityResponse]
    total: int


class FlowSyncCreateRequest(BaseModel):
    document_id: str


class FlowSyncItem(BaseModel):
    target_type: Literal["presentation", "slide", "deliverable"]
    target_id: str
    label: str
    confidence: Literal["verified", "suggested"]
    before: str = ""
    after: str = ""
    status: Literal["pending", "approved", "completed", "failed", "skipped"] = "pending"


class FlowSyncRunResponse(BaseModel):
    id: str
    project_id: str
    document_id: str
    from_version: int
    to_version: int
    status: Literal["pending", "approved", "completed", "failed", "rolled_back"]
    impact_analysis: list[FlowSyncItem]
    snapshot: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime
    updated_at: datetime


class FlowSyncApproveRequest(BaseModel):
    item_ids: list[str] = Field(default_factory=list)


class WorkflowStep(BaseModel):
    type: WorkflowStepType
    name: str = Field(min_length=1, max_length=120)
    config: dict[str, Any] = Field(default_factory=dict)


class WorkflowCreateRequest(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    description: str = Field(default="", max_length=1000)
    project_id: str | None = None
    source_document_id: str | None = None
    steps: list[WorkflowStep] = Field(default_factory=list, max_length=20)


class WorkflowUpdateRequest(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    description: str | None = Field(default=None, max_length=1000)
    project_id: str | None = None
    source_document_id: str | None = None
    steps: list[WorkflowStep] | None = Field(default=None, max_length=20)


class WorkflowResponse(BaseModel):
    id: str
    owner_id: str
    project_id: str | None
    source_document_id: str | None
    name: str
    description: str
    steps: list[WorkflowStep]
    created_at: datetime
    updated_at: datetime


class WorkflowListResponse(BaseModel):
    items: list[WorkflowResponse]
    total: int


class WorkflowStepResult(BaseModel):
    step_index: int
    type: WorkflowStepType
    name: str
    status: Literal["pending", "running", "completed", "failed", "skipped", "cancelled"]
    error: str | None = None
    result: dict[str, Any] = Field(default_factory=dict)


class WorkflowRunResponse(BaseModel):
    id: str
    workflow_id: str
    owner_id: str
    project_id: str | None
    status: Literal["pending", "running", "completed", "partial", "failed", "cancelled"]
    claimed_by: str | None = None
    steps: list[WorkflowStepResult]
    created_at: datetime
    updated_at: datetime


class UsageSummaryResponse(BaseModel):
    total_operations: int
    current_month_operations: int
    ai_operations: int
    export_operations: int
    remaining_ai_allowance: int | None
    remaining_export_allowance: int | None
    by_category: dict[str, int]
    recent: list[dict[str, Any]]

