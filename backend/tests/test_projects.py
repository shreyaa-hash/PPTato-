"""Automated tests for Phase 3 project management APIs and user isolation."""

from datetime import datetime, timezone
from typing import Any

import pytest
from bson import ObjectId
from fastapi.testclient import TestClient

from app.api.dependencies.auth import get_project_repository, get_user_repository
from app.api.dependencies.services import (
    get_deliverable_repository,
    get_document_repository,
    get_presentation_repository,
    get_storage_backend,
)
from app.core.config import Settings, get_settings
from app.db.repositories.project_repository import (
    InvalidProjectIdError,
    build_duplicate_title,
    serialize_project_document,
)
from app.db.repositories.user_repository import DuplicateEmailError, serialize_user_document
from app.main import app


class InMemoryUserRepo:
    def __init__(self) -> None:
        self.users_by_email: dict[str, dict[str, Any]] = {}
        self.users_by_id: dict[str, dict[str, Any]] = {}
        self.revoked_jtis: set[str] = set()

    async def ensure_indexes(self) -> None:
        return None

    async def get_by_email(self, email: str) -> dict[str, Any] | None:
        return self.users_by_email.get(email.strip().lower())

    async def get_by_id(self, user_id: str) -> dict[str, Any] | None:
        doc = self.users_by_id.get(user_id)
        return serialize_user_document(doc) if doc else None

    async def create_user(self, name: str, email: str, password_hash: str) -> dict[str, Any]:
        normalized = email.strip().lower()
        if normalized in self.users_by_email:
            raise DuplicateEmailError("An account with this email already exists.")
        now = datetime.now(timezone.utc)
        oid = ObjectId()
        doc = {
            "_id": oid,
            "name": name.strip(),
            "email": normalized,
            "password_hash": password_hash,
            "created_at": now,
            "updated_at": now,
        }
        self.users_by_email[normalized] = doc
        self.users_by_id[str(oid)] = doc
        return serialize_user_document(doc)

    async def revoke_token(self, jti: str, expires_at: datetime) -> None:
        del expires_at
        self.revoked_jtis.add(jti)

    async def is_token_revoked(self, jti: str) -> bool:
        return jti in self.revoked_jtis


class InMemoryProjectRepo:
    def __init__(self) -> None:
        self.projects: dict[str, dict[str, Any]] = {}

    async def ensure_indexes(self) -> None:
        return None

    @staticmethod
    def _validate_id(project_id: str) -> ObjectId:
        try:
            return ObjectId(project_id)
        except Exception as exc:
            raise InvalidProjectIdError("Invalid project ID format.") from exc

    async def create_project(
        self,
        owner_id: str,
        title: str = "Untitled Presentation",
        description: str | None = None,
    ) -> dict[str, Any]:
        now = datetime.now(timezone.utc)
        oid = ObjectId()
        doc = {
            "_id": oid,
            "owner_id": owner_id,
            "title": title.strip(),
            "description": description,
            "status": "draft",
            "created_at": now,
            "updated_at": now,
        }
        self.projects[str(oid)] = doc
        return serialize_project_document(doc)

    async def list_by_owner(self, owner_id: str) -> list[dict[str, Any]]:
        owned = [doc for doc in self.projects.values() if doc["owner_id"] == owner_id]
        owned.sort(key=lambda item: item["updated_at"], reverse=True)
        return [serialize_project_document(doc) for doc in owned]

    async def get_by_id_for_owner(
        self,
        project_id: str,
        owner_id: str,
    ) -> dict[str, Any] | None:
        self._validate_id(project_id)
        doc = self.projects.get(project_id)
        if doc is None or doc["owner_id"] != owner_id:
            return None
        return serialize_project_document(doc)

    async def update_for_owner(
        self,
        project_id: str,
        owner_id: str,
        updates: dict[str, Any],
    ) -> dict[str, Any] | None:
        self._validate_id(project_id)
        doc = self.projects.get(project_id)
        if doc is None or doc["owner_id"] != owner_id:
            return None
        doc.update(updates)
        doc["updated_at"] = datetime.now(timezone.utc)
        return serialize_project_document(doc)

    async def duplicate_for_owner(
        self,
        project_id: str,
        owner_id: str,
    ) -> dict[str, Any] | None:
        source = await self.get_by_id_for_owner(project_id, owner_id)
        if source is None:
            return None
        return await self.create_project(
            owner_id=owner_id,
            title=build_duplicate_title(source["title"]),
            description=source.get("description"),
        )

    async def delete_for_owner(self, project_id: str, owner_id: str) -> bool:
        self._validate_id(project_id)
        doc = self.projects.get(project_id)
        if doc is None or doc["owner_id"] != owner_id:
            return False
        del self.projects[project_id]
        return True


