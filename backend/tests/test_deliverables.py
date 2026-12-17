"""Automated tests for Phase 9 Deliverable Studio."""

import json
from datetime import datetime, timezone
from io import BytesIO
from pathlib import Path
from typing import Any

import docx
import httpx
import pymupdf
from bson import ObjectId
from fastapi.testclient import TestClient

from app.api.dependencies.services import get_deliverable_generator, get_deliverable_repository
from app.core.config import Settings
from app.db.repositories.deliverable_repository import (
    InvalidDeliverableIdError,
    serialize_deliverable_document,
)
from app.main import app
from app.services.ai.proxion_provider import ProxionProvider
from app.services.deliverable_generator import DeliverableGeneratorService
from tests.test_presentations import _build_mock_deck, _create_user_and_project, _setup_client


class InMemoryDeliverableRepo:
    def __init__(self) -> None:
        self.items: dict[str, dict[str, Any]] = {}

    async def ensure_indexes(self) -> None:
        return None

    @staticmethod
    def _validate_id(deliverable_id: str) -> ObjectId:
        try:
            return ObjectId(deliverable_id)
        except Exception as exc:
            raise InvalidDeliverableIdError("Invalid deliverable ID format.") from exc

    async def create_deliverable(
        self,
        *,
        project_id: str,
        presentation_id: str,
        owner_id: str,
        deliverable_type: str,
        title: str,
        settings: dict[str, Any],
        content: dict[str, Any],
        generation_metadata: dict[str, Any],
        source_document_ids: list[str] | None = None,
        source_versions: dict[str, int] | None = None,
    ) -> dict[str, Any]:
        now = datetime.now(timezone.utc)
        oid = ObjectId()
        doc = {
            "_id": oid,
            "project_id": project_id,
            "presentation_id": presentation_id,
            "owner_id": owner_id,
            "deliverable_type": deliverable_type,
            "title": title,
            "settings": settings,
            "content": content,
            "generation_metadata": generation_metadata,
            "source_document_ids": source_document_ids or [],
            "source_versions": source_versions or {},
            "created_at": now,
            "updated_at": now,
        }
        self.items[str(oid)] = doc
        return serialize_deliverable_document(doc)

    async def list_by_project_for_owner(
        self,
        project_id: str,
        owner_id: str,
        *,
        deliverable_type: str | None = None,
    ) -> list[dict[str, Any]]:
        matched = [
            d
            for d in self.items.values()
            if d["project_id"] == project_id
            and d["owner_id"] == owner_id
            and (not deliverable_type or d["deliverable_type"] == deliverable_type)
        ]
        matched.sort(key=lambda item: item["created_at"], reverse=True)
        return [serialize_deliverable_document(d) for d in matched]

    async def get_by_id_for_owner(
        self,
        deliverable_id: str,
        project_id: str,
        owner_id: str,
    ) -> dict[str, Any] | None:
        self._validate_id(deliverable_id)
        doc = self.items.get(deliverable_id)
        if doc is None or doc["project_id"] != project_id or doc["owner_id"] != owner_id:
            return None
        return serialize_deliverable_document(doc)

    async def update_for_owner(
        self,
        deliverable_id: str,
        project_id: str,
        owner_id: str,
        updates: dict[str, Any],
    ) -> dict[str, Any] | None:
        self._validate_id(deliverable_id)
        doc = self.items.get(deliverable_id)
        if doc is None or doc["project_id"] != project_id or doc["owner_id"] != owner_id:
            return None
        doc.update(updates)
        doc["updated_at"] = datetime.now(timezone.utc)
        return serialize_deliverable_document(doc)

    async def delete_for_owner(self, deliverable_id: str, project_id: str, owner_id: str) -> bool:
        self._validate_id(deliverable_id)
        doc = self.items.get(deliverable_id)
        if doc is None or doc["project_id"] != project_id or doc["owner_id"] != owner_id:
            return False
        del self.items[deliverable_id]
        return True

    async def delete_all_for_project(self, project_id: str, owner_id: str) -> int:
        keys = [k for k, d in self.items.items() if d["project_id"] == project_id and d["owner_id"] == owner_id]
        for k in keys:
            del self.items[k]
        return len(keys)


def _deliverable_settings(*, api_key: str | None = "test-proxion-key") -> Settings:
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


