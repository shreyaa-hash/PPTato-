"""Pydantic schemas for presentation project management."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator, model_validator

ProjectStatus = Literal["draft", "ready", "archived"]


def _clean_title(value: str) -> str:
    cleaned = value.strip()
    if not cleaned:
        raise ValueError("Project title cannot be empty.")
    return cleaned


def _clean_description(value: str | None) -> str | None:
    if value is None:
        return None
    cleaned = value.strip()
    return cleaned if cleaned else None


class ProjectCreateRequest(BaseModel):
    """Payload for creating a new presentation project."""

    title: str = Field(default="Untitled Presentation", min_length=1, max_length=120)
    description: str | None = Field(default=None, max_length=500)

    @field_validator("title")
    @classmethod
    def validate_title(cls, value: str) -> str:
        return _clean_title(value)

    @field_validator("description")
    @classmethod
    def validate_description(cls, value: str | None) -> str | None:
        return _clean_description(value)


class ProjectUpdateRequest(BaseModel):
    """Payload for renaming or updating a presentation project."""

    title: str | None = Field(default=None, min_length=1, max_length=120)
    description: str | None = Field(default=None, max_length=500)
    status: ProjectStatus | None = None

    @field_validator("title")
    @classmethod
    def validate_title(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return _clean_title(value)

    @field_validator("description")
    @classmethod
    def validate_description(cls, value: str | None) -> str | None:
        return _clean_description(value)

    @model_validator(mode="after")
    def validate_non_empty_update(self) -> "ProjectUpdateRequest":
        if not self.model_fields_set:
            raise ValueError("At least one field must be provided for update.")
        return self


class ProjectResponse(BaseModel):
    """Public representation of a presentation project."""

    id: str
    owner_id: str
    title: str
    description: str | None = None
    status: ProjectStatus = "draft"
    created_at: datetime
    updated_at: datetime


class ProjectListResponse(BaseModel):
    """Response wrapper for listing a user's projects."""

    items: list[ProjectResponse]
    total: int


class ProjectDeleteResponse(BaseModel):
    """Confirmation payload returned after deleting a project."""

    message: str
    id: str
