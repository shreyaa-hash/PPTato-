"""Automated tests for Phase 8 AI Presentation Assistant."""

import json
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient

from app.api.dependencies.services import get_assistant_service
from app.core.config import Settings
from app.main import app
from app.services.ai.assistant import (
    MAX_ASSISTANT_CONTEXT_CHARS,
    AIAssistantService,
    build_sanitized_slides,
)
from app.services.ai.proxion_provider import ProxionProvider
from tests.test_presentations import _build_mock_deck, _create_user_and_project, _setup_client


def _assistant_settings(*, api_key: str | None = "test-proxion-key") -> Settings:
    return Settings(
        mongodb_uri=None,
        jwt_secret_key="test-only-ephemeral-signing-key-not-for-prod",
        ai_provider="proxion",
        proxion_api_base_url="https://api.proxion.in/v1",
        proxion_api_key=api_key,
        proxion_model="GPT6Luna",
        ai_timeout_seconds=10.0,
        ai_max_retries=1,
    )


def test_assistant_chat_suggest_context_and_non_mutation(tmp_path: Path) -> None:
    captured_prompts: list[str] = []

    def gen_handler(_: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "model": "GPT6Luna",
                "choices": [{"message": {"content": json.dumps(_build_mock_deck("Assistant Deck", 5))}}],
            },
        )

    def assistant_handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content.decode("utf-8"))
        sys_prompt = body["messages"][0]["content"]
        user_prompt = body["messages"][-1]["content"]
        captured_prompts.append(sys_prompt)

        # Ensure Base64 image payloads are never forwarded to the AI model
        assert "data:image/" not in sys_prompt

        if "Review the entire presentation" in user_prompt:
            payload = {
                "reply": "Slide 2 and Slide 3 overlap slightly; consider merging key metrics.",
                "proposed_change": {"change_type": "none"},
            }
        elif "new_slide" in user_prompt or "Generate helpful new presentation content" in user_prompt:
            payload = {
                "reply": "Here is a concrete customer case study slide you can add.",
                "proposed_change": {
                    "change_type": "add_slide",
                    "summary": "Add customer case study slide",
                    "new_slide": {
                        "title": "Customer Case Study",
                        "subtitle": "Real-world impact",
                        "slide_type": "content",
                        "layout": "title-bullets",
                        "key_points": ["40% faster deck drafting", "Consistent brand themes"],
                        "content": "How teams use PPTato in weekly reviews.",
                    },
                },
            }
        else:
            slide_id = sys_prompt.split("Selected Slide ID: ")[1].splitlines()[0].strip()
            payload = {
                "reply": "Tightened the wording and clarified the bullet points.",
                "proposed_change": {
                    "change_type": "update_slide",
                    "target_slide_id": slide_id,
                    "summary": "Sharper title and concise bullets",
                    "updated_slide": {
                        "title": "Sharper Improved Title",
                        "subtitle": "Clearer subtitle",
                        "slide_type": "content",
                        "layout": "title-bullets",
                        "key_points": ["Concise point 1", "Concise point 2"],
                        "content": "Clear, readable slide explanation.",
                    },
                },
            }

        return httpx.Response(
            200,
            json={"model": "GPT6Luna", "choices": [{"message": {"content": json.dumps(payload)}}]},
        )

    client = _setup_client(tmp_path, gen_handler)
    mock_http = httpx.AsyncClient(transport=httpx.MockTransport(assistant_handler))
    assistant_service = AIAssistantService(
        ProxionProvider(_assistant_settings(), client=mock_http),
        max_retries=1,
    )
    app.dependency_overrides[get_assistant_service] = lambda: assistant_service

    try:
        alice_headers, pid = _create_user_and_project(client, "alice_ast@example.com")
        bob_headers, _ = _create_user_and_project(client, "bob_ast@example.com")

        deck = client.post(
            f"/api/projects/{pid}/generate",
            headers=alice_headers,
            json={"topic": "Assistant testing", "slide_count": 5},
        ).json()
        slide2_id = deck["slides"][1]["id"]
        original_title = deck["slides"][1]["title"]

        # Chat endpoint with sanitized slide input containing an image element
        sanitized = build_sanitized_slides(
            [
                {
                    **s,
                    "elements": [
                        {"type": "image", "src": "data:image/png;base64,AAAABBBBCCCC", "alt": "Hero photo"}
                    ],
                }
                for s in deck["slides"]
            ]
        )

        chat_res = client.post(
            f"/api/projects/{pid}/presentation/assistant/chat",
            headers=alice_headers,
            json={
                "message": "Make this slide clearer and tighter",
                "selected_slide_id": slide2_id,
                "slides": [s.model_dump() for s in sanitized],
                "history": [{"role": "user", "content": "Hi"}],
            },
        )
        assert chat_res.status_code == 200, chat_res.text
        chat_body = chat_res.json()
        assert chat_body["proposed_change"]["change_type"] == "update_slide"
        assert chat_body["proposed_change"]["target_slide_id"] == slide2_id
        assert "Hero photo" in captured_prompts[-1]

        # Saved MongoDB presentation must NOT be silently overwritten by assistant
        saved = client.get(f"/api/projects/{pid}/presentation", headers=alice_headers).json()
        assert saved["slides"][1]["title"] == original_title

        # Suggest: rewrite
        rewrite_res = client.post(
            f"/api/projects/{pid}/presentation/assistant/suggest",
            headers=alice_headers,
            json={
                "action": "rewrite",
                "tone": "academic",
                "selected_slide_id": slide2_id,
            },
        )
        assert rewrite_res.status_code == 200
        assert rewrite_res.json()["proposed_change"]["updated_slide"]["title"] == "Sharper Improved Title"

        # Suggest: generate_content -> add_slide
        gen_content = client.post(
            f"/api/projects/{pid}/presentation/assistant/suggest",
            headers=alice_headers,
            json={"action": "generate_content", "selected_slide_id": slide2_id},
        )
        assert gen_content.status_code == 200
        assert gen_content.json()["proposed_change"]["change_type"] == "add_slide"

        # Suggest: review_presentation -> no proposed_change
        review_res = client.post(
            f"/api/projects/{pid}/presentation/assistant/suggest",
            headers=alice_headers,
            json={"action": "review_presentation"},
        )
        assert review_res.status_code == 200
        assert review_res.json()["proposed_change"] is None

        # Invalid slide ID -> 400
        bad_slide = client.post(
            f"/api/projects/{pid}/presentation/assistant/chat",
            headers=alice_headers,
            json={"message": "Improve", "selected_slide_id": "nonexistent_slide_id"},
        )
        assert bad_slide.status_code == 400

        # Empty message -> 422
        empty_msg = client.post(
            f"/api/projects/{pid}/presentation/assistant/chat",
            headers=alice_headers,
            json={"message": "   "},
        )
        assert empty_msg.status_code == 422

        # Auth & cross-account isolation
        assert client.post(f"/api/projects/{pid}/presentation/assistant/chat", json={"message": "Hi"}).status_code == 401
        assert (
            client.post(
                f"/api/projects/{pid}/presentation/assistant/chat",
                headers=bob_headers,
                json={"message": "Steal"},
            ).status_code
            == 404
        )
    finally:
        app.dependency_overrides.clear()


