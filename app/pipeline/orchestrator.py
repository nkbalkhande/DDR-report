"""Main DDR pipeline orchestrator.

Executes the deterministic-first workflow end to end:

    extract -> analyze -> fuse -> reason (LLM) -> render

Each stage is timed and logged for observability. Intermediate artifacts (parsed
text, fused evidence JSON, final DDR JSON) are persisted for traceability.
"""
from __future__ import annotations

import asyncio
import uuid

from app.analyzers.inspection import InspectionAnalyzer
from app.analyzers.thermal import ThermalAnalyzer
from app.core.exceptions import DDRError, PipelineError
from app.extraction.pdf_parser import PdfParser
from app.fusion.area_mapper import AreaMapper
from app.fusion.merger import EvidenceFusionEngine
from app.llm.reasoner import DDRReasoner
from app.models.evidence import SourceType
from app.pipeline.state import PipelineResult, PipelineStage, PipelineState
from app.report.generator import ReportGenerator
from app.services.logger import get_logger
from app.services.storage import LocalStorage, get_storage

log = get_logger("pipeline")


class DDRPipeline:
    """Wire together all stages of DDR generation."""

    def __init__(
        self,
        storage: LocalStorage | None = None,
        parser: PdfParser | None = None,
        fusion: EvidenceFusionEngine | None = None,
        reasoner: DDRReasoner | None = None,
        report_generator: ReportGenerator | None = None,
    ) -> None:
        self.storage = storage or get_storage()
        self.parser = parser or PdfParser(self.storage)
        area_mapper = AreaMapper()
        self.inspection_analyzer = InspectionAnalyzer(area_mapper)
        self.thermal_analyzer = ThermalAnalyzer(area_mapper)
        self.fusion = fusion or EvidenceFusionEngine(area_mapper=area_mapper)
        self.reasoner = reasoner or DDRReasoner()
        self.report_generator = report_generator or ReportGenerator(self.storage)

    async def run(
        self,
        *,
        inspection_pdf: bytes,
        inspection_filename: str,
        thermal_pdf: bytes,
        thermal_filename: str,
        formats: list[str] | None = None,
    ) -> PipelineResult:
        """Run the DDR pipeline without blocking the event loop.

        The two PDF parses run concurrently via :func:`asyncio.gather`, the LLM
        call is awaited, and blocking CPU/IO work (analyze, fuse, render) is
        offloaded to worker threads via :func:`asyncio.to_thread`.
        """
        job_id = uuid.uuid4().hex[:12]
        state = PipelineState(job_id=job_id)
        log.info(f"[{job_id}] Pipeline started")

        try:
            # 1) EXTRACT (parse both PDFs concurrently in worker threads)
            state.start(PipelineStage.EXTRACT)
            inspection_doc, thermal_doc = await asyncio.gather(
                asyncio.to_thread(
                    self.parser.parse,
                    data=inspection_pdf,
                    filename=inspection_filename,
                    source=SourceType.INSPECTION,
                ),
                asyncio.to_thread(
                    self.parser.parse,
                    data=thermal_pdf,
                    filename=thermal_filename,
                    source=SourceType.THERMAL,
                ),
            )
            state.finish(PipelineStage.EXTRACT)

            # 2-3) ANALYZE + FUSE (deterministic CPU work -> offload to a thread)
            model = await asyncio.to_thread(
                self._analyze_and_fuse, state, job_id, inspection_doc, thermal_doc
            )

            # 4) REASON (await the provider call; event loop stays free)
            state.start(PipelineStage.REASON)
            report = await self.reasoner.generate(
                model,
                source_documents=[inspection_filename, thermal_filename],
            )
            ddr_json_path = await asyncio.to_thread(
                self.storage.save_json,
                f"{job_id}_ddr.json",
                report.model_dump(mode="json"),
            )
            state.finish(PipelineStage.REASON)

            # 5) RENDER (PDF + DOCX render concurrently inside the generator)
            state.start(PipelineStage.RENDER)
            report_paths = await self.report_generator.generate(
                report,
                basename=f"DDR_{job_id}",
                formats=formats,
            )
            state.finish(PipelineStage.RENDER)

            return self._build_result(job_id, state, model, report, report_paths, ddr_json_path)

        except DDRError:
            raise
        except Exception as exc:  # noqa: BLE001
            raise PipelineError(f"Pipeline failed: {exc}") from exc

    # ------------------------------------------------------------------ #
    # Shared stage helpers
    # ------------------------------------------------------------------ #
    def _analyze_and_fuse(self, state, job_id, inspection_doc, thermal_doc):
        # 2) ANALYZE
        state.start(PipelineStage.ANALYZE)
        inspection_obs = self.inspection_analyzer.analyze(inspection_doc)
        thermal_findings = self.thermal_analyzer.analyze(thermal_doc)
        state.finish(PipelineStage.ANALYZE)

        # 3) FUSE
        state.start(PipelineStage.FUSE)
        model = self.fusion.fuse(
            inspection_observations=inspection_obs,
            thermal_findings=thermal_findings,
            inspection_doc=inspection_doc,
            thermal_doc=thermal_doc,
        )
        self.storage.save_json(f"{job_id}_evidence.json", model.model_dump(mode="json"))
        state.finish(PipelineStage.FUSE)
        return model

    def _build_result(
        self, job_id, state, model, report, report_paths, ddr_json_path
    ) -> PipelineResult:
        conflict_count = sum(len(a.conflicts) for a in model.areas)
        result = PipelineResult(
            job_id=job_id,
            report_paths=report_paths,
            area_count=len(report.area_observations),
            conflict_count=conflict_count,
            missing_count=len(report.missing_information),
            timings=state.timings,
            total_seconds=state.total_seconds(),
            ddr_json_path=self.storage.rel(ddr_json_path),
        )
        log.info(f"[{job_id}] Pipeline complete in {result.total_seconds}s")
        return result
