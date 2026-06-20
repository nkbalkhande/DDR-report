"""Shared pytest fixtures.

Synthetic inspection/thermal PDFs are generated in-memory with PyMuPDF so the
test-suite needs no external sample files and is fully deterministic.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

# Make the project root importable.
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def _make_pdf(pages: list[str]) -> bytes:
    """Create a simple text PDF from a list of page strings."""
    import fitz

    doc = fitz.open()
    for text in pages:
        page = doc.new_page()
        page.insert_text((72, 72), text, fontsize=11)
    data = doc.tobytes()
    doc.close()
    return data


@pytest.fixture(scope="session")
def inspection_pdf_bytes() -> bytes:
    pages = [
        "Inspection Report\nProperty Condition Assessment",
        "Hall\nSkirting level dampness observed along the north wall.\n"
        "Minor efflorescence noted near the floor.",
        "Master Bedroom\nSkirting dampness and wall efflorescence observed.\n"
        "No leakage observed from the ceiling.",
        "Kitchen\nSkirting level dampness near the sink area.",
        "Common Bathroom\nCeiling dampness and tile joint gaps observed.",
        "Parking Area\nCeiling seepage observed below the first-floor slab.",
    ]
    return _make_pdf(pages)


@pytest.fixture(scope="session")
def thermal_pdf_bytes() -> bytes:
    pages = [
        "Thermal Imaging Report",
        "Hall\nCold anomaly near lower wall.\nHotspot: 25.5 C  Coldspot: 20.5 C",
        "Master Bedroom\nStrong cold anomaly indicating moisture.\n"
        "Hotspot 26.0 C Coldspot 19.0 C",
        "Parking Area\nThermal anomaly at ceiling.\nHotspot 28.0 C Coldspot 24.0 C",
    ]
    return _make_pdf(pages)


@pytest.fixture()
def storage(tmp_path, monkeypatch):
    """Storage backed by a temp directory, isolating test artifacts."""
    from app.config import settings
    from app.services.storage import LocalStorage

    monkeypatch.setattr(settings, "data_dir", tmp_path)
    settings.ensure_directories()
    return LocalStorage(root=tmp_path)
