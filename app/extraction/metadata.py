"""Lightweight containers describing parsed PDF content.

These are plain dataclasses (not Pydantic) because they are produced internally
by the extraction layer and never cross the API boundary directly.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from app.models.evidence import ExtractedImage, SourceType


@dataclass
class PageMetadata:
    """Text + image references for a single PDF page."""

    page: int
    text: str
    images: list[ExtractedImage] = field(default_factory=list)
    used_ocr: bool = False

    @property
    def char_count(self) -> int:
        return len(self.text.strip())


@dataclass
class PdfDocument:
    """The fully-parsed representation of one source PDF."""

    source: SourceType
    filename: str
    pages: list[PageMetadata] = field(default_factory=list)

    @property
    def full_text(self) -> str:
        return "\n\n".join(f"[Page {p.page}]\n{p.text}" for p in self.pages)

    @property
    def all_images(self) -> list[ExtractedImage]:
        images: list[ExtractedImage] = []
        for page in self.pages:
            images.extend(page.images)
        return images

    @property
    def page_count(self) -> int:
        return len(self.pages)
