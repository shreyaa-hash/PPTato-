"""Modular file storage abstraction with safe local filesystem implementation."""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path
from uuid import uuid4


class StorageSecurityError(ValueError):
    """Raised when a storage path violates containment or safety checks."""


@dataclass(frozen=True)
class StoredFileInfo:
    """Metadata describing a persisted file inside a storage backend."""

    stored_filename: str
    storage_key: str
    file_size: int


class StorageBackend(ABC):
    """Abstract storage interface so cloud object storage can replace local disk later."""

    @abstractmethod
    def save_bytes(
        self,
        *,
        owner_id: str,
        project_id: str,
        extension: str,
        content: bytes,
    ) -> StoredFileInfo:
        """Persist raw bytes and return internal storage coordinates."""

    @abstractmethod
    def delete(self, storage_key: str) -> bool:
        """Delete a stored file by storage key. Return True if removed, False if absent."""

    @abstractmethod
    def exists(self, storage_key: str) -> bool:
        """Return True if a stored file exists for the given storage key."""


def _sanitize_segment(value: str) -> str:
    cleaned = "".join(ch for ch in value if ch.isalnum() or ch in ("-", "_"))
    if not cleaned:
        raise StorageSecurityError("Invalid storage path segment.")
    return cleaned


class LocalStorageBackend(StorageBackend):
    """Local filesystem storage rooted inside a configured upload directory."""

    def __init__(self, base_dir: Path) -> None:
        self._base_dir = base_dir.resolve()
        self._base_dir.mkdir(parents=True, exist_ok=True)

    @property
    def base_dir(self) -> Path:
        return self._base_dir

    def _resolve_safe_path(self, relative_key: str) -> Path:
        candidate = (self._base_dir / relative_key).resolve()
        if not candidate.is_relative_to(self._base_dir):
            raise StorageSecurityError("Resolved path escapes storage root.")
        return candidate

    def save_bytes(
        self,
        *,
        owner_id: str,
        project_id: str,
        extension: str,
        content: bytes,
    ) -> StoredFileInfo:
        safe_owner = _sanitize_segment(owner_id)
        safe_project = _sanitize_segment(project_id)
        safe_ext = extension.lower().lstrip(".")
        if not safe_ext.isalnum():
            raise StorageSecurityError("Invalid file extension.")

        stored_filename = f"{uuid4().hex}.{safe_ext}"
        relative_key = f"{safe_owner}/{safe_project}/{stored_filename}"
        target_path = self._resolve_safe_path(relative_key)
        target_path.parent.mkdir(parents=True, exist_ok=True)
        target_path.write_bytes(content)

        return StoredFileInfo(
            stored_filename=stored_filename,
            storage_key=relative_key,
            file_size=len(content),
        )

    def delete(self, storage_key: str) -> bool:
        target_path = self._resolve_safe_path(storage_key)
        if not target_path.exists():
            return False
        target_path.unlink()
        return True

    def exists(self, storage_key: str) -> bool:
        target_path = self._resolve_safe_path(storage_key)
        return target_path.is_file()
