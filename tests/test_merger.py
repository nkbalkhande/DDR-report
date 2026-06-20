"""Tests for analyzers + fusion (dedup, area grouping)."""
from __future__ import annotations

import pytest

from app.analyzers.inspection import InspectionAnalyzer
from app.analyzers.thermal import ThermalAnalyzer
from app.extraction.pdf_parser import PdfParser
from app.fusion.merger import EvidenceFusionEngine
from app.models.evidence import SourceType

pytest.importorskip("fitz")


def _build_model(storage, inspection_pdf_bytes, thermal_pdf_bytes):
    parser = PdfParser(storage)
    insp_doc = parser.parse(
        data=inspection_pdf_bytes, filename="i.pdf", source=SourceType.INSPECTION
    )
    therm_doc = parser.parse(
        data=thermal_pdf_bytes, filename="t.pdf", source=SourceType.THERMAL
    )
    insp_obs = InspectionAnalyzer().analyze(insp_doc)
    therm_find = ThermalAnalyzer().analyze(therm_doc)
    model = EvidenceFusionEngine().fuse(
        inspection_observations=insp_obs,
        thermal_findings=therm_find,
        inspection_doc=insp_doc,
        thermal_doc=therm_doc,
    )
    return model


def test_fusion_groups_areas(storage, inspection_pdf_bytes, thermal_pdf_bytes):
    model = _build_model(storage, inspection_pdf_bytes, thermal_pdf_bytes)
    names = {a.name for a in model.areas}
    assert "Hall" in names
    assert "Master Bedroom" in names
    assert "Parking Area" in names


def test_fusion_dedup_no_repeats(storage, inspection_pdf_bytes, thermal_pdf_bytes):
    model = _build_model(storage, inspection_pdf_bytes, thermal_pdf_bytes)
    master = model.get_area("Master Bedroom")
    assert master is not None
    # The same dampness must not appear duplicated within an area.
    findings = [o.finding for o in master.inspection_observations]
    assert len(findings) == len(set(findings))


def test_missing_information_detected(storage, inspection_pdf_bytes, thermal_pdf_bytes):
    model = _build_model(storage, inspection_pdf_bytes, thermal_pdf_bytes)
    joined = " ".join(model.missing_information)
    assert "Property age" in joined
