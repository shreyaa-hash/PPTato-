"""Data access layer for MongoDB documents and immutable document_versions collections."""

from datetime import datetime, timezone
from typing import Any

from bson import ObjectId
from bson.errors import InvalidId
from pymongo import DESCENDING

from app.services.document_extractor import compute_text_sha256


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
        "current_version": doc.get("current_version", 1),
        "content_hash": doc.get("content_hash", ""),
        "tags": doc.get("tags", []),
        "source_group": doc.get("source_group"),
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
        "current_version": doc.get("current_version", 1),
        "content_hash": doc.get("content_hash", ""),
        "extracted_text": doc.get("extracted_text", ""),
    }


def serialize_document_version(doc: dict[str, Any]) -> dict[str, Any]:
    """Serialize an immutable document_versions record without exposing storage paths."""
    return {
        "id": str(doc["_id"]),
        "document_id": doc["document_id"],
        "project_id": doc["project_id"],
        "owner_id": doc["owner_id"],
        "version_number": doc["version_number"],
        "original_filename": doc["original_filename"],
        "file_type": doc["file_type"],
        "mime_type": doc["mime_type"],
        "file_size": doc["file_size"],
        "extraction_status": doc["extraction_status"],
        "extraction_metadata": doc.get("extraction_metadata", {}),
        "content_hash": doc["content_hash"],
        "content_changed": doc.get("content_changed", True),
        "created_at": doc["created_at"],
    }


