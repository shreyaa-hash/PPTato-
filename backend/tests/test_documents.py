"""Automated tests for Phase 4 document upload, extraction, storage, and ownership."""

from datetime import datetime, timezone
from io import BytesIO
from pathlib import Path
from typing import Any

import docx
import pptx
import pymupdf
import pytest
from bson import ObjectId
from fastapi.testclient import TestClient

from app.api.dependencies.auth import get_project_repository, get_user_repository
from app.api.dependencies.services import get_document_repository, get_storage_backend
from app.core.config import Settings, get_settings
from app.db.repositories.document_repository import (
    InvalidDocumentIdError,
    serialize_document_metadata,
    serialize_document_version,
)
from app.main import app
from app.services.document_extractor import compute_text_sha256
from app.services.storage import LocalStorageBackend
from tests.test_projects import InMemoryProjectRepo, InMemoryUserRepo


class InMemoryDocumentRepo:
    def __init__(self) -> None:
        self.docs: dict[str, dict[str, Any]] = {}
        self.versions: dict[str, list[dict[str, Any]]] = {}

    async def ensure_indexes(self) -> None:
        return None

    @staticmethod
    def _validate_id(document_id: str) -> ObjectId:
        try:
            return ObjectId(document_id)
        except Exception as exc:
            raise InvalidDocumentIdError("Invalid document ID format.") from exc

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
        now = datetime.now(timezone.utc)
        oid = ObjectId()
        doc_id_str = str(oid)
        content_hash = compute_text_sha256(extracted_text)
        doc = {
            "_id": oid,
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
            "content_hash": content_hash,
            "tags": [],
            "source_group": None,
            "created_at": now,
            "updated_at": now,
        }
        self.docs[doc_id_str] = doc
        self.versions[doc_id_str] = [
            {
                "_id": ObjectId(),
                "document_id": doc_id_str,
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
                "content_hash": content_hash,
                "created_at": now,
            }
        ]
        return serialize_document_metadata(doc)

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
    ) -> dict[str, Any] | None:
        self._validate_id(document_id)
        doc = self.docs.get(document_id)
        if doc is None or doc["project_id"] != project_id or doc["owner_id"] != owner_id:
            return None

        new_hash = compute_text_sha256(extracted_text)
        current_version = int(doc.get("current_version", 1))
        versions = self.versions.setdefault(document_id, [])

        if doc.get("content_hash") == new_hash and versions:
            latest = max(versions, key=lambda v: v["version_number"])
            return {
                "document": serialize_document_metadata(doc),
                "version": serialize_document_version(latest),
                "content_changed": False,
                "message": "Uploaded file has identical content to the current version. No new version created.",
            }

        now = datetime.now(timezone.utc)
        next_version = current_version + 1
        version_record = {
            "_id": ObjectId(),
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
            "content_hash": new_hash,
            "created_at": now,
        }
        versions.append(version_record)
        doc.update(
            {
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
                "content_hash": new_hash,
                "updated_at": now,
            }
        )
        return {
            "document": serialize_document_metadata(doc),
            "version": serialize_document_version(version_record),
            "content_changed": True,
            "message": f"Uploaded version v{next_version} successfully.",
        }

    async def list_versions_for_owner(
        self,
        document_id: str,
        project_id: str,
        owner_id: str,
    ) -> list[dict[str, Any]]:
        self._validate_id(document_id)
        doc = self.docs.get(document_id)
        if doc is None or doc["project_id"] != project_id or doc["owner_id"] != owner_id:
            return []
        versions = sorted(
            self.versions.get(document_id, []),
            key=lambda v: v["version_number"],
            reverse=True,
        )
        return [serialize_document_version(v) for v in versions]

    async def update_metadata_for_owner(
        self,
        *,
        document_id: str,
        project_id: str,
        owner_id: str,
        tags: list[str] | None = None,
        source_group: str | None = None,
    ) -> dict[str, Any] | None:
        self._validate_id(document_id)
        doc = self.docs.get(document_id)
        if doc is None or doc["project_id"] != project_id or doc["owner_id"] != owner_id:
            return None
        if tags is not None:
            doc["tags"] = tags
        if source_group is not None:
            doc["source_group"] = source_group.strip() or None
        doc["updated_at"] = datetime.now(timezone.utc)
        return serialize_document_metadata(doc)

    async def list_by_project_for_owner(
        self,
        project_id: str,
        owner_id: str,
    ) -> list[dict[str, Any]]:
        matched = [
            doc
            for doc in self.docs.values()
            if doc["project_id"] == project_id and doc["owner_id"] == owner_id
        ]
        matched.sort(key=lambda item: item["created_at"], reverse=True)
        return [serialize_document_metadata(doc) for doc in matched]

    async def get_by_id_for_owner(
        self,
        document_id: str,
        project_id: str,
        owner_id: str,
        *,
        include_content: bool = False,
        include_storage: bool = False,
    ) -> dict[str, Any] | None:
        del include_content, include_storage
        self._validate_id(document_id)
        doc = self.docs.get(document_id)
        if doc is None or doc["project_id"] != project_id or doc["owner_id"] != owner_id:
            return None
        return doc

    async def delete_for_owner(
        self,
        document_id: str,
        project_id: str,
        owner_id: str,
    ) -> dict[str, Any] | None:
        self._validate_id(document_id)
        doc = self.docs.get(document_id)
        if doc is None or doc["project_id"] != project_id or doc["owner_id"] != owner_id:
            return None
        paths = [
            v["storage_path"]
            for v in self.versions.pop(document_id, [])
            if v.get("storage_path")
        ]
        if doc.get("storage_path") and doc["storage_path"] not in paths:
            paths.append(doc["storage_path"])
        del self.docs[document_id]
        return {"_id": doc["_id"], "storage_paths": paths}

    async def delete_all_for_project(self, project_id: str, owner_id: str) -> list[str]:
        keys: list[str] = []
        to_delete = [
            key
            for key, doc in self.docs.items()
            if doc["project_id"] == project_id and doc["owner_id"] == owner_id
        ]
        for key in to_delete:
            for v in self.versions.pop(key, []):
                if v.get("storage_path"):
                    keys.append(v["storage_path"])
            if self.docs[key].get("storage_path") and self.docs[key]["storage_path"] not in keys:
                keys.append(self.docs[key]["storage_path"])
            del self.docs[key]
        return keys


