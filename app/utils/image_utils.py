"""Image helpers: format normalisation and base64 embedding for HTML reports."""
from __future__ import annotations

import base64
import mimetypes
from pathlib import Path


def guess_mime(path: str | Path) -> str:
    """Best-effort MIME type for an image path."""
    mime, _ = mimetypes.guess_type(str(path))
    return mime or "image/png"


def to_data_uri(path: str | Path) -> str | None:
    """Return a base64 ``data:`` URI for ``path`` so images embed in standalone HTML.

    Returns ``None`` if the file cannot be read.
    """
    p = Path(path)
    if not p.is_file():
        return None
    mime = guess_mime(p)
    encoded = base64.b64encode(p.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{encoded}"


def is_probably_image(filename: str) -> bool:
    """Heuristic check for common raster image extensions."""
    return filename.lower().endswith(
        (".png", ".jpg", ".jpeg", ".bmp", ".gif", ".tiff", ".webp")
    )
