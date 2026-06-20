"""REST endpoints for DDR generation and artifact download.

Handlers are intentionally thin: they read the request, delegate all business
logic to :class:`~app.services.ddr_service.DDRService`, and shape the response.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, File, Query, UploadFile
from fastapi.responses import FileResponse

from app.api.schemas import GenerateResponse, HealthResponse, StageTimingResponse
from app.config import settings
from app.dependencies import get_ddr_service
from app.services.ddr_service import DDRService
from app.services.logger import get_logger

log = get_logger("routes")
router = APIRouter()


@router.get("/health", response_model=HealthResponse, tags=["system"])
async def health() -> HealthResponse:
    """Liveness/readiness probe."""
    return HealthResponse(
        app=settings.app_name,
        env=settings.app_env,
        llm_provider=settings.llm_provider,
    )


@router.post("/generate", response_model=GenerateResponse, tags=["ddr"])
async def generate_ddr(
    inspection_report: UploadFile = File(..., description="Inspection report PDF"),
    thermal_report: UploadFile = File(..., description="Thermal imaging report PDF"),
    formats: str = Query("html,pdf", description="Comma-separated: html,pdf,docx"),
    service: DDRService = Depends(get_ddr_service),
) -> GenerateResponse:
    """Generate a DDR from an inspection PDF and a thermal PDF."""
    inspection_bytes = await inspection_report.read()
    thermal_bytes = await thermal_report.read()

    result = await service.generate(
        inspection_bytes=inspection_bytes,
        inspection_filename=inspection_report.filename,
        inspection_content_type=inspection_report.content_type,
        thermal_bytes=thermal_bytes,
        thermal_filename=thermal_report.filename,
        thermal_content_type=thermal_report.content_type,
        formats=formats,
    )

    return GenerateResponse(
        job_id=result.job_id,
        area_count=result.area_count,
        conflict_count=result.conflict_count,
        missing_count=result.missing_count,
        total_seconds=result.total_seconds,
        report_paths=result.report_paths,
        ddr_json_path=result.ddr_json_path,
        timings=[
            StageTimingResponse(
                stage=t.stage.value, seconds=t.seconds, ok=t.ok, error=t.error
            )
            for t in result.timings
        ],
        download_urls=service.download_urls(result),
    )


@router.get("/reports/{job_id}/{fmt}", tags=["ddr"])
async def download_report(
    job_id: str,
    fmt: str,
    service: DDRService = Depends(get_ddr_service),
) -> FileResponse:
    """Download a previously-generated DDR artifact."""
    artifact = service.get_report_artifact(job_id, fmt)
    return FileResponse(
        path=str(artifact.path),
        media_type=artifact.media_type,
        filename=artifact.filename,
    )