def _make_pdf_bytes(text: str | None) -> bytes:
    doc = pymupdf.open()
    page = doc.new_page()
    if text:
        page.insert_text((72, 72), text)
    return doc.tobytes()


def _make_docx_bytes(heading: str, paragraph: str) -> bytes:
    d = docx.Document()
    d.add_heading(heading, level=1)
    d.add_paragraph(paragraph)
    buf = BytesIO()
    d.save(buf)
    return buf.getvalue()


def _make_pptx_bytes(title: str, body: str) -> bytes:
    prs = pptx.Presentation()
    slide = prs.slides.add_slide(prs.slide_layouts[1])
    slide.shapes.title.text = title
    slide.placeholders[1].text = body
    buf = BytesIO()
    prs.save(buf)
    return buf.getvalue()


@pytest.fixture()
def doc_client(tmp_path: Path) -> tuple[TestClient, LocalStorageBackend]:
    user_repo = InMemoryUserRepo()
    project_repo = InMemoryProjectRepo()
    doc_repo = InMemoryDocumentRepo()
    storage = LocalStorageBackend(tmp_path / "uploads")
    test_settings = Settings(
        mongodb_uri=None,
        jwt_secret_key="test-only-ephemeral-signing-key-not-for-prod",
        upload_dir=str(tmp_path / "uploads"),
        max_upload_size_mb=1,
        max_extracted_chars=50000,
    )
    app.dependency_overrides[get_user_repository] = lambda: user_repo
    app.dependency_overrides[get_project_repository] = lambda: project_repo
    app.dependency_overrides[get_document_repository] = lambda: doc_repo
    app.dependency_overrides[get_storage_backend] = lambda: storage
    app.dependency_overrides[get_settings] = lambda: test_settings
    client = TestClient(app)
    try:
        yield client, storage
    finally:
        app.dependency_overrides.clear()


def _create_user_and_project(client: TestClient, email: str) -> tuple[dict[str, str], str]:
    signup = client.post(
        "/api/auth/signup",
        json={"name": "Doc Tester", "email": email, "password": "Password123"},
    )
    assert signup.status_code == 201
    headers = {"Authorization": f"Bearer {signup.json()['access_token']}"}
    proj = client.post("/api/projects/", headers=headers, json={"title": "Doc Project"})
    assert proj.status_code == 201
    return headers, proj.json()["id"]


