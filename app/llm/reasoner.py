"""DDR reasoning orchestrator (scatter-gather / fork-join).

Rather than issuing one large LLM request that serially produces every area's
observation, this reasoner exploits the fact that area observations are mutually
independent. It applies a map-reduce pattern:

* **MAP**   - one small LLM call per area, all fanned out and awaited together
              via :func:`asyncio.gather` (bounded by a semaphore).
* **REDUCE** - one small LLM call produces the property-level summary, run
              concurrently with the per-area calls (it depends only on the
              deterministic evidence digest).

Because the independent calls overlap, total LLM latency approaches the slowest
single call instead of the sum of all calls. Verified image references and the
"missing information" section are attached deterministically afterwards, so the
final report never depends on the LLM to reproduce ids or invent gaps.
"""
from __future__ import annotations

import asyncio
import json
from time import perf_counter

from app.config import settings
from app.llm.client import LLMClient, get_llm_client
from app.llm.prompts import PromptLibrary
from app.llm.retry import awith_retries
from app.llm.structured_output import parse_json_response
from app.models.area import Area, CanonicalAreaModel
from app.models.ddr import (
    NOT_AVAILABLE,
    AreaObservation,
    DDRImage,
    DDRReport,
    MissingInformation,
)
from app.services.logger import get_logger

log = get_logger("reasoner")

_SYSTEM_PROMPT = (
    "You are a meticulous building-diagnostics engineer that emits only "
    "valid JSON and never invents facts."
)


