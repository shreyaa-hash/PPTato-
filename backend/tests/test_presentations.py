"""Automated tests for Phase 5 AI presentation generation, retrieval, and regeneration."""

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import httpx
import pytest
from bson import ObjectId
from fastapi.testclient import TestClient

from app.api.dependencies.auth import get_project_repository, get_user_repository
from app.api.dependencies.services import (
    get_document_repository,
    get_presentation_generator,
    get_presentation_repository,
    get_storage_backend,
)
from app.core.config import Settings, get_settings
from app.db.repositories.presentation_repository import (
    RevisionConflictError,
    serialize_presentation_document,
)
from app.main import app
from app.services.ai.proxion_provider import ProxionProvider
from app.services.presentation_generator import PresentationGeneratorService
from app.services.storage import LocalStorageBackend
from tests.test_documents import (
    InMemoryDocumentRepo,
    _make_docx_bytes,
    _make_pdf_bytes,
    _make_pptx_bytes,
)
from tests.test_projects import InMemoryProjectRepo, InMemoryUserRepo


class InMemoryPresentationRepo:
    def __init__(self) -> None:
        self.items: dict[tuple[str, str], dict[str, Any]] = {}

    async def ensure_indexes(self) -> None:
        return None

    async def get_by_project_for_owner(
        self,
        project_id: str,
        owner_id: str,
    ) -> dict[str, Any] | None:
        doc = self.items.get((project_id, owner_id))
        return serialize_presentation_document(doc) if doc else None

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
    ) -> dict[str, Any]:
        now = datetime.now(timezone.utc)
        key = (project_id, owner_id)
        existing = self.items.get(key)
        doc = {
            "_id": existing["_id"] if existing else ObjectId(),
            "project_id": project_id,
            "owner_id": owner_id,
            "title": title,
            "description": description,
            "language": language,
            "audience": audience,
            "tone": tone,
            "purpose": purpose,
            "source_documents": source_documents,
            "synced_source_versions": synced_source_versions or {},
            "generation_settings": generation_settings,
            "generation_metadata": generation_metadata,
            "slides": slides,
            "revision": (existing.get("revision", 1) + 1) if existing else 1,
            "status": "ready",
            "created_at": existing["created_at"] if existing else now,
            "updated_at": now,
        }
        self.items[key] = doc
        return serialize_presentation_document(doc)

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
        key = (project_id, owner_id)
        existing = self.items.get(key)
        if existing is None:
            return None
        current_rev = existing.get("revision", 1)
        if expected_revision is not None and expected_revision != current_rev:
            raise RevisionConflictError("A newer version of this presentation was already saved.")
        existing["title"] = title
        existing["description"] = description
        existing["theme"] = theme
        existing["slides"] = slides
        existing["revision"] = current_rev + 1
        existing["updated_at"] = datetime.now(timezone.utc)
        return serialize_presentation_document(existing)

    async def delete_for_project(self, project_id: str, owner_id: str) -> bool:
        return self.items.pop((project_id, owner_id), None) is not None


def _build_mock_deck(title: str, count: int) -> dict[str, Any]:
    slides = []
    for idx in range(1, count + 1):
        slide_type = "title" if idx == 1 else ("conclusion" if idx == count else "content")
        slides.append(
            {
                "slide_number": idx,
                "slide_type": slide_type,
                "layout": "title-hero" if idx == 1 else "title-bullets",
                "title": f"{title} - Slide {idx}",
                "subtitle": "Subtitle" if idx == 1 else None,
                "key_points": [f"Point A for slide {idx}", f"Point B for slide {idx}"],
                "content": f"Detailed explanation for slide {idx}.",
                "notes": "Speaker note",
            }
        )
    return {
        "title": title,
        "description": "Structured deck generated by mock AI.",
        "slides": slides,
    }


