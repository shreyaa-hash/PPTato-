"""Editable PowerPoint (.pptx) exporter built with python-pptx."""

from io import BytesIO

from pptx import Presentation as PptxPresentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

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
    load_image_bytes_sync,
    parse_hex_color,
    primary_font_name,
)

SLIDE_WIDTH_IN = 13.333
SLIDE_HEIGHT_IN = 7.5

ALIGN_MAP = {
    "left": PP_ALIGN.LEFT,
    "center": PP_ALIGN.CENTER,
    "right": PP_ALIGN.RIGHT,
}


def _rgb(hex_color: str | None, fallback: tuple[int, int, int]) -> RGBColor:
    r, g, b = parse_hex_color(hex_color, fallback)
    return RGBColor(r, g, b)


def _add_base_slide_content(
    pptx_slide: object,
    slide: PresentationSlide,
    theme: PresentationTheme,
) -> None:
    font_name = primary_font_name(theme.font_family)
    text_rgb = _rgb(theme.text_color, (15, 23, 42))
    muted_rgb = _rgb(theme.muted_color, (71, 85, 105))
    accent_tuple = parse_hex_color(theme.accent_color, (124, 58, 237))
    accent_rgb = RGBColor(*accent_tuple)
    soft_accent_rgb = RGBColor(*blend_with_white(accent_tuple, 0.86))

    is_hero = slide.layout == "title-hero"
    margin_x = Inches(0.8)
    content_w = Inches(SLIDE_WIDTH_IN - 1.6)

    # Slide type pill badge
    badge_w = Inches(1.8)
    badge_x = Inches((SLIDE_WIDTH_IN - 1.8) / 2) if is_hero else margin_x
    badge_y = Inches(1.5) if is_hero else Inches(0.45)
    badge = pptx_slide.shapes.add_shape(  # type: ignore[attr-defined]
        MSO_SHAPE.ROUNDED_RECTANGLE,
        badge_x,
        badge_y,
        badge_w,
        Inches(0.34),
    )
    badge.fill.solid()
    badge.fill.fore_color.rgb = soft_accent_rgb
    badge.line.fill.background()
    tf_badge = badge.text_frame
    tf_badge.word_wrap = False
    tf_badge.vertical_anchor = MSO_ANCHOR.MIDDLE
    p_badge = tf_badge.paragraphs[0]
    p_badge.alignment = PP_ALIGN.CENTER
    p_badge.text = slide.slide_type.upper()
    p_badge.font.name = font_name
    p_badge.font.size = Pt(10)
    p_badge.font.bold = True
    p_badge.font.color.rgb = accent_rgb

    # Title
    title_y = Inches(2.05) if is_hero else Inches(0.92)
    title_h = Inches(1.2) if is_hero else Inches(0.8)
    title_box = pptx_slide.shapes.add_textbox(margin_x, title_y, content_w, title_h)  # type: ignore[attr-defined]
    tf_title = title_box.text_frame
    tf_title.word_wrap = True
    p_title = tf_title.paragraphs[0]
    p_title.alignment = PP_ALIGN.CENTER if is_hero else PP_ALIGN.LEFT
    p_title.text = slide.title
    p_title.font.name = font_name
    p_title.font.size = Pt(38 if is_hero else 28)
    p_title.font.bold = True
    p_title.font.color.rgb = text_rgb

    cursor_y = 3.35 if is_hero else 1.75

    # Subtitle
    if slide.subtitle:
        sub_box = pptx_slide.shapes.add_textbox(
            margin_x, Inches(cursor_y), content_w, Inches(0.55)
        )  # type: ignore[attr-defined]
        tf_sub = sub_box.text_frame
        tf_sub.word_wrap = True
        p_sub = tf_sub.paragraphs[0]
        p_sub.alignment = PP_ALIGN.CENTER if is_hero else PP_ALIGN.LEFT
        p_sub.text = slide.subtitle
        p_sub.font.name = font_name
        p_sub.font.size = Pt(18 if is_hero else 15)
        p_sub.font.color.rgb = muted_rgb
        cursor_y += 0.6

    # Body content
    if slide.content:
        body_box = pptx_slide.shapes.add_textbox(
            margin_x, Inches(cursor_y), content_w, Inches(1.1)
        )  # type: ignore[attr-defined]
        tf_body = body_box.text_frame
        tf_body.word_wrap = True
        p_body = tf_body.paragraphs[0]
        p_body.alignment = PP_ALIGN.CENTER if is_hero else PP_ALIGN.LEFT
        p_body.text = slide.content
        p_body.font.name = font_name
        p_body.font.size = Pt(14)
        p_body.font.color.rgb = muted_rgb
        cursor_y += 1.05

    # Key points (for non-hero slides)
    if not is_hero and slide.key_points:
        if slide.layout in {"two-column", "summary-grid", "process-steps"}:
            cols = 3 if slide.layout == "process-steps" else 2
            gap = 0.25
            card_w = (SLIDE_WIDTH_IN - 1.6 - gap * (cols - 1)) / cols
            card_h = 1.15
            for idx, point in enumerate(slide.key_points[:6]):
                col = idx % cols
                row = idx // cols
                x = 0.8 + col * (card_w + gap)
                y = cursor_y + row * (card_h + 0.2)
                if y + card_h > SLIDE_HEIGHT_IN - 0.45:
                    break
                card = pptx_slide.shapes.add_shape(  # type: ignore[attr-defined]
                    MSO_SHAPE.ROUNDED_RECTANGLE,
                    Inches(x),
                    Inches(y),
                    Inches(card_w),
                    Inches(card_h),
                )
                card.fill.solid()
                card.fill.fore_color.rgb = soft_accent_rgb
                card.line.color.rgb = accent_rgb
                card.line.width = Pt(0.75)
                tf_card = card.text_frame
                tf_card.word_wrap = True
                tf_card.vertical_anchor = MSO_ANCHOR.MIDDLE
                p_card = tf_card.paragraphs[0]
                prefix = f"{idx + 1}. " if slide.layout == "process-steps" else "• "
                p_card.text = f"{prefix}{point}"
                p_card.font.name = font_name
                p_card.font.size = Pt(13)
                p_card.font.color.rgb = text_rgb
        else:
            bullets_box = pptx_slide.shapes.add_textbox(  # type: ignore[attr-defined]
                margin_x,
                Inches(cursor_y),
                content_w,
                Inches(max(1.2, SLIDE_HEIGHT_IN - cursor_y - 0.6)),
            )
            tf_bullets = bullets_box.text_frame
            tf_bullets.word_wrap = True
            for idx, point in enumerate(slide.key_points):
                p_pt = tf_bullets.paragraphs[0] if idx == 0 else tf_bullets.add_paragraph()
                p_pt.text = f"•  {point}"
                p_pt.space_after = Pt(10)
                p_pt.font.name = font_name
                p_pt.font.size = Pt(15)
                p_pt.font.color.rgb = text_rgb