def test_all_four_deliverables_crud_export_and_isolation(tmp_path: Path) -> None:
    def gen_handler(_: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={"model": "GPT6Luna", "choices": [{"message": {"content": json.dumps(_build_mock_deck("Deliverable Deck", 5))}}]},
        )

    def deliv_handler(request: httpx.Request) -> httpx.Response:
        prompt = json.loads(request.content.decode("utf-8"))["messages"][1]["content"]
        if "speaker notes" in prompt:
            payload = {
                "opening_statement": "Welcome everyone.",
                "closing_statement": "Thank you for listening.",
                "total_estimated_minutes": 6.5,
                "slides": [
                    {
                        "slide_number": 1,
                        "slide_title": "Opening",
                        "speaking_script": "Start with the main vision.",
                        "bullet_explanations": ["Point A explained"],
                        "talking_points": ["Vision"],
                        "transition_to_next": "Now let's move to the details.",
                        "estimated_minutes": 1.5,
                    }
                ],
            }
        elif "printable handout" in prompt:
            payload = {
                "format": "detailed",
                "summary": "Concise handout summary.",
                "slide_explanations": [{"slide_number": 1, "heading": "Intro", "explanation": "Overview", "important_points": ["Key 1"]}],
                "key_definitions": [{"term": "Modularity", "definition": "Separating concerns."}],
                "examples": ["Service layer example"],
                "learning_takeaways": ["Keep modules decoupled"],
                "discussion_questions": ["How would you scale this?"],
            }
        elif "structured report" in prompt:
            payload = {
                "report_title": "Architecture Report",
                "executive_summary": "Executive overview.",
                "introduction": "Introductory context.",
                "sections": [{"heading": "Findings", "content": "Detailed analysis.", "key_findings": ["Finding 1"]}],
                "conclusions": "Final conclusion.",
                "recommendations": ["Adopt typed schemas"],
                "references": [],
            }
        else:
            payload = {
                "difficulty": "medium",
                "instructions": "Answer based on the deck.",
                "questions": [
                    {
                        "question_number": 1,
                        "question_type": "multiple_choice",
                        "question": "What is the key benefit?",
                        "options": ["Speed", "Maintainability", "Complexity", "None"],
                        "correct_answer": "Maintainability",
                        "explanation": "Modular design improves maintainability.",
                    }
                ],
            }
        return httpx.Response(
            200,
            json={"model": "GPT6Luna", "choices": [{"message": {"content": json.dumps(payload)}}]},
        )

    client = _setup_client(tmp_path, gen_handler)
    deliv_repo = InMemoryDeliverableRepo()
    mock_http = httpx.AsyncClient(transport=httpx.MockTransport(deliv_handler))
    app.dependency_overrides[get_deliverable_repository] = lambda: deliv_repo
    app.dependency_overrides[get_deliverable_generator] = lambda: DeliverableGeneratorService(
        ProxionProvider(_deliverable_settings(), client=mock_http),
        max_retries=1,
    )

    try:
        alice_headers, pid = _create_user_and_project(client, "alice_dlv@example.com")
        bob_headers, _ = _create_user_and_project(client, "bob_dlv@example.com")

        pres = client.post(
            f"/api/projects/{pid}/generate",
            headers=alice_headers,
            json={"topic": "Modular architecture", "slide_count": 5},
        ).json()
        original_slides = pres["slides"]

        created_by_type: dict[str, dict[str, Any]] = {}
        for dtype in ("speaker_notes", "handout", "report", "quiz"):
            res = client.post(
                f"/api/projects/{pid}/deliverables/generate",
                headers=alice_headers,
                json={"deliverable_type": dtype},
            )
            assert res.status_code == 201, res.text
            created_by_type[dtype] = res.json()

        # List all & filter
        assert client.get(f"/api/projects/{pid}/deliverables", headers=alice_headers).json()["total"] == 4
        assert client.get(f"/api/projects/{pid}/deliverables?deliverable_type=quiz", headers=alice_headers).json()["total"] == 1

        # Edit Speaker Notes
        notes = created_by_type["speaker_notes"]
        edited_content = dict(notes["content"])
        edited_content["opening_statement"] = "Updated opening script."
        patch_res = client.patch(
            f"/api/projects/{pid}/deliverables/{notes['id']}",
            headers=alice_headers,
            json={"title": "Edited Speaker Notes", "content": edited_content},
        )
        assert patch_res.status_code == 200
        assert patch_res.json()["content"]["opening_statement"] == "Updated opening script."

        # Regenerate Handout
        handout = created_by_type["handout"]
        regen_res = client.post(
            f"/api/projects/{pid}/deliverables/{handout['id']}/regenerate",
            headers=alice_headers,
        )
        assert regen_res.status_code == 200

        # Export Quiz as Student PDF (hides answer key) & Teacher DOCX (includes answer key)
        quiz = created_by_type["quiz"]
        student_pdf = client.post(
            f"/api/projects/{pid}/deliverables/{quiz['id']}/export/pdf",
            headers=alice_headers,
            json={"include_answers": False},
        )
        assert student_pdf.status_code == 200
        assert student_pdf.headers["content-type"] == "application/pdf"
        with pymupdf.open(stream=student_pdf.content, filetype="pdf") as pdf_doc:
            student_text = "\n".join(p.get_text("text") for p in pdf_doc)
            assert "What is the key benefit?" in student_text
            assert "Answer Key & Explanations" not in student_text

        teacher_docx = client.post(
            f"/api/projects/{pid}/deliverables/{quiz['id']}/export/docx",
            headers=alice_headers,
            json={"include_answers": True},
        )
        assert teacher_docx.status_code == 200
        assert (
            teacher_docx.headers["content-type"]
            == "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
        )
        parsed_docx = docx.Document(BytesIO(teacher_docx.content))
        docx_text = "\n".join(p.text for p in parsed_docx.paragraphs)
        assert "Answer Key & Explanations" in docx_text
        assert "Modular design improves maintainability." in docx_text

        # Export Report PDF
        report = created_by_type["report"]
        rep_pdf = client.post(
            f"/api/projects/{pid}/deliverables/{report['id']}/export/pdf",
            headers=alice_headers,
        )
        assert rep_pdf.status_code == 200

        # Original presentation slides remain completely untouched
        pres_after = client.get(f"/api/projects/{pid}/presentation", headers=alice_headers).json()
        assert pres_after["slides"] == original_slides

        # Auth & isolation
        assert client.get(f"/api/projects/{pid}/deliverables").status_code == 401
        assert client.get(f"/api/projects/{pid}/deliverables", headers=bob_headers).status_code == 404
        assert client.patch(f"/api/projects/{pid}/deliverables/{notes['id']}", headers=bob_headers, json={"content": edited_content}).status_code == 404
        assert client.delete(f"/api/projects/{pid}/deliverables/{notes['id']}", headers=bob_headers).status_code == 404

        # Delete deliverable
        assert client.delete(f"/api/projects/{pid}/deliverables/{notes['id']}", headers=alice_headers).status_code == 200
        assert client.get(f"/api/projects/{pid}/deliverables/{notes['id']}", headers=alice_headers).status_code == 404
    finally:
        app.dependency_overrides.clear()