class _NoopDocRepo:
    async def delete_all_for_project(self, project_id: str, owner_id: str) -> list[str]:
        del project_id, owner_id
        return []


class _NoopStorage:
    def delete(self, storage_key: str) -> bool:
        del storage_key
        return False


class _NoopPresentationRepo:
    async def delete_for_project(self, project_id: str, owner_id: str) -> bool:
        del project_id, owner_id
        return False


class _NoopDeliverableRepo:
    async def delete_all_for_project(self, project_id: str, owner_id: str) -> int:
        del project_id, owner_id
        return 0


@pytest.fixture()
def project_client() -> TestClient:
    user_repo = InMemoryUserRepo()
    project_repo = InMemoryProjectRepo()
    doc_repo = _NoopDocRepo()
    presentation_repo = _NoopPresentationRepo()
    deliverable_repo = _NoopDeliverableRepo()
    storage = _NoopStorage()
    test_settings = Settings(
        mongodb_uri=None,
        jwt_secret_key="test-only-ephemeral-signing-key-not-for-prod",
        jwt_algorithm="HS256",
        access_token_expire_minutes=60,
    )
    app.dependency_overrides[get_user_repository] = lambda: user_repo
    app.dependency_overrides[get_project_repository] = lambda: project_repo
    app.dependency_overrides[get_document_repository] = lambda: doc_repo
    app.dependency_overrides[get_presentation_repository] = lambda: presentation_repo
    app.dependency_overrides[get_deliverable_repository] = lambda: deliverable_repo
    app.dependency_overrides[get_storage_backend] = lambda: storage
    app.dependency_overrides[get_settings] = lambda: test_settings
    client = TestClient(app)
    try:
        yield client
    finally:
        app.dependency_overrides.clear()


def _signup_and_headers(client: TestClient, name: str, email: str) -> tuple[str, dict[str, str]]:
    res = client.post(
        "/api/auth/signup",
        json={"name": name, "email": email, "password": "Password123"},
    )
    assert res.status_code == 201
    body = res.json()
    return body["user"]["id"], {"Authorization": f"Bearer {body['access_token']}"}


def test_projects_require_authentication(project_client: TestClient) -> None:
    assert project_client.get("/api/projects/").status_code == 401
    assert project_client.post("/api/projects/").status_code == 401
    fake_id = str(ObjectId())
    assert project_client.get(f"/api/projects/{fake_id}").status_code == 401
    assert project_client.patch(f"/api/projects/{fake_id}", json={"title": "X"}).status_code == 401
    assert project_client.post(f"/api/projects/{fake_id}/duplicate").status_code == 401
    assert project_client.delete(f"/api/projects/{fake_id}").status_code == 401


