"""PDF rendering of the DDR HTML via Playwright/Chromium.

Playwright avoids WeasyPrint's native GTK/Pango/Cairo dependency chain on
Windows. If Chromium has not been installed yet, the renderer raises a clear
message telling the user to run ``python -m playwright install chromium``.
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from app.core.exceptions import ReportGenerationError
from app.services.logger import get_logger

log = get_logger("pdf_renderer")


class PdfRenderer:
    """Render an HTML string to a PDF file using Playwright."""

    def render_to_file(self, html: str, output_path: Path, *, base_url: str | None = None) -> Path:
        """Render ``html`` to ``output_path``.

        FastAPI handlers run inside an asyncio event loop. Playwright's sync API
        refuses to run in that same thread, so the Chromium rendering work is
        executed in a short-lived worker thread. This keeps the public renderer
        synchronous for the existing pipeline while avoiding the
        "Sync API inside the asyncio loop" error.
        """
        del base_url  # HTML uses embedded data URIs; no filesystem base URL needed.
        with ThreadPoolExecutor(max_workers=1) as executor:
            future = executor.submit(self._render_sync, html, output_path)
            return future.result()

    def _render_sync(self, html: str, output_path: Path) -> Path:
        try:
            from playwright.sync_api import Error as PlaywrightError
            from playwright.sync_api import sync_playwright
        except Exception as exc:  # noqa: BLE001 - optional dependency
            raise ReportGenerationError(
                "Playwright is not installed. Install dependencies with "
                "`pip install -r requirements.txt`, then run "
                "`python -m playwright install chromium` to enable PDF output. "
                f"Original error: {exc}"
            ) from exc

        try:
            output_path.parent.mkdir(parents=True, exist_ok=True)
            with sync_playwright() as playwright:
                browser = playwright.chromium.launch()
                page = browser.new_page()
                page.set_content(html, wait_until="networkidle")
                page.pdf(
                    path=str(output_path),
                    format="A4",
                    print_background=True,
                    margin={"top": "18mm", "right": "16mm", "bottom": "18mm", "left": "16mm"},
                )
                browser.close()
        except PlaywrightError as exc:
            message = str(exc)
            if "Executable doesn't exist" in message or "playwright install" in message:
                raise ReportGenerationError(
                    "Playwright Chromium is not installed. Run "
                    "`python -m playwright install chromium` and retry PDF generation. "
                    f"Original error: {exc}"
                ) from exc
            raise ReportGenerationError(f"Playwright failed to render PDF: {exc}") from exc
        except Exception as exc:  # noqa: BLE001
            raise ReportGenerationError(f"Failed to render PDF: {exc}") from exc

        log.info(f"Rendered DDR PDF -> {output_path}")
        return output_path
