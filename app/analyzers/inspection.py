"""Inspection report analyzer.

Turns the parsed inspection :class:`PdfDocument` into normalized
:class:`InspectionObservation` objects, each tagged with its source page, a
candidate area (resolved later) and any images on that page.
"""
from __future__ import annotations

from app.analyzers.observations import classify_issue, extract_keywords, split_sentences
from app.extraction.metadata import PdfDocument
from app.fusion.area_mapper import AreaMapper
from app.models.evidence import EvidenceSource, SourceType
from app.models.observation import InspectionObservation
from app.services.logger import get_logger

log = get_logger("inspection_analyzer")

# Sentences shorter than this are treated as noise (headers, page numbers).
_MIN_SENTENCE_CHARS = 12


class InspectionAnalyzer:
    """Produce normalized inspection observations from a parsed PDF."""

    def __init__(self, area_mapper: AreaMapper | None = None) -> None:
        self.area_mapper = area_mapper or AreaMapper()

    def analyze(self, document: PdfDocument) -> list[InspectionObservation]:
        observations: list[InspectionObservation] = []
        current_area: str | None = None

        for page in document.pages:
            page_image_ids = [img.image_id for img in page.images]
            for sentence in split_sentences(page.text):
                # Track the most recent area heading to attribute following lines.
                detected_area = self.area_mapper.detect(sentence)
                if detected_area:
                    current_area = detected_area

                if len(sentence) < _MIN_SENTENCE_CHARS:
                    continue

                issue = classify_issue(sentence)
                if issue is None:
                    continue

                area = detected_area or current_area or "Unassigned"
                observations.append(
                    InspectionObservation(
                        area=area,
                        finding=sentence,
                        source=EvidenceSource(
                            document=SourceType.INSPECTION,
                            page=page.page,
                            caption=None,
                        ),
                        image_ids=page_image_ids,
                        keywords=extract_keywords(sentence),
                    )
                )

        log.info(f"Inspection analyzer produced {len(observations)} observation(s)")
        return observations
