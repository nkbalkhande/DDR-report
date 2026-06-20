"""Thermal finding model."""
from __future__ import annotations

from pydantic import BaseModel, Field, model_validator

from app.models.evidence import EvidenceSource


class ThermalFinding(BaseModel):
    """A normalized thermal observation, optionally paired with a visual image."""

    area: str
    finding: str
    source: EvidenceSource
    hotspot_c: float | None = Field(default=None, description="Hotspot temperature (°C).")
    coldspot_c: float | None = Field(default=None, description="Coldspot temperature (°C).")
    thermal_image_id: str | None = None
    visual_image_id: str | None = None
    keywords: list[str] = Field(default_factory=list)

    @property
    def delta_c(self) -> float | None:
        """Temperature spread between hotspot and coldspot, if both known."""
        if self.hotspot_c is None or self.coldspot_c is None:
            return None
        return round(self.hotspot_c - self.coldspot_c, 2)

    @model_validator(mode="after")
    def _validate_temperatures(self) -> "ThermalFinding":
        if (
            self.hotspot_c is not None
            and self.coldspot_c is not None
            and self.hotspot_c < self.coldspot_c
        ):
            # Swap rather than reject: source labelling is occasionally inverted.
            self.hotspot_c, self.coldspot_c = self.coldspot_c, self.hotspot_c
        return self
