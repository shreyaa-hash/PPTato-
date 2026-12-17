"""Data access layer for the MongoDB deliverables collection."""

from datetime import datetime, timezone
from typing import Any

from bson import ObjectId
from bson.errors import InvalidId
from pymongo import DESCENDING


class InvalidDeliverableIdError(Exception):
    """Raised when a supplied deliverable_id is not a valid MongoDB ObjectId."""


def _parse_object_id(deliverable_id: str) -> ObjectId:
    try:
        return ObjectId(deliverable_id)
    except (InvalidId, TypeError) as exc:
        raise InvalidDeliverableIdError("Invalid deliverable ID format.") from exc


def serialize_deliverable_document(doc: dict[str, Any]) -> dict[str, Any]:
    """Convert a MongoDB deliverable document into an API-ready dictionary."""
    return {
        "id": str(doc["_id"]),
        "project_id": doc["project_id"],
        "presentation_id": doc["presentation_id"],
        "owner_id": doc["owner_id"],
        "deliverable_type": doc["deliverable_type"],
        "title": doc["title"],
        "settings": doc.get("settings", {}),
        "content": doc.get("content", {}),
        "source_document_ids": doc.get("source_document_ids", []),
        "source_versions": doc.get("source_versions", {}),
        "generation_metadata": doc.get("generation_metadata", {}),
        "created_at": doc["created_at"],
        "updated_at": doc["updated_at"],
    }


class DeliverableRepository:
    """Encapsulates MongoDB persistence for presentation deliverables."""

    def __init__(self, db: Any) -> None:
        self._deliverables = db["deliverables"]

    async def ensure_indexes(self) -> None:
        """Create compound index supporting owner- and project-scoped queries."""
        await self._deliverables.create_index(
            [("owner_id", 1), ("project_id", 1), ("created_at", DESCENDING)],
            name="idx_deliverables_owner_project_created",
        )

    async def create_deliverable(
        self,
        *,
        project_id: str,
        presentation_id: str,
        owner_id: str,
        deliverable_type: str,
        title: str,
        settings: dict[str, Any],
        content: dict[str, Any],
        generation_metadata: dict[str, Any],
        source_document_ids: list[str] | None = None,
        source_versions: dict[str, int] | None = None,
    ) -> dict[str, Any]:
        """Insert a validated deliverable record."""
        now = datetime.now(timezone.utc)
        document: dict[str, Any] = {
            "project_id": project_id,
            "presentation_id": presentation_id,
            "owner_id": owner_id,
            "deliverable_type": deliverable_type,
            "title": title,
            "settings": settings,
            "content": content,
            "source_document_ids": source_document_ids or [],
            "source_versions": source_versions or {},
            "generation_metadata": generation_metadata,
            "created_at": now,
            "updated_at": now,
        }
        result = await self._deliverables.insert_one(document)
        document["_id"] = result.inserted_id
        return serialize_deliverable_document(document)

    async def list_by_project_for_owner(
        self,
        project_id: str,
        owner_id: str,
        *,
        deliverable_type: str | None = None,
    ) -> list[dict[str, Any]]:
        """List deliverables for an owned project ordered newest first."""
        query: dict[str, Any] = {"project_id": project_id, "owner_id": owner_id}
        if deliverable_type:
            query["deliverable_type"] = deliverable_type
        cursor = self._deliverables.find(query).sort("created_at", DESCENDING)
        docs = await cursor.to_list(length=None)
        return [serialize_deliverable_document(doc) for doc in docs]

    async def get_by_id_for_owner(
        self,
        deliverable_id: str,
        project_id: str,
        owner_id: str,
    ) -> dict[str, Any] | None:
        """Fetch a single deliverable only if owned by owner_id inside project_id."""
        oid = _parse_object_id(deliverable_id)
        doc = await self._deliverables.find_one(
            {"_id": oid, "project_id": project_id, "owner_id": owner_id}
        )
        if doc is None:
            return None
        return serialize_deliverable_document(doc)

    async def update_for_owner(
        self,
        deliverable_id: str,
        project_id: str,
        owner_id: str,
        updates: dict[str, Any],
    ) -> dict[str, Any] | None:
        """Update an owned deliverable and refresh updated_at."""
        oid = _parse_object_id(deliverable_id)
        patch = {**updates, "updated_at": datetime.now(timezone.utc)}
        updated = await self._deliverables.find_one_and_update(
            {"_id": oid, "project_id": project_id, "owner_id": owner_id},
            {"$set": patch},
            return_document=True,
        )
        if updated is None:
            return None
        return serialize_deliverable_document(updated)

    async def delete_for_owner(
        self,
        deliverable_id: str,
        project_id: str,
        owner_id: str,
    ) -> bool:
        """Delete a deliverable only if owned by owner_id inside project_id."""
        oid = _parse_object_id(deliverable_id)
        result = await self._deliverables.delete_one(
            {"_id": oid, "project_id": project_id, "owner_id": owner_id}
        )
        return bool(result.deleted_count)

    async def delete_all_for_project(self, project_id: str, owner_id: str) -> int:
        """Delete all deliverables belonging to an owned project."""
        result = await self._deliverables.delete_many(
            {"project_id": project_id, "owner_id": owner_id}
        )
        return int(result.deleted_count)
