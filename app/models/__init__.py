"""Canonical data models for the DDR evidence-fusion pipeline."""
from app.models.area import Area, CanonicalAreaModel
from app.models.ddr import AreaObservation, DDRReport, MissingInformation
from app.models.evidence import EvidenceSource, ExtractedImage, NormalizedFinding
from app.models.observation import InspectionObservation, Severity
from app.models.thermal import ThermalFinding

__all__ = [
    "Area",
    "CanonicalAreaModel",
    "AreaObservation",
    "DDRReport",
    "MissingInformation",
    "EvidenceSource",
    "ExtractedImage",
    "NormalizedFinding",
    "InspectionObservation",
    "Severity",
    "ThermalFinding",
]
