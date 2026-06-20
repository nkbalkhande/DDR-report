"""Tests for conflict detection between inspection and thermal evidence."""
from __future__ import annotations

from app.fusion.conflict_detector import ConflictDetector
from app.models.area import Area
from app.models.evidence import EvidenceSource, SourceType
from app.models.observation import InspectionObservation
from app.models.thermal import ThermalFinding


def _inspection(area: str, finding: str, keywords: list[str]) -> InspectionObservation:
    return InspectionObservation(
        area=area,
        finding=finding,
        source=EvidenceSource(document=SourceType.INSPECTION, page=1),
        keywords=keywords,
    )


def _thermal(area: str, finding: str, hot: float, cold: float) -> ThermalFinding:
    return ThermalFinding(
        area=area,
        finding=finding,
        source=EvidenceSource(document=SourceType.THERMAL, page=1),
        hotspot_c=hot,
        coldspot_c=cold,
    )


def test_conflict_negation_vs_thermal_anomaly():
    area = Area(name="Master Bedroom")
    area.inspection_observations.append(
        _inspection("Master Bedroom", "No leakage observed.", [])
    )
    area.thermal_findings.append(
        _thermal("Master Bedroom", "Strong cold anomaly indicating moisture.", 26.0, 19.0)
    )
    conflicts = ConflictDetector().detect(area)
    assert conflicts
    assert "no visible leakage" in conflicts[0].lower()


def test_no_conflict_when_consistent():
    area = Area(name="Hall")
    area.inspection_observations.append(
        _inspection("Hall", "Skirting dampness observed.", ["dampness"])
    )
    area.thermal_findings.append(
        _thermal("Hall", "Cold anomaly near lower wall.", 25.5, 20.5)
    )
    conflicts = ConflictDetector().detect(area)
    # Inspection dampness + thermal anomaly agree -> no conflict.
    assert conflicts == []