def test_project_crud_and_sorting(project_client: TestClient) -> None:
    user_id, headers = _signup_and_headers(project_client, "Alice", "alice@example.com")

    # Empty state initially
    empty_res = project_client.get("/api/projects/", headers=headers)
    assert empty_res.status_code == 200
    assert empty_res.json() == {"items": [], "total": 0}

    # Create default untitled project
    create_1 = project_client.post("/api/projects/", headers=headers)
    assert create_1.status_code == 201
    p1 = create_1.json()
    assert p1["title"] == "Untitled Presentation"
    assert p1["status"] == "draft"
    assert p1["owner_id"] == user_id

    # Create second project
    create_2 = project_client.post(
        "/api/projects/",
        headers=headers,
        json={"title": "Q4 Roadmap", "description": "Product strategy"},
    )
    assert create_2.status_code == 201
    p2 = create_2.json()

    # Rename p1 so it becomes the most recently updated
    rename_res = project_client.patch(
        f"/api/projects/{p1['id']}",
        headers=headers,
        json={"title": "Renamed Pitch Deck"},
    )
    assert rename_res.status_code == 200
    assert rename_res.json()["title"] == "Renamed Pitch Deck"

    # List projects sorted by updated_at desc (p1 should now be first)
    list_res = project_client.get("/api/projects/", headers=headers)
    assert list_res.status_code == 200
    items = list_res.json()["items"]
    assert len(items) == 2
    assert items[0]["id"] == p1["id"]
    assert items[1]["id"] == p2["id"]

    # Get single project
    get_res = project_client.get(f"/api/projects/{p1['id']}", headers=headers)
    assert get_res.status_code == 200
    assert get_res.json()["title"] == "Renamed Pitch Deck"

    # Duplicate project -> new unique ID and copy title
    dup_res = project_client.post(f"/api/projects/{p1['id']}/duplicate", headers=headers)
    assert dup_res.status_code == 201
    p_copy = dup_res.json()
    assert p_copy["id"] != p1["id"]
    assert p_copy["title"] == "Renamed Pitch Deck (Copy)"

    # Delete original
    del_res = project_client.delete(f"/api/projects/{p1['id']}", headers=headers)
    assert del_res.status_code == 200
    assert del_res.json()["id"] == p1["id"]
    assert project_client.get(f"/api/projects/{p1['id']}", headers=headers).status_code == 404


def test_user_isolation_between_accounts(project_client: TestClient) -> None:
    _, alice_headers = _signup_and_headers(project_client, "Alice", "alice2@example.com")
    _, bob_headers = _signup_and_headers(project_client, "Bob", "bob@example.com")

    alice_project = project_client.post(
        "/api/projects/",
        headers=alice_headers,
        json={"title": "Alice Secret Deck"},
    ).json()
    pid = alice_project["id"]

    # Bob sees empty list and cannot read, rename, duplicate, or delete Alice's project
    assert project_client.get("/api/projects/", headers=bob_headers).json()["total"] == 0
    assert project_client.get(f"/api/projects/{pid}", headers=bob_headers).status_code == 404
    assert (
        project_client.patch(
            f"/api/projects/{pid}",
            headers=bob_headers,
            json={"title": "Hijacked"},
        ).status_code
        == 404
    )
    assert (
        project_client.post(f"/api/projects/{pid}/duplicate", headers=bob_headers).status_code
        == 404
    )
    assert project_client.delete(f"/api/projects/{pid}", headers=bob_headers).status_code == 404

    # Alice's project remains untouched
    alice_get = project_client.get(f"/api/projects/{pid}", headers=alice_headers)
    assert alice_get.status_code == 200
    assert alice_get.json()["title"] == "Alice Secret Deck"


def test_validation_and_invalid_project_ids(project_client: TestClient) -> None:
    _, headers = _signup_and_headers(project_client, "Cara", "cara@example.com")
    created = project_client.post("/api/projects/", headers=headers).json()

    # Invalid ObjectId -> 400
    assert project_client.get("/api/projects/not-a-valid-id", headers=headers).status_code == 400
    assert (
        project_client.patch(
            "/api/projects/not-a-valid-id",
            headers=headers,
            json={"title": "Valid"},
        ).status_code
        == 400
    )

    # Blank title / empty update -> 422
    assert (
        project_client.patch(
            f"/api/projects/{created['id']}",
            headers=headers,
            json={"title": "   "},
        ).status_code
        == 422
    )
    assert (
        project_client.patch(
            f"/api/projects/{created['id']}",
            headers=headers,
            json={},
        ).status_code
        == 422
    )
