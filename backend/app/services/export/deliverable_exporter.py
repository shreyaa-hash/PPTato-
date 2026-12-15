"""PDF and DOCX exporters for Phase 9 deliverables."""

from io import BytesIO
from typing import Any

import docx
import pymupdf
from docx.shared import Pt, RGBColor

from app.schemas.deliverable import DeliverableType


def _flatten_deliverable_lines(
    *,
    title: str,
    deliverable_type: DeliverableType,
    content: dict[str, Any],
    include_answers: bool = True,
) -> list[tuple[str, str]]:
    """Convert structured deliverable content into (kind, text) blocks for PDF/DOCX."""
    blocks: list[tuple[str, str]] = [("h1", title)]

    if deliverable_type == "speaker_notes":
        mins = content.get("total_estimated_minutes", "")
        blocks.append(("meta", f"Speaker Notes · Estimated Total Duration: {mins} min"))
        blocks.append(("h2", "Opening Statement"))
        blocks.append(("body", str(content.get("opening_statement", ""))))

        for s in content.get("slides", []):
            blocks.append(
                ("h2", f"Slide {s.get('slide_number')}: {s.get('slide_title')} (~{s.get('estimated_minutes')} min)")
            )
            blocks.append(("body", str(s.get("speaking_script", ""))))
            for exp in s.get("bullet_explanations", []):
                blocks.append(("bullet", f"Explanation: {exp}"))
            for tp in s.get("talking_points", []):
                blocks.append(("bullet", f"Talking point: {tp}"))
            if s.get("transition_to_next"):
                blocks.append(("meta", f"Transition: {s['transition_to_next']}"))

        blocks.append(("h2", "Closing Statement"))
        blocks.append(("body", str(content.get("closing_statement", ""))))

    elif deliverable_type == "handout":
        blocks.append(("meta", f"Handout Format: {str(content.get('format', 'detailed')).title()}"))
        blocks.append(("h2", "Summary"))
        blocks.append(("body", str(content.get("summary", ""))))

        if content.get("slide_explanations"):
            blocks.append(("h2", "Slide-by-Slide Explanations"))
            for sec in content["slide_explanations"]:
                blocks.append(("h3", f"Slide {sec.get('slide_number')}: {sec.get('heading')}"))
                blocks.append(("body", str(sec.get("explanation", ""))))
                for pt in sec.get("important_points", []):
                    blocks.append(("bullet", str(pt)))

        if content.get("key_definitions"):
            blocks.append(("h2", "Key Definitions"))
            for d in content["key_definitions"]:
                blocks.append(("bullet", f"{d.get('term')}: {d.get('definition')}"))

        if content.get("examples"):
            blocks.append(("h2", "Examples"))
            for ex in content["examples"]:
                blocks.append(("bullet", str(ex)))

        if content.get("learning_takeaways"):
            blocks.append(("h2", "Learning Takeaways"))
            for tk in content["learning_takeaways"]:
                blocks.append(("bullet", str(tk)))

        if content.get("discussion_questions"):
            blocks.append(("h2", "Discussion Questions"))
            for dq in content["discussion_questions"]:
                blocks.append(("bullet", str(dq)))

    elif deliverable_type == "report":
        blocks.append(("h2", "Executive Summary"))
        blocks.append(("body", str(content.get("executive_summary", ""))))
        blocks.append(("h2", "Introduction"))
        blocks.append(("body", str(content.get("introduction", ""))))

        for sec in content.get("sections", []):
            blocks.append(("h2", str(sec.get("heading", ""))))
            blocks.append(("body", str(sec.get("content", ""))))
            for kf in sec.get("key_findings", []):
                blocks.append(("bullet", str(kf)))

        blocks.append(("h2", "Conclusions"))
        blocks.append(("body", str(content.get("conclusions", ""))))

        if content.get("recommendations"):
            blocks.append(("h2", "Recommendations"))
            for rec in content["recommendations"]:
                blocks.append(("bullet", str(rec)))

        if content.get("references"):
            blocks.append(("h2", "References"))
            for ref in content["references"]:
                blocks.append(("bullet", str(ref)))

    elif deliverable_type == "quiz":
        mode_label = "Answer Key Included" if include_answers else "Student Version"
        blocks.append(
            ("meta", f"Difficulty: {str(content.get('difficulty', 'medium')).title()} · {mode_label}")
        )
        blocks.append(("body", str(content.get("instructions", ""))))

        for q in content.get("questions", []):
            qtype = str(q.get("question_type", "")).replace("_", " ").title()
            blocks.append(("h2", f"Q{q.get('question_number')} ({qtype})"))
            blocks.append(("body", str(q.get("question", ""))))
            for idx, opt in enumerate(q.get("options", []), start=1):
                blocks.append(("bullet", f"{chr(64 + idx)}. {opt}"))

        if include_answers:
            blocks.append(("h2", "Answer Key & Explanations"))
            for q in content.get("questions", []):
                blocks.append(
                    ("h3", f"Q{q.get('question_number')}: {q.get('correct_answer')}")
                )
                blocks.append(("body", str(q.get("explanation", ""))))

    return blocks


