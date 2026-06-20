"""DDR domain service — the single entrypoint between transport and pipeline.

Everything that wants to generate or retrieve a DDR goes through this service:
the API layer, CLI scripts and tests all call :class:`DDRService` rather than
touching :class:`~app.pipeline.orchestrator.DDRPipeline` directly.

Responsibilities owned here (kept out of the route handlers):
  * validating and sanitising uploaded PDFs,
  * normalising the requested output formats,
  * invoking the pipeline,
  * resolving generated artifacts for download.

This keeps transport (FastAPI) thin and makes the business workflow reusable and
unit-testable in isolation.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from app.core.exceptions import StorageError
from app.core.security import sanitize_filename, validate_pdf_upload
from app.pipeline.orchestrator import DDRPipeline
from app.pipeline.state import PipelineResult
from app.services.logger import get_logger
from app.services.storage import LocalStorage, get_storage

log = get_logger("ddr_service")

ALLOWED_FORMATS: tuple[str, ...] = ("html", "pdf", "docx")
_DEFAULT_FORMATS: tuple[str, ...] = ("html", "pdf")

_MEDIA_TYPES = {
    "html": "text/html",
    "pdf": "application/pdf",
    "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
}


@dataclass
class ReportArtifact:
    """A resolved, downloadable report artifact."""

    path: Path
    media_type: str
    filename: str


class DDRService:
    """Orchestrates DDR generation and retrieval on top of the pipeline."""

    def __init__(
        self,
        pipeline: DDRPipeline | None = None,
        storage: LocalStorage | None = None,
    ) -> None:
        self.storage = storage or get_storage()
        self.pipeline = pipeline or DDRPipeline(storage=self.storage)

    # ------------------------------------------------------------------ #
    # Generation
    # ------------------------------------------------------------------ #
    async def generate(
        self,
        *,
        inspection_bytes: bytes,
        inspection_filename: str | None,
        inspection_content_type: str | None,
        thermal_bytes: bytes,
        thermal_filename: str | None,
        thermal_content_type: str | None,
        formats: str | list[str] | None = None,
    ) -> PipelineResult:
        """Validate inputs and run the full DDR pipeline without blocking the
        event loop.

        Accepts raw upload data (bytes + declared filename/content type) so the
        transport layer only has to read the request body. Validation is cheap
        and stays inline; the heavy extract/reason/render work is awaited.
        """
        inspection_name = inspection_filename or "inspection.pdf"
        thermal_name = thermal_filename or "thermal.pdf"

        validate_pdf_upload(inspection_name, inspection_content_type, len(inspection_bytes))
        validate_pdf_upload(thermal_name, thermal_content_type, len(thermal_bytes))

        chosen = self.normalize_formats(formats)

        log.info(
            f"Generating DDR (inspection={inspection_name!r}, thermal={thermal_name!r}, "
            f"formats={chosen})"
        )
        return await self.pipeline.run(
            inspection_pdf=inspection_bytes,
            inspection_filename=sanitize_filename(inspection_name),
            thermal_pdf=thermal_bytes,
            thermal_filename=sanitize_filename(thermal_name),
            formats=chosen,
        )

    # ------------------------------------------------------------------ #
    # Retrieval
    # ------------------------------------------------------------------ #
    def get_report_artifact(self, job_id: str, fmt: str) -> ReportArtifact:
        """Resolve a previously-generated artifact for download.

        Raises :class:`StorageError` for unknown formats or missing files.
        """
        fmt = fmt.lower()
        if fmt not in ALLOWED_FORMATS:
            raise StorageError(f"Unsupported format: {fmt}")

        # Job ids are hex; sanitise to prevent path traversal.
        safe_job = sanitize_filename(job_id)
        path = self.storage.report_path(f"DDR_{safe_job}.{fmt}")
        if not path.is_file():
            raise StorageError(f"Report not found for job {safe_job!r} ({fmt}).")

        return ReportArtifact(path=path, media_type=_MEDIA_TYPES[fmt], filename=path.name)

    # ------------------------------------------------------------------ #
    # Helpers
    # ------------------------------------------------------------------ #
    @staticmethod
    def normalize_formats(formats: str | list[str] | None) -> list[str]:
        """Normalise requested output formats to a validated, deduped list."""
        if formats is None:
            return list(_DEFAULT_FORMATS)
        if isinstance(formats, str):
            requested = [f.strip().lower() for f in formats.split(",")]
        else:
            requested = [f.strip().lower() for f in formats]

        chosen: list[str] = []
        for fmt in requested:
            if fmt in ALLOWED_FORMATS and fmt not in chosen:
                chosen.append(fmt)
        return chosen or ["html"]

    @staticmethod
    def download_urls(result: PipelineResult, *, prefix: str = "/api/v1/reports") -> dict[str, str]:
        """Build download URLs for each generated format."""
        return {fmt: f"{prefix}/{result.job_id}/{fmt}" for fmt in result.report_paths}
