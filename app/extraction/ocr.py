"""OCR fallback using Tesseract via ``pytesseract``.

OCR is only invoked when a page yields too little embedded text (scanned pages /
image-only PDFs). Tesseract is an optional system dependency; if unavailable the
engine degrades gracefully and returns empty text rather than crashing.
"""
from __future__ import annotations

from io import BytesIO

from app.config import settings
from app.core.exceptions import OCRError
from app.services.logger import get_logger

log = get_logger("ocr")


class OcrEngine:
    """Thin wrapper around pytesseract with lazy, defensive imports."""

    def __init__(self) -> None:
        self.enabled = settings.ocr_enabled
        self._pytesseract = None
        self._Image = None
        if self.enabled:
            self._init_backend()

    def _init_backend(self) -> None:
        try:
            import pytesseract
            from PIL import Image
        except ImportError as exc:  # pragma: no cover - optional dependency
            log.warning(f"OCR disabled (missing dependency): {exc}")
            self.enabled = False
            return
        if settings.tesseract_cmd:
            pytesseract.pytesseract.tesseract_cmd = settings.tesseract_cmd
        self._pytesseract = pytesseract
        self._Image = Image

    def available(self) -> bool:
        return self.enabled and self._pytesseract is not None

    def image_to_text(self, image_bytes: bytes) -> str:
        """Run OCR on raw image bytes; return extracted text (possibly empty)."""
        if not self.available():
            return ""
        try:
            image = self._Image.open(BytesIO(image_bytes))
            return self._pytesseract.image_to_string(image).strip()
        except Exception as exc:  # noqa: BLE001 - OCR backend raises broadly
            log.warning(f"OCR failed: {exc}")
            raise OCRError(f"OCR processing failed: {exc}") from exc
