"""Conflict detection between inspection and thermal evidence.

Surfaces disagreements rather than letting the LLM silently pick a side. The
canonical example: inspection states 'no leakage' while thermal shows a strong
cold anomaly indicating moisture.
"""
from __future__ import annotations

from app.analyzers.observations import is_negation
from app.models.area import Area
from app.services.logger import get_logger
from app.utils.constants import THERMAL_ANOMALY_DELTA_C, THERMAL_MOISTURE_CUES

log = get_logger("conflict_detector")


class ConflictDetector:
    """Detect inspection/thermal conflicts at the area level."""

    def detect(self, area: Area) -> list[str]:
        """Return human-readable conflict statements for an area."""
        conflicts: list[str] = []

        inspection_negates_moisture = any(
            is_negation(obs.finding) for obs in area.inspection_observations
        )
        thermal_suggests_moisture = self._thermal_indicates_moisture(area)

        if inspection_negates_moisture and thermal_suggests_moisture:
            conflicts.append(
                "Inspection report indicates no visible leakage/dampness, while thermal "
                "imaging suggests a moisture anomaly. Further verification recommended."
            )

        # Conflict: inspection reports dampness but thermal shows no anomaly here.
        inspection_reports_damp = any(
            "dampness" in obs.keywords or "ceiling_seepage" in obs.keywords
            for obs in area.inspection_observations
        )
        if (
            inspection_reports_damp
            and area.thermal_findings
            and not thermal_suggests_moisture
        ):
            conflicts.append(
                "Inspection report notes dampness, but thermal readings for this area do "
                "not show a significant anomaly. Severity may be lower than visual cues "
                "suggest; further verification recommended."
            )

        if conflicts:
            log.info(f"Detected {len(conflicts)} conflict(s) in area '{area.name}'")
        return conflicts

    @staticmethod
    def _thermal_indicates_moisture(area: Area) -> bool:
        for finding in area.thermal_findings:
            text = finding.finding.casefold()
            if any(cue in text for cue in THERMAL_MOISTURE_CUES):
                return True
            delta = finding.delta_c
            if delta is not None and delta >= THERMAL_ANOMALY_DELTA_C:
                return True
        return False
