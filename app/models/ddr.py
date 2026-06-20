"""Final DDR output models.

These define the *strict* structure the LLM must produce and which is validated
before rendering. They map 1:1 to the sections required by the assignment.
"""
from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field

from app.models.observation import Severity

NOT_AVAILABLE = "Not Available"


class DDRImage(BaseModel):
    """An image reference embedded under an area observation in the DDR."""

    image_id: str
    image_path: str
    image_type: str
    caption: str | None = None


class AreaObservation(BaseModel):
    """A fully-reasoned, area-wise observation block in the DDR."""

    area: str
    observation: str
    severity: Severity = Severity.UNKNOWN
    severity_reason: str
    root_cause: str
    recommendation: str
    conflicts: list[str] = Field(default_factory=list)
    images: list[DDRImage] = Field(default_factory=list)


class MissingInformation(BaseModel):
    """An explicitly-flagged gap in the source data (never invented)."""

    field: str
    note: str = NOT_AVAILABLE


class DDRReport(BaseModel):
    """The complete, validated DDR ready for rendering.

    Section ordering mirrors the assignment specification exactly.
    """

    title: str = "Detailed Damage Report (DDR)"
    generated_at: datetime = Field(default_factory=datetime.utcnow)

    # 1. Property Issue Summary
    property_issue_summary: str

    # 2. Area-wise Observations (includes root cause, severity, recommendations)
    area_observations: list[AreaObservation] = Field(default_factory=list)

    # 6. Additional Notes
    additional_notes: str = ""

    # 7. Missing or Unclear Information
    missing_information: list[MissingInformation] = Field(default_factory=list)

    # Provenance / audit metadata (not rendered as a section).
    source_documents: list[str] = Field(default_factory=list)

    def area_names(self) -> list[str]:
        return [obs.area for obs in self.area_observations]
