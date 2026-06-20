"""Image-to-area mapping.

Associates extracted images with the area they belong to. Inspection images are
attributed by the area resolved on their source page; thermal images by the
area of the thermal finding that references them. Images that cannot be
attributed remain on their best-guess page area.
"""
from __future__ import annotations

from app.extraction.metadata import PdfDocument
from app.fusion.area_mapper import AreaMapper
from app.models.area import CanonicalAreaModel
from app.models.evidence import ExtractedImage
from app.services.logger import get_logger

log = get_logger("image_mapper")


class ImageMapper:
    """Attach extracted images to their canonical areas."""

    def __init__(self, area_mapper: AreaMapper | None = None) -> None:
        self.area_mapper = area_mapper or AreaMapper()

    def map_images(
        self,
        model: CanonicalAreaModel,
        inspection_doc: PdfDocument,
        thermal_doc: PdfDocument,
    ) -> None:
        """Mutate ``model`` in place, attaching images to areas."""
        # Index images by id for quick lookup.
        image_index: dict[str, ExtractedImage] = {}
        for img in inspection_doc.all_images + thermal_doc.all_images:
            image_index[img.image_id] = img

        # 1) Attach images referenced by inspection observations.
        for area in model.areas:
            referenced: set[str] = set()
            for obs in area.inspection_observations:
                referenced.update(obs.image_ids)
            for finding in area.thermal_findings:
                if finding.thermal_image_id:
                    referenced.add(finding.thermal_image_id)
                if finding.visual_image_id:
                    referenced.add(finding.visual_image_id)

            for image_id in referenced:
                img = image_index.get(image_id)
                if img is None:
                    continue
                attached = img.model_copy(update={"area": area.name})
                if attached.image_id not in area.image_ids:
                    area.images.append(attached)

        # 2) Page-based fallback for inspection images not yet attributed.
        self._attach_by_page(model, inspection_doc)

        total = sum(len(a.images) for a in model.areas)
        log.info(f"Mapped {total} image(s) across {len(model.areas)} area(s)")

    def _attach_by_page(self, model: CanonicalAreaModel, document: PdfDocument) -> None:
        # Build a page -> area map from observation source pages.
        page_area: dict[int, str] = {}
        for area in model.areas:
            for page in area.source_pages:
                page_area.setdefault(page, area.name)

        for page in document.pages:
            area_name = page_area.get(page.page)
            if not area_name:
                continue
            area = model.get_area(area_name)
            if area is None:
                continue
            for img in page.images:
                if img.image_id not in area.image_ids:
                    area.images.append(img.model_copy(update={"area": area.name}))
