"""Evidence fusion engine — builds the canonical, room-centric model.

This is the single integration point that:
  1. normalizes & dedupes inspection + thermal findings,
  2. groups them by canonical area,
  3. attaches images (via :class:`ImageMapper`),
  4. detects conflicts (via :class:`ConflictDetector`),
  5. records explicitly-missing information.

The resulting :class:`CanonicalAreaModel` is the sole input to the LLM layer.
"""
from __future__ import annotations

from app.extraction.metadata import PdfDocument
from app.fusion.area_mapper import AreaMapper
from app.fusion.conflict_detector import ConflictDetector
from app.fusion.deduplicator import Deduplicator
from app.fusion.image_mapper import ImageMapper
from app.models.area import CanonicalAreaModel
from app.models.observation import InspectionObservation
from app.models.thermal import ThermalFinding
from app.services.logger import get_logger
from app.utils.constants import DEFAULT_AREA_ORDER, NOT_AVAILABLE

log = get_logger("fusion")

# Property-level facts we expect in a complete report. Anything absent is flagged
# as missing rather than invented.
EXPECTED_PROPERTY_FACTS = ["Property age", "Construction type", "Date of inspection"]


class EvidenceFusionEngine:
    """Fuse normalized findings into a canonical area model."""

    def __init__(
        self,
        area_mapper: AreaMapper | None = None,
        deduplicator: Deduplicator | None = None,
        conflict_detector: ConflictDetector | None = None,
        image_mapper: ImageMapper | None = None,
    ) -> None:
        self.area_mapper = area_mapper or AreaMapper()
        self.deduplicator = deduplicator or Deduplicator()
        self.conflict_detector = conflict_detector or ConflictDetector()
        self.image_mapper = image_mapper or ImageMapper(self.area_mapper)

    def fuse(
        self,
        *,
        inspection_observations: list[InspectionObservation],
        thermal_findings: list[ThermalFinding],
        inspection_doc: PdfDocument,
        thermal_doc: PdfDocument,
    ) -> CanonicalAreaModel:
        model = CanonicalAreaModel()

        # 1) Normalize area names to canonical form.
        for obs in inspection_observations:
            obs.area = self.area_mapper.normalize(obs.area)
        for finding in thermal_findings:
            finding.area = self.area_mapper.normalize(finding.area)

        # 2) Deduplicate within each source.
        inspection_observations = self.deduplicator.dedupe_inspection(inspection_observations)
        thermal_findings = self.deduplicator.dedupe_thermal(thermal_findings)

        # 3) Group into areas.
        for obs in inspection_observations:
            if obs.area == "Unassigned":
                model.unassigned_observations.append(obs)
                continue
            area = model.upsert_area(obs.area)
            area.inspection_observations.append(obs)
            area.add_source_page(obs.source.page)

        for finding in thermal_findings:
            if finding.area == "Unassigned":
                model.unassigned_thermal.append(finding)
                continue
            area = model.upsert_area(finding.area)
            area.thermal_findings.append(finding)
            area.add_source_page(finding.source.page)

        # 4) Attach images to areas.
        self.image_mapper.map_images(model, inspection_doc, thermal_doc)

        # 5) Detect conflicts per area.
        for area in model.areas:
            area.conflicts = self.conflict_detector.detect(area)

        # 6) Record missing property-level info (explicit, never invented).
        model.missing_information = self._detect_missing(inspection_doc, thermal_doc)

        # 7) Order areas consistently for the report.
        model.areas.sort(key=self._area_sort_key)

        log.info(
            f"Fusion complete: {len(model.areas)} area(s), "
            f"{len(model.missing_information)} missing field(s)"
        )
        return model

    @staticmethod
    def _area_sort_key(area) -> tuple[int, str]:
        try:
            return (DEFAULT_AREA_ORDER.index(area.name), area.name)
        except ValueError:
            return (len(DEFAULT_AREA_ORDER), area.name)

    @staticmethod
    def _detect_missing(inspection_doc: PdfDocument, thermal_doc: PdfDocument) -> list[str]:
        corpus = (inspection_doc.full_text + " " + thermal_doc.full_text).casefold()
        missing: list[str] = []
        probes = {
            "Property age": ["property age", "age of property", "year built", "built in"],
            "Construction type": ["construction type", "rcc", "load bearing", "structure type"],
            "Date of inspection": ["date of inspection", "inspection date", "inspected on"],
        }
        for fact, terms in probes.items():
            if not any(term in corpus for term in terms):
                missing.append(f"{fact}: {NOT_AVAILABLE}")
        return missing
