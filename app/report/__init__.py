"""DDR rendering layer: HTML -> PDF/DOCX with images embedded by area."""
from app.report.generator import ReportGenerator
from app.report.html_renderer import HtmlRenderer
from app.report.pdf_renderer import PdfRenderer

__all__ = ["ReportGenerator", "HtmlRenderer", "PdfRenderer"]
