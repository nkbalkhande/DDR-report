"""High-level workflow helper for scripts.

A thin async convenience wrapper that delegates to the
:class:`~app.services.ddr_service.DDRService` — the same entrypoint the API uses
— so command-line usage shares the exact business workflow (validation, format
normalisation, pipeline invocation). Callers drive it with :func:`asyncio.run`.
"""
from __future__ import annotations

from app.pipeline.state import PipelineResult
from app.services.ddr_service import DDRService


async def generate_ddr(
    *,
    inspection_pdf: bytes,
    inspection_filename: str,
    thermal_pdf: bytes,
    thermal_filename: str,
    formats: list[str] | None = None,
    service: DDRService | None = None,
) -> PipelineResult:
    """Run the full DDR workflow via the (non-blocking) service layer."""
    service = service or DDRService()
    return await service.generate(
        inspection_bytes=inspection_pdf,
        inspection_filename=inspection_filename,
        inspection_content_type="application/pdf",
        thermal_bytes=thermal_pdf,
        thermal_filename=thermal_filename,
        thermal_content_type="application/pdf",
        formats=formats,
    )
