"""Room-centric canonical area model.

Every observation in the system belongs to exactly one :class:`Area`. This is the
single source of truth that prevents duplicate reporting and anchors images,
thermal findings and conflicts to a physical location.
"""
from __future__ import annotations

from pydantic import BaseModel, Field

from app.models.evidence import ExtractedImage
from app.models.observation import InspectionObservation
from app.models.thermal import ThermalFinding


class Area(BaseModel):
    """A single physical area (room/zone) and all evidence attached to it."""

    name: str
    inspection_observations: list[InspectionObservation] = Field(default_factory=list)
    thermal_findings: list[ThermalFinding] = Field(default_factory=list)
    images: list[ExtractedImage] = Field(default_factory=list)
    source_pages: list[int] = Field(default_factory=list)
    # Populated by the fusion layer.
    conflicts: list[str] = Field(default_factory=list)

    @property
    def has_thermal(self) -> bool:
        return bool(self.thermal_findings)

    @property
    def image_ids(self) -> list[str]:
        return [img.image_id for img in self.images]

    def add_source_page(self, page: int) -> None:
        if page not in self.source_pages:
            self.source_pages.append(page)
            self.source_pages.sort()


class CanonicalAreaModel(BaseModel):
    """The complete normalized, room-centric knowledge model for one job.

    Produced by the fusion engine and consumed by the LLM reasoning layer.
    """

    areas: list[Area] = Field(default_factory=list)
    # Global findings that could not be attributed to a specific area.
    unassigned_observations: list[InspectionObservation] = Field(default_factory=list)
    unassigned_thermal: list[ThermalFinding] = Field(default_factory=list)
    # Property-level facts that were explicitly absent from the documents.
    missing_information: list[str] = Field(default_factory=list)

    def get_area(self, name: str) -> Area | None:
        for area in self.areas:
            if area.name.casefold() == name.casefold():
                return area
        return None

    def upsert_area(self, name: str) -> Area:
        existing = self.get_area(name)
        if existing is not None:
            return existing
        area = Area(name=name)
        self.areas.append(area)
        return area
