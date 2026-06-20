"""Per-page text extraction with OCR fallback.

For each page we take the embedded text layer. When that is too sparse (scanned
or image-only pages) and OCR is enabled, we render the page to a pixmap and OCR
it. This keeps the extraction robust across heterogeneous report formats.
"""
from __future__ import annotations

from typing import TYPE_CHECKING

from app.config import settings
from app.extraction.ocr import OcrEngine
from app.services.logger import get_logger

if TYPE_CHECKING:  # pragma: no cover
    import fitz

log = get_logger("text_extractor")


class TextExtractor:
    """Extract text from PDF pages, falling back to OCR when needed."""

    def __init__(self, ocr: OcrEngine | None = None) -> None:
        self.ocr = ocr or OcrEngine()

    def extract_page_text(self, doc: "fitz.Document", page_index: int) -> tuple[str, bool]:
        """Return ``(text, used_ocr)`` for a 0-based page index."""
        page = doc[page_index]
        text = (page.get_text("text") or "").strip()

        if len(text) >= settings.ocr_min_text_chars or not self.ocr.available():
            return text, False

        # Sparse text -> attempt OCR on a rendered pixmap.
        log.debug(f"Page {page_index + 1} sparse ({len(text)} chars); attempting OCR")
        try:
            pix = page.get_pixmap(dpi=200)
            ocr_text = self.ocr.image_to_text(pix.tobytes("png"))
        except Exception as exc:  # noqa: BLE001
            log.warning(f"OCR render failed on page {page_index + 1}: {exc}")
            return text, False

        if len(ocr_text) > len(text):
            return ocr_text, True
        return text, False
