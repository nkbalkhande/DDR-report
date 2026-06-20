"""Thermal report analyzer.

Produces normalized :class:`ThermalFinding` objects with parsed hotspot/coldspot
temperatures and links each finding to its thermal image and (best-effort) the
paired visible-light image on the same page.
"""
from __future__ import annotations

from app.analyzers.observations import extract_keywords, split_sentences
from app.analyzers.temperature import parse_temperatures
from app.extraction.metadata import PageMetadata, PdfDocument
from app.fusion.area_mapper import AreaMapper
from app.models.evidence import EvidenceSource, SourceType
from app.models.thermal import ThermalFinding
from app.services.logger import get_logger
from app.utils.constants import THERMAL_MOISTURE_CUES

log = get_logger("thermal_analyzer")


class ThermalAnalyzer:
    """Produce normalized thermal findings from a parsed thermal PDF."""

    def __init__(self, area_mapper: AreaMapper | None = None) -> None:
        self.area_mapper = area_mapper or AreaMapper()

    def analyze(self, document: PdfDocument) -> list[ThermalFinding]:
        findings: list[ThermalFinding] = []
        current_area: str | None = None

        for page in document.pages:
            detected_area = self.area_mapper.detect(page.text)
            if detected_area:
                current_area = detected_area
            area = detected_area or current_area or "Unassigned"

            hotspot, coldspot = parse_temperatures(page.text)
            thermal_id, visual_id = self._pair_images(page)

            if hotspot is None and coldspot is None and thermal_id is None:
                # Nothing thermally interesting on this page.
                continue

            finding_text = self._summarize(page.text, hotspot, coldspot)
            findings.append(
                ThermalFinding(
                    area=area,
                    finding=finding_text,
                    source=EvidenceSource(
                        document=SourceType.THERMAL,
                        page=page.page,
                    ),
                    hotspot_c=hotspot,
                    coldspot_c=coldspot,
                    thermal_image_id=thermal_id,
                    visual_image_id=visual_id,
                    keywords=extract_keywords(page.text),
                )
            )

        log.info(f"Thermal analyzer produced {len(findings)} finding(s)")
        return findings

    @staticmethod
    def _pair_images(page: PageMetadata) -> tuple[str | None, str | None]:
        """Heuristically pair a thermal image with its visible counterpart.

        Thermal report pages typically contain two images: the thermal capture
        and the visible-light photo. We treat the first as thermal and the
        second (if present) as the paired visual.
        """
        ids = [img.image_id for img in page.images]
        thermal_id = ids[0] if ids else None
        visual_id = ids[1] if len(ids) > 1 else None
        return thermal_id, visual_id

    @staticmethod
    def _summarize(text: str, hotspot: float | None, coldspot: float | None) -> str:
        cues = [c for c in THERMAL_MOISTURE_CUES if c in text.casefold()]
        sentences = split_sentences(text)
        cue_sentence = next(
            (s for s in sentences if any(c in s.casefold() for c in THERMAL_MOISTURE_CUES)),
            None,
        )
        parts: list[str] = []
        if cue_sentence:
            parts.append(cue_sentence)
        elif cues:
            parts.append(f"Thermal cue(s) detected: {', '.join(cues)}.")
        if hotspot is not None and coldspot is not None:
            parts.append(f"Hotspot {hotspot}°C / Coldspot {coldspot}°C.")
        elif hotspot is not None:
            parts.append(f"Hotspot {hotspot}°C.")
        return " ".join(parts) or "Thermal reading captured."
