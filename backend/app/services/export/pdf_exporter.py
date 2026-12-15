"""16:9 PDF presentation exporter built with PyMuPDF (fitz)."""

import math

import pymupdf

from app.schemas.presentation import (
    ChartElement,
    ImageElement,
    PresentationResponse,
    PresentationSlide,
    PresentationTheme,
    ShapeElement,
    TextElement,
)
from app.services.export.common import (
    blend_with_white,
    hex_to_pdf_rgb,
    load_image_bytes_sync,
    parse_hex_color,
)

PAGE_WIDTH_PT = 960.0
PAGE_HEIGHT_PT = 540.0

PIE_COLORS = [
    (0.49, 0.23, 0.93),
    (0.65, 0.55, 0.98),
    (0.15, 0.39, 0.92),
    (0.06, 0.73, 0.51),
    (0.96, 0.62, 0.04),
    (0.93, 0.28, 0.60),
]


def _pick_pdf_font(font_family: str, *, bold: bool = False, italic: bool = False) -> str:
    lower = (font_family or "").lower()
    if "georgia" in lower or "serif" in lower and "sans" not in lower:
        if bold and italic:
            return "tibi"
        if bold:
            return "tibo"
        if italic:
            return "tiit"
        return "tiro"
    if "mono" in lower or "consolas" in lower:
        if bold and italic:
            return "cobi"
        if bold:
            return "cobo"
        if italic:
            return "coit"
        return "cour"
    if bold and italic:
        return "hebi"
    if bold:
        return "hebo"
    if italic:
        return "heit"
    return "helv"


def _draw_base_slide(
    page: pymupdf.Page,
    slide: PresentationSlide,
    theme: PresentationTheme,
) -> None:
    text_col = hex_to_pdf_rgb(theme.text_color, (0.06, 0.09, 0.16))
    muted_col = hex_to_pdf_rgb(theme.muted_color, (0.28, 0.33, 0.41))
    accent_255 = parse_hex_color(theme.accent_color, (124, 58, 237))
    accent_col = tuple(c / 255.0 for c in accent_255)
    soft_accent_col = tuple(c / 255.0 for c in blend_with_white(accent_255, 0.86))

    font_reg = _pick_pdf_font(theme.font_family)
    font_bold = _pick_pdf_font(theme.font_family, bold=True)

    is_hero = slide.layout == "title-hero"
    margin_x = 56.0
    content_w = PAGE_WIDTH_PT - margin_x * 2

    # Slide type badge
    badge_w = 130.0
    badge_x = (PAGE_WIDTH_PT - badge_w) / 2 if is_hero else margin_x
    badge_y = 115.0 if is_hero else 34.0
    badge_rect = pymupdf.Rect(badge_x, badge_y, badge_x + badge_w, badge_y + 24.0)
    page.draw_rect(badge_rect, color=None, fill=soft_accent_col, radius=0.35)
    page.insert_textbox(
        pymupdf.Rect(badge_x, badge_y + 5.0, badge_x + badge_w, badge_y + 22.0),
        slide.slide_type.upper(),
        fontsize=9,
        fontname=font_bold,
        color=accent_col,
        align=pymupdf.TEXT_ALIGN_CENTER,
    )

    # Title
    title_y = 152.0 if is_hero else 70.0
    title_h = 84.0 if is_hero else 58.0
    align = pymupdf.TEXT_ALIGN_CENTER if is_hero else pymupdf.TEXT_ALIGN_LEFT
    page.insert_textbox(
        pymupdf.Rect(margin_x, title_y, margin_x + content_w, title_y + title_h),
        slide.title,
        fontsize=30 if is_hero else 22,
        fontname=font_bold,
        color=text_col,
        align=align,
    )

    cursor_y = 242.0 if is_hero else 130.0

    # Subtitle
    if slide.subtitle:
        page.insert_textbox(
            pymupdf.Rect(margin_x, cursor_y, margin_x + content_w, cursor_y + 42.0),
            slide.subtitle,
            fontsize=14 if is_hero else 12,
            fontname=font_reg,
            color=muted_col,
            align=align,
        )
        cursor_y += 42.0

    # Body content
    if slide.content:
        page.insert_textbox(
            pymupdf.Rect(margin_x, cursor_y, margin_x + content_w, cursor_y + 74.0),
            slide.content,
            fontsize=11.5,
            fontname=font_reg,
            color=muted_col,
            align=align,
        )
        cursor_y += 72.0

    # Key points
    if not is_hero and slide.key_points:
        if slide.layout in {"two-column", "summary-grid", "process-steps"}:
            cols = 3 if slide.layout == "process-steps" else 2
            gap = 16.0
            card_w = (content_w - gap * (cols - 1)) / cols
            card_h = 78.0
            for idx, point in enumerate(slide.key_points[:6]):
                col = idx % cols
                row = idx // cols
                x = margin_x + col * (card_w + gap)
                y = cursor_y + row * (card_h + 14.0)
                if y + card_h > PAGE_HEIGHT_PT - 34.0:
                    break
                card_rect = pymupdf.Rect(x, y, x + card_w, y + card_h)
                page.draw_rect(card_rect, color=accent_col, fill=soft_accent_col, width=0.8, radius=0.12)
                prefix = f"{idx + 1}. " if slide.layout == "process-steps" else "• "
                page.insert_textbox(
                    pymupdf.Rect(x + 10, y + 10, x + card_w - 10, y + card_h - 10),
                    f"{prefix}{point}",
                    fontsize=10.5,
                    fontname=font_reg,
                    color=text_col,
                )
        else:
            for point in slide.key_points:
                if cursor_y > PAGE_HEIGHT_PT - 54.0:
                    break
                page.insert_textbox(
                    pymupdf.Rect(margin_x, cursor_y, margin_x + content_w, cursor_y + 34.0),
                    f"•  {point}",
                    fontsize=12,
                    fontname=font_reg,
                    color=text_col,
                )
                cursor_y += 30.0

    # Footer
    if not is_hero:
        page.insert_text(
            pymupdf.Point(margin_x, PAGE_HEIGHT_PT - 20.0),
            f"Slide {slide.slide_number}",
            fontsize=8.5,
            fontname=font_reg,
            color=muted_col,
        )


