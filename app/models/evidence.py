"""Low-level evidence primitives shared across the pipeline.

Everything extracted from a source PDF carries *provenance* (document, page,
image id) so the final DDR remains fully traceable and auditable.
"""
from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, Field


class SourceType(str, Enum):
    """Which document a piece of evidence originated from."""

    INSPECTION = "inspection"
    THERMAL = "thermal"


class ImageType(str, Enum):
    """Kind of image extracted from a PDF."""

    INSPECTION = "inspection"
    THERMAL = "thermal"
    VISUAL = "visual"  # the visible-light photo paired with a thermal image


class EvidenceSource(BaseModel):
    """Provenance metadata attached to every finding and image."""

    document: SourceType
    page: int = Field(..., ge=1, description="1-based source page number.")
    caption: str | None = None
    raw_text_ref: str | None = Field(
        default=None, description="Optional reference into the stored extracted text."
    )


class ExtractedImage(BaseModel):
    """An image extracted from a PDF, with provenance and area association."""

    image_id: str = Field(..., description="Stable id (content hash or page-index).")
    image_path: str = Field(..., description="Relative path to the stored image file.")
    image_type: ImageType
    page: int = Field(..., ge=1)
    area: str | None = None
    caption: str | None = None
    # For thermal images, the visible-light counterpart, if any.
    paired_visual_image_id: str | None = None


class NormalizedFinding(BaseModel):
    """A single normalized observation prior to area-level fusion.

    This is the deterministic, code-produced representation. The LLM is *not*
    involved in creating these — only in reasoning over the fused result.
    """

    area: str
    issue: str
    source: EvidenceSource
    image_ids: list[str] = Field(default_factory=list)
    # Optional thermal measurements when source == THERMAL.
    hotspot_c: float | None = None
    coldspot_c: float | None = None
    keywords: list[str] = Field(default_factory=list)
