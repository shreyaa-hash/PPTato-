"""Data access layer for the MongoDB projects collection."""

from datetime import datetime, timezone
from typing import Any

from bson import ObjectId
from bson.errors import InvalidId
from pymongo import DESCENDING


class InvalidProjectIdError(Exception):
    """Raised when a supplied project_id is not a valid MongoDB ObjectId."""


def _parse_object_id(project_id: str) -> ObjectId:
    try:
        return ObjectId(project_id)
    except (InvalidId, TypeError) as exc:
        raise InvalidProjectIdError("Invalid project ID format.") from exc


def serialize_project_document(doc: dict[str, Any]) -> dict[str, Any]:
    """Convert a MongoDB project document into an API-ready dictionary."""
    return {
        "id": str(doc["_id"]),
        "owner_id": doc["owner_id"],
        "title": doc["title"],
        "description": doc.get("description"),
        "status": doc.get("status", "draft"),
        "created_at": doc["created_at"],
        "updated_at": doc["updated_at"],
    }


def build_duplicate_title(original_title: str, max_length: int = 120) -> str:
    """Build a copy title that fits within the project title length limit."""
    suffix = " (Copy)"
    trimmed = original_title.strip() or "Untitled Presentation"
    if len(trimmed) + len(suffix) <= max_length:
        return f"{trimmed}{suffix}"
    allowed = max_length - len(suffix)
    return f"{trimmed[:allowed].rstrip()}{suffix}"


class ProjectRepository:
    """Encapsulates MongoDB persistence for user-owned presentation projects."""

    def __init__(self, db: Any) -> None:
        self._projects = db["projects"]

    async def ensure_indexes(self) -> None:
        """Create indexes supporting owner-scoped queries sorted by updated_at."""
        await self._projects.create_index(
            [("owner_id", 1), ("updated_at", DESCENDING)],
            name="idx_projects_owner_updated",
        )

    async def create_project(
        self,
        owner_id: str,
        title: str = "Untitled Presentation",
        description: str | None = None,
    ) -> dict[str, Any]:
        """Insert a new draft project owned by the given user."""
        now = datetime.now(timezone.utc)
        document: dict[str, Any] = {
            "owner_id": owner_id,
            "title": title.strip(),
            "description": description,
            "status": "draft",
            "created_at": now,
            "updated_at": now,
        }
        result = await self._projects.insert_one(document)
        document["_id"] = result.inserted_id
        return serialize_project_document(document)

    async def list_by_owner(self, owner_id: str) -> list[dict[str, Any]]:
        """Return all projects belonging to owner_id ordered by most recently updated."""
        cursor = self._projects.find({"owner_id": owner_id}).sort("updated_at", DESCENDING)
        docs = await cursor.to_list(length=None)
        return [serialize_project_document(doc) for doc in docs]

    async def get_by_id_for_owner(
        self,
        project_id: str,
        owner_id: str,
    ) -> dict[str, Any] | None:
        """Fetch a single project only if it belongs to owner_id."""
        oid = _parse_object_id(project_id)
        doc = await self._projects.find_one({"_id": oid, "owner_id": owner_id})
        if doc is None:
            return None
        return serialize_project_document(doc)

    async def update_for_owner(
        self,
        project_id: str,
        owner_id: str,
        updates: dict[str, Any],
    ) -> dict[str, Any] | None:
        """Update permitted fields on an owner's project and refresh updated_at."""
        oid = _parse_object_id(project_id)
        patch = {**updates, "updated_at": datetime.now(timezone.utc)}
        result = await self._projects.find_one_and_update(
            {"_id": oid, "owner_id": owner_id},
            {"$set": patch},
            return_document=True,
        )
        if result is None:
            return None
        return serialize_project_document(result)

    async def duplicate_for_owner(
        self,
        project_id: str,
        owner_id: str,
    ) -> dict[str, Any] | None:
        """Clone an owner's project into a new document with a new _id and copy title."""
        source = await self.get_by_id_for_owner(project_id, owner_id)
        if source is None:
            return None
        return await self.create_project(
            owner_id=owner_id,
            title=build_duplicate_title(source["title"]),
            description=source.get("description"),
        )

    async def delete_for_owner(self, project_id: str, owner_id: str) -> bool:
        """Delete a project only if owned by owner_id. Return True if deleted."""
        oid = _parse_object_id(project_id)
        result = await self._projects.delete_one({"_id": oid, "owner_id": owner_id})
        return bool(result.deleted_count)