def test_assistant_provider_errors_and_context_truncation(tmp_path: Path) -> None:
    def gen_handler(_: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "model": "GPT6Luna",
                "choices": [{"message": {"content": json.dumps(_build_mock_deck("Err Deck", 5))}}],
            },
        )

    client = _setup_client(tmp_path, gen_handler)
    try:
        headers, pid = _create_user_and_project(client, "err_ast@example.com")
        deck = client.post(
            f"/api/projects/{pid}/generate",
            headers=headers,
            json={"topic": "Error handling", "slide_count": 5},
        ).json()
        slide_id = deck["slides"][0]["id"]

        # 1. Unavailable (unconfigured key) -> 503
        unconf_service = AIAssistantService(
            ProxionProvider(_assistant_settings(api_key=None)),
            max_retries=0,
        )
        app.dependency_overrides[get_assistant_service] = lambda: unconf_service
        assert (
            client.post(
                f"/api/projects/{pid}/presentation/assistant/chat",
                headers=headers,
                json={"message": "Help", "selected_slide_id": slide_id},
            ).status_code
            == 503
        )

        # 2. Timeout -> 504
        def timeout_handler(req: httpx.Request) -> httpx.Response:
            raise httpx.ReadTimeout("Timed out", request=req)

        to_http = httpx.AsyncClient(transport=httpx.MockTransport(timeout_handler))
        app.dependency_overrides[get_assistant_service] = lambda: AIAssistantService(
            ProxionProvider(_assistant_settings(), client=to_http),
            max_retries=1,
        )
        assert (
            client.post(
                f"/api/projects/{pid}/presentation/assistant/suggest",
                headers=headers,
                json={"action": "improve_slide", "selected_slide_id": slide_id},
            ).status_code
            == 504
        )

        # 3. Invalid model JSON -> 502
        def bad_json_handler(_: httpx.Request) -> httpx.Response:
            return httpx.Response(200, json={"choices": [{"message": {"content": "NOT JSON"}}]})

        bad_http = httpx.AsyncClient(transport=httpx.MockTransport(bad_json_handler))
        app.dependency_overrides[get_assistant_service] = lambda: AIAssistantService(
            ProxionProvider(_assistant_settings(), client=bad_http),
            max_retries=1,
        )
        assert (
            client.post(
                f"/api/projects/{pid}/presentation/assistant/chat",
                headers=headers,
                json={"message": "Improve", "selected_slide_id": slide_id},
            ).status_code
            == 502
        )

        # 4. Large context is safely truncated without crashing
        captured_len = {"len": 0}

        def big_ctx_handler(request: httpx.Request) -> httpx.Response:
            body = json.loads(request.content.decode("utf-8"))
            captured_len["len"] = len(body["messages"][0]["content"])
            return httpx.Response(
                200,
                json={
                    "model": "GPT6Luna",
                    "choices": [
                        {"message": {"content": json.dumps({"reply": "Reviewed.", "proposed_change": None})}}
                    ],
                },
            )

        big_http = httpx.AsyncClient(transport=httpx.MockTransport(big_ctx_handler))
        app.dependency_overrides[get_assistant_service] = lambda: AIAssistantService(
            ProxionProvider(_assistant_settings(), client=big_http),
            max_retries=0,
        )
        huge_slides = [
            {
                "id": s["id"],
                "slide_number": s["slide_number"],
                "slide_type": s["slide_type"],
                "layout": s["layout"],
                "title": s["title"],
                "subtitle": s["subtitle"],
                "key_points": s["key_points"],
                "content": "A" * 3800,
                "elements": [],
            }
            for s in deck["slides"]
        ]
        big_res = client.post(
            f"/api/projects/{pid}/presentation/assistant/suggest",
            headers=headers,
            json={"action": "review_presentation", "slides": huge_slides},
        )
        assert big_res.status_code == 200
        assert captured_len["len"] <= MAX_ASSISTANT_CONTEXT_CHARS + 1200
    finally:
        app.dependency_overrides.clear()
