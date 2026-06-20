"""Top-level PDF parser orchestrating text + image extraction.

Opens a PDF with PyMuPDF and produces a :class:`PdfDocument` containing
per-page text (with OCR fallback) and all extracted, persisted images.
"""
from __future__ import annotations

from app.core.exceptions import ExtractionError
from app.core.security import looks_like_pdf
from app.extraction.image_extractor import ImageExtractor
from app.extraction.metadata import PageMetadata, PdfDocument
from app.extraction.ocr import OcrEngine
from app.extraction.text_extractor import TextExtractor
from app.models.evidence import SourceType
from app.services.logger import get_logger
from app.services.storage import LocalStorage

log = get_logger("pdf_parser")


class PdfParser:
    """Parse a PDF into normalized text + image evidence."""

    def __init__(self, storage: LocalStorage, ocr: OcrEngine | None = None) -> None:
        self.storage = storage
        self.text_extractor = TextExtractor(ocr=ocr)

    def parse(self, *, data: bytes, filename: str, source: SourceType) -> PdfDocument:
        """Parse ``data`` (raw PDF bytes) into a :class:`PdfDocument`."""
        if not looks_like_pdf(data[:5]):
            raise ExtractionError(f"{filename!r} is not a valid PDF (bad header).")

        try:
            import fitz  # PyMuPDF
        except ImportError as exc:  # pragma: no cover - hard dependency
            raise ExtractionError(f"PyMuPDF (fitz) is not installed: {exc}") from exc

        image_extractor = ImageExtractor(self.storage, source)

        try:
            doc = fitz.open(stream=data, filetype="pdf")
        except Exception as exc:  # noqa: BLE001
            raise ExtractionError(f"Could not open PDF {filename!r}: {exc}") from exc

        document = PdfDocument(source=source, filename=filename)
        try:
            for page_index in range(doc.page_count):
                text, used_ocr = self.text_extractor.extract_page_text(doc, page_index)
                images = image_extractor.extract_page_images(doc, page_index)
                document.pages.append(
                    PageMetadata(
                        page=page_index + 1,
                        text=text,
                        images=images,
                        used_ocr=used_ocr,
                    )
                )
        finally:
            doc.close()

        log.info(
            f"Parsed {filename!r}: {document.page_count} pages, "
            f"{len(document.all_images)} images, source={source.value}"
        )

        # Persist the raw extracted text for traceability.
        self.storage.save_text(f"{source.value}_{filename}.txt", document.full_text)
        return document