def test_pdf_docx_pptx_upload_extraction_and_deletion(
    doc_client: tuple[TestClient, LocalStorageBackend],
) -> None:
    client, storage = doc_client
    headers, project_id = _create_user_and_project(client, "docs1@example.com")

    samples = [
        (
            "brief.pdf",
            _make_pdf_bytes("PPTato quarterly goals and roadmap."),
            "application/pdf",
            "pdf",
            "PPTato quarterly goals",
        ),
        (
            "notes.docx",
            _make_docx_bytes("Project Overview", "Key takeaways for the presentation."),
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            "docx",
            "# Project Overview",
        ),
        (
            "deck.pptx",
            _make_pptx_bytes("Slide Heading", "Bullet point content here."),
            "application/vnd.openxmlformats-officedocument.presentationml.presentation",
            "pptx",
            "Slide Heading",
        ),
    ]

    created_ids: list[str] = []
    for filename, content, mime, expected_type, expected_snippet in samples:
        res = client.post(
            f"/api/projects/{project_id}/documents",
            headers=headers,
            files={"file": (filename, content, mime)},
        )
        assert res.status_code == 201, res.text
        meta = res.json()
        assert meta["file_type"] == expected_type
        assert meta["extraction_status"] == "completed"
        assert "storage_path" not in meta
        assert "stored_filename" not in meta
        created_ids.append(meta["id"])

        content_res = client.get(
            f"/api/projects/{project_id}/documents/{meta['id']}/content",
            headers=headers,
        )
        assert content_res.status_code == 200
        assert expected_snippet in content_res.json()["extracted_text"]

    list_res = client.get(f"/api/projects/{project_id}/documents", headers=headers)
    assert list_res.status_code == 200
    assert list_res.json()["total"] == 3

    # Delete one document and verify disk cleanup
    del_res = client.delete(
        f"/api/projects/{project_id}/documents/{created_ids[0]}",
        headers=headers,
    )
    assert del_res.status_code == 200
    assert (
        client.get(
            f"/api/projects/{project_id}/documents/{created_ids[0]}",
            headers=headers,
        ).status_code
        == 404
    )
    # Only 2 files should remain in storage directory
    stored_files = list(storage.base_dir.rglob("*.*"))
    assert len(stored_files) == 2


def test_upload_validation_corrupted_empty_and_size_limit(
    doc_client: tuple[TestClient, LocalStorageBackend],
) -> None:
    client, _ = doc_client
    headers, project_id = _create_user_and_project(client, "docs2@example.com")

    # Executable / unsupported extension rejected
    exe_res = client.post(
        f"/api/projects/{project_id}/documents",
        headers=headers,
        files={"file": ("malware.exe", b"MZ\x90\x00", "application/octet-stream")},
    )
    assert exe_res.status_code == 415

    # Empty file rejected
    empty_res = client.post(
        f"/api/projects/{project_id}/documents",
        headers=headers,
        files={"file": ("empty.pdf", b"", "application/pdf")},
    )
    assert empty_res.status_code == 400

    # Corrupted PDF rejected
    bad_pdf = client.post(
        f"/api/projects/{project_id}/documents",
        headers=headers,
        files={"file": ("broken.pdf", b"%PDF-1.4 corrupted-garbage", "application/pdf")},
    )
    assert bad_pdf.status_code == 422

    # Oversized file (>1 MB in test settings) rejected
    oversized = client.post(
        f"/api/projects/{project_id}/documents",
        headers=headers,
        files={"file": ("huge.pdf", b"%PDF-" + b"0" * (1024 * 1024 + 10), "application/pdf")},
    )
    assert oversized.status_code == 413

    # Valid PDF with no extractable text -> stored with extraction_status='empty'
    blank_pdf = client.post(
        f"/api/projects/{project_id}/documents",
        headers=headers,
        files={"file": ("scan.pdf", _make_pdf_bytes(None), "application/pdf")},
    )
    assert blank_pdf.status_code == 201
    assert blank_pdf.json()["extraction_status"] == "empty"


def test_document_ownership_isolation_and_path_traversal_safety(
    doc_client: tuple[TestClient, LocalStorageBackend],
) -> None:
    client, storage = doc_client
    alice_headers, alice_project_id = _create_user_and_project(client, "alice_doc@example.com")
    bob_headers, _ = _create_user_and_project(client, "bob_doc@example.com")

    # Path traversal attempt in original_filename is stripped safely
    up_res = client.post(
        f"/api/projects/{alice_project_id}/documents",
        headers=alice_headers,
        files={"file": ("../../etc/passwd.pdf", _make_pdf_bytes("Hello"), "application/pdf")},
    )
    assert up_res.status_code == 201
    doc_id = up_res.json()["id"]
    assert up_res.json()["original_filename"] == "passwd.pdf"
    stored_files = list(storage.base_dir.rglob("*.pdf"))
    assert len(stored_files) == 1
    assert stored_files[0].resolve().is_relative_to(storage.base_dir.resolve())

    # Bob cannot access, list, or delete Alice's documents
    assert client.get(f"/api/projects/{alice_project_id}/documents", headers=bob_headers).status_code == 404
    assert (
        client.get(
            f"/api/projects/{alice_project_id}/documents/{doc_id}",
            headers=bob_headers,
        ).status_code
        == 404
    )
    assert (
        client.get(
            f"/api/projects/{alice_project_id}/documents/{doc_id}/content",
            headers=bob_headers,
        ).status_code
        == 404
    )
    assert (
        client.delete(
            f"/api/projects/{alice_project_id}/documents/{doc_id}",
            headers=bob_headers,
        ).status_code
        == 404
    )
    assert (
        client.post(
            f"/api/projects/{alice_project_id}/documents",
            headers=bob_headers,
            files={"file": ("bob.pdf", _make_pdf_bytes("Bob"), "application/pdf")},
        ).status_code
        == 404
    )
