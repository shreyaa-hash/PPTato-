"""Automated tests for Phase 4 AI provider abstraction, Proxion handling, and AI routes."""

import json
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient

from app.api.dependencies.auth import get_project_repository, get_user_repository
from app.api.dependencies.services import (
    get_ai_service,
    get_document_repository,
    get_storage_backend,
)
from app.core.config import Settings, get_settings
from app.main import app
from app.services.ai.base import (
    AIAuthenticationError,
    AIInvalidResponseError,
    AIModelError,
    AIPermissionError,
    AIRateLimitError,
    AITimeoutError,
)
from app.services.ai.operations import AIService
from app.services.ai.proxion_provider import ProxionProvider
from app.services.storage import LocalStorageBackend
from tests.test_documents import InMemoryDocumentRepo, _make_pdf_bytes
from tests.test_projects import InMemoryProjectRepo, InMemoryUserRepo


def _make_settings(*, api_key: str | None = "test-proxion-key") -> Settings:
    return Settings(
        mongodb_uri=None,
        jwt_secret_key="test-only-ephemeral-signing-key-not-for-prod",
        ai_provider="proxion",
        proxion_api_base_url="https://api.proxion.in/v1",
        proxion_api_key=api_key,
        proxion_model="gpt-4o-mini",
        ai_timeout_seconds=10.0,
        ai_max_retries=1,
    )


