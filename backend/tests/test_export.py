"""Automated tests for Phase 7 PPTX and PDF export endpoints."""

import base64
import json
from io import BytesIO
from pathlib import Path

import httpx
import pymupdf
from PIL import Image
from pptx import Presentation as PptxPresentation

from app.api.dependencies.services import get_presentation_repository
from app.main import app
from tests.test_presentations import _build_mock_deck, _create_user_and_project, _setup_client


def _sample_png_data_uri() -> str:
    img = Image.new("RGB", (32, 32), color=(124, 58, 237))
    buf = BytesIO()
    img.save(buf, format="PNG")
    b64 = base64.b64encode(buf.getvalue()).decode("ascii")
    return f"data:image/png;base64,{b64}"


def test_pptx_and_pdf_export_fidelity_order_and_headers(tmp_path: Path) -> None:
    def handler(_: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "model": "GPT6Luna",
                "choices": [{"message": {"content": json.dumps(_build_mock_deck("Q4 Export Deck", 5))}}],
            },
        )

    client = _setup_client(tmp_path, handler)
    try:
        alice_headers, pid = _create_user_and_project(client, "alice_exp@example.com")
        bob_headers, _ = _create_user_and_project(client, "bob_exp@example.com")

        # 404 before presentation exists
        assert client.post(f"/api/projects/{pid}/presentation/export/pptx", headers=alice_headers).status_code == 404
        assert client.post(f"/api/projects/{pid}/presentation/export/pdf", headers=alice_headers).status_code == 404

        gen = client.post(
            f"/api/projects/{pid}/generate",
            headers=alice_headers,
            json={"topic": "Export test", "slide_count": 5},
        ).json()

        slides = gen["slides"]
        slides[0]["title"] = "Opening Hero Slide"
        slides[1]["title"] = "Second Analytics Slide"
        slides[1]["elements"] = [
            {"id": "t1", "type": "text", "x": 10, "y": 65, "width": 35, "height": 15, "text": "Editable Note", "bold": True, "color": "#FFFFFF"},
            {"id": "s1", "type": "shape", "x": 50, "y": 15, "width": 25, "height": 18, "shape_kind": "rounded", "label": "Callout Box"},
            {"id": "i1", "type": "image", "x": 10, "y": 20, "width": 25, "height": 25, "src": _sample_png_data_uri(), "alt": "Sample"},
            {"id": "c1", "type": "chart", "x": 52, "y": 40, "width": 40, "height": 42, "chart_type": "bar", "title": "Revenue", "data": [{"label": "Q1", "value": 30}, {"label": "Q2", "value": 55}]},
        ]

        save_res = client.put(
            f"/api/projects/{pid}/presentation",
            headers=alice_headers,
            json={
                "title": "Q4 Export Deck",
                "description": gen["description"],
                "theme": {
                    "theme_id": "midnight-plum",
                    "name": "Midnight Plum",
                    "background_color": "#1E1B4B",
                    "accent_color": "#A78BFA",
                    "text_color": "#F8FAFC",
                    "muted_color": "#CBD5E1",
                    "font_family": "Inter, system-ui, sans-serif",
                },
                "slides": slides,
                "expected_revision": gen["revision"],
            },
        )
        assert save_res.status_code == 200

        # PPTX Export
        pptx_res = client.post(
            f"/api/projects/{pid}/presentation/export/pptx",
            headers=alice_headers,
        )
        assert pptx_res.status_code == 200
        assert (
            pptx_res.headers["content-type"]
            == "application/vnd.openxmlformats-officedocument.presentationml.presentation"
        )
        assert 'filename="Q4_Export_Deck.pptx"' in pptx_res.headers["content-disposition"]

        prs = PptxPresentation(BytesIO(pptx_res.content))
        assert len(prs.slides) == 5
        assert round(prs.slide_width.inches, 2) == 13.33
        assert round(prs.slide_height.inches, 2) == 7.5
        slide1_text = "\n".join(
            sh.text_frame.text for sh in prs.slides[0].shapes if sh.has_text_frame
        )
        slide2_text = "\n".join(
            sh.text_frame.text for sh in prs.slides[1].shapes if sh.has_text_frame
        )
        assert "Opening Hero Slide" in slide1_text
        assert "Second Analytics Slide" in slide2_text
        assert "Editable Note" in slide2_text
        assert any(sh.has_chart for sh in prs.slides[1].shapes)
        # Theme background color #1E1B4B preserved
        assert str(prs.slides[0].background.fill.fore_color.rgb) == "1E1B4B"

        # PDF Export
        pdf_res = client.post(
            f"/api/projects/{pid}/presentation/export/pdf",
            headers=alice_headers,
        )
        assert pdf_res.status_code == 200
        assert pdf_res.headers["content-type"] == "application/pdf"
        assert 'filename="Q4_Export_Deck.pdf"' in pdf_res.headers["content-disposition"]

        with pymupdf.open(stream=pdf_res.content, filetype="pdf") as pdf_doc:
            assert len(pdf_doc) == 5
            assert round(pdf_doc[0].rect.width, 1) == 960.0
            assert round(pdf_doc[0].rect.height, 1) == 540.0
            assert "Opening Hero Slide" in pdf_doc[0].get_text("text")
            page2_text = pdf_doc[1].get_text("text")
            assert "Second Analytics Slide" in page2_text
            assert "Editable Note" in page2_text
            assert len(pdf_doc[1].get_images()) >= 1

        # Auth & ownership enforcement
        assert client.post(f"/api/projects/{pid}/presentation/export/pptx").status_code == 401
        assert client.post(f"/api/projects/{pid}/presentation/export/pdf").status_code == 401
        assert client.post(f"/api/projects/{pid}/presentation/export/pptx", headers=bob_headers).status_code == 404
        assert client.post(f"/api/projects/{pid}/presentation/export/pdf", headers=bob_headers).status_code == 404

        # Invalid presentation data returns 422
        pres_repo = app.dependency_overrides[get_presentation_repository]()
        pres_repo.items[(pid, gen["owner_id"])]["slides"] = []
        assert client.post(f"/api/projects/{pid}/presentation/export/pptx", headers=alice_headers).status_code == 422
        assert client.post(f"/api/projects/{pid}/presentation/export/pdf", headers=alice_headers).status_code == 422
    finally:
        app.dependency_overrides.clear()