def test_deliverable_invalid_ai_unavailable_and_timeout(tmp_path: Path) -> None:
    def gen_handler(_: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={"model": "GPT6Luna", "choices": [{"message": {"content": json.dumps(_build_mock_deck("Err Deck", 5))}}]},
        )

    client = _setup_client(tmp_path, gen_handler)
    deliv_repo = InMemoryDeliverableRepo()
    app.dependency_overrides[get_deliverable_repository] = lambda: deliv_repo

    try:
        headers, pid = _create_user_and_project(client, "dlv_err@example.com")
        client.post(
            f"/api/projects/{pid}/generate",
            headers=headers,
            json={"topic": "Error test", "slide_count": 5},
        )

        # Unavailable -> 503
        app.dependency_overrides[get_deliverable_generator] = lambda: DeliverableGeneratorService(
            ProxionProvider(_deliverable_settings(api_key=None)),
            max_retries=0,
        )
        assert (
            client.post(
                f"/api/projects/{pid}/deliverables/generate",
                headers=headers,
                json={"deliverable_type": "quiz"},
            ).status_code
            == 503
        )

        # Timeout -> 504
        def to_handler(req: httpx.Request) -> httpx.Response:
            raise httpx.ReadTimeout("Timed out", request=req)

        to_http = httpx.AsyncClient(transport=httpx.MockTransport(to_handler))
        app.dependency_overrides[get_deliverable_generator] = lambda: DeliverableGeneratorService(
            ProxionProvider(_deliverable_settings(), client=to_http),
            max_retries=1,
        )
        assert (
            client.post(
                f"/api/projects/{pid}/deliverables/generate",
                headers=headers,
                json={"deliverable_type": "report"},
            ).status_code
            == 504
        )

        # Invalid AI JSON -> 502
        def bad_handler(_: httpx.Request) -> httpx.Response:
            return httpx.Response(200, json={"choices": [{"message": {"content": "{invalid"}}]})

        bad_http = httpx.AsyncClient(transport=httpx.MockTransport(bad_handler))
        app.dependency_overrides[get_deliverable_generator] = lambda: DeliverableGeneratorService(
            ProxionProvider(_deliverable_settings(), client=bad_http),
            max_retries=1,
        )
        assert (
            client.post(
                f"/api/projects/{pid}/deliverables/generate",
                headers=headers,
                json={"deliverable_type": "handout"},
            ).status_code
            == 502
        )
    finally:
        app.dependency_overrides.clear()