def export_deliverable_to_docx(
    *,
    title: str,
    deliverable_type: DeliverableType,
    content: dict[str, Any],
    include_answers: bool = True,
) -> bytes:
    """Render any deliverable into a clean Word (.docx) document."""
    document = docx.Document()
    blocks = _flatten_deliverable_lines(
        title=title,
        deliverable_type=deliverable_type,
        content=content,
        include_answers=include_answers,
    )

    for kind, text in blocks:
        if not text.strip():
            continue
        if kind == "h1":
            h = document.add_heading(text, level=1)
            for run in h.runs:
                run.font.color.rgb = RGBColor(109, 40, 217)
        elif kind == "h2":
            document.add_heading(text, level=2)
        elif kind == "h3":
            document.add_heading(text, level=3)
        elif kind == "meta":
            p = document.add_paragraph()
            run = p.add_run(text)
            run.italic = True
            run.font.size = Pt(10)
            run.font.color.rgb = RGBColor(100, 116, 139)
        elif kind == "bullet":
            document.add_paragraph(text, style="List Bullet")
        else:
            document.add_paragraph(text)

    buf = BytesIO()
    document.save(buf)
    return buf.getvalue()


def export_deliverable_to_pdf(
    *,
    title: str,
    deliverable_type: DeliverableType,
    content: dict[str, Any],
    include_answers: bool = True,
) -> bytes:
    """Render any deliverable into a multi-page Letter PDF using PyMuPDF."""
    blocks = _flatten_deliverable_lines(
        title=title,
        deliverable_type=deliverable_type,
        content=content,
        include_answers=include_answers,
    )

    doc = pymupdf.open()
    page_w, page_h = 612.0, 792.0  # US Letter
    margin_x = 50.0
    margin_top = 50.0
    margin_bottom = 50.0
    usable_w = page_w - 2 * margin_x

    page = doc.new_page(width=page_w, height=page_h)
    y = margin_top

    def new_page() -> tuple[pymupdf.Page, float]:
        return doc.new_page(width=page_w, height=page_h), margin_top

    for kind, text in blocks:
        clean = text.strip()
        if not clean:
            continue

        if kind == "h1":
            fontsize, fontname, color, spacing = 18.0, "hebo", (0.43, 0.16, 0.85), 10.0
        elif kind == "h2":
            fontsize, fontname, color, spacing = 13.0, "hebo", (0.12, 0.11, 0.29), 8.0
        elif kind == "h3":
            fontsize, fontname, color, spacing = 11.0, "hebo", (0.20, 0.25, 0.33), 5.0
        elif kind == "meta":
            fontsize, fontname, color, spacing = 9.5, "heit", (0.39, 0.45, 0.55), 6.0
        elif kind == "bullet":
            clean = f"•  {clean}"
            fontsize, fontname, color, spacing = 10.5, "helv", (0.06, 0.09, 0.16), 4.0
        else:
            fontsize, fontname, color, spacing = 10.5, "helv", (0.06, 0.09, 0.16), 6.0

        # Estimate height generously based on character wrap length
        chars_per_line = max(45, int(usable_w / (fontsize * 0.52)))
        lines = sum(max(1, (len(line) + chars_per_line - 1) // chars_per_line) for line in clean.splitlines())
        box_h = lines * (fontsize * 1.38) + 8.0

        if y + box_h > page_h - margin_bottom:
            page, y = new_page()

        rect = pymupdf.Rect(margin_x, y, margin_x + usable_w, min(page_h - margin_bottom, y + box_h))
        page.insert_textbox(rect, clean, fontsize=fontsize, fontname=fontname, color=color)
        y += box_h + spacing

    return doc.tobytes(deflate=True)