@pytest.mark.anyio
async def test_proxion_provider_connectivity_and_errors() -> None:
    def handler_ok(request: httpx.Request) -> httpx.Response:
        assert request.headers["Authorization"] == "Bearer test-proxion-key"
        return httpx.Response(200, json={"data": [{"id": "gpt-4o-mini"}]})

    client_ok = httpx.AsyncClient(transport=httpx.MockTransport(handler_ok))
    provider_ok = ProxionProvider(_make_settings(), client=client_ok)
    ok, msg = await provider_ok.check_connectivity()
    assert ok is True
    assert "reachable" in msg.lower()
    await client_ok.aclose()

    def handler_401(_: httpx.Request) -> httpx.Response:
        return httpx.Response(401, json={"error": "invalid_api_key"})

    client_401 = httpx.AsyncClient(transport=httpx.MockTransport(handler_401))
    provider_401 = ProxionProvider(_make_settings(), client=client_401)
    with pytest.raises(AIAuthenticationError):
        await provider_401.chat_completion([{"role": "user", "content": "Hello"}])
    await client_401.aclose()

    def handler_403(_: httpx.Request) -> httpx.Response:
        return httpx.Response(403, json={"error": {"message": "Model not allowed for this API key"}})

    client_403 = httpx.AsyncClient(transport=httpx.MockTransport(handler_403))
    provider_403 = ProxionProvider(_make_settings(), client=client_403)
    with pytest.raises(AIPermissionError, match="Model not allowed"):
        await provider_403.chat_completion([{"role": "user", "content": "Hello"}])
    await client_403.aclose()

    def handler_400(_: httpx.Request) -> httpx.Response:
        return httpx.Response(400, json={"error": {"message": "Unknown model requested"}})

    client_400 = httpx.AsyncClient(transport=httpx.MockTransport(handler_400))
    provider_400 = ProxionProvider(_make_settings(), client=client_400)
    with pytest.raises(AIModelError, match="Unknown model requested"):
        await provider_400.chat_completion([{"role": "user", "content": "Hello"}])
    await client_400.aclose()

    def handler_429(_: httpx.Request) -> httpx.Response:
        return httpx.Response(429, json={"error": "rate_limit"})

    client_429 = httpx.AsyncClient(transport=httpx.MockTransport(handler_429))
    provider_429 = ProxionProvider(_make_settings(), client=client_429)
    with pytest.raises(AIRateLimitError):
        await provider_429.chat_completion([{"role": "user", "content": "Hello"}])
    await client_429.aclose()

    def handler_timeout(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("Timed out", request=request)

    client_to = httpx.AsyncClient(transport=httpx.MockTransport(handler_timeout))
    provider_to = ProxionProvider(_make_settings(), client=client_to)
    with pytest.raises(AITimeoutError):
        await provider_to.chat_completion([{"role": "user", "content": "Hello"}])
    await client_to.aclose()


@pytest.mark.anyio
async def test_ai_service_structured_json_and_retry_on_invalid_json() -> None:
    attempts = {"count": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        attempts["count"] += 1
        if attempts["count"] == 1:
            return httpx.Response(
                200,
                json={"choices": [{"message": {"content": "NOT VALID JSON"}}]},
            )
        valid_payload = {
            "deck_title": "PPTato Launch",
            "slides": [
                {
                    "slide_number": 1,
                    "title": "Introduction",
                    "subtitle": "Ideas in. Magic out.",
                    "key_points": ["Fast drafting", "Clean structure"],
                    "content": "Overview of PPTato capabilities.",
                }
            ],
        }
        return httpx.Response(
            200,
            json={
                "model": "gpt-4o-mini",
                "choices": [{"message": {"content": f"```json\n{json.dumps(valid_payload)}\n```"}}],
            },
        )

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        service = AIService(ProxionProvider(_make_settings(), client=client), max_retries=1)
        result, model = await service.generate_structured_slides("PPTato launch notes", max_slides=3)
        assert attempts["count"] == 2
        assert model == "gpt-4o-mini"
        assert result.deck_title == "PPTato Launch"
        assert len(result.slides) == 1

    # Always-invalid JSON raises AIInvalidResponseError after exhausting retries
    def bad_handler(_: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"choices": [{"message": {"content": "{broken"}}]})

    async with httpx.AsyncClient(transport=httpx.MockTransport(bad_handler)) as bad_client:
        service_bad = AIService(ProxionProvider(_make_settings(), client=bad_client), max_retries=1)
        with pytest.raises(AIInvalidResponseError):
            await service_bad.summarize_document("Some text", filename="doc.pdf")


def test_ai_endpoints_with_document_and_unavailable_state(tmp_path: Path) -> None:
    user_repo = InMemoryUserRepo()
    project_repo = InMemoryProjectRepo()
    doc_repo = InMemoryDocumentRepo()
    storage = LocalStorageBackend(tmp_path / "uploads")
    settings = _make_settings(api_key="test-proxion-key")

    def mock_proxion(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/models"):
            return httpx.Response(200, json={"data": [{"id": "gpt-4o-mini"}]})
        body = json.loads(request.content.decode("utf-8"))
        system_prompt = body["messages"][0]["content"]
        if "executive_summary" in system_prompt:
            payload = {
                "title": "Q4 Brief",
                "executive_summary": "A concise summary of Q4 targets.",
                "key_topics": ["Growth", "Product"],
                "key_points": ["Launch PPTato Phase 4", "Validate document extraction"],
            }
        elif "key_concepts" in system_prompt:
            payload = {
                "subject": "Product Roadmap",
                "audience": "Engineering Team",
                "sections": [{"heading": "Overview", "summary": "Covers Phase 4 milestones."}],
                "key_facts": ["Supports PDF, DOCX, and PPTX"],
                "key_concepts": ["Provider Abstraction", "Text Extraction"],
            }
        else:
            payload = {
                "deck_title": "Q4 Brief",
                "slides": [
                    {
                        "slide_number": 1,
                        "title": "Q4 Overview",
                        "subtitle": None,
                        "key_points": ["Milestone 1"],
                        "content": "Slide body",
                    }
                ],
            }
        return httpx.Response(
            200,
            json={"model": "gpt-4o-mini", "choices": [{"message": {"content": json.dumps(payload)}}]},
        )

    mock_http = httpx.AsyncClient(transport=httpx.MockTransport(mock_proxion))
    mock_service = AIService(ProxionProvider(settings, client=mock_http), max_retries=1)

    app.dependency_overrides[get_user_repository] = lambda: user_repo
    app.dependency_overrides[get_project_repository] = lambda: project_repo
    app.dependency_overrides[get_document_repository] = lambda: doc_repo
    app.dependency_overrides[get_storage_backend] = lambda: storage
    app.dependency_overrides[get_settings] = lambda: settings
    app.dependency_overrides[get_ai_service] = lambda: mock_service

    client = TestClient(app)
    try:
        signup = client.post(
            "/api/auth/signup",
            json={"name": "AI Tester", "email": "ai@example.com", "password": "Password123"},
        )
        headers = {"Authorization": f"Bearer {signup.json()['access_token']}"}
        project_id = client.post("/api/projects/", headers=headers).json()["id"]

        status_res = client.get("/api/ai/status", headers=headers)
        assert status_res.status_code == 200
        assert status_res.json()["reachable"] is True

        up_res = client.post(
            f"/api/projects/{project_id}/documents",
            headers=headers,
            files={"file": ("roadmap.pdf", _make_pdf_bytes("Q4 targets and architecture."), "application/pdf")},
        )
        doc_id = up_res.json()["id"]

        sum_res = client.post(
            f"/api/projects/{project_id}/documents/{doc_id}/summarize",
            headers=headers,
        )
        assert sum_res.status_code == 200
        assert sum_res.json()["summary"]["title"] == "Q4 Brief"

        ana_res = client.post(
            f"/api/projects/{project_id}/documents/{doc_id}/analyze",
            headers=headers,
        )
        assert ana_res.status_code == 200
        assert ana_res.json()["analysis"]["subject"] == "Product Roadmap"

        slides_res = client.post(
            "/api/ai/slides/generate-json",
            headers=headers,
            json={"content": "Q4 targets and architecture.", "max_slides": 4},
        )
        assert slides_res.status_code == 200
        assert len(slides_res.json()["result"]["slides"]) == 1

        # Empty document cannot be summarized
        empty_up = client.post(
            f"/api/projects/{project_id}/documents",
            headers=headers,
            files={"file": ("blank.pdf", _make_pdf_bytes(None), "application/pdf")},
        )
        empty_doc_id = empty_up.json()["id"]
        empty_sum = client.post(
            f"/api/projects/{project_id}/documents/{empty_doc_id}/summarize",
            headers=headers,
        )
        assert empty_sum.status_code == 422

        # When AI key is unconfigured, status reports configured=False and summarize returns 503
        unconfigured_settings = _make_settings(api_key=None)
        unconfigured_service = AIService(ProxionProvider(unconfigured_settings), max_retries=0)
        app.dependency_overrides[get_ai_service] = lambda: unconfigured_service

        unconf_status = client.get("/api/ai/status", headers=headers)
        assert unconf_status.status_code == 200
        assert unconf_status.json()["configured"] is False
        assert unconf_status.json()["reachable"] is False

        unconf_sum = client.post(
            f"/api/projects/{project_id}/documents/{doc_id}/summarize",
            headers=headers,
        )
        assert unconf_sum.status_code == 503
    finally:
        app.dependency_overrides.clear()
