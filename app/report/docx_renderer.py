"""Optional DOCX rendering of the DDR via python-docx.

Provides a Word-format alternative to PDF. Mirrors the same section ordering and
embeds images by area when the files are available.
"""
from __future__ import annotations

from pathlib import Path

from app.config import settings
from app.core.exceptions import ReportGenerationError
from app.models.ddr import DDRReport
from app.services.logger import get_logger

log = get_logger("docx_renderer")


class DocxRenderer:
    """Render a :class:`DDRReport` to a .docx file."""

    def __init__(self, data_root: Path | None = None) -> None:
        self.data_root = data_root or settings.data_dir

    def render_to_file(self, report: DDRReport, output_path: Path) -> Path:
        try:
            from docx import Document
            from docx.shared import Inches
        except Exception as exc:  # noqa: BLE001
            raise ReportGenerationError(
                f"python-docx is not available for DOCX output: {exc}"
            ) from exc

        try:
            doc = Document()
            doc.add_heading(report.title, level=0)

            doc.add_heading("1. Property Issue Summary", level=1)
            doc.add_paragraph(report.property_issue_summary)

            doc.add_heading("2. Area-wise Observations", level=1)
            for obs in report.area_observations:
                doc.add_heading(f"{obs.area}  [{obs.severity.value}]", level=2)
                doc.add_paragraph(f"Observation: {obs.observation}")
                doc.add_paragraph(f"Probable Root Cause: {obs.root_cause}")
                doc.add_paragraph(f"Severity Reasoning: {obs.severity_reason}")
                doc.add_paragraph(f"Recommended Action: {obs.recommendation}")
                for conflict in obs.conflicts:
                    doc.add_paragraph(f"Conflict Detected: {conflict}")
                for img in obs.images:
                    path = Path(img.image_path)
                    if not path.is_absolute():
                        path = self.data_root / img.image_path
                    if path.is_file():
                        try:
                            doc.add_picture(str(path), width=Inches(3.0))
                        except Exception:  # noqa: BLE001 - skip unreadable images
                            doc.add_paragraph("Image Not Available")
                    else:
                        doc.add_paragraph("Image Not Available")

            doc.add_heading("3. Additional Notes", level=1)
            doc.add_paragraph(report.additional_notes or "No additional notes.")

            doc.add_heading("4. Missing or Unclear Information", level=1)
            if report.missing_information:
                for item in report.missing_information:
                    doc.add_paragraph(f"{item.field}: {item.note}", style="List Bullet")
            else:
                doc.add_paragraph("None reported.")

            output_path.parent.mkdir(parents=True, exist_ok=True)
            doc.save(str(output_path))
        except ReportGenerationError:
            raise
        except Exception as exc:  # noqa: BLE001
            raise ReportGenerationError(f"Failed to render DOCX: {exc}") from exc

        log.info(f"Rendered DDR DOCX -> {output_path}")
        return output_path