def _add_text_element(pptx_slide: object, el: TextElement) -> None:
    left = Inches((el.x / 100.0) * SLIDE_WIDTH_IN)
    top = Inches((el.y / 100.0) * SLIDE_HEIGHT_IN)
    width = Inches((el.width / 100.0) * SLIDE_WIDTH_IN)
    height = Inches((el.height / 100.0) * SLIDE_HEIGHT_IN)

    tb = pptx_slide.shapes.add_textbox(left, top, width, height)  # type: ignore[attr-defined]
    tf = tb.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.alignment = ALIGN_MAP.get(el.align, PP_ALIGN.LEFT)
    p.text = el.text
    p.font.name = primary_font_name(el.font_family)
    p.font.size = Pt(max(10, int(el.font_size * 0.85)))
    p.font.bold = el.bold
    p.font.italic = el.italic
    p.font.underline = el.underline
    p.font.color.rgb = _rgb(el.color, (15, 23, 42))


def _add_image_element(pptx_slide: object, el: ImageElement) -> None:
    left = Inches((el.x / 100.0) * SLIDE_WIDTH_IN)
    top = Inches((el.y / 100.0) * SLIDE_HEIGHT_IN)
    width = Inches((el.width / 100.0) * SLIDE_WIDTH_IN)
    height = Inches((el.height / 100.0) * SLIDE_HEIGHT_IN)

    img_bytes = load_image_bytes_sync(el.src)
    if img_bytes is None:
        fallback = pptx_slide.shapes.add_shape(  # type: ignore[attr-defined]
            MSO_SHAPE.ROUNDED_RECTANGLE, left, top, width, height
        )
        fallback.fill.solid()
        fallback.fill.fore_color.rgb = RGBColor(241, 245, 249)
        fallback.line.color.rgb = RGBColor(148, 163, 184)
        fallback.text_frame.paragraphs[0].text = f"[Image: {el.alt}]"
        return

    pptx_slide.shapes.add_picture(BytesIO(img_bytes), left, top, width=width, height=height)  # type: ignore[attr-defined]


