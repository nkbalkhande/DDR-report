"""Deduplication of overlapping observations within an area.

Collapses near-identical findings (same area + same normalized issue text /
fingerprint) into a single representative, merging their image references and
source pages. This is what prevents the DDR from listing the same dampness five
times.
"""
from __future__ import annotations

from app.models.observation import InspectionObservation
from app.models.thermal import ThermalFinding
from app.services.logger import get_logger
from app.utils.hashing import finding_fingerprint, normalize_text

log = get_logger("deduplicator")


class Deduplicator:
    """Collapse duplicate findings while preserving provenance."""

    def dedupe_inspection(
        self, observations: list[InspectionObservation]
    ) -> list[InspectionObservation]:
        by_fp: dict[str, InspectionObservation] = {}
        for obs in observations:
            fp = finding_fingerprint(obs.area, self._issue_key(obs))
            if fp in by_fp:
                self._merge_inspection(by_fp[fp], obs)
            else:
                by_fp[fp] = obs.model_copy(deep=True)
        result = list(by_fp.values())
        log.info(f"Inspection dedupe: {len(observations)} -> {len(result)}")
        return result

    def dedupe_thermal(self, findings: list[ThermalFinding]) -> list[ThermalFinding]:
        by_fp: dict[str, ThermalFinding] = {}
        for finding in findings:
            fp = finding_fingerprint(finding.area, finding.finding)
            if fp in by_fp:
                self._merge_thermal(by_fp[fp], finding)
            else:
                by_fp[fp] = finding.model_copy(deep=True)
        result = list(by_fp.values())
        log.info(f"Thermal dedupe: {len(findings)} -> {len(result)}")
        return result

    # -- helpers ----------------------------------------------------------- #
    @staticmethod
    def _issue_key(obs: InspectionObservation) -> str:
        # Prefer the classified keywords for grouping; fall back to text.
        if obs.keywords:
            return " ".join(sorted(set(obs.keywords)))
        return normalize_text(obs.finding)

    @staticmethod
    def _merge_inspection(target: InspectionObservation, other: InspectionObservation) -> None:
        target.image_ids = sorted(set(target.image_ids) | set(other.image_ids))
        target.keywords = sorted(set(target.keywords) | set(other.keywords))
        # Keep the longer, more descriptive finding text.
        if len(other.finding) > len(target.finding):
            target.finding = other.finding

    @staticmethod
    def _merge_thermal(target: ThermalFinding, other: ThermalFinding) -> None:
        target.hotspot_c = target.hotspot_c if target.hotspot_c is not None else other.hotspot_c
        target.coldspot_c = (
            target.coldspot_c if target.coldspot_c is not None else other.coldspot_c
        )
        target.thermal_image_id = target.thermal_image_id or other.thermal_image_id
        target.visual_image_id = target.visual_image_id or other.visual_image_id
        target.keywords = sorted(set(target.keywords) | set(other.keywords))