def _make_settings() -> Settings:
    return Settings(
        mongodb_uri=None,
        jwt_secret_key="test-only-ephemeral-signing-key-not-for-prod",
        ai_provider="proxion",
        proxion_api_base_url="https://api.proxion.in/v1",
        proxion_api_key="test-proxion-key",
        proxion_model="GPT6Luna",
        ai_timeout_seconds=10.0,
        ai_max_retries=1,
    )


def _setup_client(tmp_path: Path, handler: Any) -> TestClient:
    user_repo = InMemoryUserRepo()
    project_repo = InMemoryProjectRepo()
    doc_repo = InMemoryDocumentRepo()
    pres_repo = InMemoryPresentationRepo()
    storage = LocalStorageBackend(tmp_path / "uploads")
    settings = _make_settings()

    http_client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    provider = ProxionProvider(settings, client=http_client)
    generator = PresentationGeneratorService(provider, max_retries=1)

    app.dependency_overrides[get_user_repository] = lambda: user_repo
    app.dependency_overrides[get_project_repository] = lambda: project_repo
    app.dependency_overrides[get_document_repository] = lambda: doc_repo
    app.dependency_overrides[get_presentation_repository] = lambda: pres_repo
    app.dependency_overrides[get_storage_backend] = lambda: storage
    app.dependency_overrides[get_settings] = lambda: settings
    app.dependency_overrides[get_presentation_generator] = lambda: generator
    return TestClient(app)


def _create_user_and_project(client: TestClient, email: str) -> tuple[dict[str, str], str]:
    up = client.post(
        "/api/auth/signup",
        json={"name": "Presenter", "email": email, "password": "Password123"},
    )
    assert up.status_code == 201
    headers = {"Authorization": f"Bearer {up.json()['access_token']}"}
    proj = client.post("/api/projects/", headers=headers, json={"title": "Deck Project"})
    assert proj.status_code == 201
    return headers, proj.json()["id"]


def test_generate_from_prompt_retrieve_and_regenerate_preserves_on_failure(tmp_path: Path) -> None:
    mode = {"behavior": "ok_5"}

    def handler(_: httpx.Request) -> httpx.Response:
        if mode["behavior"] == "ok_5":
            return httpx.Response(
                200,
                json={
                    "model": "GPT6Luna",
                    "choices": [
                        {"message": {"content": json.dumps(_build_mock_deck("AI Basics", 5))}}
                    ],
                },
            )
        if mode["behavior"] == "ok_6":
            return httpx.Response(
                200,
                json={
                    "model": "GPT6Luna",
                    "choices": [
                        {"message": {"content": json.dumps(_build_mock_deck("AI Basics v2", 6))}}
                    ],
                },
            )
        if mode["behavior"] == "timeout":
            raise httpx.ReadTimeout("Timed out")
        return httpx.Response(200, json={"choices": [{"message": {"content": "{bad json"}}]})

    client = _setup_client(tmp_path, handler)
    try:
        headers, pid = _create_user_and_project(client, "p5a@example.com")

        # No saved presentation initially
        assert client.get(f"/api/projects/{pid}/presentation", headers=headers).status_code == 404

        # Generate from prompt
        gen_res = client.post(
            f"/api/projects/{pid}/generate",
            headers=headers,
            json={
                "topic": "Introduction to Neural Networks",
                "slide_count": 5,
                "audience": "Students",
                "tone": "Simple and educational",
                "language": "English",
            },
        )
        assert gen_res.status_code == 201, gen_res.text
        body = gen_res.json()
        assert len(body["slides"]) == 5
        assert body["slides"][0]["id"]
        assert body["slides"][0]["slide_type"] == "title"
        assert body["slides"][-1]["slide_type"] == "conclusion"

        # Saved presentation retrieval
        get_res = client.get(f"/api/projects/{pid}/presentation", headers=headers)
        assert get_res.status_code == 200
        assert get_res.json()["id"] == body["id"]

        # Failed regeneration (timeout) preserves previous saved deck
        mode["behavior"] = "timeout"
        fail_regen = client.post(
            f"/api/projects/{pid}/presentation/regenerate",
            headers=headers,
        )
        assert fail_regen.status_code == 504
        preserved = client.get(f"/api/projects/{pid}/presentation", headers=headers)
        assert preserved.status_code == 200
        assert preserved.json()["title"] == "AI Basics"
        assert len(preserved.json()["slides"]) == 5

        # Successful regeneration updates deck
        mode["behavior"] = "ok_6"
        ok_regen = client.post(
            f"/api/projects/{pid}/presentation/regenerate",
            headers=headers,
            json={"slide_count": 6},
        )
        assert ok_regen.status_code == 200
        assert len(ok_regen.json()["slides"]) == 6
        assert ok_regen.json()["title"] == "AI Basics v2"
    finally:
        app.dependency_overrides.clear()


