"""Pydantic schemas for uploaded documents and extracted text."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

DocumentFileType = Literal["pdf", "docx", "pptx"]
ExtractionStatus = Literal["completed", "empty", "failed"]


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
    extracted_text: str


class DocumentDeleteResponse(BaseModel):
    """Confirmation returned after deleting a document and its stored file."""

    message: str
    id: str
