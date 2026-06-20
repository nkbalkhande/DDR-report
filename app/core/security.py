"""Lightweight security helpers for file uploads.

These are deterministic, dependency-free guards executed before any user-supplied
PDF touches the extraction layer. They mitigate path traversal and oversized /
mistyped uploads (a subset of OWASP A03/A05 concerns).
"""
from __future__ import annotations

import re
from pathlib import PurePosixPath

from app.core.exceptions import DDRError

# 50 MB hard cap per uploaded PDF.
MAX_UPLOAD_BYTES = 50 * 1024 * 1024
ALLOWED_PDF_CONTENT_TYPES = {"application/pdf", "application/x-pdf", "application/octet-stream"}
_SAFE_NAME_RE = re.compile(r"[^A-Za-z0-9._-]+")


class UploadValidationError(DDRError):
    status_code = 400
    code = "upload_validation_error"


def sanitize_filename(filename: str) -> str:
    """Return a filesystem-safe basename, stripping any directory components.

    Prevents path traversal (``../``) and exotic characters by reducing the
    name to its basename and whitelisting characters.
    """
    base = PurePosixPath(filename.replace("\\", "/")).name
    safe = _SAFE_NAME_RE.sub("_", base).strip("._") or "upload"
    return safe


def validate_pdf_upload(filename: str, content_type: str | None, size: int) -> None:
    """Validate an uploaded PDF's name, declared content type and size."""
    if size <= 0:
        raise UploadValidationError("Uploaded file is empty.")
    if size > MAX_UPLOAD_BYTES:
        raise UploadValidationError(
            f"File exceeds maximum size of {MAX_UPLOAD_BYTES // (1024 * 1024)} MB."
        )
    if not filename.lower().endswith(".pdf"):
        raise UploadValidationError("Only .pdf files are accepted.")
    if content_type and content_type.lower() not in ALLOWED_PDF_CONTENT_TYPES:
        raise UploadValidationError(f"Unsupported content type: {content_type!r}.")


def looks_like_pdf(header: bytes) -> bool:
    """Return True if the byte header carries the ``%PDF-`` magic number."""
    return header[:5] == b"%PDF-"
