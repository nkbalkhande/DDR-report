"""Test doubles for the LLM layer.

:class:`FakeDDRClient` implements the :class:`app.llm.client.LLMClient` protocol
deterministically and offline. It parses the canonical evidence embedded in the
prompt and emits a schema-valid DDR JSON, so the full pipeline can be tested
without any network access or API keys (and without LangChain installed).
"""
from __future__ import annotations

import json

from app.models.ddr import NOT_AVAILABLE
from app.models.observation import Severity


class FakeDDRClient:
    """Deterministic offline implementation of the LLMClient protocol.

    Mirrors the scatter-gather reasoner: it inspects the prompt to decide whether
    it is being asked for a single area's observation (map step) or the
    property-level summary (reduce step), and responds accordingly.
    """

    async def acomplete_json(self, system_prompt: str, user_prompt: str) -> str:  # noqa: ARG002
        if "AREA EVIDENCE:" in user_prompt:
            area = self._extract_json(user_prompt, "AREA EVIDENCE:")
            return json.dumps(self._build_area(area))
        if "DDR SUMMARY TASK" in user_prompt:
            digest = self._extract_json(user_prompt, "AREA DIGEST:")
            return json.dumps(self._build_summary_payload(digest))
        # Backwards-compatible fallback: full single-shot evidence model.
        evidence = self._extract_json(user_prompt, "CANONICAL EVIDENCE MODEL:")
        return json.dumps(self._build_ddr(evidence))

    @staticmethod
    def _extract_json(user_prompt: str, start_marker: str) -> dict:
        chunk = user_prompt.split(start_marker, 1)[1].strip()
        # Drop a trailing schema section if present (single-shot fallback).
        chunk = chunk.split("JSON SCHEMA THE OUTPUT MUST SATISFY:", 1)[0].strip()
        return json.loads(chunk)

    def _build_ddr(self, evidence: dict) -> dict:
        areas = evidence.get("areas", [])
        area_observations = [self._build_area(a) for a in areas]
        missing = [
            {"field": item.split(":")[0].strip(), "note": NOT_AVAILABLE}
            for item in evidence.get("missing_information", [])
        ]
        return {
            "property_issue_summary": self._build_summary(area_observations) or NOT_AVAILABLE,
            "area_observations": area_observations,
            "additional_notes": self._build_notes(evidence),
            "missing_information": missing,
        }

    def _build_summary_payload(self, digest: dict) -> dict:
        areas = digest.get("areas", [])
        names = ", ".join(a.get("name", "") for a in areas)
        summary = (
            f"The inspection identified defects across {len(areas)} area(s): {names}."
            if areas
            else NOT_AVAILABLE
        )
        notes = []
        if digest.get("unassigned_observations"):
            notes.append("Some inspection findings could not be attributed to a specific area.")
        if digest.get("unassigned_thermal"):
            notes.append("Some thermal findings could not be attributed to a specific area.")
        return {"property_issue_summary": summary, "additional_notes": " ".join(notes)}

    def _build_area(self, area: dict) -> dict:
        inspection = area.get("inspection_observations", [])
        thermal = area.get("thermal_findings", [])
        conflicts = area.get("conflicts", [])
        severity, reason = self._grade(inspection, thermal, conflicts)
        return {
            "area": area.get("name", "Unknown Area"),
            "observation": self._merge_observation(inspection, thermal),
            "severity": severity.value,
            "severity_reason": reason,
            "root_cause": self._infer_root_cause(inspection, thermal),
            "recommendation": self._recommend(severity, conflicts),
            "conflicts": conflicts,
        }

    @staticmethod
    def _merge_observation(inspection: list, thermal: list) -> str:
        visual = "; ".join(sorted({o.get("finding", "") for o in inspection if o.get("finding")}))
        thermal_txt = "; ".join(sorted({t.get("finding", "") for t in thermal if t.get("finding")}))
        if visual and thermal_txt:
            return f"{visual}. Thermal imaging corroborates: {thermal_txt}".strip()
        return visual or thermal_txt or NOT_AVAILABLE

    @staticmethod
    def _grade(inspection: list, thermal: list, conflicts: list) -> tuple[Severity, str]:
        if conflicts:
            return Severity.MEDIUM, "Conflicting evidence; cautious grade pending verification."
        if inspection and thermal:
            return Severity.HIGH, "Visual defect corroborated by thermal anomaly."
        if inspection:
            return Severity.MEDIUM, "Visual defect without thermal corroboration."
        if thermal:
            return Severity.MEDIUM, "Thermal anomaly without a visual inspection note."
        return Severity.UNKNOWN, "Insufficient evidence to grade severity."

    @staticmethod
    def _infer_root_cause(inspection: list, thermal: list) -> str:
        keywords: set[str] = set()
        for o in inspection:
            keywords.update(o.get("keywords", []))
        if "ceiling_seepage" in keywords:
            return "Probable water ingress through the slab/ceiling junction."
        if "skirting_dampness" in keywords or "dampness" in keywords:
            return "Probable moisture intrusion at lower wall / skirting level."
        if thermal:
            return "Probable moisture intrusion indicated by thermal anomaly."
        return NOT_AVAILABLE

    @staticmethod
    def _recommend(severity: Severity, conflicts: list) -> str:
        if conflicts:
            return "Conduct targeted moisture-meter testing to resolve the conflict."
        if severity in (Severity.HIGH, Severity.CRITICAL):
            return "Investigate and arrest the moisture source, then repair and re-test."
        if severity == Severity.MEDIUM:
            return "Monitor and schedule waterproofing/sealing repairs."
        return "Further inspection recommended."

    @staticmethod
    def _build_summary(area_observations: list) -> str:
        if not area_observations:
            return ""
        areas = ", ".join(a["area"] for a in area_observations)
        return f"The inspection identified defects across {len(area_observations)} area(s): {areas}."

    @staticmethod
    def _build_notes(evidence: dict) -> str:
        notes = []
        if evidence.get("unassigned_observations"):
            notes.append("Some inspection findings could not be attributed to a specific area.")
        if evidence.get("unassigned_thermal"):
            notes.append("Some thermal findings could not be attributed to a specific area.")
        return " ".join(notes)
