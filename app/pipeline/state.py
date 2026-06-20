"""Pipeline state and result containers.

Captures per-stage timing and status for observability, plus the final artifact
paths returned to the API caller.
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from enum import Enum


class PipelineStage(str, Enum):
    """Ordered stages of the DDR pipeline."""

    EXTRACT = "extract"
    ANALYZE = "analyze"
    FUSE = "fuse"
    REASON = "reason"
    RENDER = "render"


@dataclass
class StageTiming:
    stage: PipelineStage
    seconds: float
    ok: bool = True
    error: str | None = None


@dataclass
class PipelineState:
    """Mutable state threaded through the orchestrator for observability."""

    job_id: str
    timings: list[StageTiming] = field(default_factory=list)
    _starts: dict[PipelineStage, float] = field(default_factory=dict)

    def start(self, stage: PipelineStage) -> None:
        self._starts[stage] = time.perf_counter()

    def finish(self, stage: PipelineStage, *, ok: bool = True, error: str | None = None) -> None:
        start = self._starts.get(stage, time.perf_counter())
        self.timings.append(
            StageTiming(stage=stage, seconds=round(time.perf_counter() - start, 3), ok=ok, error=error)
        )

    def total_seconds(self) -> float:
        return round(sum(t.seconds for t in self.timings), 3)


@dataclass
class PipelineResult:
    """The outcome returned to the API layer."""

    job_id: str
    report_paths: dict[str, str]
    area_count: int
    conflict_count: int
    missing_count: int
    timings: list[StageTiming]
    total_seconds: float
    ddr_json_path: str | None = None
