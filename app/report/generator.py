"""Report generation facade.

Coordinates HTML/PDF/DOCX renderers and writes the chosen output formats to the
storage service, returning their paths.
"""
from __future__ import annotations

import asyncio
from pathlib import Path

from app.config import settings
from app.models.ddr import DDRReport
from app.report.docx_renderer import DocxRenderer
from app.report.html_renderer import HtmlRenderer
from app.report.pdf_renderer import PdfRenderer
from app.services.logger import get_logger
from app.services.storage import LocalStorage
from app.utils.file_utils import write_text

log = get_logger("report_generator")


class ReportGenerator:
    """Render and persist a DDR in one or more formats."""

    def __init__(
        self,
        storage: LocalStorage,
        html_renderer: HtmlRenderer | None = None,
        pdf_renderer: PdfRenderer | None = None,
        docx_renderer: DocxRenderer | None = None,
    ) -> None:
        self.storage = storage
        self.html_renderer = html_renderer or HtmlRenderer()
        self.pdf_renderer = pdf_renderer or PdfRenderer()
        self.docx_renderer = docx_renderer or DocxRenderer()

    async def generate(
        self,
        report: DDRReport,
        *,
        basename: str,
        formats: list[str] | None = None,
    ) -> dict[str, str]:
        """Render the requested ``formats`` and return ``{format: relative_path}``.

        Supported formats: ``html``, ``pdf``, ``docx``. HTML is always produced as
        the canonical artifact (PDF is rendered from it). The independent PDF and
        DOCX renders then run concurrently via :func:`asyncio.gather`, each in a
        worker thread, so the slow Playwright PDF render no longer blocks DOCX.
        PDF/DOCX failures degrade gracefully.
        """
        formats = formats or ["html", "pdf"]
        outputs: dict[str, str] = {}

        # HTML first: it is the canonical artifact and the PDF source.
        html = self.html_renderer.render(report)
        html_path = self.storage.report_path(f"{basename}.html")
        write_text(html_path, html)
        outputs["html"] = self.storage.rel(html_path)

        # PDF and DOCX are independent -> render them in parallel.
        tasks: dict[str, asyncio.Task[str]] = {}
        if "pdf" in formats:
            tasks["pdf"] = asyncio.create_task(
                asyncio.to_thread(self._render_pdf, html, basename)
            )
        if "docx" in formats:
            tasks["docx"] = asyncio.create_task(
                asyncio.to_thread(self._render_docx, report, basename)
            )

        if tasks:
            results = await asyncio.gather(*tasks.values(), return_exceptions=True)
            for fmt, result in zip(tasks.keys(), results):
                if isinstance(result, Exception):
                    log.warning(f"{fmt.upper()} generation skipped: {result}")
                else:
                    outputs[fmt] = result

        return outputs

    # ------------------------------------------------------------------ #
    # Blocking render helpers (executed in worker threads)
    # ------------------------------------------------------------------ #
    def _render_pdf(self, html: str, basename: str) -> str:
        pdf_path = self.storage.report_path(f"{basename}.pdf")
        self.pdf_renderer.render_to_file(
            html, pdf_path, base_url=str(settings.data_dir.resolve())
        )
        return self.storage.rel(pdf_path)

    def _render_docx(self, report: DDRReport, basename: str) -> str:
        docx_path = self.storage.report_path(f"{basename}.docx")
        self.docx_renderer.render_to_file(report, docx_path)
        return self.storage.rel(docx_path)
