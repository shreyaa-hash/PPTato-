"""Automated tests for Phase 1 health endpoints and Phase 2 authentication."""

from datetime import datetime, timedelta, timezone
from typing import Any

import pytest
from bson import ObjectId
from fastapi.testclient import TestClient

from app.api.dependencies.auth import get_user_repository
from app.core.config import Settings, get_settings
from app.core.security import create_access_token
from app.db.mongodb import mongodb_manager
from app.db.repositories.user_repository import DuplicateEmailError, serialize_user_document
from app.main import app


class InMemoryUserRepository:
    """In-memory stand-in for UserRepository to test auth routes deterministically."""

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
        if doc is None:
            return None
        return serialize_user_document(doc)

    async def create_user(
        self,
        name: str,
        email: str,
        password_hash: str,
    ) -> dict[str, Any]:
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


@pytest.fixture()
def test_context() -> tuple[TestClient, InMemoryUserRepository, Settings]:
    repo = InMemoryUserRepository()
    test_settings = Settings(
        mongodb_uri=None,
        jwt_secret_key="test-only-ephemeral-signing-key-not-for-prod",
        jwt_algorithm="HS256",
        access_token_expire_minutes=60,
    )
    app.dependency_overrides[get_user_repository] = lambda: repo
    app.dependency_overrides[get_settings] = lambda: test_settings
    client = TestClient(app)
    try:
        yield client, repo, test_settings
    finally:
        app.dependency_overrides.clear()


def test_health_endpoint_ok(test_context: tuple[TestClient, InMemoryUserRepository, Settings]) -> None:
    client, _, _ = test_context
    res = client.get("/api/health")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "ok"
    assert body["service"] == "PPTato API"


def test_db_health_endpoint_when_connected_mocked(
    monkeypatch: pytest.MonkeyPatch,
    test_context: tuple[TestClient, InMemoryUserRepository, Settings],
) -> None:
    client, _, _ = test_context

    async def fake_verify(_: Settings) -> tuple[bool, float | None, str]:
        return True, 12.3, "MongoDB Atlas connection verified."

    monkeypatch.setattr(mongodb_manager, "verify_connection", fake_verify)
    res = client.get("/api/health/db")
    assert res.status_code == 200
    body = res.json()
    assert body["connected"] is True
    assert body["status"] == "connected"
    assert body["latency_ms"] == 12.3


def test_signup_stores_hashed_password_and_rejects_duplicate_email(
    test_context: tuple[TestClient, InMemoryUserRepository, Settings],
) -> None:
    client, repo, _ = test_context

    signup_res = client.post(
        "/api/auth/signup",
        json={
            "name": "Alex Rivera",
            "email": "Alex@Example.com",
            "password": "Password123",
        },
    )
    assert signup_res.status_code == 201
    data = signup_res.json()
    assert data["token_type"] == "bearer"
    assert data["access_token"]
    assert data["user"]["email"] == "alex@example.com"
    assert "password_hash" not in data["user"]
    assert "password" not in data["user"]

    stored = repo.users_by_email["alex@example.com"]
    assert stored["password_hash"] != "Password123"
    assert stored["password_hash"].startswith("$argon2")

    dup_res = client.post(
        "/api/auth/signup",
        json={
            "name": "Another User",
            "email": "alex@example.com",
            "password": "Password123",
        },
    )
    assert dup_res.status_code == 409


def test_login_and_wrong_password_rejected(
    test_context: tuple[TestClient, InMemoryUserRepository, Settings],
) -> None:
    client, _, _ = test_context
    client.post(
        "/api/auth/signup",
        json={"name": "Sam Lee", "email": "sam@example.com", "password": "Password123"},
    )

    ok_res = client.post(
        "/api/auth/login",
        json={"email": "sam@example.com", "password": "Password123"},
    )
    assert ok_res.status_code == 200
    assert ok_res.json()["access_token"]

    bad_res = client.post(
        "/api/auth/login",
        json={"email": "sam@example.com", "password": "WrongPassword99"},
    )
    assert bad_res.status_code == 401


def test_protected_me_route_and_logout_revocation(
    test_context: tuple[TestClient, InMemoryUserRepository, Settings],
) -> None:
    client, _, test_settings = test_context

    # Unauthenticated request rejected
    unauth = client.get("/api/auth/me")
    assert unauth.status_code == 401

    # Expired token rejected
    expired_token, _ = create_access_token(
        str(ObjectId()),
        test_settings,
        expires_delta=timedelta(seconds=-10),
    )
    expired_res = client.get(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {expired_token}"},
    )
    assert expired_res.status_code == 401

    # Signup & access protected route
    signup = client.post(
        "/api/auth/signup",
        json={"name": "Taylor Kim", "email": "taylor@example.com", "password": "Password123"},
    ).json()
    token = signup["access_token"]

    me_res = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me_res.status_code == 200
    me_body = me_res.json()
    assert me_body["email"] == "taylor@example.com"
    assert "password_hash" not in me_body

    # Logout revokes token
    logout_res = client.post("/api/auth/logout", headers={"Authorization": f"Bearer {token}"})
    assert logout_res.status_code == 200

    after_logout = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert after_logout.status_code == 401