class DDRReasoner:
    """Generate a validated DDR from the canonical evidence model."""

    def __init__(
        self,
        client: LLMClient | None = None,
        prompts: PromptLibrary | None = None,
    ) -> None:
        self.client = client or get_llm_client()
        self.prompts = prompts or PromptLibrary()

    async def generate(
        self, model: CanonicalAreaModel, *, source_documents: list[str]
    ) -> DDRReport:
        """Generate a validated DDR using a scatter-gather LLM strategy.

        All per-area calls and the summary call are launched together and awaited
        with :func:`asyncio.gather`, so the dominant LLM latency overlaps instead
        of accumulating.
        """
        started = perf_counter()
        # Bound the fan-out so we never exceed provider rate limits even when a
        # property has many areas.
        semaphore = asyncio.Semaphore(max(1, settings.llm_max_concurrency))

        log.info(
            "DDR reasoner scatter-gather started: "
            f"areas={len(model.areas)}, max_concurrency={settings.llm_max_concurrency}"
        )

        # MAP (one task per area) + REDUCE (summary) launched concurrently.
        area_tasks = [
            asyncio.create_task(self._observe_area(area, semaphore)) for area in model.areas
        ]
        summary_task = asyncio.create_task(self._summarize(model, semaphore))

        area_observations = await asyncio.gather(*area_tasks)
        summary = await summary_task

        report = DDRReport(
            property_issue_summary=summary.get("property_issue_summary") or NOT_AVAILABLE,
            area_observations=list(area_observations),
            additional_notes=summary.get("additional_notes", ""),
            missing_information=self._missing_information(model),
        )
        log.info(
            f"DDR reasoner LLM stage complete in {round(perf_counter() - started, 3)}s "
            f"({len(area_observations)} area call(s) + 1 summary call)"
        )
        return self._finalize(report, model, source_documents)

    # ------------------------------------------------------------------ #
    # MAP: per-area observation (independent -> parallelizable)
    # ------------------------------------------------------------------ #
    async def _observe_area(self, area: Area, semaphore: asyncio.Semaphore) -> AreaObservation:
        area_json = json.dumps(self._area_evidence(area), separators=(",", ":"))
        user_prompt = self.prompts.render("area_observation", area_json=area_json)

        async def _attempt() -> AreaObservation:
            raw = await self.client.acomplete_json(_SYSTEM_PROMPT, user_prompt)
            payload = parse_json_response(raw)
            payload["area"] = area.name  # anchor to the canonical area name
            payload.pop("images", None)  # images are re-attached deterministically
            return AreaObservation.model_validate(payload)

        async with semaphore:
            return await awith_retries(_attempt, max_retries=settings.llm_max_retries)

    # ------------------------------------------------------------------ #
    # REDUCE: property-level summary (depends only on the evidence digest)
    # ------------------------------------------------------------------ #
    async def _summarize(self, model: CanonicalAreaModel, semaphore: asyncio.Semaphore) -> dict:
        digest_json = json.dumps(self._summary_digest(model), separators=(",", ":"))
        user_prompt = self.prompts.render("ddr_summary", digest_json=digest_json)

        async def _attempt() -> dict:
            raw = await self.client.acomplete_json(_SYSTEM_PROMPT, user_prompt)
            payload = parse_json_response(raw)
            if not isinstance(payload, dict):  # pragma: no cover - defensive
                raise ValueError("summary response was not a JSON object")
            return payload

        async with semaphore:
            return await awith_retries(_attempt, max_retries=settings.llm_max_retries)

    # ------------------------------------------------------------------ #
    # Deterministic assembly helpers
    # ------------------------------------------------------------------ #
    @staticmethod
    def _missing_information(model: CanonicalAreaModel) -> list[MissingInformation]:
        return [
            MissingInformation(field=item.split(":")[0].strip(), note=NOT_AVAILABLE)
            for item in model.missing_information
        ]

    def _finalize(
        self,
        report: DDRReport,
        model: CanonicalAreaModel,
        source_documents: list[str],
    ) -> DDRReport:
        report.source_documents = source_documents
        # Re-attach verified images from the evidence model (defensive).
        self._reattach_images(report, model)
        log.info(f"Generated DDR with {len(report.area_observations)} area observation(s)")
        return report

    @staticmethod
    def _reattach_images(report: DDRReport, model: CanonicalAreaModel) -> None:
        """Replace LLM image lists with the verified images from the evidence model."""
        for obs in report.area_observations:
            area = model.get_area(obs.area)
            if area is None:
                continue
            obs.images = [
                DDRImage(
                    image_id=img.image_id,
                    image_path=img.image_path,
                    image_type=img.image_type.value,
                    caption=img.caption,
                )
                for img in area.images
            ]

    @staticmethod
    def _area_evidence(area: Area) -> dict:
        """Compact evidence for a SINGLE area (the unit of the map step).

        Full image metadata is intentionally omitted because images are
        deterministically re-attached after validation; only image ids are kept
        as audit context.
        """
        return {
            "name": area.name,
            "inspection_observations": [
                obs.model_dump(mode="json") for obs in area.inspection_observations
            ],
            "thermal_findings": [
                finding.model_dump(mode="json") for finding in area.thermal_findings
            ],
            "image_ids": area.image_ids,
            "source_pages": area.source_pages,
            "conflicts": area.conflicts,
        }

    @staticmethod
    def _summary_digest(model: CanonicalAreaModel) -> dict:
        """A small cross-area digest for the reduce step.

        Deliberately terse: just enough signal (per-area finding counts and short
        text) for a property-level summary, without the full evidence payload.
        """
        return {
            "areas": [
                {
                    "name": area.name,
                    "inspection_findings": [
                        obs.model_dump(mode="json").get("finding", "")
                        for obs in area.inspection_observations
                    ],
                    "thermal_findings": [
                        finding.model_dump(mode="json").get("finding", "")
                        for finding in area.thermal_findings
                    ],
                    "conflicts": area.conflicts,
                }
                for area in model.areas
            ],
            "unassigned_observations": len(model.unassigned_observations),
            "unassigned_thermal": len(model.unassigned_thermal),
        }


def _ensure_json(value: str) -> dict:
    """Utility used in tests to assert a string is valid JSON."""
    return json.loads(value)