def _add_shape_element(pptx_slide: object, el: ShapeElement) -> None:
    left = Inches((el.x / 100.0) * SLIDE_WIDTH_IN)
    top = Inches((el.y / 100.0) * SLIDE_HEIGHT_IN)
    width = Inches((el.width / 100.0) * SLIDE_WIDTH_IN)
    height = Inches((el.height / 100.0) * SLIDE_HEIGHT_IN)

    shape_map = {
        "rectangle": MSO_SHAPE.RECTANGLE,
        "rounded": MSO_SHAPE.ROUNDED_RECTANGLE,
        "circle": MSO_SHAPE.OVAL,
        "pill": MSO_SHAPE.ROUNDED_RECTANGLE,
    }
    shape = pptx_slide.shapes.add_shape(  # type: ignore[attr-defined]
        shape_map.get(el.shape_kind, MSO_SHAPE.ROUNDED_RECTANGLE),
        left,
        top,
        width,
        height,
    )
    shape.fill.solid()
    shape.fill.fore_color.rgb = _rgb(el.fill_color, (237, 233, 254))
    if el.border_width > 0:
        shape.line.color.rgb = _rgb(el.border_color, (124, 58, 237))
        shape.line.width = Pt(el.border_width)
    else:
        shape.line.fill.background()

    if el.label:
        tf = shape.text_frame
        tf.word_wrap = True
        tf.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = tf.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER
        p.text = el.label
        p.font.size = Pt(13)
        p.font.bold = True
        p.font.color.rgb = RGBColor(30, 27, 75)


def _add_chart_element(pptx_slide: object, el: ChartElement) -> None:
    left = Inches((el.x / 100.0) * SLIDE_WIDTH_IN)
    top = Inches((el.y / 100.0) * SLIDE_HEIGHT_IN)
    width = Inches((el.width / 100.0) * SLIDE_WIDTH_IN)
    height = Inches((el.height / 100.0) * SLIDE_HEIGHT_IN)

    points = el.data or []
    if not points:
        return

    chart_data = CategoryChartData()
    chart_data.categories = [pt.label for pt in points]
    chart_data.add_series(el.title or "Series 1", [pt.value for pt in points])

    chart_type_map = {
        "bar": XL_CHART_TYPE.COLUMN_CLUSTERED,
        "line": XL_CHART_TYPE.LINE_MARKERS,
        "pie": XL_CHART_TYPE.PIE,
    }
    chart_frame = pptx_slide.shapes.add_chart(  # type: ignore[attr-defined]
        chart_type_map.get(el.chart_type, XL_CHART_TYPE.COLUMN_CLUSTERED),
        left,
        top,
        width,
        height,
        chart_data,
    )
    chart = chart_frame.chart
    chart.has_title = bool(el.title)
    if el.title:
        chart.chart_title.text_frame.text = el.title
    chart.has_legend = el.chart_type == "pie"


def export_presentation_to_pptx(presentation: PresentationResponse) -> bytes:
    """Render a validated PresentationResponse into an editable 16:9 PPTX byte stream."""
    prs = PptxPresentation()
    prs.slide_width = Inches(SLIDE_WIDTH_IN)
    prs.slide_height = Inches(SLIDE_HEIGHT_IN)
    blank_layout = prs.slide_layouts[6]

    theme = presentation.theme
    for slide in sorted(presentation.slides, key=lambda s: s.slide_number):
        pptx_slide = prs.slides.add_slide(blank_layout)

        bg_fill = pptx_slide.background.fill
        bg_fill.solid()
        bg_fill.fore_color.rgb = _rgb(
            slide.background_color or theme.background_color,
            (255, 255, 255),
        )

        _add_base_slide_content(pptx_slide, slide, theme)

        for element in slide.elements:
            if isinstance(element, TextElement):
                _add_text_element(pptx_slide, element)
            elif isinstance(element, ImageElement):
                _add_image_element(pptx_slide, element)
            elif isinstance(element, ShapeElement):
                _add_shape_element(pptx_slide, element)
            elif isinstance(element, ChartElement):
                _add_chart_element(pptx_slide, element)

    output = BytesIO()
    prs.save(output)
    return output.getvalue()
