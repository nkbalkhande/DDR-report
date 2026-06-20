"""Domain-level exception hierarchy.

Using a typed exception hierarchy lets the API layer translate failures into
meaningful HTTP responses while the rest of the codebase raises semantic errors.
"""
from __future__ import annotations


class DDRError(Exception):
    """Base class for all DDR builder errors."""

    status_code: int = 500
    code: str = "ddr_error"

    def __init__(self, message: str, *, details: dict | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.details = details or {}


class ExtractionError(DDRError):
    """Raised when PDF text/image extraction fails."""

    status_code = 422
    code = "extraction_error"


class OCRError(DDRError):
    """Raised when OCR processing fails."""

    status_code = 422
    code = "ocr_error"


class AnalysisError(DDRError):
    """Raised when an analyzer cannot interpret extracted content."""

    status_code = 422
    code = "analysis_error"


class FusionError(DDRError):
    """Raised when evidence fusion (dedup/conflict/mapping) fails."""

    status_code = 422
    code = "fusion_error"


class LLMError(DDRError):
    """Raised when the LLM call fails or returns unusable output."""

    status_code = 502
    code = "llm_error"


class SchemaValidationError(DDRError):
    """Raised when structured output fails JSON-schema validation."""

    status_code = 422
    code = "schema_validation_error"


class ReportGenerationError(DDRError):
    """Raised when the DDR cannot be rendered."""

    status_code = 500
    code = "report_generation_error"


class StorageError(DDRError):
    """Raised when reading/writing artifacts fails."""

    status_code = 500
    code = "storage_error"


class PipelineError(DDRError):
    """Raised when the orchestration pipeline fails as a whole."""

    status_code = 500
    code = "pipeline_error"