def test_generate_from_multiple_documents_and_ownership_checks(tmp_path: Path) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        req_json = json.loads(request.content.decode("utf-8"))
        user_content = req_json["messages"][1]["content"]
        assert "SOURCE MATERIAL:" in user_content
        return httpx.Response(
            200,
            json={
                "model": "GPT6Luna",
                "choices": [
                    {"message": {"content": json.dumps(_build_mock_deck("Multi-Doc Deck", 5))}}
                ],
            },
        )

    client = _setup_client(tmp_path, handler)
    try:
        alice_headers, pid = _create_user_and_project(client, "alice_p5@example.com")
        bob_headers, _ = _create_user_and_project(client, "bob_p5@example.com")

        pdf_id = client.post(
            f"/api/projects/{pid}/documents",
            headers=alice_headers,
            files={"file": ("a.pdf", _make_pdf_bytes("PDF facts"), "application/pdf")},
        ).json()["id"]
        docx_id = client.post(
            f"/api/projects/{pid}/documents",
            headers=alice_headers,
            files={
                "file": (
                    "b.docx",
                    _make_docx_bytes("Heading", "DOCX details"),
                    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                )
            },
        ).json()["id"]
        pptx_id = client.post(
            f"/api/projects/{pid}/documents",
            headers=alice_headers,
            files={
                "file": (
                    "c.pptx",
                    _make_pptx_bytes("Slide", "PPTX points"),
                    "application/vnd.openxmlformats-officedocument.presentationml.presentation",
                )
            },
        ).json()["id"]

        gen = client.post(
            f"/api/projects/{pid}/generate",
            headers=alice_headers,
            json={
                "source_document_ids": [pdf_id, docx_id, pptx_id],
                "slide_count": 5,
            },
        )
        assert gen.status_code == 201, gen.text
        assert len(gen.json()["source_documents"]) == 3

        # Bob cannot generate, retrieve, or regenerate Alice's project presentation
        assert (
            client.post(
                f"/api/projects/{pid}/generate",
                headers=bob_headers,
                json={"topic": "Steal", "slide_count": 5},
            ).status_code
            == 404
        )
        assert client.get(f"/api/projects/{pid}/presentation", headers=bob_headers).status_code == 404
        assert (
            client.post(
                f"/api/projects/{pid}/presentation/regenerate",
                headers=bob_headers,
            ).status_code
            == 404
        )
    finally:
        app.dependency_overrides.clear()


def test_malformed_ai_retry_recovery_and_validation(tmp_path: Path) -> None:
    calls = {"n": 0}

    def handler(_: httpx.Request) -> httpx.Response:
        calls["n"] += 1
        if calls["n"] == 1:
            return httpx.Response(200, json={"choices": [{"message": {"content": "NOT JSON"}}]})
        return httpx.Response(
            200,
            json={
                "model": "GPT6Luna",
                "choices": [
                    {
                        "message": {
                            "content": f"```json\n{json.dumps(_build_mock_deck('Recovered', 5))}\n```"
                        }
                    }
                ],
            },
        )

    client = _setup_client(tmp_path, handler)
    try:
        headers, pid = _create_user_and_project(client, "p5val@example.com")

        # Validation: neither topic nor documents -> 422
        assert (
            client.post(
                f"/api/projects/{pid}/generate",
                headers=headers,
                json={"slide_count": 5},
            ).status_code
            == 422
        )

        # Validation: slide_count out of 5..20 bounds -> 422
        assert (
            client.post(
                f"/api/projects/{pid}/generate",
                headers=headers,
                json={"topic": "Test", "slide_count": 2},
            ).status_code
            == 422
        )

        # Retry recovery succeeds on 2nd attempt
        res = client.post(
            f"/api/projects/{pid}/generate",
            headers=headers,
            json={"topic": "Retry recovery test", "slide_count": 5},
        )
        assert res.status_code == 201
        assert calls["n"] == 2
        assert res.json()["title"] == "Recovered"
    finally:
        app.dependency_overrides.clear()


