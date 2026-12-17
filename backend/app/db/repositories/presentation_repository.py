"""Data access layer for the MongoDB presentations collection."""

from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from app.schemas.presentation import PresentationTheme


class RevisionConflictError(Exception):
    """Raised when a stale save attempts to overwrite a newer presentation revision."""


class SlideValidationError(ValueError):
    """Raised when slide creation, deletion, or reordering fails domain rules."""


def serialize_presentation_document(doc: dict[str, Any]) -> dict[str, Any]:
    """Convert a MongoDB presentation document into an API-ready dictionary."""
    raw_slides = doc.get("slides", [])
    normalized_slides = []
    for idx, slide in enumerate(raw_slides, start=1):
        item = dict(slide)
        item.setdefault("id", uuid4().hex[:12])
        item["slide_number"] = idx
        item.setdefault("elements", [])
        item.setdefault("padding", 32)
        item.setdefault("background_color", None)
        item.setdefault("source_document_ids", [])
        item.setdefault("source_versions", {})
        normalized_slides.append(item)

    return {
        "id": str(doc["_id"]),
        "project_id": doc["project_id"],
        "owner_id": doc["owner_id"],
        "title": doc["title"],
        "description": doc.get("description", ""),
        "language": doc.get("language", "English"),
        "audience": doc.get("audience", "General audience"),
        "tone": doc.get("tone", "Professional"),
        "purpose": doc.get("purpose", "Inform and align"),
        "theme": doc.get("theme") or PresentationTheme().model_dump(),
        "revision": doc.get("revision", 1),
        "source_documents": doc.get("source_documents", []),
        "synced_source_versions": doc.get("synced_source_versions", {}),
        "generation_settings": doc.get("generation_settings", {}),
        "generation_metadata": doc.get("generation_metadata", {}),
        "slides": normalized_slides,
        "status": doc.get("status", "ready"),
        "created_at": doc["created_at"],
        "updated_at": doc["updated_at"],
    }


class PresentationRepository:
    """Encapsulates MongoDB persistence for project presentations."""

    def __init__(self, db: Any) -> None:
        self._presentations = db["presentations"]

    async def ensure_indexes(self) -> None:
        """Create unique compound index enforcing one presentation per owned project."""
        await self._presentations.create_index(
            [("project_id", 1), ("owner_id", 1)],
            unique=True,
            name="uq_presentations_project_owner",
        )

    async def get_by_project_for_owner(
        self,
        project_id: str,
        owner_id: str,
    ) -> dict[str, Any] | None:
        """Fetch saved presentation for an owned project."""
        doc = await self._presentations.find_one(
            {"project_id": project_id, "owner_id": owner_id}
        )
        if doc is None:
            return None
        return serialize_presentation_document(doc)

    async def upsert_for_project(
        self,
        *,
        project_id: str,
        owner_id: str,
        title: str,
        description: str,
        language: str,
        audience: str,
        tone: str,
        purpose: str,
        source_documents: list[dict[str, Any]],
        synced_source_versions: dict[str, int] | None = None,
        generation_settings: dict[str, Any],
        generation_metadata: dict[str, Any],
        slides: list[dict[str, Any]],
        theme: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Save or replace a project's validated presentation while preserving created_at."""
        now = datetime.now(timezone.utc)
        update_doc = {
            "project_id": project_id,
            "owner_id": owner_id,
            "title": title,
            "description": description,
            "language": language,
            "audience": audience,
            "tone": tone,
            "purpose": purpose,
            "theme": theme or PresentationTheme().model_dump(),
            "source_documents": source_documents,
            "synced_source_versions": synced_source_versions or {},
            "generation_settings": generation_settings,
            "generation_metadata": generation_metadata,
            "slides": slides,
            "status": "ready",
            "updated_at": now,
        }
        saved = await self._presentations.find_one_and_update(
            {"project_id": project_id, "owner_id": owner_id},
            {
                "$set": update_doc,
                "$inc": {"revision": 1},
                "$setOnInsert": {"created_at": now},
            },
            upsert=True,
            return_document=True,
        )
        return serialize_presentation_document(saved)

    async def update_presentation_for_owner(
        self,
        *,
        project_id: str,
        owner_id: str,
        title: str,
        description: str,
        theme: dict[str, Any],
        slides: list[dict[str, Any]],
        expected_revision: int | None = None,
    ) -> dict[str, Any] | None:
        """Persist edited slides, theme, and metadata with optional revision guard."""
        query: dict[str, Any] = {"project_id": project_id, "owner_id": owner_id}
        if expected_revision is not None:
            query["$or"] = [
                {"revision": expected_revision},
                # Backward compatibility for Phase 5 docs that predate the revision field.
                {"revision": {"$exists": False}},
            ]

        now = datetime.now(timezone.utc)
        updated = await self._presentations.find_one_and_update(
            query,
            {
                "$set": {
                    "title": title,
                    "description": description,
                    "theme": theme,
                    "slides": slides,
                    "updated_at": now,
                },
                "$inc": {"revision": 1},
            },
            return_document=True,
        )
        if updated is not None:
            return serialize_presentation_document(updated)

        if expected_revision is not None:
            existing = await self._presentations.find_one(
                {"project_id": project_id, "owner_id": owner_id},
                {"_id": 1},
            )
            if existing is not None:
                raise RevisionConflictError(
                    "A newer version of this presentation was already saved."
                )
        return None

    async def delete_for_project(self, project_id: str, owner_id: str) -> bool:
        """Delete the presentation belonging to an owned project."""
        result = await self._presentations.delete_one(
            {"project_id": project_id, "owner_id": owner_id}
        )
        return bool(result.deleted_count)
