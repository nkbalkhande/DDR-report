"""HTML rendering of the DDR via Jinja2.

Images are embedded as base64 ``data:`` URIs so the produced HTML is fully
self-contained (and renders identically through Playwright/Chromium). Image paths in the
report are relative to ``settings.data_dir``; the ``data_uri`` filter resolves
them against that root.
"""
from __future__ import annotations

from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape

from app.config import settings
from app.core.exceptions import ReportGenerationError
from app.models.ddr import DDRReport
from app.services.logger import get_logger
from app.utils.constants import IMAGE_NOT_AVAILABLE
from app.utils.image_utils import to_data_uri

log = get_logger("html_renderer")

TEMPLATES_DIR = Path(__file__).resolve().parent / "templates"


class HtmlRenderer:
    """Render a :class:`DDRReport` to a standalone HTML string."""

    def __init__(self, data_root: Path | None = None) -> None:
        self.data_root = data_root or settings.data_dir
        self.env = Environment(
            loader=FileSystemLoader(str(TEMPLATES_DIR)),
            autoescape=select_autoescape(["html", "xml"]),
        )
        self.env.filters["data_uri"] = self._data_uri_filter

    def _data_uri_filter(self, image_path: str | None) -> str | None:
        if not image_path:
            return None
        candidate = Path(image_path)
        if not candidate.is_absolute():
            candidate = self.data_root / image_path
        return to_data_uri(candidate)

    def render(self, report: DDRReport) -> str:
        try:
            styles = (TEMPLATES_DIR / "styles.css").read_text(encoding="utf-8")
            template = self.env.get_template("report.html")
            html = template.render(
                report=report,
                styles=styles,
                image_not_available=IMAGE_NOT_AVAILABLE,
            )
        except Exception as exc:  # noqa: BLE001
            raise ReportGenerationError(f"Failed to render HTML: {exc}") from exc
        log.info("Rendered DDR HTML")
        return html
