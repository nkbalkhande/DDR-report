"""Tests for the PDF extraction layer."""
from __future__ import annotations

import pytest

from app.core.exceptions import ExtractionError
from app.extraction.pdf_parser import PdfParser
from app.models.evidence import SourceType

fitz = pytest.importorskip("fitz")


def test_parse_inspection_pdf(storage, inspection_pdf_bytes):
    parser = PdfParser(storage)
    doc = parser.parse(
        data=inspection_pdf_bytes, filename="inspection.pdf", source=SourceType.INSPECTION
    )
    assert doc.page_count == 6
    assert "Skirting level dampness" in doc.full_text
    assert doc.source == SourceType.INSPECTION


def test_parse_rejects_non_pdf(storage):
    parser = PdfParser(storage)
    with pytest.raises(ExtractionError):
        parser.parse(data=b"not a pdf", filename="bad.pdf", source=SourceType.INSPECTION)


def test_parse_thermal_pdf(storage, thermal_pdf_bytes):
    parser = PdfParser(storage)
    doc = parser.parse(
        data=thermal_pdf_bytes, filename="thermal.pdf", source=SourceType.THERMAL
    )
    assert doc.page_count == 4
    assert "Cold anomaly" in doc.full_text
