"""Embedded image extraction from PDFs using PyMuPDF.

Every raster image embedded in a page is extracted, content-hashed for a stable
id, persisted via the storage service and returned with full provenance (page,
type). Area association happens later in the fusion layer.
"""
from __future__ import annotations

from typing import TYPE_CHECKING

from app.models.evidence import ExtractedImage, ImageType, SourceType
from app.services.logger import get_logger
from app.services.storage import LocalStorage
from app.utils.hashing import sha1_bytes

if TYPE_CHECKING:  # pragma: no cover
    import fitz

log = get_logger("image_extractor")


class ImageExtractor:
    """Extract and persist embedded images from a PyMuPDF document."""

    def __init__(self, storage: LocalStorage, source: SourceType) -> None:
        self.storage = storage
        self.source = source
        self.image_type = (
            ImageType.THERMAL if source == SourceType.THERMAL else ImageType.INSPECTION
        )
        # Content digests already persisted in this run, so identical images that
        # repeat across many pages (common in thermal exports) are written once.
        self._written_digests: dict[str, str] = {}

    def extract_page_images(self, doc: "fitz.Document", page_index: int) -> list[ExtractedImage]:
        """Extract all images on a single 0-based page index."""
        page = doc[page_index]
        page_number = page_index + 1
        results: list[ExtractedImage] = []
        seen_xrefs: set[int] = set()

        for img_info in page.get_images(full=True):
            xref = img_info[0]
            if xref in seen_xrefs:
                continue
            seen_xrefs.add(xref)
            try:
                base = doc.extract_image(xref)
            except Exception as exc:  # noqa: BLE001
                log.warning(f"Failed to extract image xref={xref} page={page_number}: {exc}")
                continue

            data = base.get("image")
            ext = base.get("ext", "png")
            if not data:
                continue

            digest = sha1_bytes(data)
            image_id = f"{self.source.value}_p{page_number}_{digest}"
            filename = f"{image_id}.{ext}"

            # Reuse an already-written file when the exact bytes repeat, avoiding
            # thousands of redundant disk writes on image-heavy PDFs.
            cached_rel = self._written_digests.get(digest)
            if cached_rel is not None:
                rel_path = cached_rel
            else:
                if self.source == SourceType.THERMAL:
                    stored = self.storage.save_thermal_image(filename, data)
                else:
                    stored = self.storage.save_inspection_image(filename, data)
                rel_path = self.storage.rel(stored)
                self._written_digests[digest] = rel_path

            results.append(
                ExtractedImage(
                    image_id=image_id,
                    image_path=rel_path,
                    image_type=self.image_type,
                    page=page_number,
                )
            )

        if results:
            log.debug(f"Extracted {len(results)} image(s) from page {page_number}")
        return results