def _el_rect(x: float, y: float, w: float, h: float) -> pymupdf.Rect:
    x0 = (x / 100.0) * PAGE_WIDTH_PT
    y0 = (y / 100.0) * PAGE_HEIGHT_PT
    x1 = x0 + (w / 100.0) * PAGE_WIDTH_PT
    y1 = y0 + (h / 100.0) * PAGE_HEIGHT_PT
    return pymupdf.Rect(x0, y0, x1, y1)


def _draw_chart_pdf(page: pymupdf.Page, el: ChartElement) -> None:
    rect = _el_rect(el.x, el.y, el.width, el.height)
    page.draw_rect(rect, color=(0.88, 0.89, 0.92), fill=(1, 1, 1), width=1.0, radius=0.06)

    if el.title:
        page.insert_textbox(
            pymupdf.Rect(rect.x0 + 10, rect.y0 + 8, rect.x1 - 10, rect.y0 + 28),
            el.title,
            fontsize=10.5,
            fontname="hebo",
            color=(0.06, 0.09, 0.16),
        )

    points = el.data or []
    if not points:
        return

    plot = pymupdf.Rect(rect.x0 + 14, rect.y0 + 32, rect.x1 - 14, rect.y1 - 22)
    accent = hex_to_pdf_rgb(el.color, (0.49, 0.23, 0.93))
    max_val = max((abs(p.value) for p in points), default=1.0) or 1.0

    if el.chart_type == "bar":
        slot_w = plot.width / len(points)
        bar_w = max(8.0, slot_w * 0.56)
        for idx, pt in enumerate(points):
            bx = plot.x0 + idx * slot_w + (slot_w - bar_w) / 2
            bh = max(4.0, (max(0.0, pt.value) / max_val) * (plot.height - 16))
            by = plot.y1 - bh
            page.draw_rect(pymupdf.Rect(bx, by, bx + bar_w, plot.y1), color=None, fill=accent)
            page.insert_textbox(
                pymupdf.Rect(bx - 6, plot.y1 + 2, bx + bar_w + 6, plot.y1 + 16),
                pt.label[:8],
                fontsize=7.5,
                color=(0.28, 0.33, 0.41),
                align=pymupdf.TEXT_ALIGN_CENTER,
            )
    elif el.chart_type == "line":
        page.draw_line(pymupdf.Point(plot.x0, plot.y1), pymupdf.Point(plot.x1, plot.y1), color=(0.82, 0.84, 0.88))
        coords: list[pymupdf.Point] = []
        for idx, pt in enumerate(points):
            px = (
                plot.x0 + plot.width / 2
                if len(points) == 1
                else plot.x0 + 10 + (idx * (plot.width - 20)) / max(1, len(points) - 1)
            )
            py = plot.y1 - (max(0.0, pt.value) / max_val) * (plot.height - 14)
            coords.append(pymupdf.Point(px, py))
            page.insert_textbox(
                pymupdf.Rect(px - 18, plot.y1 + 2, px + 18, plot.y1 + 16),
                pt.label[:7],
                fontsize=7.5,
                color=(0.28, 0.33, 0.41),
                align=pymupdf.TEXT_ALIGN_CENTER,
            )
        for i in range(len(coords) - 1):
            page.draw_line(coords[i], coords[i + 1], color=accent, width=2.0)
        for pt_coord in coords:
            page.draw_circle(pt_coord, 3.5, color=accent, fill=accent)
    elif el.chart_type == "pie":
        cx = plot.x0 + min(plot.width * 0.34, plot.height * 0.48)
        cy = plot.y0 + plot.height * 0.5
        radius = min(plot.width * 0.28, plot.height * 0.44)
        total = sum(max(0.0, p.value) for p in points) or 1.0
        angle = -math.pi / 2
        for idx, pt in enumerate(points):
            frac = max(0.0, pt.value) / total
            sweep = frac * math.pi * 2
            col = accent if idx == 0 else PIE_COLORS[idx % len(PIE_COLORS)]
            steps = max(4, int(sweep / 0.15))
            poly = [pymupdf.Point(cx, cy)]
            for s in range(steps + 1):
                a = angle + (sweep * s) / steps
                poly.append(pymupdf.Point(cx + radius * math.cos(a), cy + radius * math.sin(a)))
            page.draw_polyline(poly, color=col, fill=col, closePath=True)
            angle += sweep

            if idx < 5:
                ly = plot.y0 + 8 + idx * 18
                lx = cx + radius + 16
                if lx + 60 < rect.x1:
                    page.draw_circle(pymupdf.Point(lx, ly + 4), 3.5, color=col, fill=col)
                    page.insert_text(
                        pymupdf.Point(lx + 8, ly + 7),
                        f"{pt.label[:10]} ({pt.value:g})",
                        fontsize=8,
                        color=(0.2, 0.25, 0.33),
                    )