def test_timeout_does_not_double_wait_and_allows_clean_retry(tmp_path: Path) -> None:
    calls = {"n": 0, "should_timeout": True}

    def handler(_: httpx.Request) -> httpx.Response:
        calls["n"] += 1
        if calls["should_timeout"]:
            raise httpx.ReadTimeout("Simulated Proxion timeout")
        return httpx.Response(
            200,
            json={
                "model": "GPT6Luna",
                "choices": [
                    {"message": {"content": json.dumps(_build_mock_deck("After Timeout", 8))}}
                ],
            },
        )

    client = _setup_client(tmp_path, handler)
    try:
        headers, pid = _create_user_and_project(client, "p5timeout@example.com")

        # Timeout fails immediately after 1 attempt (no double-waiting) with helpful message
        res_timeout = client.post(
            f"/api/projects/{pid}/generate",
            headers=headers,
            json={"topic": "Timeout check", "slide_count": 8},
        )
        assert res_timeout.status_code == 504
        assert calls["n"] == 1
        assert "timed out" in res_timeout.json()["detail"].lower()

        # Lock is released; user can retry cleanly once provider recovers
        calls["should_timeout"] = False
        res_retry = client.post(
            f"/api/projects/{pid}/generate",
            headers=headers,
            json={"topic": "Timeout check", "slide_count": 8},
        )
        assert res_retry.status_code == 201
        assert len(res_retry.json()["slides"]) == 8
    finally:
        app.dependency_overrides.clear()


