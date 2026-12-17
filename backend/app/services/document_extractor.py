"""Upload validation and structured text extraction for PDF, DOCX, and PPTX files."""

import hashlib
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path
from typing import Literal

import docx
import pptx
import pymupdf

DocumentType = Literal["pdf", "docx", "pptx"]

ALLOWED_MIME_BY_EXT: dict[str, set[str]] = {
    "pdf": {"application/pdf"},
    "docx": {
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    },
    "pptx": {
        "application/vnd.openxmlformats-officedocument.presentationml.presentation",
    },
}

CANONICAL_MIME_BY_EXT: dict[str, str] = {
    "pdf": "application/pdf",
    "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "pptx": "application/vnd.openxmlformats-officedocument.presentationml.presentation",
}

GENERIC_BROWSER_MIMES = {"", "application/octet-stream"}


class DocumentValidationError(ValueError):
    """Raised when an uploaded file fails extension, MIME, size, or magic-byte checks."""

    def __init__(self, message: str, status_code: int = 400) -> None:
        super().__init__(message)
        self.status_code = status_code


class CorruptedDocumentError(ValueError):
    """Raised when a document cannot be parsed due to corruption or invalid structure."""


@dataclass(frozen=True)
class ValidatedUpload:
    """Validated file metadata ready for storage and extraction."""

    original_filename: str
    file_type: DocumentType
    mime_type: str
    content: bytes


@dataclass(frozen=True)
class ExtractionResult:
    """Structured extraction output separated from API route handling."""

    status: Literal["completed", "empty"]
    text: str
    page_count: int | None = None
    slide_count: int | None = None
    char_count: int = 0
    truncated: bool = False
    message: str | None = None


def validate_upload_file(
    *,
    filename: str | None,
    content_type: str | None,
    content: bytes,
    max_size_bytes: int,
) -> ValidatedUpload:
    """Validate uploaded filename, extension, MIME type, size, and magic header."""
    if not filename:
        raise DocumentValidationError("A filename is required.", status_code=400)

    safe_name = Path(filename).name.strip()
    if not safe_name:
        raise DocumentValidationError("Invalid filename.", status_code=400)

    ext = Path(safe_name).suffix.lower().lstrip(".")
    if ext not in ALLOWED_MIME_BY_EXT:
        raise DocumentValidationError(
            "Unsupported file type. Only PDF (.pdf), Word (.docx), and PowerPoint (.pptx) files are allowed.",
            status_code=415,
        )

    if len(content) == 0:
        raise DocumentValidationError("Uploaded file is empty (0 bytes).", status_code=400)

    if len(content) > max_size_bytes:
        max_mb = max_size_bytes // (1024 * 1024)
        raise DocumentValidationError(
            f"File exceeds the maximum upload size limit of {max_mb} MB.",
            status_code=413,
        )

    normalized_mime = (content_type or "").split(";")[0].strip().lower()
    allowed_mimes = ALLOWED_MIME_BY_EXT[ext]
    if normalized_mime not in allowed_mimes and normalized_mime not in GENERIC_BROWSER_MIMES:
        raise DocumentValidationError(
            f"Invalid MIME type '{normalized_mime}' for .{ext} file.",
            status_code=415,
        )

    # Verify binary file signature to prevent renamed executables or spoofing.
    if ext == "pdf" and not content.startswith(b"%PDF-"):
        raise DocumentValidationError(
            "File content does not match a valid PDF header.",
            status_code=422,
        )
    if ext in {"docx", "pptx"} and not content.startswith(b"PK\x03\x04"):
        raise DocumentValidationError(
            f"File content does not match a valid .{ext} archive.",
            status_code=422,
        )

    return ValidatedUpload(
        original_filename=safe_name,
        file_type=ext,  # type: ignore[arg-type]
        mime_type=CANONICAL_MIME_BY_EXT[ext],
        content=content,
    )