def export_presentation_to_pdf(presentation: PresentationResponse) -> bytes:
    """Render a validated PresentationResponse into a 16:9 PDF byte stream."""
    doc = pymupdf.open()
    theme = presentation.theme

    for slide in sorted(presentation.slides, key=lambda s: s.slide_number):
        page = doc.new_page(width=PAGE_WIDTH_PT, height=PAGE_HEIGHT_PT)
        bg_col = hex_to_pdf_rgb(slide.background_color or theme.background_color, (1.0, 1.0, 1.0))
        page.draw_rect(page.rect, color=None, fill=bg_col)

        _draw_base_slide(page, slide, theme)

        for el in slide.elements:
            rect = _el_rect(el.x, el.y, el.width, el.height)
            if isinstance(el, TextElement):
                align_map = {
                    "left": pymupdf.TEXT_ALIGN_LEFT,
                    "center": pymupdf.TEXT_ALIGN_CENTER,
                    "right": pymupdf.TEXT_ALIGN_RIGHT,
                }
                page.draw_rect(rect, color=None, fill=(1.0, 1.0, 1.0), fill_opacity=0.75, radius=0.06)
                page.insert_textbox(
                    pymupdf.Rect(rect.x0 + 6, rect.y0 + 6, rect.x1 - 6, rect.y1 - 6),
                    el.text,
                    fontsize=max(8.0, el.font_size * 0.72),
                    fontname=_pick_pdf_font(el.font_family, bold=el.bold, italic=el.italic),
                    color=hex_to_pdf_rgb(el.color, (0.06, 0.09, 0.16)),
                    align=align_map.get(el.align, pymupdf.TEXT_ALIGN_LEFT),
                )
            elif isinstance(el, ImageElement):
                img_bytes = load_image_bytes_sync(el.src)
                if img_bytes is not None:
                    page.insert_image(
                        rect,
                        stream=img_bytes,
                        keep_proportion=(el.object_fit == "contain"),
                    )
                else:
                    page.draw_rect(rect, color=(0.58, 0.64, 0.72), fill=(0.95, 0.96, 0.98))
                    page.insert_textbox(
                        rect,
                        f"[Image: {el.alt}]",
                        fontsize=9,
                        color=(0.39, 0.45, 0.55),
                        align=pymupdf.TEXT_ALIGN_CENTER,
                    )
            elif isinstance(el, ShapeElement):
                fill_col = hex_to_pdf_rgb(el.fill_color, (0.93, 0.91, 1.0))
                border_col = hex_to_pdf_rgb(el.border_color, (0.49, 0.23, 0.93))
                if el.shape_kind == "circle":
                    page.draw_oval(
                        rect,
                        color=border_col if el.border_width > 0 else None,
                        fill=fill_col,
                        width=float(el.border_width),
                        fill_opacity=el.opacity,
                    )
                else:
                    radius = 0.45 if el.shape_kind == "pill" else (0.14 if el.shape_kind == "rounded" else None)
                    page.draw_rect(
                        rect,
                        color=border_col if el.border_width > 0 else None,
                        fill=fill_col,
                        width=float(el.border_width),
                        fill_opacity=el.opacity,
                        radius=radius,
                    )
                if el.label:
                    page.insert_textbox(
                        pymupdf.Rect(rect.x0 + 6, rect.y0 + rect.height * 0.35, rect.x1 - 6, rect.y1 - 6),
                        el.label,
                        fontsize=10.5,
                        fontname="hebo",
                        color=(0.12, 0.11, 0.29),
                        align=pymupdf.TEXT_ALIGN_CENTER,
                    )
            elif isinstance(el, ChartElement):
                _draw_chart_pdf(page, el)

    return doc.tobytes(deflate=True)
