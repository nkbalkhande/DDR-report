"""API request/response models."""
from __future__ import annotations

from pydantic import BaseModel, Field


class StageTimingResponse(BaseModel):
    stage: str
    seconds: float
    ok: bool
    error: str | None = None


class GenerateResponse(BaseModel):
    """Response returned after a successful DDR generation."""

    job_id: str
    area_count: int
    conflict_count: int
    missing_count: int
    total_seconds: float
    report_paths: dict[str, str] = Field(
        ..., description="Map of format -> relative artifact path."
    )
    ddr_json_path: str | None = None
    timings: list[StageTimingResponse] = Field(default_factory=list)
    download_urls: dict[str, str] = Field(
        default_factory=dict, description="Map of format -> download endpoint URL."
    )


class HealthResponse(BaseModel):
    status: str = "ok"
    app: str
    env: str
    llm_provider: str


class ErrorResponse(BaseModel):
    code: str
    message: str
    details: dict | None = None