def _finalize_text(
    chunks: list[str],
    *,
    max_chars: int,
    page_count: int | None = None,
    slide_count: int | None = None,
) -> ExtractionResult:
    combined = "\n\n".join(part for part in chunks if part.strip()).strip()
    if not combined:
        return ExtractionResult(
            status="empty",
            text="",
            page_count=page_count,
            slide_count=slide_count,
            char_count=0,
            truncated=False,
            message="No extractable text was found in this document.",
        )

    truncated = len(combined) > max_chars
    final_text = combined[:max_chars].rstrip() if truncated else combined
    message = (
        f"Extracted text truncated to {max_chars:,} characters."
        if truncated
        else "Text extracted successfully."
    )
    return ExtractionResult(
        status="completed",
        text=final_text,
        page_count=page_count,
        slide_count=slide_count,
        char_count=len(final_text),
        truncated=truncated,
        message=message,
    )


def _extract_pdf(content: bytes, max_chars: int) -> ExtractionResult:
    try:
        with pymupdf.open(stream=content, filetype="pdf") as pdf_doc:
            page_count = len(pdf_doc)
            chunks: list[str] = []
            for idx, page in enumerate(pdf_doc, start=1):
                page_text = (page.get_text("text") or "").strip()
                if page_text:
                    chunks.append(f"--- Page {idx} ---\n{page_text}")
    except Exception as exc:
        raise CorruptedDocumentError("Unable to parse PDF file. It may be corrupted or encrypted.") from exc

    return _finalize_text(chunks, max_chars=max_chars, page_count=page_count)


def _extract_docx(content: bytes, max_chars: int) -> ExtractionResult:
    try:
        document = docx.Document(BytesIO(content))
        chunks: list[str] = []
        for para in document.paragraphs:
            text = para.text.strip()
            if not text:
                continue
            style_name = (para.style.name if para.style else "") or ""
            if style_name.startswith("Heading 1"):
                chunks.append(f"# {text}")
            elif style_name.startswith("Heading 2"):
                chunks.append(f"## {text}")
            elif style_name.startswith("Heading"):
                chunks.append(f"### {text}")
            else:
                chunks.append(text)

        for table in document.tables:
            rows_text: list[str] = []
            for row in table.rows:
                cells = [cell.text.strip().replace("\n", " ") for cell in row.cells]
                if any(cells):
                    rows_text.append(" | ".join(cells))
            if rows_text:
                chunks.append("\n".join(rows_text))
    except Exception as exc:
        raise CorruptedDocumentError("Unable to parse DOCX file. It may be corrupted.") from exc

    return _finalize_text(chunks, max_chars=max_chars)


def _extract_pptx(content: bytes, max_chars: int) -> ExtractionResult:
    try:
        presentation = pptx.Presentation(BytesIO(content))
        slide_count = len(presentation.slides)
        chunks: list[str] = []

        for idx, slide in enumerate(presentation.slides, start=1):
            slide_lines: list[str] = []
            title_shape = slide.shapes.title
            title_text = title_shape.text.strip() if title_shape and title_shape.has_text_frame else ""
            if title_text:
                slide_lines.append(f"Title: {title_text}")

            for shape in slide.shapes:
                if shape == title_shape:
                    continue
                if shape.has_text_frame:
                    for paragraph in shape.text_frame.paragraphs:
                        p_text = paragraph.text.strip()
                        if p_text:
                            slide_lines.append(p_text)
                elif shape.has_table:
                    for row in shape.table.rows:
                        cells = [cell.text.strip().replace("\n", " ") for cell in row.cells]
                        if any(cells):
                            slide_lines.append(" | ".join(cells))

            if slide_lines:
                chunks.append(f"--- Slide {idx} ---\n" + "\n".join(slide_lines))
    except Exception as exc:
        raise CorruptedDocumentError("Unable to parse PPTX file. It may be corrupted.") from exc

    return _finalize_text(chunks, max_chars=max_chars, slide_count=slide_count)


def compute_text_sha256(text: str) -> str:
    """Compute a deterministic SHA-256 hex digest from extracted text."""
    normalized = text.strip().encode("utf-8")
    return hashlib.sha256(normalized).hexdigest()


def extract_document_text(
    *,
    file_type: DocumentType,
    content: bytes,
    max_chars: int,
) -> ExtractionResult:
    """Extract structured text from validated PDF, DOCX, or PPTX bytes."""
    if file_type == "pdf":
        return _extract_pdf(content, max_chars)
    if file_type == "docx":
        return _extract_docx(content, max_chars)
    if file_type == "pptx":
        return _extract_pptx(content, max_chars)
    raise DocumentValidationError("Unsupported document type.", status_code=415)
