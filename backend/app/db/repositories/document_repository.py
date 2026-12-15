"""Data access layer for the MongoDB documents collection."""

from datetime import datetime, timezone
from typing import Any

from bson import ObjectId
from bson.errors import InvalidId
from pymongo import DESCENDING


class InvalidDocumentIdError(Exception):
    """Raised when a supplied document_id is not a valid MongoDB ObjectId."""


def _parse_object_id(document_id: str) -> ObjectId:
    try:
        return ObjectId(document_id)
    except (InvalidId, TypeError) as exc:
        raise InvalidDocumentIdError("Invalid document ID format.") from exc


def serialize_document_metadata(doc: dict[str, Any]) -> dict[str, Any]:
    """Serialize document metadata without exposing internal storage paths or raw text."""
    return {
        "id": str(doc["_id"]),
        "owner_id": doc["owner_id"],
        "project_id": doc["project_id"],
        "original_filename": doc["original_filename"],
        "file_type": doc["file_type"],
        "mime_type": doc["mime_type"],
        "file_size": doc["file_size"],
        "extraction_status": doc["extraction_status"],
        "extraction_metadata": doc.get("extraction_metadata", {}),
        "created_at": doc["created_at"],
        "updated_at": doc["updated_at"],
    }


def serialize_document_content(doc: dict[str, Any]) -> dict[str, Any]:
    """Serialize extracted text content payload without internal storage paths."""
    return {
        "id": str(doc["_id"]),
        "project_id": doc["project_id"],
        "original_filename": doc["original_filename"],
        "file_type": doc["file_type"],
        "extraction_status": doc["extraction_status"],
        "extraction_metadata": doc.get("extraction_metadata", {}),
        "extracted_text": doc.get("extracted_text", ""),
    }


class DocumentRepository:
    """Encapsulates MongoDB persistence for project documents."""

    def __init__(self, db: Any) -> None:
        self._documents = db["documents"]

    async def ensure_indexes(self) -> None:
        """Create indexes supporting owner- and project-scoped document queries."""
        await self._documents.create_index(
            [("owner_id", 1), ("project_id", 1), ("created_at", DESCENDING)],
            name="idx_documents_owner_project_created",
        )

    async def create_document(
        self,
        *,
        owner_id: str,
        project_id: str,
        original_filename: str,
        stored_filename: str,
        file_type: str,
        mime_type: str,
        file_size: int,
        storage_path: str,
        extraction_status: str,
        extraction_metadata: dict[str, Any],
        extracted_text: str,
    ) -> dict[str, Any]:
        """Insert a document metadata + extracted text record and return safe metadata."""
        now = datetime.now(timezone.utc)
        document: dict[str, Any] = {
            "owner_id": owner_id,
            "project_id": project_id,
            "original_filename": original_filename,
            "stored_filename": stored_filename,
            "file_type": file_type,
            "mime_type": mime_type,
            "file_size": file_size,
            "storage_path": storage_path,
            "extraction_status": extraction_status,
            "extraction_metadata": extraction_metadata,
            "extracted_text": extracted_text,
            "created_at": now,
            "updated_at": now,
        }
        result = await self._documents.insert_one(document)
        document["_id"] = result.inserted_id
        return serialize_document_metadata(document)

    async def list_by_project_for_owner(
        self,
        project_id: str,
        owner_id: str,
    ) -> list[dict[str, Any]]:
        """List metadata for all documents in a project owned by owner_id."""
        cursor = (
            self._documents.find(
                {"project_id": project_id, "owner_id": owner_id},
                {"extracted_text": 0, "storage_path": 0, "stored_filename": 0},
            )
            .sort("created_at", DESCENDING)
        )
        docs = await cursor.to_list(length=None)
        return [serialize_document_metadata(doc) for doc in docs]

    async def get_by_id_for_owner(
        self,
        document_id: str,
        project_id: str,
        owner_id: str,
        *,
        include_content: bool = False,
        include_storage: bool = False,
    ) -> dict[str, Any] | None:
        """Fetch an owner-scoped document record inside a project."""
        oid = _parse_object_id(document_id)
        projection: dict[str, int] = {}
        if not include_content:
            projection["extracted_text"] = 0
        if not include_storage:
            projection["storage_path"] = 0
            projection["stored_filename"] = 0

        doc = await self._documents.find_one(
            {"_id": oid, "project_id": project_id, "owner_id": owner_id},
            projection or None,
        )
        return doc

    async def delete_for_owner(
        self,
        document_id: str,
        project_id: str,
        owner_id: str,
    ) -> dict[str, Any] | None:
        """Delete an owner-scoped document record and return internal storage_path for cleanup."""
        oid = _parse_object_id(document_id)
        return await self._documents.find_one_and_delete(
            {"_id": oid, "project_id": project_id, "owner_id": owner_id},
            projection={"_id": 1, "storage_path": 1},
        )

    async def delete_all_for_project(self, project_id: str, owner_id: str) -> list[str]:
        """Delete all documents for an owned project and return storage_paths to remove."""
        cursor = self._documents.find(
            {"project_id": project_id, "owner_id": owner_id},
            {"storage_path": 1},
        )
        docs = await cursor.to_list(length=None)
        storage_paths = [doc["storage_path"] for doc in docs if doc.get("storage_path")]
        if docs:
            await self._documents.delete_many({"project_id": project_id, "owner_id": owner_id})
        return storage_paths
