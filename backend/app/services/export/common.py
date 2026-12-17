"""Shared helpers for PPTX and PDF presentation exporters."""

import base64
import re
from io import BytesIO
from urllib.parse import urlparse

import httpx
from PIL import Image, UnidentifiedImageError

MAX_REMOTE_IMAGE_BYTES = 5 * 1024 * 1024


def sanitize_export_filename(title: str, extension: str) -> str:
    """Build a safe ASCII download filename from a presentation or deliverable title."""
    ext = extension.lower().lstrip(".")
    normalized = (title or "").replace("\u2014", "-").replace("\u2013", "-")
    ascii_only = normalized.encode("ascii", "ignore").decode("ascii")
    cleaned = re.sub(r'[<>:"/\\|?*\x00-\x1f]+', "", ascii_only).strip()
    cleaned = re.sub(r"\s+", "_", cleaned)
    cleaned = cleaned.strip("._-")[:80]
    base = cleaned or "PPTato_Presentation"
    return f"{base}.{ext}"


def parse_hex_color(
    value: str | None,
    fallback: tuple[int, int, int] = (15, 23, 42),
) -> tuple[int, int, int]:
    """Parse #RRGGBB or #RGB hex colors into an (R, G, B) 0-255 tuple."""
    if not value:
        return fallback
    hex_str = value.strip().lstrip("#")
    if len(hex_str) == 3:
        hex_str = "".join(ch * 2 for ch in hex_str)
    if len(hex_str) != 6:
        return fallback
    try:
        return (
            int(hex_str[0:2], 16),
            int(hex_str[2:4], 16),
            int(hex_str[4:6], 16),
        )
    except ValueError:
        return fallback


def hex_to_pdf_rgb(
    value: str | None,
    fallback: tuple[float, float, float] = (0.06, 0.09, 0.16),
) -> tuple[float, float, float]:
    """Convert #RRGGBB hex color into normalized (0.0-1.0) RGB tuple for PyMuPDF."""
    r, g, b = parse_hex_color(
        value,
        (int(fallback[0] * 255), int(fallback[1] * 255), int(fallback[2] * 255)),
    )
    return (r / 255.0, g / 255.0, b / 255.0)


def blend_with_white(rgb: tuple[int, int, int], factor: float = 0.88) -> tuple[int, int, int]:
    """Lighten an RGB tuple toward white for subtle card/badge fills."""
    return (
        int(rgb[0] + (255 - rgb[0]) * factor),
        int(rgb[1] + (255 - rgb[1]) * factor),
        int(rgb[2] + (255 - rgb[2]) * factor),
    )


def primary_font_name(font_family: str | None) -> str:
    """Extract the primary font name from a CSS font-family stack."""
    if not font_family:
        return "Arial"
    first = font_family.split(",")[0].strip().strip('"').strip("'")
    if first.lower() in {"system-ui", "-apple-system", "sans-serif", "ui-sans-serif"}:
        return "Arial"
    if first.lower() in {"serif"}:
        return "Georgia"
    if first.lower() in {"ui-monospace", "monospace"}:
        return "Consolas"
    return first or "Arial"


def _normalize_image_bytes(raw_bytes: bytes) -> bytes | None:
    """Validate and normalize raster image bytes to PNG/JPEG compatible with PPTX and PDF."""
    try:
        with Image.open(BytesIO(raw_bytes)) as img:
            fmt = (img.format or "").upper()
            if fmt in {"PNG", "JPEG", "JPG"}:
                return raw_bytes
            converted = img.convert("RGBA" if "A" in img.getbands() else "RGB")
            out = BytesIO()
            converted.save(out, format="PNG")
            return out.getvalue()
    except (UnidentifiedImageError, OSError, ValueError):
        return None


def load_image_bytes_sync(src: str) -> bytes | None:
    """Load and validate image bytes from a data URI or public http(s) URL."""
    trimmed = src.strip()
    if trimmed.startswith("data:image/"):
        header, _, b64_data = trimmed.partition(",")
        if ";base64" not in header or not b64_data:
            return None
        try:
            raw = base64.b64decode(b64_data, validate=True)
        except ValueError:
            return None
        return _normalize_image_bytes(raw)

    parsed = urlparse(trimmed)
    if parsed.scheme in {"http", "https"} and parsed.netloc:
        try:
            with httpx.Client(timeout=8.0, follow_redirects=True) as client:
                resp = client.get(trimmed)
                if resp.status_code != 200 or len(resp.content) > MAX_REMOTE_IMAGE_BYTES:
                    return None
                return _normalize_image_bytes(resp.content)
        except httpx.HTTPError:
            return None

    return None
