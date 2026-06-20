"""Inspection observation models and severity enum."""
from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, Field

from app.models.evidence import EvidenceSource


class Severity(str, Enum):
    """Severity grading used throughout the DDR.

    ``UNKNOWN`` is used when there is insufficient evidence to grade — never
    guessed.
    """

    LOW = "Low"
    MEDIUM = "Medium"
    HIGH = "High"
    CRITICAL = "Critical"
    UNKNOWN = "Unknown"


class InspectionObservation(BaseModel):
    """A normalized observation extracted from the inspection report."""

    area: str
    finding: str
    source: EvidenceSource
    image_ids: list[str] = Field(default_factory=list)
    probable_cause: str | None = None
    keywords: list[str] = Field(default_factory=list)