def test_editor_update_theme_elements_reorder_and_slide_crud(tmp_path: Path) -> None:
    def handler(_: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "model": "GPT6Luna",
                "choices": [{"message": {"content": json.dumps(_build_mock_deck("Studio Deck", 5))}}],
            },
        )

    client = _setup_client(tmp_path, handler)
    try:
        alice_headers, pid = _create_user_and_project(client, "alice_ed@example.com")
        bob_headers, _ = _create_user_and_project(client, "bob_ed@example.com")

        gen = client.post(
            f"/api/projects/{pid}/generate",
            headers=alice_headers,
            json={"topic": "Editor test", "slide_count": 5},
        ).json()

        # Add slide
        added = client.post(
            f"/api/projects/{pid}/presentation/slides",
            headers=alice_headers,
            json={"title": "Added Slide", "slide_type": "content", "layout": "two-column"},
        )
        assert added.status_code == 201
        slides = added.json()["slides"]
        assert len(slides) == 6
        added_id = slides[-1]["id"]

        # Reorder slides (move added slide to index 0)
        reordered_ids = [added_id] + [s["id"] for s in slides[:-1]]
        reordered = client.patch(
            f"/api/projects/{pid}/presentation/slides/reorder",
            headers=alice_headers,
            json={"slide_ids": reordered_ids},
        )
        assert reordered.status_code == 200
        assert reordered.json()["slides"][0]["id"] == added_id
        assert reordered.json()["slides"][0]["slide_number"] == 1

        # Invalid reorder permutation rejected
        bad_reorder = client.patch(
            f"/api/projects/{pid}/presentation/slides/reorder",
            headers=alice_headers,
            json={"slide_ids": reordered_ids[:-1]},
        )
        assert bad_reorder.status_code == 400

        # Full PUT save with theme + visual elements + optimistic revision check
        current = reordered.json()
        edited_slides = current["slides"]
        edited_slides[0]["elements"] = [
            {"id": "el_1", "type": "text", "x": 10, "y": 60, "width": 40, "height": 15, "text": "Custom note", "bold": True},
            {"id": "el_2", "type": "shape", "x": 55, "y": 20, "width": 30, "height": 20, "shape_kind": "pill", "label": "Highlight"},
            {"id": "el_3", "type": "chart", "x": 50, "y": 45, "width": 40, "height": 40, "chart_type": "pie", "title": "Share", "data": [{"label": "A", "value": 60}, {"label": "B", "value": 40}]},
            {"id": "el_4", "type": "image", "x": 10, "y": 20, "width": 25, "height": 25, "src": "https://example.com/pic.png", "alt": "Pic"},
        ]
        put_res = client.put(
            f"/api/projects/{pid}/presentation",
            headers=alice_headers,
            json={
                "title": "Updated Studio Title",
                "description": current["description"],
                "theme": {
                    "theme_id": "midnight-plum",
                    "name": "Midnight Plum",
                    "background_color": "#1E1B4B",
                    "accent_color": "#A78BFA",
                    "text_color": "#F8FAFC",
                    "muted_color": "#CBD5E1",
                    "font_family": "Inter, system-ui, sans-serif",
                },
                "slides": edited_slides,
                "expected_revision": current["revision"],
            },
        )
        assert put_res.status_code == 200, put_res.text
        assert put_res.json()["theme"]["theme_id"] == "midnight-plum"
        assert len(put_res.json()["slides"][0]["elements"]) == 4

        # Stale revision rejected with 409 Conflict
        stale_res = client.put(
            f"/api/projects/{pid}/presentation",
            headers=alice_headers,
            json={
                "title": "Stale Overwrite",
                "description": "",
                "theme": current["theme"],
                "slides": edited_slides,
                "expected_revision": current["revision"],
            },
        )
        assert stale_res.status_code == 409

        # Invalid image URI rejected with 422
        bad_img = dict(edited_slides[0])
        bad_img["elements"] = [
            {"id": "el_bad", "type": "image", "x": 10, "y": 10, "width": 20, "height": 20, "src": "javascript:alert(1)"}
        ]
        invalid_put = client.put(
            f"/api/projects/{pid}/presentation",
            headers=alice_headers,
            json={
                "title": "Bad",
                "description": "",
                "theme": current["theme"],
                "slides": [bad_img],
            },
        )
        assert invalid_put.status_code == 422

        # Delete slide
        del_slide = client.delete(
            f"/api/projects/{pid}/presentation/slides/{added_id}",
            headers=alice_headers,
        )
        assert del_slide.status_code == 200
        assert len(del_slide.json()["slides"]) == 5

        # Unauthorized & cross-account isolation
        assert client.put(f"/api/projects/{pid}/presentation", json={"title": "X", "slides": edited_slides}).status_code == 401
        assert client.put(f"/api/projects/{pid}/presentation", headers=bob_headers, json={"title": "X", "slides": edited_slides}).status_code == 404
        assert client.post(f"/api/projects/{pid}/presentation/slides", headers=bob_headers).status_code == 404
        assert client.delete(f"/api/projects/{pid}/presentation/slides/{edited_slides[1]['id']}", headers=bob_headers).status_code == 404

        # Backward compatibility for Phase 5 docs missing theme/revision/elements
        legacy_serialized = serialize_presentation_document({
            "_id": ObjectId(),
            "project_id": pid,
            "owner_id": gen["owner_id"],
            "title": "Legacy Deck",
            "slides": [{"slide_number": 1, "title": "Old Slide", "content": "Body", "key_points": []}],
            "created_at": datetime.now(timezone.utc),
            "updated_at": datetime.now(timezone.utc),
        })
        assert legacy_serialized["theme"]["theme_id"] == "pptato-lavender"
        assert legacy_serialized["revision"] == 1
        assert legacy_serialized["slides"][0]["elements"] == []
    finally:
        app.dependency_overrides.clear()
