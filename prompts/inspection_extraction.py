"""Inspection extraction prompt (optional LLM-assisted mode)."""

prompt = """\
You are extracting structured observations from a building INSPECTION report.

NOTE: In this system, inspection extraction is performed deterministically in code
(see app/analyzers/inspection.py). This prompt is provided for an optional
LLM-assisted extraction mode and as documentation of the expected schema.

Given the raw page text, return a JSON array of observations. Each item:
{
  "area": "<canonical area name or best guess>",
  "issue": "<concise description of the observed defect>",
  "page": <1-based page number>,
  "negation": <true if the text asserts ABSENCE of an issue, else false>
}

RULES:
- Extract only what the text states. Never infer causes or severity here.
- Preserve the page number for traceability.
- If no area is identifiable, use "Unassigned".
- Return ONLY the JSON array, no commentary.
"""