class DocumentRepository:
    """Encapsulates MongoDB persistence for project documents and immutable versions."""

    def __init__(self, db: Any) -> None:
        self._documents = db["documents"]
        self._versions = db["document_versions"]

    async def ensure_indexes(self) -> None:
        """Create indexes supporting owner- and project-scoped document & version queries."""
        await self._documents.create_index(
            [("owner_id", 1), ("project_id", 1), ("created_at", DESCENDING)],
            name="idx_documents_owner_project_created",
        )
        await self._versions.create_index(
            [("owner_id", 1), ("document_id", 1), ("version_number", DESCENDING)],
            unique=True,
            name="uq_doc_versions_owner_doc_num",
        )
        await self._versions.create_index(
            [("owner_id", 1), ("project_id", 1)],
            name="idx_doc_versions_owner_project",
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
        content_hash: str | None = None,
    ) -> dict[str, Any]:
        """Insert a document metadata + extracted text record and its v1 immutable snapshot."""
        now = datetime.now(timezone.utc)
        resolved_hash = content_hash if content_hash is not None else compute_text_sha256(extracted_text)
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
            "current_version": 1,
            "content_hash": resolved_hash,
            "tags": [],
            "source_group": None,
            "created_at": now,
            "updated_at": now,
        }
        result = await self._documents.insert_one(document)
        document["_id"] = result.inserted_id
        doc_id = str(result.inserted_id)

        version_doc: dict[str, Any] = {
            "document_id": doc_id,
            "project_id": project_id,
            "owner_id": owner_id,
            "version_number": 1,
            "original_filename": original_filename,
            "stored_filename": stored_filename,
            "file_type": file_type,
            "mime_type": mime_type,
            "file_size": file_size,
            "storage_path": storage_path,
            "extraction_status": extraction_status,
            "extraction_metadata": extraction_metadata,
            "extracted_text": extracted_text,
            "content_hash": resolved_hash,
            "content_changed": True,
            "created_at": now,
        }
        await self._versions.insert_one(version_doc)
        return serialize_document_metadata(document)

    async def add_document_version(
        self,
        *,
        document_id: str,
        project_id: str,
        owner_id: str,
        original_filename: str,
        stored_filename: str,
        file_type: str,
        mime_type: str,
        file_size: int,
        storage_path: str,
        extraction_status: str,
        extraction_metadata: dict[str, Any],
        extracted_text: str,
        content_hash: str,
    ) -> tuple[dict[str, Any], dict[str, Any], bool] | None:
        """Add an immutable version if content_hash changed; otherwise keep existing version."""
        oid = _parse_object_id(document_id)
        existing = await self._documents.find_one(
            {"_id": oid, "project_id": project_id, "owner_id": owner_id}
        )
        if existing is None:
            return None

        existing_hash = existing.get("content_hash") or compute_text_sha256(
            str(existing.get("extracted_text") or "")
        )
        current_ver = int(existing.get("current_version", 1))

        if content_hash == existing_hash:
            latest_ver_doc = await self._versions.find_one(
                {"document_id": document_id, "project_id": project_id, "owner_id": owner_id},
                sort=[("version_number", DESCENDING)],
            )
            if latest_ver_doc is None:
                # Legacy document created before Phase 10A: backfill v1 snapshot cleanly.
                latest_ver_doc = {
                    "_id": ObjectId(),
                    "document_id": document_id,
                    "project_id": project_id,
                    "owner_id": owner_id,
                    "version_number": current_ver,
                    "original_filename": existing["original_filename"],
                    "stored_filename": existing.get("stored_filename", ""),
                    "file_type": existing["file_type"],
                    "mime_type": existing["mime_type"],
                    "file_size": existing["file_size"],
                    "storage_path": existing.get("storage_path", ""),
                    "extraction_status": existing["extraction_status"],
                    "extraction_metadata": existing.get("extraction_metadata", {}),
                    "extracted_text": existing.get("extracted_text", ""),
                    "content_hash": existing_hash,
                    "content_changed": True,
                    "created_at": existing["created_at"],
                }
                await self._versions.insert_one(latest_ver_doc)
            return (
                serialize_document_metadata(existing),
                serialize_document_version(latest_ver_doc),
                False,
            )

        # Ensure legacy v1 is snapshotted before recording v2 so v1 is never lost.
        has_v1 = await self._versions.find_one(
            {"document_id": document_id, "owner_id": owner_id},
            {"_id": 1},
        )
        if has_v1 is None:
            await self._versions.insert_one(
                {
                    "document_id": document_id,
                    "project_id": project_id,
                    "owner_id": owner_id,
                    "version_number": current_ver,
                    "original_filename": existing["original_filename"],
                    "stored_filename": existing.get("stored_filename", ""),
                    "file_type": existing["file_type"],
                    "mime_type": existing["mime_type"],
                    "file_size": existing["file_size"],
                    "storage_path": existing.get("storage_path", ""),
                    "extraction_status": existing["extraction_status"],
                    "extraction_metadata": existing.get("extraction_metadata", {}),
                    "extracted_text": existing.get("extracted_text", ""),
                    "content_hash": existing_hash,
                    "content_changed": True,
                    "created_at": existing["created_at"],
                }
            )

        next_version = current_ver + 1
        now = datetime.now(timezone.utc)
        version_doc: dict[str, Any] = {
            "document_id": document_id,
            "project_id": project_id,
            "owner_id": owner_id,
            "version_number": next_version,
            "original_filename": original_filename,
            "stored_filename": stored_filename,
            "file_type": file_type,
            "mime_type": mime_type,
            "file_size": file_size,
            "storage_path": storage_path,
            "extraction_status": extraction_status,
            "extraction_metadata": extraction_metadata,
            "extracted_text": extracted_text,
            "content_hash": content_hash,
            "content_changed": True,
            "created_at": now,
        }
        v_res = await self._versions.insert_one(version_doc)
        version_doc["_id"] = v_res.inserted_id

        updated_doc = await self._documents.find_one_and_update(
            {"_id": oid, "project_id": project_id, "owner_id": owner_id},
            {
                "$set": {
                    "original_filename": original_filename,
                    "stored_filename": stored_filename,
                    "file_type": file_type,
                    "mime_type": mime_type,
                    "file_size": file_size,
                    "storage_path": storage_path,
                    "extraction_status": extraction_status,
                    "extraction_metadata": extraction_metadata,
                    "extracted_text": extracted_text,
                    "current_version": next_version,
                    "content_hash": content_hash,
                    "updated_at": now,
                }
            },
            return_document=True,
        )
        assert updated_doc is not None
        return (
            serialize_document_metadata(updated_doc),
            serialize_document_version(version_doc),
            True,
        )

    async def list_versions_for_owner(
        self,
        document_id: str,
        project_id: str,
        owner_id: str,
    ) -> list[dict[str, Any]]:
        """List immutable versions for an owned document ordered newest first."""
        _parse_object_id(document_id)
        cursor = (
            self._versions.find(
                {
                    "document_id": document_id,
                    "project_id": project_id,
                    "owner_id": owner_id,
                },
                {"extracted_text": 0, "storage_path": 0, "stored_filename": 0},
            )
            .sort("version_number", DESCENDING)
        )
        docs = await cursor.to_list(length=None)
        return [serialize_document_version(doc) for doc in docs]

    async def restore_version_for_owner(
        self,
        document_id: str,
        version_number: int,
        project_id: str,
        owner_id: str,
    ) -> dict[str, Any] | None:
        """Restore an immutable source version as a new recoverable current version."""
        oid = _parse_object_id(document_id)
        existing = await self._documents.find_one(
            {"_id": oid, "project_id": project_id, "owner_id": owner_id}
        )
        if existing is None:
            return None
        version = await self._versions.find_one({
            "document_id": document_id,
            "project_id": project_id,
            "owner_id": owner_id,
            "version_number": version_number,
        })
        if version is None:
            return None
        now = datetime.now(timezone.utc)
        next_version = int(existing.get("current_version", 1)) + 1
        restored = {
            "document_id": document_id,
            "project_id": project_id,
            "owner_id": owner_id,
            "version_number": next_version,
            "original_filename": version["original_filename"],
            "stored_filename": version.get("stored_filename", ""),
            "file_type": version["file_type"],
            "mime_type": version["mime_type"],
            "file_size": version["file_size"],
            "storage_path": version.get("storage_path", ""),
            "extraction_status": version["extraction_status"],
            "extraction_metadata": version.get("extraction_metadata", {}),
            "extracted_text": version.get("extracted_text", ""),
            "content_hash": version["content_hash"],
            "content_changed": True,
            "created_at": now,
        }
        await self._versions.insert_one(restored)
        updated = await self._documents.find_one_and_update(
            {"_id": oid, "project_id": project_id, "owner_id": owner_id},
            {"$set": {
                "original_filename": restored["original_filename"],
                "stored_filename": restored["stored_filename"],
                "file_type": restored["file_type"],
                "mime_type": restored["mime_type"],
                "file_size": restored["file_size"],
                "storage_path": restored["storage_path"],
                "extraction_status": restored["extraction_status"],
                "extraction_metadata": restored["extraction_metadata"],
                "extracted_text": restored["extracted_text"],
                "current_version": next_version,
                "content_hash": restored["content_hash"],
                "updated_at": now,
            }},
            return_document=True,
        )
        return serialize_document_metadata(updated) if updated else None

    async def update_metadata_for_owner(
        self,
        document_id: str,
        project_id: str,
        owner_id: str,
        updates: dict[str, Any],
    ) -> dict[str, Any] | None:
        """Update tags or source_group on an owned document."""
        oid = _parse_object_id(document_id)
        patch = {**updates, "updated_at": datetime.now(timezone.utc)}
        updated = await self._documents.find_one_and_update(
            {"_id": oid, "project_id": project_id, "owner_id": owner_id},
            {"$set": patch},
            return_document=True,
        )
        if updated is None:
            return None
        return serialize_document_metadata(updated)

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
        """Delete document and all immutable version records, returning storage_paths."""
        oid = _parse_object_id(document_id)
        deleted_doc = await self._documents.find_one_and_delete(
            {"_id": oid, "project_id": project_id, "owner_id": owner_id},
            projection={"_id": 1, "storage_path": 1},
        )
        if deleted_doc is None:
            return None

        ver_cursor = self._versions.find(
            {"document_id": document_id, "project_id": project_id, "owner_id": owner_id},
            {"storage_path": 1},
        )
        ver_docs = await ver_cursor.to_list(length=None)
        await self._versions.delete_many(
            {"document_id": document_id, "project_id": project_id, "owner_id": owner_id}
        )

        paths: list[str] = []
        if deleted_doc.get("storage_path"):
            paths.append(deleted_doc["storage_path"])
        for v in ver_docs:
            sp = v.get("storage_path")
            if sp and sp not in paths:
                paths.append(sp)

        return {"_id": deleted_doc["_id"], "storage_paths": paths}

    async def delete_all_for_project(self, project_id: str, owner_id: str) -> list[str]:
        """Delete all documents & version snapshots for an owned project."""
        cursor = self._documents.find(
            {"project_id": project_id, "owner_id": owner_id},
            {"storage_path": 1},
        )
        docs = await cursor.to_list(length=None)
        ver_cursor = self._versions.find(
            {"project_id": project_id, "owner_id": owner_id},
            {"storage_path": 1},
        )
        ver_docs = await ver_cursor.to_list(length=None)

        paths: set[str] = set()
        for doc in docs:
            if doc.get("storage_path"):
                paths.add(doc["storage_path"])
        for v in ver_docs:
            if v.get("storage_path"):
                paths.add(v["storage_path"])

        if docs:
            await self._documents.delete_many({"project_id": project_id, "owner_id": owner_id})
        if ver_docs:
            await self._versions.delete_many({"project_id": project_id, "owner_id": owner_id})

        return list(paths)
