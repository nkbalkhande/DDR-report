"""End-to-end tests driving the service layer with an offline LLM test double."""
from __future__ import annotations

import pytest

from app.llm.reasoner import DDRReasoner
from app.llm.validators import validate_ddr_payload
from app.models.ddr import NOT_AVAILABLE
from app.pipeline.orchestrator import DDRPipeline
from app.report.generator import ReportGenerator
from app.services.ddr_service import DDRService
from tests.fakes import FakeDDRClient

pytest.importorskip("fitz")


def _service(storage) -> DDRService:
    """Build a DDRService wired to use the offline FakeDDRClient."""
    reasoner = DDRReasoner(client=FakeDDRClient())
    pipeline = DDRPipeline(
        storage=storage,
        reasoner=reasoner,
        report_generator=ReportGenerator(storage),
    )
    return DDRService(pipeline=pipeline, storage=storage)


async def test_full_pipeline_html_only(storage, inspection_pdf_bytes, thermal_pdf_bytes):
    service = _service(storage)
    result = await service.generate(
        inspection_bytes=inspection_pdf_bytes,
        inspection_filename="inspection.pdf",
        inspection_content_type="application/pdf",
        thermal_bytes=thermal_pdf_bytes,
        thermal_filename="thermal.pdf",
        thermal_content_type="application/pdf",
        formats=["html"],
    )
    assert result.area_count >= 3
    assert "html" in result.report_paths
    assert result.total_seconds >= 0


async def test_pipeline_reports_conflict(storage, inspection_pdf_bytes, thermal_pdf_bytes):
    service = _service(storage)
    result = await service.generate(
        inspection_bytes=inspection_pdf_bytes,
        inspection_filename="inspection.pdf",
        inspection_content_type="application/pdf",
        thermal_bytes=thermal_pdf_bytes,
        thermal_filename="thermal.pdf",
        thermal_content_type="application/pdf",
        formats=["html"],
    )
    # Master Bedroom has "No leakage" + thermal anomaly -> at least one conflict.
    assert result.conflict_count >= 1


async def test_service_artifact_retrieval(storage, inspection_pdf_bytes, thermal_pdf_bytes):
    service = _service(storage)
    result = await service.generate(
        inspection_bytes=inspection_pdf_bytes,
        inspection_filename="inspection.pdf",
        inspection_content_type="application/pdf",
        thermal_bytes=thermal_pdf_bytes,
        thermal_filename="thermal.pdf",
        thermal_content_type="application/pdf",
        formats=["html"],
    )
    artifact = service.get_report_artifact(result.job_id, "html")
    assert artifact.path.is_file()
    assert artifact.media_type == "text/html"


async def test_mock_ddr_is_schema_valid(storage, inspection_pdf_bytes, thermal_pdf_bytes):
    from app.analyzers.inspection import InspectionAnalyzer
    from app.analyzers.thermal import ThermalAnalyzer
    from app.extraction.pdf_parser import PdfParser
    from app.fusion.merger import EvidenceFusionEngine
    from app.models.evidence import SourceType

    parser = PdfParser(storage)
    insp = parser.parse(data=inspection_pdf_bytes, filename="i.pdf", source=SourceType.INSPECTION)
    therm = parser.parse(data=thermal_pdf_bytes, filename="t.pdf", source=SourceType.THERMAL)
    model = EvidenceFusionEngine().fuse(
        inspection_observations=InspectionAnalyzer().analyze(insp),
        thermal_findings=ThermalAnalyzer().analyze(therm),
        inspection_doc=insp,
        thermal_doc=therm,
    )
    report = await DDRReasoner(client=FakeDDRClient()).generate(
        model, source_documents=["i.pdf", "t.pdf"]
    )
    # Round-trips through schema validation cleanly.
    validate_ddr_payload(report.model_dump(mode="json"))
    # No invented property age — must be flagged Not Available.
    assert any(m.note == NOT_AVAILABLE for m in report.missing_information)
