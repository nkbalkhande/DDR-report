"""Versioned prompt templates as Python modules.

Each module exposes a module-level ``prompt`` string. Importing from one place
keeps prompt names stable and discoverable::

    from prompts import FINAL_DDR_GENERATION
"""
from prompts.area_observation import prompt as AREA_OBSERVATION
from prompts.ddr_summary import prompt as DDR_SUMMARY
from prompts.evidence_merge import prompt as EVIDENCE_MERGE
from prompts.final_ddr_generation import prompt as FINAL_DDR_GENERATION
from prompts.inspection_extraction import prompt as INSPECTION_EXTRACTION
from prompts.severity_assessment import prompt as SEVERITY_ASSESSMENT
from prompts.thermal_extraction import prompt as THERMAL_EXTRACTION

# Registry keyed by stable name, used by the PromptLibrary.
PROMPTS: dict[str, str] = {
    "final_ddr_generation": FINAL_DDR_GENERATION,
    "area_observation": AREA_OBSERVATION,
    "ddr_summary": DDR_SUMMARY,
    "inspection_extraction": INSPECTION_EXTRACTION,
    "thermal_extraction": THERMAL_EXTRACTION,
    "evidence_merge": EVIDENCE_MERGE,
    "severity_assessment": SEVERITY_ASSESSMENT,
}

__all__ = [
    "PROMPTS",
    "FINAL_DDR_GENERATION",
    "AREA_OBSERVATION",
    "DDR_SUMMARY",
    "INSPECTION_EXTRACTION",
    "THERMAL_EXTRACTION",
    "EVIDENCE_MERGE",
    "SEVERITY_ASSESSMENT",
]
