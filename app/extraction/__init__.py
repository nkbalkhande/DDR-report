"""Deterministic PDF text/image extraction layer.

This layer is intentionally AI-free: extraction, image handling and OCR fallback
are all done in code so the downstream evidence is reproducible and auditable.
"""
from app.extraction.image_extractor import ImageExtractor
from app.extraction.metadata import PageMetadata, PdfDocument
from app.extraction.ocr import OcrEngine
from app.extraction.pdf_parser import PdfParser
from app.extraction.text_extractor import TextExtractor

__all__ = [
    "ImageExtractor",
    "PageMetadata",
    "PdfDocument",
    "OcrEngine",
    "PdfParser",
    "TextExtractor",
]
