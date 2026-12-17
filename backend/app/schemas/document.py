"""Pydantic schemas for uploaded documents, immutable versions, and dependency tracking."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator

DocumentFileType = Literal["pdf", "docx", "pptx"]
ExtractionStatus = Literal["completed", "empty", "failed"]
DependencyStatus = Literal["verified", "unassigned", "none"]


class ExtractionMetadata(BaseModel):
    """Structured metadata captured during document text extraction."""

    page_count: int | None = None
    slide_count: int | None = None
    char_count: int = 0
    truncated: bool = False
    message: str | None = None


class DocumentResponse(BaseModel):
    """Public document metadata (never exposes server filesystem paths)."""

    id: str
    owner_id: str
    project_id: str
    original_filename: str
    file_type: DocumentFileType
    mime_type: str
    file_size: int
    extraction_status: ExtractionStatus
    extraction_metadata: ExtractionMetadata = Field(default_factory=ExtractionMetadata)
    current_version: int = 1
    content_hash: str = ""
    tags: list[str] = Field(default_factory=list)
    source_group: str | None = None
    created_at: datetime
    updated_at: datetime


class DocumentListResponse(BaseModel):
    """List wrapper for project documents."""

    items: list[DocumentResponse]
    total: int


class DocumentContentResponse(BaseModel):
    """Extracted text payload for a single document."""

    id: str
    project_id: str
    original_filename: str
    file_type: DocumentFileType
    extraction_status: ExtractionStatus
    extraction_metadata: ExtractionMetadata
    current_version: int = 1
    content_hash: str = ""
    extracted_text: str


class DocumentDeleteResponse(BaseModel):
    """Confirmation returned after deleting a document and its stored files."""

    message: str
    id: str


class DocumentVersionResponse(BaseModel):
    """Immutable snapshot metadata for a specific uploaded version of a source document."""

    id: str
    document_id: str
    project_id: str
    owner_id: str
    version_number: int
    original_filename: str
    file_type: DocumentFileType
    mime_type: str
    file_size: int
    extraction_status: ExtractionStatus
    extraction_metadata: ExtractionMetadata = Field(default_factory=ExtractionMetadata)
    content_hash: str
    content_changed: bool = True
    created_at: datetime


class DocumentVersionListResponse(BaseModel):
    """List of immutable versions for a source document."""

    items: list[DocumentVersionResponse]
    total: int


class DocumentVersionUploadResponse(BaseModel):
    """Result returned when uploading a new version of an existing source document."""

    document: DocumentResponse
    version: DocumentVersionResponse
    content_changed: bool
    message: str


class DocumentMetadataUpdateRequest(BaseModel):
    """Payload for updating source library tags and grouping."""

    tags: list[str] | None = Field(default=None, max_length=15)
    source_group: str | None = Field(default=None, max_length=60)

    @field_validator("tags")
    @classmethod
    def clean_tags(cls, value: list[str] | None) -> list[str] | None:
        if value is None:
            return None
        seen: set[str] = set()
        cleaned: list[str] = []
        for tag in value:
            t = tag.strip()[:32]
            if t and t.lower() not in seen:
                seen.add(t.lower())
                cleaned.append(t)
        return cleaned

    @field_validator("source_group")
    @classmethod
    def clean_group(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned if cleaned else None


class DependentSlideRef(BaseModel):
    """Slide verified to depend on a source document."""

    id: str
    slide_number: int
    title: str
    tracked_version: int | None = None


class DependentDeliverableRef(BaseModel):
    """Deliverable verified to depend on a source document."""

    id: str
    deliverable_type: str
    title: str
    tracked_version: int | None = None


class DocumentDependenciesResponse(BaseModel):
    """Verified and legacy dependency summary for a source document."""

    document_id: str
    current_version: int
    has_presentation: bool
    presentation_id: str | None = None
    presentation_synced_version: int | None = None
    dependency_status: DependencyStatus = "none"
    dependent_slides: list[DependentSlideRef] = Field(default_factory=list)
    dependent_deliverables: list[DependentDeliverableRef] = Field(default_factory=list)
